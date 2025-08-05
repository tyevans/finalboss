from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access
from schemas.agent import (
    AgentCreate, AgentUpdate, AgentResponse, AgentHealthStatus, 
    AgentMetrics, AgentDeployment, AgentStatusUpdate, AgentStatus
)
from schemas.tool import AgentToolAssignmentResponse
from models.agent import Agent
from models.organization import Organization

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.post("/", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    agent_data: AgentCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new agent"""
    # Check if user has access to the organization
    org = db.query(Organization).filter(Organization.id == agent_data.organization_id).first()
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    
    await require_organization_access(str(agent_data.organization_id), current_user, db)
    
    # Check if slug is unique within the organization
    existing_agent = db.query(Agent).filter(
        Agent.organization_id == agent_data.organization_id,
        Agent.slug == agent_data.slug
    ).first()
    if existing_agent:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Agent with this slug already exists in the organization"
        )
    
    # Create the agent
    agent = Agent(**agent_data.model_dump())
    db.add(agent)
    db.commit()
    db.refresh(agent)
    
    return agent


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
    """List agents with optional filtering"""
    query = db.query(Agent)
    
    # If organization_id is provided, check access
    if organization_id:
        await require_organization_access(str(organization_id), current_user, db)
        query = query.filter(Agent.organization_id == organization_id)
    else:
        # Get all organizations the user has access to
        from models.user_organization import UserOrganization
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
    return agents


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get agent by ID"""
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    return agent


@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: UUID,
    agent_data: AgentUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update agent"""
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    # Update fields
    update_data = agent_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(agent, field, value)
    
    db.commit()
    db.refresh(agent)
    return agent


@router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete agent and all associated records"""
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    try:
        # Delete the agent - cascade deletes will handle related records
        db.delete(agent)
        db.commit()
    except Exception as e:
        db.rollback()
        # Log the error for debugging
        import logging
        logging.error(f"Error deleting agent {agent_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete agent: {str(e)}"
        )


@router.get("/{agent_id}/health", response_model=AgentHealthStatus)
async def get_agent_health(
    agent_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get agent health status"""
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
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
    """Get agent performance metrics"""
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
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
    """Deploy agent to specified environment"""
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    # Update deployment information
    agent.deployment_url = deployment_data.deployment_url
    agent.deployment_environment = deployment_data.deployment_environment
    agent.health_check_url = deployment_data.health_check_url
    agent.status = AgentStatus.STARTING
    
    from datetime import datetime, timezone
    agent.last_deployed_at = datetime.now(timezone.utc)
    
    db.commit()
    db.refresh(agent)
    return agent


@router.patch("/{agent_id}/status", response_model=AgentResponse)
async def update_agent_status(
    agent_id: UUID,
    status_data: AgentStatusUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update agent status"""
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    # Update status and related fields
    agent.status = status_data.status
    if status_data.deployment_url:
        agent.deployment_url = status_data.deployment_url
    if status_data.health_check_url:
        agent.health_check_url = status_data.health_check_url
    
    from datetime import datetime, timezone
    agent.last_activity_at = datetime.now(timezone.utc)
    
    db.commit()
    db.refresh(agent)
    return agent


# Agent Tools Endpoint (delegation to agent_tools router functionality)
@router.get("/{agent_id}/tools", response_model=List[AgentToolAssignmentResponse])
async def list_agent_tools(
    agent_id: UUID,
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    skip: int = Query(0, ge=0, description="Number of tool assignments to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of tool assignments to return"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List tools assigned to an agent
    
    This endpoint provides the same functionality as /api/agent-tools/agents/{agent_id}/tools
    but follows the more intuitive REST pattern under the agents resource.
    """
    # Check if agent exists and user has access
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    # Import here to avoid circular imports
    from models.agent_tool import AgentTool
    from sqlalchemy.orm import joinedload
    
    query = db.query(AgentTool).options(joinedload(AgentTool.tool)).filter(AgentTool.agent_id == agent_id)
    
    if is_enabled is not None:
        query = query.filter(AgentTool.is_enabled == is_enabled)
    
    # Apply pagination
    assignments = query.offset(skip).limit(limit).all()
    return assignments
