"""API endpoints for agent task management."""

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from datetime import datetime
import json
import asyncio

from database import get_db
from schemas.agent_task import (
    TaskCreateRequest,
    TaskBatchCreateRequest,
    TaskResponse,
    TaskTreeResponse,
    TaskEventResponse,
    TaskDelegationRequest,
    TaskDelegationResponse,
    TaskStreamEvent,
    TaskStatusResponse
)
from services.agent_task_service import AgentTaskService
from services.auth import get_current_user
from models.user import User
from models.agent_task import TaskStatus
from finalboss.orchestration.orchestrator import AgentOrchestrator
from finalboss.components.task import TaskComponent

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


@router.post("/agents/{agent_id}/tasks", response_model=TaskResponse)
async def create_task(
    agent_id: UUID,
    task: TaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new task for an agent."""
    service = AgentTaskService(db)
    
    # Convert request to TaskDefinition
    from finalboss.components.task import TaskDefinition
    task_def = TaskDefinition(
        title=task.title,
        description=task.description,
        task_type=task.task_type.value,
        input_context=task.input_context,
        priority=task.priority.value
    )
    
    created_task = await service.create_task(
        agent_id=agent_id,
        task_definition=task_def,
        parent_task_id=task.parent_task_id
    )
    
    return TaskResponse.model_validate(created_task)


@router.post("/agents/{agent_id}/tasks/batch", response_model=List[TaskResponse])
async def create_batch_tasks(
    agent_id: UUID,
    request: TaskBatchCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create multiple tasks for an agent."""
    service = AgentTaskService(db)
    
    tasks = await service.create_batch_tasks(agent_id, request)
    
    return [TaskResponse.model_validate(t) for t in tasks]


@router.get("/agents/{agent_id}/tasks", response_model=List[TaskResponse])
async def get_agent_tasks(
    agent_id: UUID,
    status: Optional[TaskStatus] = Query(None),
    include_subtasks: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all tasks for an agent."""
    service = AgentTaskService(db)
    
    tasks = await service.get_agent_tasks(
        agent_id=agent_id,
        status=status,
        include_subtasks=include_subtasks
    )
    
    return [TaskResponse.model_validate(t) for t in tasks]


@router.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a specific task."""
    service = AgentTaskService(db)
    
    task = await service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return TaskResponse.model_validate(task)


@router.get("/tasks/{task_id}/tree", response_model=TaskTreeResponse)
async def get_task_tree(
    task_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get a task with its full subtask tree."""
    service = AgentTaskService(db)
    
    tree = await service.get_task_tree(task_id)
    if not tree:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return tree


@router.patch("/tasks/{task_id}/status")
async def update_task_status(
    task_id: UUID,
    status: TaskStatus,
    output_result: Optional[dict] = None,
    error_message: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update task status."""
    service = AgentTaskService(db)
    
    task = await service.update_task_status(
        task_id=task_id,
        status=status,
        output_result=output_result,
        error_message=error_message
    )
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return TaskResponse.model_validate(task)


@router.post("/tasks/{task_id}/assign/{agent_id}")
async def assign_task(
    task_id: UUID,
    agent_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Assign a task to a specific agent."""
    service = AgentTaskService(db)
    
    task = await service.assign_task_to_agent(task_id, agent_id)
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return TaskResponse.model_validate(task)


@router.get("/tasks/{task_id}/events", response_model=List[TaskEventResponse])
async def get_task_events(
    task_id: UUID,
    limit: int = Query(100, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get events for a specific task."""
    service = AgentTaskService(db)
    
    events = await service.get_task_events(task_id, limit)
    
    return events


@router.get("/agents/{agent_id}/events", response_model=List[TaskEventResponse])
async def get_agent_events(
    agent_id: UUID,
    since: Optional[datetime] = Query(None),
    limit: int = Query(100, le=1000),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all task events for an agent."""
    service = AgentTaskService(db)
    
    events = await service.get_agent_events(agent_id, since, limit)
    
    return events


@router.post("/delegate", response_model=TaskDelegationResponse)
async def delegate_tasks(
    request: TaskDelegationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delegate tasks to sub-agents through the ECS system."""
    
    # Get the agent's entity from the orchestrator
    orchestrator = AgentOrchestrator.get_instance()
    entity = orchestrator.get_agent_entity(request.agent_id)
    
    if not entity:
        raise HTTPException(status_code=404, detail="Agent not found in ECS")
    
    # Get the task component
    task_comp = orchestrator.world.component_manager.get_component(
        entity.id, TaskComponent
    )
    
    if not task_comp:
        raise HTTPException(
            status_code=400,
            detail="Agent does not have task management capability"
        )
    
    # Use the task delegation tool
    from finalboss.builtin_tools.task_delegation import TaskDelegationTool
    
    result = await TaskDelegationTool.execute(
        task_component=task_comp,
        tasks=request.tasks,
        execution_strategy=request.execution_strategy
    )
    
    return TaskDelegationResponse(**result)


@router.get("/agents/{agent_id}/status", response_model=TaskStatusResponse)
async def get_agent_task_status(
    agent_id: UUID,
    include_subtasks: bool = Query(True),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get the current task execution status for an agent."""
    
    # Get the agent's entity from the orchestrator
    orchestrator = AgentOrchestrator.get_instance()
    entity = orchestrator.get_agent_entity(agent_id)
    
    if not entity:
        raise HTTPException(status_code=404, detail="Agent not found in ECS")
    
    # Get the task component
    task_comp = orchestrator.world.component_manager.get_component(
        entity.id, TaskComponent
    )
    
    if not task_comp:
        raise HTTPException(
            status_code=400,
            detail="Agent does not have task management capability"
        )
    
    # Use the status tool
    from finalboss.builtin_tools.task_delegation import TaskStatusTool
    
    result = await TaskStatusTool.execute(
        task_component=task_comp,
        include_subtasks=include_subtasks
    )
    
    if result["success"]:
        return TaskStatusResponse(**result["status"])
    else:
        raise HTTPException(status_code=500, detail=result.get("error"))


@router.get("/agents/{agent_id}/events/stream")
async def stream_task_events(
    agent_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Stream task events for an agent using Server-Sent Events."""
    
    async def event_generator():
        """Generate SSE events."""
        orchestrator = AgentOrchestrator.get_instance()
        last_check = datetime.utcnow()
        
        while True:
            try:
                # Get agent entity
                entity = orchestrator.get_agent_entity(agent_id)
                if not entity:
                    yield f"data: {json.dumps({'error': 'Agent not found'})}\n\n"
                    break
                
                # Get task component
                task_comp = orchestrator.world.component_manager.get_component(
                    entity.id, TaskComponent
                )
                
                if task_comp:
                    # Get pending events
                    events = task_comp.get_pending_events()
                    
                    for event in events:
                        stream_event = TaskStreamEvent(
                            type=event["type"],
                            message=event["message"],
                            data=event.get("data", {}),
                            timestamp=event["timestamp"],
                            task_id=event.get("task_id"),
                            agent_id=str(agent_id),
                            depth=event.get("depth", 0)
                        )
                        
                        yield f"data: {stream_event.model_dump_json()}\n\n"
                
                # Also get database events
                service = AgentTaskService(db)
                db_events = await service.get_agent_events(
                    agent_id, since=last_check, limit=10
                )
                
                for db_event in db_events:
                    stream_event = TaskStreamEvent(
                        type=db_event.event_type,
                        message=db_event.message or "",
                        data=db_event.event_data or {},
                        timestamp=db_event.created_at.isoformat(),
                        task_id=str(db_event.task_id),
                        agent_id=str(db_event.agent_id),
                        depth=0
                    )
                    
                    yield f"data: {stream_event.model_dump_json()}\n\n"
                
                last_check = datetime.utcnow()
                
                # Send heartbeat
                yield f": heartbeat\n\n"
                
                # Wait before next check
                await asyncio.sleep(1)
                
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


@router.websocket("/agents/{agent_id}/events/ws")
async def websocket_task_events(
    websocket: WebSocket,
    agent_id: UUID,
    db: Session = Depends(get_db)
):
    """WebSocket endpoint for real-time task events."""
    await websocket.accept()
    
    orchestrator = AgentOrchestrator.get_instance()
    
    try:
        while True:
            # Get agent entity
            entity = orchestrator.get_agent_entity(agent_id)
            if not entity:
                await websocket.send_json({"error": "Agent not found"})
                break
            
            # Get task component
            task_comp = orchestrator.world.component_manager.get_component(
                entity.id, TaskComponent
            )
            
            if task_comp:
                # Get pending events
                events = task_comp.get_pending_events()
                
                for event in events:
                    stream_event = TaskStreamEvent(
                        type=event["type"],
                        message=event["message"],
                        data=event.get("data", {}),
                        timestamp=event["timestamp"],
                        task_id=event.get("task_id"),
                        agent_id=str(agent_id),
                        depth=event.get("depth", 0)
                    )
                    
                    await websocket.send_json(stream_event.model_dump())
            
            # Small delay to prevent busy-waiting
            await asyncio.sleep(0.1)
            
    except WebSocketDisconnect:
        pass
    except Exception as e:
        await websocket.send_json({"error": str(e)})
        await websocket.close()