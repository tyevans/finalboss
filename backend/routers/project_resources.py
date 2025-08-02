from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access, require_organization_admin
from models.project import Project
from models.project_resource import ProjectResource, ResourceType, ResourceStatus
from schemas.project_resource import ProjectResourceCreate, ProjectResourceUpdate, ProjectResourceResponse

router = APIRouter(prefix="/api/projects/{project_id}/resources", tags=["project-resources"])


@router.post("/", response_model=ProjectResourceResponse, status_code=status.HTTP_201_CREATED)
async def create_project_resource(
    project_id: UUID,
    resource_data: ProjectResourceCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new resource for a project"""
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
    
    # Check if resource slug is unique within the project
    existing_resource = db.query(ProjectResource).filter(
        ProjectResource.project_id == project_id,
        ProjectResource.slug == resource_data.slug,
        ProjectResource.is_active == True
    ).first()
    
    if existing_resource:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Resource slug already exists in this project"
        )
    
    # Create resource
    resource = ProjectResource(
        project_id=project_id,
        **resource_data.model_dump()
    )
    db.add(resource)
    db.commit()
    db.refresh(resource)
    
    # Update project resource count
    project.update_resource_count()
    db.commit()
    
    return resource


@router.get("/", response_model=List[ProjectResourceResponse])
async def get_project_resources(
    project_id: UUID,
    resource_type: Optional[ResourceType] = Query(None, description="Filter by resource type"),
    status_filter: Optional[ResourceStatus] = Query(None, description="Filter by resource status"),
    is_active: Optional[bool] = Query(None, description="Filter by active status"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """Get resources for a project"""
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
    
    query = db.query(ProjectResource).filter(
        ProjectResource.project_id == project_id
    )
    
    if resource_type:
        query = query.filter(ProjectResource.resource_type == resource_type)
    
    if status_filter:
        query = query.filter(ProjectResource.status == status_filter)
    
    if is_active is not None:
        query = query.filter(ProjectResource.is_active == is_active)
    
    resources = query.offset(skip).limit(limit).all()
    return resources


@router.get("/types")
async def get_resource_types():
    """Get available resource types"""
    return {
        "types": [
            {
                "value": resource_type.value,
                "name": resource_type.value.replace("_", " ").title(),
                "description": _get_resource_type_description(resource_type)
            }
            for resource_type in ResourceType
        ]
    }


def _get_resource_type_description(resource_type: ResourceType) -> str:
    """Get description for resource type"""
    descriptions = {
        ResourceType.DATABASE: "Database connection or instance",
        ResourceType.STORAGE: "File storage bucket or volume",
        ResourceType.QUEUE: "Message queue (SQS, RabbitMQ, etc.)",
        ResourceType.CACHE: "Cache service (Redis, Memcached)",
        ResourceType.API_ENDPOINT: "External API endpoint",
        ResourceType.WEBHOOK: "Webhook endpoint",
        ResourceType.CANVAS: "2D canvas for rendering",
        ResourceType.STREAM: "Data stream or event stream",
        ResourceType.SECRET: "Secrets and credentials",
        ResourceType.CONFIG: "Configuration files or data",
        ResourceType.CUSTOM: "Custom resource type"
    }
    return descriptions.get(resource_type, "Unknown resource type")


@router.get("/{resource_id}", response_model=ProjectResourceResponse)
async def get_project_resource(
    project_id: UUID,
    resource_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get specific resource details"""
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
    
    # Get resource
    resource = db.query(ProjectResource).filter(
        ProjectResource.id == resource_id,
        ProjectResource.project_id == project_id
    ).first()
    
    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource not found"
        )
    
    return resource


@router.put("/{resource_id}", response_model=ProjectResourceResponse)
async def update_project_resource(
    project_id: UUID,
    resource_id: UUID,
    resource_data: ProjectResourceUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update project resource"""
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
    
    # Get resource
    resource = db.query(ProjectResource).filter(
        ProjectResource.id == resource_id,
        ProjectResource.project_id == project_id
    ).first()
    
    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource not found"
        )
    
    # Check slug uniqueness if updated
    update_data = resource_data.model_dump(exclude_unset=True)
    if "slug" in update_data:
        existing_resource = db.query(ProjectResource).filter(
            ProjectResource.project_id == project_id,
            ProjectResource.slug == update_data["slug"],
            ProjectResource.id != resource_id,
            ProjectResource.is_active == True
        ).first()
        if existing_resource:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Resource slug already exists in this project"
            )
    
    # Update fields
    for field, value in update_data.items():
        setattr(resource, field, value)
    
    # Update last used timestamp if resource is being used
    if resource.status == ResourceStatus.IN_USE:
        from datetime import datetime, timezone
        resource.last_used_at = datetime.now(timezone.utc)
    
    db.commit()
    db.refresh(resource)
    
    return resource


@router.delete("/{resource_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project_resource(
    project_id: UUID,
    resource_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete (soft delete) project resource"""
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
    
    # Get resource
    resource = db.query(ProjectResource).filter(
        ProjectResource.id == resource_id,
        ProjectResource.project_id == project_id
    ).first()
    
    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource not found"
        )
    
    # Check if resource is currently in use
    if resource.status == ResourceStatus.IN_USE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete resource that is currently in use"
        )
    
    # Soft delete
    resource.is_active = False
    resource.status = ResourceStatus.ARCHIVED
    db.commit()
    
    # Update project resource count
    project.update_resource_count()
    db.commit()


@router.post("/{resource_id}/health-check")
async def perform_health_check(
    project_id: UUID,
    resource_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Perform a health check on the resource"""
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
    
    # Get resource
    resource = db.query(ProjectResource).filter(
        ProjectResource.id == resource_id,
        ProjectResource.project_id == project_id
    ).first()
    
    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource not found"
        )
    
    # Update health check timestamp
    from datetime import datetime, timezone
    resource.last_health_check = datetime.now(timezone.utc)
    
    # Here you would implement actual health check logic based on resource type
    # For now, we'll just return the current health status
    is_healthy = resource.is_healthy() if hasattr(resource, 'is_healthy') else True
    
    if is_healthy:
        if resource.status == ResourceStatus.ERROR:
            resource.status = ResourceStatus.AVAILABLE
    else:
        resource.status = ResourceStatus.ERROR
    
    db.commit()
    
    return {
        "resource_id": str(resource.id),
        "is_healthy": is_healthy,
        "status": resource.status.value,
        "last_health_check": resource.last_health_check.isoformat(),
        "uptime_percentage": resource.uptime_percentage
    }


@router.get("/{resource_id}/stats")
async def get_resource_stats(
    project_id: UUID,
    resource_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get resource usage statistics"""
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
    
    # Get resource
    resource = db.query(ProjectResource).filter(
        ProjectResource.id == resource_id,
        ProjectResource.project_id == project_id
    ).first()
    
    if not resource:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resource not found"
        )
    
    return {
        "resource_id": str(resource.id),
        "total_requests": resource.total_requests,
        "data_transferred_gb": resource.data_transferred_gb,
        "error_count": resource.error_count,
        "error_rate": resource.get_error_rate() if hasattr(resource, 'get_error_rate') else 0,
        "uptime_percentage": resource.uptime_percentage,
        "monthly_cost_usd": resource.monthly_cost_usd / 100 if resource.monthly_cost_usd else 0,  # Convert from cents
        "last_used_at": resource.last_used_at.isoformat() if resource.last_used_at else None,
        "last_health_check": resource.last_health_check.isoformat() if resource.last_health_check else None
    }
