"""API routes for workspace management."""

import time
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from sqlalchemy import desc, asc, func
from typing import List, Optional
from uuid import UUID

from database import get_db
from models.workspace import Workspace, WorkspaceFile, WorkspaceAccess
from schemas.workspace import (
    WorkspaceCreateSchema,
    WorkspaceUpdateSchema,
    WorkspaceResponseSchema,
    WorkspaceFileResponseSchema,
    WorkspaceAccessSchema,
    WorkspaceAccessResponseSchema,
    WorkspaceScanRequestSchema,
    WorkspaceScanResultSchema,
    WorkspaceStatsSchema,
    WorkspaceSearchRequestSchema,
    WorkspaceSearchResultSchema,
)
from services.auth import get_current_user, CurrentUser
from services.workspace_service import WorkspaceService

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


@router.post("/", response_model=WorkspaceResponseSchema)
async def create_workspace(
    workspace: WorkspaceCreateSchema,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Create a new file workspace."""
    service = WorkspaceService(db)
    return await service.create_workspace(workspace, current_user.keycloak_id)


@router.get("/", response_model=List[WorkspaceResponseSchema])
async def list_workspaces(
    organization_id: Optional[UUID] = Query(None, description="Filter by organization"),
    project_id: Optional[UUID] = Query(None, description="Filter by project"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """List workspaces with optional filtering."""
    service = WorkspaceService(db)
    return await service.list_workspaces(
        current_user_id=current_user.keycloak_id,
        organization_id=organization_id,
        project_id=project_id,
        skip=skip,
        limit=limit
    )


@router.get("/{workspace_id}", response_model=WorkspaceResponseSchema)
async def get_workspace(
    workspace_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Get a specific workspace by ID."""
    service = WorkspaceService(db)
    workspace = await service.get_workspace(workspace_id, current_user.keycloak_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace


@router.put("/{workspace_id}", response_model=WorkspaceResponseSchema)
async def update_workspace(
    workspace_id: UUID,
    workspace_update: WorkspaceUpdateSchema,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Update an existing workspace."""
    service = WorkspaceService(db)
    workspace = await service.update_workspace(workspace_id, workspace_update, current_user.keycloak_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace


@router.delete("/{workspace_id}")
async def delete_workspace(
    workspace_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Delete a workspace and all associated files."""
    service = WorkspaceService(db)
    success = await service.delete_workspace(workspace_id, current_user.keycloak_id)
    if not success:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return {"message": "Workspace deleted successfully"}


@router.post("/{workspace_id}/scan", response_model=WorkspaceScanResultSchema)
async def scan_workspace(
    workspace_id: UUID,
    scan_request: WorkspaceScanRequestSchema,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Scan a workspace for files and update the index."""
    service = WorkspaceService(db)
    
    # Verify workspace access
    workspace = await service.get_workspace(workspace_id, current_user.keycloak_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    # Start scan
    start_time = time.time()
    result = await service.scan_workspace(workspace_id, scan_request, current_user.keycloak_id)
    result.scan_duration_seconds = time.time() - start_time
    
    return result


@router.get("/{workspace_id}/files", response_model=List[WorkspaceFileResponseSchema])
async def list_workspace_files(
    workspace_id: UUID,
    path_prefix: Optional[str] = Query(None, description="Filter files by path prefix"),
    file_type: Optional[str] = Query(None, description="Filter by file extension (e.g., '.py')"),
    language: Optional[str] = Query(None, description="Filter by programming language"),
    include_directories: bool = Query(True, description="Include directories in results"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """List files in a workspace with optional filtering."""
    service = WorkspaceService(db)
    return await service.list_workspace_files(
        workspace_id=workspace_id,
        current_user_id=current_user.keycloak_id,
        path_prefix=path_prefix,
        file_type=file_type,
        language=language,
        include_directories=include_directories,
        skip=skip,
        limit=limit
    )


@router.get("/{workspace_id}/files/{file_id}", response_model=WorkspaceFileResponseSchema)
async def get_workspace_file(
    workspace_id: UUID,
    file_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Get a specific file from a workspace."""
    service = WorkspaceService(db)
    file = await service.get_workspace_file(workspace_id, file_id, current_user.keycloak_id)
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    return file


@router.get("/{workspace_id}/files/{file_id}/content")
async def get_file_content(
    workspace_id: UUID,
    file_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Get the content of a specific file."""
    service = WorkspaceService(db)
    content = await service.get_file_content(workspace_id, file_id, current_user.keycloak_id)
    if content is None:
        raise HTTPException(status_code=404, detail="File not found or is binary")
    return {"content": content}


@router.post("/{workspace_id}/search", response_model=WorkspaceSearchResultSchema)
async def search_workspace_files(
    workspace_id: UUID,
    search_request: WorkspaceSearchRequestSchema,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Search for files in a workspace."""
    service = WorkspaceService(db)
    
    # Verify workspace access
    workspace = await service.get_workspace(workspace_id, current_user.keycloak_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    start_time = time.time()
    results = await service.search_workspace_files(workspace_id, search_request, current_user.keycloak_id)
    results.search_duration_seconds = time.time() - start_time
    
    return results


@router.get("/{workspace_id}/stats", response_model=WorkspaceStatsSchema)
async def get_workspace_stats(
    workspace_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Get statistics for a workspace."""
    service = WorkspaceService(db)
    
    # Verify workspace access
    workspace = await service.get_workspace(workspace_id, current_user.keycloak_id)
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    
    return await service.get_workspace_stats(workspace_id, current_user.keycloak_id)


@router.post("/{workspace_id}/access", response_model=WorkspaceAccessResponseSchema)
async def grant_workspace_access(
    workspace_id: UUID,
    access: WorkspaceAccessSchema,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Grant an agent access to a workspace."""
    service = WorkspaceService(db)
    return await service.grant_workspace_access(workspace_id, access, current_user.keycloak_id)


@router.get("/{workspace_id}/access", response_model=List[WorkspaceAccessResponseSchema])
async def list_workspace_access(
    workspace_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """List all agents with access to a workspace."""
    service = WorkspaceService(db)
    return await service.list_workspace_access(workspace_id, current_user.keycloak_id)


@router.delete("/{workspace_id}/access/{agent_id}")
async def revoke_workspace_access(
    workspace_id: UUID,
    agent_id: UUID,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user)
):
    """Revoke an agent's access to a workspace."""
    service = WorkspaceService(db)
    success = await service.revoke_workspace_access(workspace_id, agent_id, current_user.keycloak_id)
    if not success:
        raise HTTPException(status_code=404, detail="Access record not found")
    return {"message": "Access revoked successfully"}