"""API routes for project world management."""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional, List
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser
from services.project_world_service import ProjectWorldService
from models.project import Project

router = APIRouter(prefix="/projects/{project_id}/world", tags=["project-worlds"])

# Initialize the service
project_world_service = ProjectWorldService()


@router.post("/initialize")
async def initialize_project_world(
    project_id: UUID,
    auto_start: bool = False,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """Initialize an ECS world for a project."""
    
    # Verify project exists and user has access
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Initialize the world
    success = await project_world_service.initialize_project_world(
        db, project_id, auto_start
    )
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to initialize project world")
    
    return {
        "message": "Project world initialized successfully",
        "project_id": str(project_id),
        "auto_started": auto_start
    }


@router.post("/start")
async def start_project_world(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """Start a project's ECS world simulation."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    success = await project_world_service.start_project_world(db, project_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to start project world")
    
    return {
        "message": "Project world started successfully",
        "project_id": str(project_id)
    }


@router.post("/stop")
async def stop_project_world(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """Stop a project's ECS world simulation."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    success = await project_world_service.stop_project_world(db, project_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to stop project world")
    
    return {
        "message": "Project world stopped successfully",
        "project_id": str(project_id)
    }


@router.post("/pause")
async def pause_project_world(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """Pause a project's ECS world simulation."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    success = await project_world_service.pause_project_world(db, project_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to pause project world")
    
    return {
        "message": "Project world paused successfully",
        "project_id": str(project_id)
    }


@router.post("/resume")
async def resume_project_world(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """Resume a paused project's ECS world simulation."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    success = await project_world_service.resume_project_world(db, project_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to resume project world")
    
    return {
        "message": "Project world resumed successfully",
        "project_id": str(project_id)
    }


@router.get("/state")
async def get_project_world_state(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get the current state of a project's ECS world."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    state = project_world_service.get_project_world_state(project_id)
    
    if not state:
        return {
            "project_id": str(project_id),
            "world_status": "not_initialized",
            "message": "Project world not yet initialized"
        }
    
    return state


@router.get("/filesystem-resources")
async def get_project_filesystem_resources(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> List[Dict[str, Any]]:
    """Get filesystem resources (files and directories) from a project's ECS world."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    resources = project_world_service.get_project_filesystem_resources(project_id)
    
    return resources


@router.post("/agents/{agent_id}")
async def add_agent_to_project_world(
    project_id: UUID,
    agent_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """Add an agent to the project's ECS world."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    success = await project_world_service.add_agent_to_project_world(
        db, project_id, agent_id
    )
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to add agent to project world")
    
    return {
        "message": "Agent added to project world successfully",
        "project_id": str(project_id),
        "agent_id": str(agent_id)
    }


@router.post("/tasks/{task_id}")
async def create_task_in_project_world(
    project_id: UUID,
    task_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """Create a task in the project's ECS world."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    success = await project_world_service.create_task_in_project_world(
        db, project_id, task_id
    )
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to create task in project world")
    
    return {
        "message": "Task created in project world successfully",
        "project_id": str(project_id),
        "task_id": str(task_id)
    }


@router.post("/sync")
async def sync_project_world(
    project_id: UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """Sync project world state with database."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    # Run sync in background
    background_tasks.add_task(
        project_world_service.sync_project_with_database,
        db, project_id
    )
    
    return {
        "message": "Project world sync initiated",
        "project_id": str(project_id)
    }


@router.delete("/")
async def cleanup_project_world(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """Clean up and remove a project's ECS world."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    success = await project_world_service.cleanup_project_world(db, project_id)
    
    if not success:
        raise HTTPException(status_code=500, detail="Failed to cleanup project world")
    
    return {
        "message": "Project world cleaned up successfully",
        "project_id": str(project_id)
    }


@router.get("/metrics")
async def get_project_world_metrics(
    project_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
) -> Dict[str, Any]:
    """Get detailed metrics for a project's ECS world."""
    
    # Verify project exists
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    
    state = project_world_service.get_project_world_state(project_id)
    
    if not state:
        raise HTTPException(status_code=404, detail="Project world not initialized")
    
    # Extract and return metrics
    return {
        "project_id": str(project_id),
        "simulation_metrics": {
            "simulation_time": state.get("simulation_time", 0),
            "frame_count": state.get("frame_count", 0),
            "target_fps": state.get("config", {}).get("target_fps", 30)
        },
        "agent_metrics": {
            "total_agents": state.get("agent_count", 0),
            "active_agents": len([a for a in state.get("agents", []) if a.get("active", False)])
        },
        "task_metrics": state.get("task_stats", {}),
        "performance_metrics": state.get("metrics", {}),
        "world_status": state.get("world_status", "unknown")
    }