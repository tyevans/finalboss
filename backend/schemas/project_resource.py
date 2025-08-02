from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID

from models.project_resource import ResourceType, ResourceStatus


class ProjectResourceBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100, pattern="^[a-z0-9-]+$")
    description: Optional[str] = None
    resource_type: ResourceType
    config: Optional[Dict[str, Any]] = None
    connection_string: Optional[str] = Field(None, max_length=1000)
    credentials: Optional[Dict[str, Any]] = None
    version: Optional[str] = Field(None, max_length=50)
    provider: Optional[str] = Field(None, max_length=100)
    region: Optional[str] = Field(None, max_length=100)
    max_connections: Optional[int] = Field(None, ge=0)
    storage_limit_gb: Optional[int] = Field(None, ge=0)
    bandwidth_limit_mbps: Optional[int] = Field(None, ge=0)
    request_limit_per_minute: Optional[int] = Field(None, ge=0)
    health_check_url: Optional[str] = Field(None, max_length=500)
    is_shared: bool = False
    auto_provision: bool = False
    monthly_cost_usd: Optional[int] = Field(None, ge=0)  # Cost in cents


class ProjectResourceCreate(ProjectResourceBase):
    pass


class ProjectResourceUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    status: Optional[ResourceStatus] = None
    config: Optional[Dict[str, Any]] = None
    connection_string: Optional[str] = Field(None, max_length=1000)
    credentials: Optional[Dict[str, Any]] = None
    version: Optional[str] = Field(None, max_length=50)
    provider: Optional[str] = Field(None, max_length=100)
    region: Optional[str] = Field(None, max_length=100)
    max_connections: Optional[int] = Field(None, ge=0)
    storage_limit_gb: Optional[int] = Field(None, ge=0)
    bandwidth_limit_mbps: Optional[int] = Field(None, ge=0)
    request_limit_per_minute: Optional[int] = Field(None, ge=0)
    health_check_url: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None
    is_shared: Optional[bool] = None
    auto_provision: Optional[bool] = None
    monthly_cost_usd: Optional[int] = Field(None, ge=0)


class ProjectResourceResponse(ProjectResourceBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    project_id: UUID
    status: ResourceStatus
    uptime_percentage: Optional[int] = None
    total_requests: int
    data_transferred_gb: int
    error_count: int
    is_active: bool
    last_health_check: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    last_used_at: Optional[datetime] = None
