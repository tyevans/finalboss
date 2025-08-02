from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access, require_organization_admin
from models.project import Project
from models.project_agent import ProjectAgent
from models.agent import Agent
from schemas.project_agent import ProjectAgentCreate, ProjectAgentUpdate, ProjectAgentResponse, ProjectAgentWithDetails

router = APIRouter(prefix="/api/projects/{project_id}/agents", tags=["project-agents"])


@router.post("/", response_model=ProjectAgentResponse, status_code=status.HTTP_201_CREATED)
async def assign_agent_to_project(
    project_id: UUID,
    agent_data: ProjectAgentCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Assign an agent to a project"""
    # Get project and check access
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.is_active == True
    ).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check organization access
    await require_organization_access(str(project.organization_id), current_user, db)
    
    # Verify agent exists and belongs to the same organization
    agent = db.query(Agent).filter(
        Agent.id == agent_data.agent_id,
        Agent.organization_id == project.organization_id,
        Agent.is_active == True
    ).first()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found or doesn't belong to the same organization"
        )
    
    # Check if agent is already assigned to this project
    existing_assignment = db.query(ProjectAgent).filter(
        ProjectAgent.project_id == project_id,
        ProjectAgent.agent_id == agent_data.agent_id
    ).first()
    
    if existing_assignment:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Agent is already assigned to this project"
        )
    
    # Create project agent assignment
    project_agent = ProjectAgent(
        project_id=project_id,
        **agent_data.model_dump()
    )
    db.add(project_agent)
    db.commit()
    db.refresh(project_agent)
    
    # Update project agent count
    project.update_agent_count()
    db.commit()
    
    return project_agent


@router.get("/", response_model=List[ProjectAgentWithDetails])
async def get_project_agents(
    project_id: UUID,
    include_agent_details: bool = Query(True, description="Include agent details"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """Get agents assigned to a project"""
    # Get project and check access
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.is_active == True
    ).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check organization access
    await require_organization_access(str(project.organization_id), current_user, db)
    
    query = db.query(ProjectAgent).filter(
        ProjectAgent.project_id == project_id
    )
    
    if include_agent_details:
        query = query.options(joinedload(ProjectAgent.agent))
    
    if is_active is not None:
        query = query.filter(ProjectAgent.is_active == is_active)
    
    project_agents = query.offset(skip).limit(limit).all()
    
    # Convert to response format
    result = []
    for project_agent in project_agents:
        agent_dict = project_agent.to_dict()
        if include_agent_details and project_agent.agent:
            agent_dict["agent"] = project_agent.agent.to_dict()
        result.append(agent_dict)
    
    return result


@router.get("/{agent_assignment_id}", response_model=ProjectAgentWithDetails)
async def get_project_agent(
    project_id: UUID,
    agent_assignment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific agent assignment details"""
    # Get project and check access
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.is_active == True
    ).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check organization access
    await require_organization_access(str(project.organization_id), current_user, db)
    
    # Get project agent with agent details
    project_agent = db.query(ProjectAgent).options(
        joinedload(ProjectAgent.agent)
    ).filter(
        ProjectAgent.id == agent_assignment_id,
        ProjectAgent.project_id == project_id
    ).first()
    
    if not project_agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent assignment not found"
        )
    
    # Convert to response format
    agent_dict = project_agent.to_dict()
    if project_agent.agent:
        agent_dict["agent"] = project_agent.agent.to_dict()
    
    return agent_dict


@router.put("/{agent_assignment_id}", response_model=ProjectAgentResponse)
async def update_project_agent(
    project_id: UUID,
    agent_assignment_id: UUID,
    agent_data: ProjectAgentUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update agent assignment configuration"""
    # Get project and check access
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.is_active == True
    ).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check organization access
    await require_organization_access(str(project.organization_id), current_user, db)
    
    # Get project agent
    project_agent = db.query(ProjectAgent).filter(
        ProjectAgent.id == agent_assignment_id,
        ProjectAgent.project_id == project_id
    ).first()
    
    if not project_agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent assignment not found"
        )
    
    # Update fields
    update_data = agent_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(project_agent, field, value)
    
    # Update activity timestamp
    project_agent.update_activity()
    
    db.commit()
    db.refresh(project_agent)
    
    return project_agent


@router.delete("/{agent_assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_agent_from_project(
    project_id: UUID,
    agent_assignment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove agent from project"""
    # Get project and check access
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.is_active == True
    ).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check organization access
    await require_organization_access(str(project.organization_id), current_user, db)
    
    # Get project agent
    project_agent = db.query(ProjectAgent).filter(
        ProjectAgent.id == agent_assignment_id,
        ProjectAgent.project_id == project_id
    ).first()
    
    if not project_agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent assignment not found"
        )
    
    # Check if agent is required
    if project_agent.is_required:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot remove required agent from project"
        )
    
    # Remove assignment
    db.delete(project_agent)
    db.commit()
    
    # Update project agent count
    project.update_agent_count()
    db.commit()


@router.post("/{agent_assignment_id}/activate", response_model=ProjectAgentResponse)
async def activate_project_agent(
    project_id: UUID,
    agent_assignment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Activate agent in project"""
    # Get project and check access
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.is_active == True
    ).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check organization access
    await require_organization_access(str(project.organization_id), current_user, db)
    
    # Get project agent
    project_agent = db.query(ProjectAgent).filter(
        ProjectAgent.id == agent_assignment_id,
        ProjectAgent.project_id == project_id
    ).first()
    
    if not project_agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent assignment not found"
        )
    
    if project_agent.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Agent is already active"
        )
    
    # Activate agent
    project_agent.is_active = True
    project_agent.update_activity()
    
    db.commit()
    db.refresh(project_agent)
    
    return project_agent


@router.post("/{agent_assignment_id}/deactivate", response_model=ProjectAgentResponse)
async def deactivate_project_agent(
    project_id: UUID,
    agent_assignment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Deactivate agent in project"""
    # Get project and check access
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.is_active == True
    ).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check organization access
    await require_organization_access(str(project.organization_id), current_user, db)
    
    # Get project agent
    project_agent = db.query(ProjectAgent).filter(
        ProjectAgent.id == agent_assignment_id,
        ProjectAgent.project_id == project_id
    ).first()
    
    if not project_agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent assignment not found"
        )
    
    if not project_agent.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Agent is already inactive"
        )
    
    # Check if agent is required
    if project_agent.is_required:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate required agent"
        )
    
    # Deactivate agent
    project_agent.is_active = False
    
    db.commit()
    db.refresh(project_agent)
    
    return project_agent


@router.get("/{agent_assignment_id}/stats")
async def get_project_agent_stats(
    project_id: UUID,
    agent_assignment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get agent performance statistics within the project"""
    # Get project and check access
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.is_active == True
    ).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check organization access
    await require_organization_access(str(project.organization_id), current_user, db)
    
    # Get project agent
    project_agent = db.query(ProjectAgent).filter(
        ProjectAgent.id == agent_assignment_id,
        ProjectAgent.project_id == project_id
    ).first()
    
    if not project_agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent assignment not found"
        )
    
    return {
        "agent_assignment_id": str(project_agent.id),
        "project_requests": project_agent.project_requests,
        "project_errors": project_agent.project_errors,
        "project_uptime_minutes": project_agent.project_uptime_minutes,
        "success_rate": project_agent.get_project_success_rate(),
        "error_rate": project_agent.get_project_error_rate(),
        "last_activity_at": project_agent.last_activity_at.isoformat() if project_agent.last_activity_at else None,
        "assigned_at": project_agent.assigned_at.isoformat() if project_agent.assigned_at else None
    }
