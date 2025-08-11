"""ECS-based agent management API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from uuid import UUID
import json
import asyncio

from database import get_db
from schemas.agent import (
    AgentCreate, AgentUpdate, AgentResponse, AgentHealthStatus, 
    AgentMetrics, AgentDeployment, AgentStatusUpdate, AgentStatus
)
from schemas.agent_query import QueryRequest, QueryResponse
from schemas.agent_chat import ChatSessionCreate, ChatSessionResponse, ChatMessageRequest, ChatMessageResponse, AgentStatusResponse
from schemas.tool import AgentToolAssignmentResponse
from services.ecs_agent_service import ECSAgentService
from services.auth import get_current_user, CurrentUser, require_organization_access
from models.user import User
from finalboss.components.message import MessageComponent
from finalboss.components.task import TaskComponent
from finalboss.ai.components.cognitive import AIComponent

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.post("/", response_model=AgentResponse)
async def create_agent(
    agent_data: AgentCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new agent in the ECS world."""
    # Extract organization_id from request body
    organization_id = agent_data.organization_id
    
    # Check if user has access to the organization
    await require_organization_access(str(organization_id), current_user, db)
    
    service = ECSAgentService.get_instance(db)
    
    try:
        agent = await service.create_agent(agent_data, organization_id)
        return AgentResponse.model_validate(agent)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get an agent by ID."""
    service = ECSAgentService.get_instance(db)
    
    agent = await service.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return AgentResponse.model_validate(agent)


@router.patch("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: UUID,
    update_data: AgentUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update an agent."""
    service = ECSAgentService.get_instance(db)
    
    agent = await service.update_agent(agent_id, update_data)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return AgentResponse.model_validate(agent)


@router.delete("/{agent_id}")
async def delete_agent(
    agent_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete an agent."""
    service = ECSAgentService.get_instance(db)
    
    success = await service.delete_agent(agent_id)
    if not success:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return {"message": "Agent deleted successfully"}


@router.get("/", response_model=List[AgentResponse])
async def list_agents(
    organization_id: Optional[UUID] = Query(None, description="Filter by organization ID"),
    agent_type: Optional[str] = Query(None, description="Filter by agent type"),
    status: Optional[AgentStatus] = Query(None, description="Filter by agent status"),
    skip: int = Query(0, ge=0, description="Number of agents to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of agents to return"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List agents with optional filtering."""
    from models.agent import Agent
    from models.user_organization import UserOrganization
    
    query = db.query(Agent)
    
    # If organization_id is provided, check access
    if organization_id:
        await require_organization_access(str(organization_id), current_user, db)
        query = query.filter(Agent.organization_id == organization_id)
    else:
        # Get all organizations the user has access to
        user_orgs = db.query(UserOrganization.organization_id).filter(
            UserOrganization.user_id == current_user.db_user.id
        ).subquery()
        query = query.filter(Agent.organization_id.in_(user_orgs))
    
    # Apply filters
    if agent_type:
        query = query.filter(Agent.agent_type == agent_type)
    if status:
        query = query.filter(Agent.status == status)
    
    # Apply pagination
    agents = query.offset(skip).limit(limit).all()
    return [AgentResponse.model_validate(agent) for agent in agents]


@router.get("/organization/{organization_id}", response_model=List[AgentResponse])
async def list_organization_agents(
    organization_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all agents for an organization."""
    # Check if user has access to the organization
    await require_organization_access(str(organization_id), current_user, db)
    
    service = ECSAgentService.get_instance(db)
    
    agents = await service.get_all_agents(organization_id)
    return [AgentResponse.model_validate(agent) for agent in agents]


@router.post("/{agent_id}/activate")
async def activate_agent_in_ecs(
    agent_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Activate a regular agent in the ECS system."""
    from models.agent import Agent, AgentStatus
    
    # Get the agent from database
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    service = ECSAgentService.get_instance(db)
    
    # Check if agent is already in ECS
    if agent_id in service.entity_map:
        return {"message": "Agent already active in ECS", "status": "already_active"}
    
    # Create ECS entity for the agent
    entity = await service._create_ecs_entity(agent)
    service.entity_map[agent_id] = entity
    service.agent_map[entity.id] = agent
    
    # Update agent status to active
    agent.status = AgentStatus.ACTIVE
    db.commit()
    
    return {"message": "Agent activated in ECS successfully", "status": "activated"}


@router.get("/{agent_id}/status", response_model=AgentStatusResponse)
async def get_agent_status(
    agent_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get current ECS status of an agent."""
    service = ECSAgentService.get_instance(db)
    
    status = service.get_agent_status(agent_id)
    return AgentStatusResponse(**status)


@router.get("/{agent_id}/health", response_model=AgentHealthStatus)
async def get_agent_health(
    agent_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get agent health status."""
    from models.agent import Agent
    from models.organization import Organization
    
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    return AgentHealthStatus(
        agent_id=agent.id,
        status=agent.status,
        is_healthy=agent.is_healthy(),
        last_health_check=agent.last_health_check,
        response_time_ms=agent.average_response_time_ms
    )


@router.get("/{agent_id}/metrics", response_model=AgentMetrics)
async def get_agent_metrics(
    agent_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get agent performance metrics."""
    from models.agent import Agent
    
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    return AgentMetrics(
        agent_id=agent.id,
        total_requests=agent.total_requests,
        successful_requests=agent.successful_requests,
        failed_requests=agent.failed_requests,
        success_rate=agent.success_rate,
        error_rate=agent.error_rate,
        average_response_time_ms=agent.average_response_time_ms,
        last_activity_at=agent.last_activity_at
    )


@router.post("/{agent_id}/deploy", response_model=AgentResponse)
async def deploy_agent(
    agent_id: UUID,
    deployment_data: AgentDeployment,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deploy agent to specified environment."""
    from models.agent import Agent
    from datetime import datetime, timezone
    
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    # Update deployment information
    agent.deployment_url = deployment_data.deployment_url
    agent.deployment_environment = deployment_data.deployment_environment
    agent.health_check_url = deployment_data.health_check_url
    agent.status = AgentStatus.STARTING
    agent.last_deployed_at = datetime.now(timezone.utc)
    
    db.commit()
    db.refresh(agent)
    return AgentResponse.model_validate(agent)


@router.patch("/{agent_id}/status", response_model=AgentResponse)
async def update_agent_status(
    agent_id: UUID,
    status_data: AgentStatusUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update agent status."""
    from models.agent import Agent
    from datetime import datetime, timezone
    
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    # Update status and related fields
    agent.status = status_data.status
    if status_data.deployment_url:
        agent.deployment_url = status_data.deployment_url
    if status_data.health_check_url:
        agent.health_check_url = status_data.health_check_url
    agent.last_activity_at = datetime.now(timezone.utc)
    
    db.commit()
    db.refresh(agent)
    return AgentResponse.model_validate(agent)


@router.get("/{agent_id}/tools", response_model=List[AgentToolAssignmentResponse])
async def list_agent_tools(
    agent_id: UUID,
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    skip: int = Query(0, ge=0, description="Number of tool assignments to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of tool assignments to return"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List tools assigned to an agent."""
    from models.agent import Agent
    from models.agent_tool import AgentTool
    from sqlalchemy.orm import joinedload
    
    # Check if agent exists and user has access
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    query = db.query(AgentTool).options(joinedload(AgentTool.tool)).filter(AgentTool.agent_id == agent_id)
    
    if is_enabled is not None:
        query = query.filter(AgentTool.is_enabled == is_enabled)
    
    # Apply pagination
    assignments = query.offset(skip).limit(limit).all()
    return [AgentToolAssignmentResponse.model_validate(assignment) for assignment in assignments]


@router.post("/{agent_id}/tools/{tool_id}")
async def assign_tool(
    agent_id: UUID,
    tool_id: UUID,
    configuration: Optional[Dict[str, Any]] = None,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Assign a tool to an agent."""
    service = ECSAgentService.get_instance(db)
    
    success = await service.assign_tool(agent_id, tool_id, configuration)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to assign tool")
    
    return {"message": "Tool assigned successfully"}


@router.post("/{agent_id}/query", response_model=QueryResponse)
async def query_agent(
    agent_id: UUID,
    query: QueryRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a query to an agent."""
    service = ECSAgentService.get_instance(db)
    
    try:
        response = await service.query_agent(agent_id, query, current_user.db_user.id)
        return response
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except TimeoutError:
        raise HTTPException(status_code=408, detail="Agent response timeout")


@router.post("/{agent_id}/chat/sessions", response_model=ChatSessionResponse)
async def create_chat_session(
    agent_id: UUID,
    session_data: ChatSessionCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new chat session with an agent."""
    service = ECSAgentService.get_instance(db)
    
    try:
        session = await service.create_chat_session(
            agent_id,
            current_user.db_user.id,
            session_data.title
        )
        return ChatSessionResponse.model_validate(session)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/chat/sessions/{session_id}/messages", response_model=ChatMessageResponse)
async def send_chat_message(
    session_id: UUID,
    message: ChatMessageRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Send a message in a chat session."""
    service = ECSAgentService.get_instance(db)
    
    try:
        response = await service.send_chat_message(
            session_id,
            message.content,
            current_user.db_user.id
        )
        return ChatMessageResponse.model_validate(response)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.websocket("/{agent_id}/events")
async def websocket_agent_events(
    websocket: WebSocket,
    agent_id: UUID,
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for real-time agent events."""
    await websocket.accept()
    
    service = ECSAgentService.get_instance(db)
    
    if agent_id not in service.entity_map:
        await websocket.send_json({"error": "Agent not found or inactive"})
        await websocket.close()
        return
    
    entity = service.entity_map[agent_id]
    
    try:
        while True:
            # Get agent components
            message_comp = service.world.get_component(entity, MessageComponent)
            task_comp = service.world.get_component(entity, TaskComponent)
            ai_comp = service.world.get_component(entity, AIComponent)
            
            events = []
            
            # Check for new messages
            if message_comp and message_comp.outbox:
                for msg in message_comp.outbox[:]:  # Copy list to avoid modification during iteration
                    events.append({
                        "type": "message",
                        "data": {
                            "role": msg.sender,
                            "content": msg.content,
                            "metadata": msg.metadata
                        }
                    })
                    message_comp.outbox.remove(msg)
            
            # Check for task events
            if task_comp:
                task_events = task_comp.get_pending_events()
                for event in task_events:
                    events.append({
                        "type": "task_event",
                        "data": event
                    })
            
            # Check AI state changes
            if ai_comp:
                events.append({
                    "type": "ai_state",
                    "data": {
                        "state": ai_comp.state.value,
                        "last_decision_time": ai_comp.last_decision_time
                    }
                })
            
            # Send events to client
            for event in events:
                await websocket.send_json(event)
            
            # Small delay to prevent busy-waiting
            await asyncio.sleep(0.1)
            
    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({"error": str(e)})
        await websocket.close()


@router.get("/{agent_id}/stream")
async def stream_agent_events(
    agent_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Stream agent events using Server-Sent Events."""
    service = ECSAgentService.get_instance(db)
    
    if agent_id not in service.entity_map:
        raise HTTPException(status_code=404, detail="Agent not found or inactive")
    
    entity = service.entity_map[agent_id]
    
    async def event_generator():
        """Generate SSE events."""
        while True:
            try:
                # Get components
                message_comp = service.world.get_component(entity, MessageComponent)
                task_comp = service.world.get_component(entity, TaskComponent)
                
                # Check for messages
                if message_comp and message_comp.outbox:
                    for msg in message_comp.outbox[:]:
                        event_data = {
                            "type": "message",
                            "role": msg.sender,
                            "content": msg.content,
                            "metadata": msg.metadata
                        }
                        yield f"data: {json.dumps(event_data)}\n\n"
                        message_comp.outbox.remove(msg)
                
                # Check for task events
                if task_comp:
                    events = task_comp.get_pending_events()
                    for event in events:
                        event_data = {
                            "type": "task_event",
                            **event
                        }
                        yield f"data: {json.dumps(event_data)}\n\n"
                
                # Heartbeat
                yield f": heartbeat\n\n"
                
                await asyncio.sleep(0.5)
                
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
                break
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


# Global world simulation endpoints removed - simulations should only run within project orchestrators or ECS chat sessions
# The following endpoints have been disabled:
# - POST /world/pause
# - POST /world/resume
# - GET /world/stats
# - POST /world/simulation/start
# - POST /world/simulation/stop