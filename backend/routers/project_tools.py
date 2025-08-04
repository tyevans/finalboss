from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access
from schemas.tool import (
    ProjectToolAssignmentCreate, ProjectToolAssignmentUpdate, ProjectToolAssignmentResponse
)
from models.project_tool import ProjectTool
from models.project import Project
from models.tool import Tool

router = APIRouter(prefix="/api/project-tools", tags=["project-tools"])


@router.post("/", response_model=ProjectToolAssignmentResponse, status_code=status.HTTP_201_CREATED)
async def assign_tool_to_project(
    assignment_data: ProjectToolAssignmentCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Assign a tool to a project"""
    # Check if project exists and user has access
    project = db.query(Project).filter(Project.id == assignment_data.project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    
    await require_organization_access(str(project.organization_id), current_user, db)
    
    # Check if tool exists
    tool = db.query(Tool).filter(Tool.id == assignment_data.tool_id).first()
    if not tool:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found")
    
    # Check if tool is accessible (public or same organization)
    if not tool.is_public and tool.organization_id != project.organization_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Tool is not accessible to this project's organization"
        )
    
    # Check if assignment already exists
    existing_assignment = db.query(ProjectTool).filter(
        ProjectTool.project_id == assignment_data.project_id,
        ProjectTool.tool_id == assignment_data.tool_id
    ).first()
    if existing_assignment:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Tool is already assigned to this project"
        )
    
    # Create the assignment
    assignment = ProjectTool(
        **assignment_data.model_dump(),
        assigned_by_user_id=current_user.db_user.id
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    
    return assignment


@router.get("/", response_model=List[ProjectToolAssignmentResponse])
async def list_project_tool_assignments(
    project_id: Optional[UUID] = Query(None, description="Filter by project ID"),
    tool_id: Optional[UUID] = Query(None, description="Filter by tool ID"),
    organization_id: Optional[UUID] = Query(None, description="Filter by organization ID"),
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    skip: int = Query(0, ge=0, description="Number of assignments to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of assignments to return"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List project tool assignments with optional filtering"""
    query = db.query(ProjectTool).join(Project)
    
    # Apply organization filter
    if organization_id:
        await require_organization_access(str(organization_id), current_user, db)
        query = query.filter(Project.organization_id == organization_id)
    else:
        # Get all organizations the user has access to
        from models.user_organization import UserOrganization
        user_orgs = db.query(UserOrganization.organization_id).filter(
            UserOrganization.user_id == current_user.db_user.id
        ).subquery()
        query = query.filter(Project.organization_id.in_(user_orgs))
    
    # Apply filters
    if project_id:
        query = query.filter(ProjectTool.project_id == project_id)
    if tool_id:
        query = query.filter(ProjectTool.tool_id == tool_id)
    if is_enabled is not None:
        query = query.filter(ProjectTool.is_enabled == is_enabled)
    
    # Apply pagination
    assignments = query.offset(skip).limit(limit).all()
    return assignments


@router.get("/{assignment_id}", response_model=ProjectToolAssignmentResponse)
async def get_project_tool_assignment(
    assignment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get project tool assignment by ID"""
    assignment = db.query(ProjectTool).join(Project).filter(ProjectTool.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(assignment.project.organization_id), current_user, db)
    
    return assignment


@router.put("/{assignment_id}", response_model=ProjectToolAssignmentResponse)
async def update_project_tool_assignment(
    assignment_id: UUID,
    assignment_data: ProjectToolAssignmentUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update project tool assignment"""
    assignment = db.query(ProjectTool).join(Project).filter(ProjectTool.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(assignment.project.organization_id), current_user, db)
    
    # Update fields
    update_data = assignment_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(assignment, field, value)
    
    db.commit()
    db.refresh(assignment)
    return assignment


@router.delete("/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_tool_from_project(
    assignment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove tool assignment from project"""
    assignment = db.query(ProjectTool).join(Project).filter(ProjectTool.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(assignment.project.organization_id), current_user, db)
    
    db.delete(assignment)
    db.commit()


@router.get("/projects/{project_id}/tools", response_model=List[ProjectToolAssignmentResponse])
async def list_project_tools(
    project_id: UUID,
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all tools assigned to a specific project"""
    # Check if project exists and user has access
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    
    await require_organization_access(str(project.organization_id), current_user, db)
    
    query = db.query(ProjectTool).filter(ProjectTool.project_id == project_id)
    
    if is_enabled is not None:
        query = query.filter(ProjectTool.is_enabled == is_enabled)
    
    assignments = query.all()
    return assignments


@router.get("/tools/{tool_id}/projects", response_model=List[ProjectToolAssignmentResponse])
async def list_tool_projects(
    tool_id: UUID,
    organization_id: Optional[UUID] = Query(None, description="Filter by organization ID"),
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all projects that have a specific tool assigned"""
    # Check if tool exists
    tool = db.query(Tool).filter(Tool.id == tool_id).first()
    if not tool:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found")
    
    query = db.query(ProjectTool).join(Project).filter(ProjectTool.tool_id == tool_id)
    
    # Apply organization filter
    if organization_id:
        await require_organization_access(str(organization_id), current_user, db)
        query = query.filter(Project.organization_id == organization_id)
    else:
        # Get all organizations the user has access to
        from models.user_organization import UserOrganization
        user_orgs = db.query(UserOrganization.organization_id).filter(
            UserOrganization.user_id == current_user.db_user.id
        ).subquery()
        query = query.filter(Project.organization_id.in_(user_orgs))
    
    if is_enabled is not None:
        query = query.filter(ProjectTool.is_enabled == is_enabled)
    
    assignments = query.all()
    return assignments
