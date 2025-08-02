from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access, require_organization_admin
from models.project import Project, ProjectStatus
from models.project_template import ProjectTemplate
from models.organization import Organization
from schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse, ProjectWithDetails

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.post("/", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    organization_id: UUID = Query(..., description="Organization ID"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new project"""
    # Check organization access
    await require_organization_access(str(organization_id), current_user, db)
    
    # Verify organization exists
    organization = db.query(Organization).filter(
        Organization.id == organization_id,
        Organization.is_active == True
    ).first()
    if not organization:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    # Verify template exists and is active
    template = db.query(ProjectTemplate).filter(
        ProjectTemplate.id == project_data.template_id,
        ProjectTemplate.is_active == True
    ).first()
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project template not found"
        )
    
    # Check if slug is unique within organization
    existing_project = db.query(Project).filter(
        Project.organization_id == organization_id,
        Project.slug == project_data.slug,
        Project.is_active == True
    ).first()
    if existing_project:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project slug already exists in organization"
        )
    
    # Create project
    project = Project(
        organization_id=organization_id,
        **project_data.model_dump()
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    
    # Increment template usage
    template.increment_usage()
    db.commit()
    
    return project


@router.get("/", response_model=List[ProjectResponse])
async def get_projects(
    organization_id: UUID = Query(..., description="Organization ID"),
    status_filter: Optional[ProjectStatus] = Query(None, description="Filter by project status"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """Get projects for an organization"""
    # Check organization access
    await require_organization_access(str(organization_id), current_user, db)
    
    query = db.query(Project).filter(
        Project.organization_id == organization_id,
        Project.is_active == True
    )
    
    if status_filter:
        query = query.filter(Project.status == status_filter)
    
    projects = query.offset(skip).limit(limit).all()
    return projects


@router.get("/{project_id}", response_model=ProjectWithDetails)
async def get_project(
    project_id: UUID,
    include_agents: bool = Query(False, description="Include project agents"),
    include_resources: bool = Query(False, description="Include project resources"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get project details"""
    # Get project with template
    query = db.query(Project).options(joinedload(Project.template))
    
    if include_agents:
        query = query.options(joinedload(Project.agents))
    
    if include_resources:
        query = query.options(joinedload(Project.resources))
    
    project = query.filter(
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
    
    # Convert to response format
    project_dict = project.to_dict()
    project_dict["template"] = project.template.to_dict() if project.template else None
    
    if include_agents:
        project_dict["agents"] = [agent.to_dict() for agent in project.agents]
    
    if include_resources:
        project_dict["resources"] = [resource.to_dict() for resource in project.resources]
    
    return project_dict


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: UUID,
    project_data: ProjectUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update project"""
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.is_active == True
    ).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check organization admin access for certain operations
    membership = await require_organization_access(str(project.organization_id), current_user, db)
    
    # Some operations require admin access
    admin_fields = ["status", "allocated_memory_mb", "allocated_cpu_cores", "storage_quota_gb"]
    update_data = project_data.model_dump(exclude_unset=True)
    
    if any(field in update_data for field in admin_fields):
        await require_organization_admin(str(project.organization_id), current_user, db)
    
    # Check slug uniqueness if updated
    if "slug" in update_data:
        existing_project = db.query(Project).filter(
            Project.organization_id == project.organization_id,
            Project.slug == update_data["slug"],
            Project.id != project_id,
            Project.is_active == True
        ).first()
        if existing_project:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Project slug already exists in organization"
            )
    
    # Update fields
    for field, value in update_data.items():
        setattr(project, field, value)
    
    db.commit()
    db.refresh(project)
    
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete (soft delete) project"""
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.is_active == True
    ).first()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Check organization admin access
    await require_organization_admin(str(project.organization_id), current_user, db)
    
    # Soft delete
    project.is_active = False
    project.status = ProjectStatus.ARCHIVED
    db.commit()


@router.post("/{project_id}/start", response_model=ProjectResponse)
async def start_project(
    project_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Start a project"""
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
    
    if project.status == ProjectStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project is already active"
        )
    
    # Update status
    project.status = ProjectStatus.ACTIVE
    from datetime import datetime, timezone
    project.last_activity_at = datetime.now(timezone.utc)
    
    db.commit()
    db.refresh(project)
    
    return project


@router.post("/{project_id}/stop", response_model=ProjectResponse)
async def stop_project(
    project_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Stop a project"""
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
    
    if project.status == ProjectStatus.STOPPED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project is already stopped"
        )
    
    # Update status
    project.status = ProjectStatus.STOPPED
    
    db.commit()
    db.refresh(project)
    
    return project


@router.get("/{project_id}/health")
async def get_project_health(
    project_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get project health status"""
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
    
    return {
        "project_id": str(project.id),
        "is_healthy": project.is_healthy(),
        "status": project.status.value,
        "agent_count": project.agent_count,
        "resource_count": project.resource_count,
        "total_requests": project.total_requests,
        "total_uptime_minutes": project.total_uptime_minutes,
        "last_activity_at": project.last_activity_at.isoformat() if project.last_activity_at else None
    }
