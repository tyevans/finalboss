from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID
from enum import Enum

from models.project import ProjectStatus


class ProjectBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100, pattern="^[a-z0-9-]+$")
    description: Optional[str] = None
    version: str = Field("1.0.0", max_length=50)
    icon_url: Optional[str] = Field(None, max_length=500)
    tags: Optional[List[str]] = None
    config: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, str]] = None
    deployment_environment: str = Field("development", max_length=100)
    allocated_memory_mb: Optional[int] = Field(None, ge=0)
    allocated_cpu_cores: Optional[int] = Field(None, ge=0)
    storage_quota_gb: Optional[int] = Field(None, ge=0)
    auto_start: bool = False


class ProjectCreate(ProjectBase):
    template_id: UUID


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    version: Optional[str] = Field(None, max_length=50)
    icon_url: Optional[str] = Field(None, max_length=500)
    tags: Optional[List[str]] = None
    config: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, str]] = None
    status: Optional[ProjectStatus] = None
    deployment_url: Optional[str] = Field(None, max_length=500)
    deployment_environment: Optional[str] = Field(None, max_length=100)
    allocated_memory_mb: Optional[int] = Field(None, ge=0)
    allocated_cpu_cores: Optional[int] = Field(None, ge=0)
    storage_quota_gb: Optional[int] = Field(None, ge=0)
    auto_start: Optional[bool] = None
    is_active: Optional[bool] = None


class ProjectResponse(ProjectBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    organization_id: UUID
    template_id: UUID
    status: ProjectStatus
    deployment_url: Optional[str] = None
    agent_count: int
    resource_count: int
    total_requests: int
    total_uptime_minutes: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_deployed_at: Optional[datetime] = None
    last_activity_at: Optional[datetime] = None


class ProjectWithDetails(ProjectResponse):
    template: Optional[Dict[str, Any]] = None
    agents: Optional[List[Dict[str, Any]]] = None
    resources: Optional[List[Dict[str, Any]]] = None
