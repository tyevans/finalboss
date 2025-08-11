"""Service layer for workspace operations."""

import os
import hashlib
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func

from models.workspace import Workspace, WorkspaceFile, WorkspaceAccess
from models.agent import Agent
from models.organization import Organization
from models.project import Project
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

# Import ECS components for workspace management
from finalboss.core.world import World
from finalboss.systems.filesystem import FileSystemManager
from finalboss.components.filesystem import WorkspaceComponent


class WorkspaceService:
    """Service for managing file workspaces."""
    
    def __init__(self, db: Session):
        self.db = db
        # Initialize ECS world for file system management
        self.world = World()
        self.file_system = FileSystemManager(self.world)
        self.world.add_system(self.file_system)
    
    async def create_workspace(self, workspace_data: WorkspaceCreateSchema, created_by: str) -> WorkspaceResponseSchema:
        """Create a new workspace."""
        # Validate the root path exists
        if not os.path.exists(workspace_data.root_path):
            raise ValueError(f"Root path does not exist: {workspace_data.root_path}")
        
        # Create database record
        workspace = Workspace(
            name=workspace_data.name,
            description=workspace_data.description or "",
            root_path=os.path.abspath(workspace_data.root_path),
            project_type=workspace_data.project_type,
            organization_id=workspace_data.organization_id,
            project_id=workspace_data.project_id,
            scan_patterns=workspace_data.scan_patterns,
            ignore_patterns=workspace_data.ignore_patterns,
            read_only=workspace_data.read_only,
            created_by=created_by
        )
        
        self.db.add(workspace)
        self.db.commit()
        self.db.refresh(workspace)
        
        # Create ECS workspace entity
        workspace_entity = self.file_system.create_workspace(
            name=workspace.name,
            root_path=workspace.root_path,
            description=workspace.description
        )
        
        return WorkspaceResponseSchema.model_validate(workspace)
    
    async def get_workspace(self, workspace_id: UUID, current_user_id: str) -> Optional[WorkspaceResponseSchema]:
        """Get a workspace by ID."""
        workspace = self.db.query(Workspace).filter(Workspace.id == workspace_id).first()
        if not workspace:
            return None
        
        # Add file statistics
        file_stats = self._get_workspace_file_stats(workspace_id)
        workspace_dict = workspace.__dict__.copy()
        workspace_dict.update(file_stats)
        
        return WorkspaceResponseSchema.model_validate(workspace_dict)
    
    async def list_workspaces(
        self,
        current_user_id: str,
        organization_id: Optional[UUID] = None,
        project_id: Optional[UUID] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[WorkspaceResponseSchema]:
        """List workspaces with optional filtering."""
        query = self.db.query(Workspace)
        
        if organization_id:
            query = query.filter(Workspace.organization_id == organization_id)
        if project_id:
            query = query.filter(Workspace.project_id == project_id)
        
        workspaces = query.offset(skip).limit(limit).all()
        
        result = []
        for workspace in workspaces:
            file_stats = self._get_workspace_file_stats(workspace.id)
            workspace_dict = workspace.__dict__.copy()
            workspace_dict.update(file_stats)
            result.append(WorkspaceResponseSchema.model_validate(workspace_dict))
        
        return result
    
    async def update_workspace(
        self,
        workspace_id: UUID,
        workspace_update: WorkspaceUpdateSchema,
        current_user_id: str
    ) -> Optional[WorkspaceResponseSchema]:
        """Update an existing workspace."""
        workspace = self.db.query(Workspace).filter(Workspace.id == workspace_id).first()
        if not workspace:
            return None
        
        # Update fields
        update_data = workspace_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(workspace, field, value)
        
        workspace.updated_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(workspace)
        
        return WorkspaceResponseSchema.model_validate(workspace)
    
    async def delete_workspace(self, workspace_id: UUID, current_user_id: str) -> bool:
        """Delete a workspace and all associated data."""
        workspace = self.db.query(Workspace).filter(Workspace.id == workspace_id).first()
        if not workspace:
            return False
        
        # Delete all associated files and access records (cascade should handle this)
        self.db.delete(workspace)
        self.db.commit()
        
        return True
    
    async def scan_workspace(
        self,
        workspace_id: UUID,
        scan_request: WorkspaceScanRequestSchema,
        current_user_id: str
    ) -> WorkspaceScanResultSchema:
        """Scan a workspace and update file index."""
        workspace = self.db.query(Workspace).filter(Workspace.id == workspace_id).first()
        if not workspace:
            raise ValueError("Workspace not found")
        
        # Update scan patterns if provided
        if scan_request.scan_patterns:
            workspace.scan_patterns = scan_request.scan_patterns
        if scan_request.ignore_patterns:
            workspace.ignore_patterns = scan_request.ignore_patterns
        
        # Create or get ECS workspace entity
        workspace_entity = self.file_system.create_workspace(
            name=workspace.name,
            root_path=workspace.root_path,
            description=workspace.description
        )
        
        # Perform ECS scan
        scan_results = self.file_system.scan_workspace(workspace_entity, scan_request.force_rescan)
        
        if not scan_results.get("skipped"):
            # Clear existing database records if force rescan
            if scan_request.force_rescan:
                self.db.query(WorkspaceFile).filter(WorkspaceFile.workspace_id == workspace_id).delete()
            
            # Get all file entities from ECS and sync to database
            workspace_comp = self.world.get_component(workspace_entity, WorkspaceComponent)
            if workspace_comp:
                self._sync_ecs_files_to_database(workspace_entity, workspace_comp, workspace)
                
                # Update workspace scan timestamp
                workspace.last_scan = datetime.utcnow()
                self.db.commit()
        
        return WorkspaceScanResultSchema(**scan_results)
    
    async def list_workspace_files(
        self,
        workspace_id: UUID,
        current_user_id: str,
        path_prefix: Optional[str] = None,
        file_type: Optional[str] = None,
        language: Optional[str] = None,
        include_directories: bool = True,
        skip: int = 0,
        limit: int = 100
    ) -> List[WorkspaceFileResponseSchema]:
        """List files in a workspace with filtering."""
        query = self.db.query(WorkspaceFile).filter(WorkspaceFile.workspace_id == workspace_id)
        
        # Apply filters
        if not include_directories:
            query = query.filter(WorkspaceFile.is_directory == False)
        
        if path_prefix:
            query = query.filter(WorkspaceFile.path.like(f"{path_prefix}%"))
        
        if file_type:
            query = query.filter(WorkspaceFile.path.like(f"%{file_type}"))
        
        if language:
            query = query.filter(WorkspaceFile.language == language)
        
        files = query.order_by(WorkspaceFile.path).offset(skip).limit(limit).all()
        return [WorkspaceFileResponseSchema.model_validate(file) for file in files]
    
    async def get_workspace_file(
        self,
        workspace_id: UUID,
        file_id: UUID,
        current_user_id: str
    ) -> Optional[WorkspaceFileResponseSchema]:
        """Get a specific file from a workspace."""
        file = self.db.query(WorkspaceFile).filter(
            and_(
                WorkspaceFile.workspace_id == workspace_id,
                WorkspaceFile.id == file_id
            )
        ).first()
        
        if not file:
            return None
        
        return WorkspaceFileResponseSchema.model_validate(file)
    
    async def get_file_content(
        self,
        workspace_id: UUID,
        file_id: UUID,
        current_user_id: str
    ) -> Optional[str]:
        """Get the content of a file."""
        file = self.db.query(WorkspaceFile).filter(
            and_(
                WorkspaceFile.workspace_id == workspace_id,
                WorkspaceFile.id == file_id
            )
        ).first()
        
        if not file or file.is_directory or file.is_binary:
            return None
        
        try:
            with open(file.path, 'r', encoding=file.encoding or 'utf-8') as f:
                return f.read()
        except Exception:
            return None
    
    async def search_workspace_files(
        self,
        workspace_id: UUID,
        search_request: WorkspaceSearchRequestSchema,
        current_user_id: str
    ) -> WorkspaceSearchResultSchema:
        """Search for files in a workspace."""
        query = self.db.query(WorkspaceFile).filter(WorkspaceFile.workspace_id == workspace_id)
        
        # Apply search filters
        search_conditions = []
        
        # Search in file names and paths
        search_conditions.append(WorkspaceFile.name.ilike(f"%{search_request.query}%"))
        search_conditions.append(WorkspaceFile.path.ilike(f"%{search_request.query}%"))
        
        if search_request.file_types:
            file_type_conditions = [WorkspaceFile.path.like(f"%.{ext}") for ext in search_request.file_types]
            query = query.filter(or_(*file_type_conditions))
        
        if search_request.languages:
            query = query.filter(WorkspaceFile.language.in_(search_request.languages))
        
        # Apply search conditions
        query = query.filter(or_(*search_conditions))
        
        # Get total count
        total_matches = query.count()
        
        # Apply pagination
        files = query.limit(search_request.max_results).all()
        
        return WorkspaceSearchResultSchema(
            files=[WorkspaceFileResponseSchema.model_validate(file) for file in files],
            total_matches=total_matches,
            search_duration_seconds=0.0,  # Will be set by the router
            query=search_request.query,
            filters_applied={
                "file_types": search_request.file_types,
                "languages": search_request.languages,
                "include_content": search_request.include_content
            }
        )
    
    async def get_workspace_stats(
        self,
        workspace_id: UUID,
        current_user_id: str
    ) -> WorkspaceStatsSchema:
        """Get statistics for a workspace."""
        # Get file counts and size statistics
        stats_query = self.db.query(
            func.count(WorkspaceFile.id).label('total_files'),
            func.sum(func.case((WorkspaceFile.is_directory == True, 1), else_=0)).label('total_directories'),
            func.sum(WorkspaceFile.size).label('total_size_bytes'),
            func.max(WorkspaceFile.modified_at).label('last_activity')
        ).filter(WorkspaceFile.workspace_id == workspace_id).first()
        
        # Get language breakdown
        language_stats = self.db.query(
            WorkspaceFile.language,
            func.count(WorkspaceFile.id).label('count')
        ).filter(
            and_(
                WorkspaceFile.workspace_id == workspace_id,
                WorkspaceFile.language.isnot(None)
            )
        ).group_by(WorkspaceFile.language).all()
        
        # Get file type breakdown (by extension)
        file_type_stats = self.db.query(
            func.substring(WorkspaceFile.name, '\\.[^.]*$').label('extension'),
            func.count(WorkspaceFile.id).label('count')
        ).filter(
            and_(
                WorkspaceFile.workspace_id == workspace_id,
                WorkspaceFile.is_directory == False,
                WorkspaceFile.name.like('%.%')
            )
        ).group_by(func.substring(WorkspaceFile.name, '\\.[^.]*$')).all()
        
        return WorkspaceStatsSchema(
            total_files=stats_query.total_files or 0,
            total_directories=stats_query.total_directories or 0,
            total_size_bytes=stats_query.total_size_bytes or 0,
            languages={lang: count for lang, count in language_stats},
            file_types={ext or 'no_extension': count for ext, count in file_type_stats},
            last_activity=stats_query.last_activity
        )
    
    async def grant_workspace_access(
        self,
        workspace_id: UUID,
        access: WorkspaceAccessSchema,
        current_user_id: str
    ) -> WorkspaceAccessResponseSchema:
        """Grant an agent access to a workspace."""
        # Check if access already exists
        existing = self.db.query(WorkspaceAccess).filter(
            and_(
                WorkspaceAccess.workspace_id == workspace_id,
                WorkspaceAccess.agent_id == access.agent_id
            )
        ).first()
        
        if existing:
            # Update existing access
            existing.can_read = access.can_read
            existing.can_write = access.can_write
            existing.can_execute = access.can_execute
            existing.can_admin = access.can_admin
            existing.granted_by = current_user_id
            existing.granted_at = datetime.utcnow()
        else:
            # Create new access record
            existing = WorkspaceAccess(
                workspace_id=workspace_id,
                agent_id=access.agent_id,
                can_read=access.can_read,
                can_write=access.can_write,
                can_execute=access.can_execute,
                can_admin=access.can_admin,
                granted_by=current_user_id
            )
            self.db.add(existing)
        
        self.db.commit()
        self.db.refresh(existing)
        
        return WorkspaceAccessResponseSchema.model_validate(existing)
    
    async def list_workspace_access(
        self,
        workspace_id: UUID,
        current_user_id: str
    ) -> List[WorkspaceAccessResponseSchema]:
        """List all agents with access to a workspace."""
        access_records = self.db.query(WorkspaceAccess).filter(
            WorkspaceAccess.workspace_id == workspace_id
        ).all()
        
        return [WorkspaceAccessResponseSchema.model_validate(record) for record in access_records]
    
    async def revoke_workspace_access(
        self,
        workspace_id: UUID,
        agent_id: UUID,
        current_user_id: str
    ) -> bool:
        """Revoke an agent's access to a workspace."""
        access_record = self.db.query(WorkspaceAccess).filter(
            and_(
                WorkspaceAccess.workspace_id == workspace_id,
                WorkspaceAccess.agent_id == agent_id
            )
        ).first()
        
        if not access_record:
            return False
        
        self.db.delete(access_record)
        self.db.commit()
        return True
    
    def _get_workspace_file_stats(self, workspace_id: UUID) -> Dict[str, int]:
        """Get file statistics for a workspace."""
        stats = self.db.query(
            func.count(func.case((WorkspaceFile.is_directory == False, 1))).label('file_count'),
            func.count(func.case((WorkspaceFile.is_directory == True, 1))).label('directory_count'),
            func.sum(WorkspaceFile.size).label('total_size_bytes')
        ).filter(WorkspaceFile.workspace_id == workspace_id).first()
        
        return {
            'file_count': stats.file_count or 0,
            'directory_count': stats.directory_count or 0,
            'total_size_bytes': stats.total_size_bytes or 0
        }
    
    def _sync_ecs_files_to_database(self, workspace_entity, workspace_comp, workspace_db):
        """Sync ECS file entities to database records."""
        # This is a simplified sync - in practice you'd want more sophisticated syncing
        from finalboss.components.filesystem import FileInodeComponent, FileContentComponent
        
        file_entities = self.file_system.get_workspace_files(workspace_entity)
        
        for file_entity in file_entities:
            inode = self.world.get_component(file_entity, FileInodeComponent)
            content = self.world.get_component(file_entity, FileContentComponent)
            
            if not inode:
                continue
            
            # Check if file already exists in database
            db_file = self.db.query(WorkspaceFile).filter(
                and_(
                    WorkspaceFile.workspace_id == workspace_db.id,
                    WorkspaceFile.path == inode.path
                )
            ).first()
            
            if not db_file:
                # Create new database record
                db_file = WorkspaceFile(
                    workspace_id=workspace_db.id,
                    name=inode.name,
                    path=inode.path,
                    parent_path=inode.parent_path,
                    is_directory=inode.is_directory,
                    size=inode.size,
                    mime_type=inode.mime_type,
                    encoding=inode.encoding,
                    content_hash=inode.content_hash
                )
                
                if content:
                    db_file.language = content.language
                    db_file.line_count = content.line_count
                    db_file.is_binary = content.is_binary
                
                self.db.add(db_file)
            else:
                # Update existing record
                db_file.size = inode.size
                db_file.content_hash = inode.content_hash
                db_file.modified_at = datetime.utcnow()
                
                if content:
                    db_file.language = content.language
                    db_file.line_count = content.line_count
                    db_file.is_binary = content.is_binary
        
        self.db.commit()