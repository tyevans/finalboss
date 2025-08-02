from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_realm_roles
from models.project_template import ProjectTemplate, ProjectTemplateType
from schemas.project_template import ProjectTemplateCreate, ProjectTemplateUpdate, ProjectTemplateResponse

router = APIRouter(prefix="/api/project-templates", tags=["project-templates"])


@router.get("/debug/user-roles")
async def debug_user_roles(
    current_user: CurrentUser = Depends(get_current_user)
):
    """Debug endpoint to check what roles the current user has"""
    return {
        "username": current_user.username,
        "keycloak_id": current_user.keycloak_id,
        "realm_roles": current_user.realm_roles,
        "client_roles": current_user.client_roles,
        "all_roles": current_user.all_roles,
        "keycloak_user_data": current_user.keycloak_user
    }


@router.post("/", response_model=ProjectTemplateResponse, status_code=status.HTTP_201_CREATED)
@require_realm_roles(["admin", "template_manager"])
async def create_project_template(
    template_data: ProjectTemplateCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new project template (admin only)"""
    # Check if slug is unique
    existing_template = db.query(ProjectTemplate).filter(
        ProjectTemplate.slug == template_data.slug
    ).first()
    if existing_template:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Template slug already exists"
        )
    
    # Create template
    template = ProjectTemplate(**template_data.model_dump())
    db.add(template)
    db.commit()
    db.refresh(template)
    
    return template


@router.get("/", response_model=List[ProjectTemplateResponse])
async def get_project_templates(
    template_type: Optional[ProjectTemplateType] = Query(None, description="Filter by template type"),
    category: Optional[str] = Query(None, description="Filter by category"),
    is_public: Optional[bool] = Query(True, description="Filter by public/private"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000)
):
    """Get project templates"""
    query = db.query(ProjectTemplate).filter(
        ProjectTemplate.is_active == True
    )
    
    # Filter by public/private (non-admin users can only see public templates)
    if not any(role in current_user.all_roles for role in ["admin", "template_manager"]):
        query = query.filter(ProjectTemplate.is_public == True)
    elif is_public is not None:
        query = query.filter(ProjectTemplate.is_public == is_public)
    
    if template_type:
        query = query.filter(ProjectTemplate.template_type == template_type)
    
    if category:
        query = query.filter(ProjectTemplate.category == category)
    
    templates = query.offset(skip).limit(limit).all()
    return templates


@router.get("/types")
async def get_template_types():
    """Get available project template types"""
    return {
        "types": [
            {
                "value": template_type.value,
                "name": template_type.value.replace("_", " ").title()
            }
            for template_type in ProjectTemplateType
        ]
    }


@router.get("/{template_id}", response_model=ProjectTemplateResponse)
async def get_project_template(
    template_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get project template details"""
    template = db.query(ProjectTemplate).filter(
        ProjectTemplate.id == template_id,
        ProjectTemplate.is_active == True
    ).first()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project template not found"
        )
    
    # Check if user can access private templates
    if not template.is_public:
        if not any(role in current_user.all_roles for role in ["admin", "template_manager"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to private template"
            )
    
    return template


@router.get("/slug/{slug}", response_model=ProjectTemplateResponse)
async def get_project_template_by_slug(
    slug: str,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get project template by slug"""
    template = db.query(ProjectTemplate).filter(
        ProjectTemplate.slug == slug,
        ProjectTemplate.is_active == True
    ).first()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project template not found"
        )
    
    # Check if user can access private templates
    if not template.is_public:
        if not any(role in current_user.all_roles for role in ["admin", "template_manager"]):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to private template"
            )
    
    return template


@router.put("/{template_id}", response_model=ProjectTemplateResponse)
@require_realm_roles(["admin", "template_manager"])
async def update_project_template(
    template_id: UUID,
    template_data: ProjectTemplateUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update project template (admin only)"""
    template = db.query(ProjectTemplate).filter(
        ProjectTemplate.id == template_id,
        ProjectTemplate.is_active == True
    ).first()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project template not found"
        )
    
    # Check slug uniqueness if updated
    update_data = template_data.model_dump(exclude_unset=True)
    if "slug" in update_data:
        existing_template = db.query(ProjectTemplate).filter(
            ProjectTemplate.slug == update_data["slug"],
            ProjectTemplate.id != template_id
        ).first()
        if existing_template:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Template slug already exists"
            )
    
    # Update fields
    for field, value in update_data.items():
        setattr(template, field, value)
    
    db.commit()
    db.refresh(template)
    
    return template


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
@require_realm_roles(["admin"])
async def delete_project_template(
    template_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete (soft delete) project template (admin only)"""
    template = db.query(ProjectTemplate).filter(
        ProjectTemplate.id == template_id,
        ProjectTemplate.is_active == True
    ).first()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project template not found"
        )
    
    # Check if template is being used by any projects
    from models.project import Project
    projects_using_template = db.query(Project).filter(
        Project.template_id == template_id,
        Project.is_active == True
    ).count()
    
    if projects_using_template > 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete template: {projects_using_template} active projects are using it"
        )
    
    # Soft delete
    template.is_active = False
    db.commit()


@router.get("/{template_id}/usage")
@require_realm_roles(["admin", "template_manager"])
async def get_template_usage(
    template_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get template usage statistics (admin only)"""
    template = db.query(ProjectTemplate).filter(
        ProjectTemplate.id == template_id,
        ProjectTemplate.is_active == True
    ).first()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project template not found"
        )
    
    # Get active projects using this template
    from models.project import Project
    active_projects = db.query(Project).filter(
        Project.template_id == template_id,
        Project.is_active == True
    ).count()
    
    return {
        "template_id": str(template.id),
        "total_usage": template.usage_count,
        "active_projects": active_projects,
        "last_used": None  # Could add this field to track when template was last used
    }
