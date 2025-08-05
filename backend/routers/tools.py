from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access
from schemas.tool import (
    ToolCreate, ToolUpdate, ToolResponse, ToolMetrics, ToolUsageUpdate,
    ToolType, ToolStatus, ToolCategory
)
from models.tool import Tool
from models.organization import Organization

router = APIRouter(prefix="/api/tools", tags=["tools"])


@router.post("/", response_model=ToolResponse, status_code=status.HTTP_201_CREATED)
async def create_tool(
    tool_data: ToolCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new tool"""
    # Check if user has access to the organization
    if tool_data.organization_id:
        org = db.query(Organization).filter(Organization.id == tool_data.organization_id).first()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
        
        await require_organization_access(str(tool_data.organization_id), current_user, db)
    
    # Check if slug is unique within the organization or globally for public tools
    existing_tool = db.query(Tool).filter(
        Tool.organization_id == tool_data.organization_id,
        Tool.slug == tool_data.slug
    ).first()
    if existing_tool:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Tool with this slug already exists in the organization"
        )
    
    # Create the tool
    tool = Tool(**tool_data.model_dump())
    db.add(tool)
    db.commit()
    db.refresh(tool)
    
    return tool


@router.get("/", response_model=List[ToolResponse])
async def list_tools(
    organization_id: Optional[UUID] = Query(None, description="Filter by organization ID"),
    include_global: Optional[bool] = Query(True, description="Include global tools (without organization_id) when filtering by organization"),
    tool_type: Optional[ToolType] = Query(None, description="Filter by tool type"),
    category: Optional[ToolCategory] = Query(None, description="Filter by category"),
    status: Optional[ToolStatus] = Query(None, description="Filter by status"),
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    is_public: Optional[bool] = Query(None, description="Filter by public status"),
    search: Optional[str] = Query(None, description="Search in name and description"),
    skip: int = Query(0, ge=0, description="Number of tools to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of tools to return"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List tools with optional filtering
    
    When organization_id is provided:
    - If include_global is True (default): Returns tools from the organization AND global tools (organization_id = None)
    - If include_global is False: Returns only tools from the specific organization
    
    When organization_id is not provided:
    - Returns tools from all user's organizations plus public tools
    """
    query = db.query(Tool)
    
    # Apply organization filter
    if organization_id:
        await require_organization_access(str(organization_id), current_user, db)
        if include_global:
            # Include both organization tools and global tools (organization_id is None)
            query = query.filter(
                (Tool.organization_id == organization_id) | 
                (Tool.organization_id.is_(None))
            )
        else:
            # Only tools from the specific organization
            query = query.filter(Tool.organization_id == organization_id)
    else:
        # Include public tools and tools from user's organizations
        from models.user_organization import UserOrganization
        user_orgs = db.query(UserOrganization.organization_id).filter(
            UserOrganization.user_id == current_user.db_user.id
        ).subquery()
        query = query.filter(
            (Tool.organization_id.in_(user_orgs)) | 
            (Tool.is_public == True)
        )
    
    # Apply filters
    if tool_type:
        query = query.filter(Tool.tool_type == tool_type)
    if category:
        query = query.filter(Tool.category == category)
    if status:
        query = query.filter(Tool.status == status)
    if is_enabled is not None:
        query = query.filter(Tool.is_enabled == is_enabled)
    if is_public is not None:
        query = query.filter(Tool.is_public == is_public)
    if search:
        query = query.filter(
            (Tool.name.ilike(f"%{search}%")) |
            (Tool.description.ilike(f"%{search}%"))
        )
    
    # Apply pagination
    tools = query.offset(skip).limit(limit).all()
    return tools


@router.get("/{tool_id}", response_model=ToolResponse)
async def get_tool(
    tool_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get tool by ID"""
    tool = db.query(Tool).filter(Tool.id == tool_id).first()
    if not tool:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found")
    
    # Check access permissions
    if not tool.is_public and tool.organization_id:
        await require_organization_access(str(tool.organization_id), current_user, db)
    
    return tool


@router.put("/{tool_id}", response_model=ToolResponse)
async def update_tool(
    tool_id: UUID,
    tool_data: ToolUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update tool"""
    tool = db.query(Tool).filter(Tool.id == tool_id).first()
    if not tool:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found")
    
    # Check if user has access to the organization
    if tool.organization_id:
        await require_organization_access(str(tool.organization_id), current_user, db)
    
    # Update fields
    update_data = tool_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(tool, field, value)
    
    db.commit()
    db.refresh(tool)
    return tool


@router.delete("/{tool_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tool(
    tool_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete tool"""
    tool = db.query(Tool).filter(Tool.id == tool_id).first()
    if not tool:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found")
    
    # Check if user has access to the organization
    if tool.organization_id:
        await require_organization_access(str(tool.organization_id), current_user, db)
    
    db.delete(tool)
    db.commit()


@router.get("/{tool_id}/metrics", response_model=ToolMetrics)
async def get_tool_metrics(
    tool_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get tool performance metrics"""
    tool = db.query(Tool).filter(Tool.id == tool_id).first()
    if not tool:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found")
    
    # Check access permissions
    if not tool.is_public and tool.organization_id:
        await require_organization_access(str(tool.organization_id), current_user, db)
    
    return ToolMetrics(
        tool_id=tool.id,
        total_uses=tool.total_uses,
        successful_uses=tool.successful_uses,
        failed_uses=tool.failed_uses,
        success_rate=tool.success_rate,
        failure_rate=tool.failure_rate,
        average_execution_time_ms=tool.average_execution_time_ms,
        last_used_at=tool.last_used_at
    )


@router.post("/{tool_id}/usage", status_code=status.HTTP_204_NO_CONTENT)
async def update_tool_usage(
    tool_id: UUID,
    usage_data: ToolUsageUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update tool usage statistics"""
    tool = db.query(Tool).filter(Tool.id == tool_id).first()
    if not tool:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found")
    
    # Check access permissions
    if not tool.is_public and tool.organization_id:
        await require_organization_access(str(tool.organization_id), current_user, db)
    
    # Update usage statistics
    from datetime import datetime, timezone
    
    tool.total_uses += 1
    if usage_data.success:
        tool.successful_uses += 1
    else:
        tool.failed_uses += 1
    
    # Update average execution time
    if tool.average_execution_time_ms is None:
        tool.average_execution_time_ms = usage_data.execution_time_ms
    else:
        # Calculate running average
        total_time = tool.average_execution_time_ms * (tool.total_uses - 1) + usage_data.execution_time_ms
        tool.average_execution_time_ms = total_time // tool.total_uses
    
    tool.last_used_at = datetime.now(timezone.utc)
    
    db.commit()


@router.get("/categories/", response_model=List[str])
async def list_tool_categories():
    """List all available tool categories"""
    return [category.value for category in ToolCategory]


@router.get("/types/", response_model=List[str])
async def list_tool_types():
    """List all available tool types"""
    return [tool_type.value for tool_type in ToolType]


@router.get("/statuses/", response_model=List[str])
async def list_tool_statuses():
    """List all available tool statuses"""
    return [status.value for status in ToolStatus]
