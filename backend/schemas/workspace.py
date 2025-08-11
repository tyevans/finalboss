"""Pydantic schemas for workspace API operations."""

from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Set
from datetime import datetime
from uuid import UUID


class WorkspaceBaseSchema(BaseModel):
    """Base schema for workspace operations."""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    root_path: str = Field(..., min_length=1, max_length=1024)
    project_type: Optional[str] = Field(None, max_length=50)
    read_only: bool = Field(default=False)
    
    @validator('root_path')
    def validate_root_path(cls, v):
        """Validate root path is absolute and not empty."""
        if not v.strip():
            raise ValueError("Root path cannot be empty")
        return v.strip()


class WorkspaceCreateSchema(WorkspaceBaseSchema):
    """Schema for creating a new workspace."""
    organization_id: Optional[UUID] = None
    project_id: Optional[UUID] = None
    scan_patterns: Optional[List[str]] = Field(default=["**/*"])
    ignore_patterns: Optional[List[str]] = Field(default=[".git/**", "__pycache__/**", "node_modules/**"])


class WorkspaceUpdateSchema(BaseModel):
    """Schema for updating an existing workspace."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=2000)
    project_type: Optional[str] = Field(None, max_length=50)
    read_only: Optional[bool] = None
    scan_patterns: Optional[List[str]] = None
    ignore_patterns: Optional[List[str]] = None


class WorkspaceResponseSchema(WorkspaceBaseSchema):
    """Schema for workspace API responses."""
    id: UUID
    organization_id: Optional[UUID]
    project_id: Optional[UUID]
    last_scan: Optional[datetime]
    scan_patterns: List[str]
    ignore_patterns: List[str]
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str]
    
    # File statistics
    file_count: Optional[int] = 0
    directory_count: Optional[int] = 0
    total_size_bytes: Optional[int] = 0
    
    class Config:
        from_attributes = True


class WorkspaceFileBaseSchema(BaseModel):
    """Base schema for workspace file operations."""
    name: str = Field(..., min_length=1, max_length=255)
    path: str = Field(..., min_length=1, max_length=2048)
    is_directory: bool = Field(default=False)
    mime_type: Optional[str] = Field(None, max_length=100)
    encoding: Optional[str] = Field(default="utf-8", max_length=50)


class WorkspaceFileResponseSchema(WorkspaceFileBaseSchema):
    """Schema for workspace file API responses."""
    id: UUID
    workspace_id: UUID
    parent_path: Optional[str]
    size: int
    content_hash: Optional[str]
    language: Optional[str]
    line_count: int
    is_binary: bool
    created_at: datetime
    modified_at: datetime
    accessed_at: datetime
    
    # Analysis data
    analysis_data: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True


class WorkspaceAccessSchema(BaseModel):
    """Schema for workspace access control."""
    agent_id: UUID
    can_read: bool = True
    can_write: bool = False
    can_execute: bool = False
    can_admin: bool = False


class WorkspaceAccessResponseSchema(WorkspaceAccessSchema):
    """Schema for workspace access API responses."""
    id: UUID
    workspace_id: UUID
    granted_at: datetime
    granted_by: Optional[str]
    
    class Config:
        from_attributes = True


class WorkspaceScanRequestSchema(BaseModel):
    """Schema for workspace scan requests."""
    force_rescan: bool = Field(default=False)
    scan_patterns: Optional[List[str]] = None
    ignore_patterns: Optional[List[str]] = None


class WorkspaceScanResultSchema(BaseModel):
    """Schema for workspace scan results."""
    files_discovered: int
    directories_discovered: int
    files_analyzed: int
    errors: List[str]
    scan_duration_seconds: Optional[float] = None
    skipped: bool = False
    reason: Optional[str] = None


class FileAnalysisSchema(BaseModel):
    """Schema for file analysis data."""
    language: Optional[str] = None
    imports: List[str] = Field(default_factory=list)
    exports: List[str] = Field(default_factory=list)
    classes: List[str] = Field(default_factory=list)
    functions: List[str] = Field(default_factory=list)
    
    # Language-specific data
    python_data: Optional[Dict[str, Any]] = None
    javascript_data: Optional[Dict[str, Any]] = None
    css_data: Optional[Dict[str, Any]] = None
    markdown_data: Optional[Dict[str, Any]] = None


class WorkspaceStatsSchema(BaseModel):
    """Schema for workspace statistics."""
    total_files: int
    total_directories: int
    total_size_bytes: int
    languages: Dict[str, int]  # language -> file count
    file_types: Dict[str, int]  # extension -> file count
    last_activity: Optional[datetime]


class WorkspaceSearchRequestSchema(BaseModel):
    """Schema for workspace file search requests."""
    query: str = Field(..., min_length=1, max_length=500)
    file_types: Optional[List[str]] = None  # Filter by file extensions
    languages: Optional[List[str]] = None   # Filter by programming languages
    include_content: bool = Field(default=False)
    max_results: int = Field(default=100, ge=1, le=1000)


class WorkspaceSearchResultSchema(BaseModel):
    """Schema for workspace search results."""
    files: List[WorkspaceFileResponseSchema]
    total_matches: int
    search_duration_seconds: float
    query: str
    filters_applied: Dict[str, Any]