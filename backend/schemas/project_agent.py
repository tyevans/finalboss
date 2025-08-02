from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID


class ProjectAgentBase(BaseModel):
    role: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    project_config: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, str]] = None
    deployment_config: Optional[Dict[str, Any]] = None
    resource_allocation: Optional[Dict[str, Any]] = None
    priority: int = Field(1, ge=1, le=10)
    auto_start: bool = True
    is_required: bool = False


class ProjectAgentCreate(ProjectAgentBase):
    agent_id: UUID


class ProjectAgentUpdate(BaseModel):
    role: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    project_config: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, str]] = None
    deployment_config: Optional[Dict[str, Any]] = None
    resource_allocation: Optional[Dict[str, Any]] = None
    priority: Optional[int] = Field(None, ge=1, le=10)
    auto_start: Optional[bool] = None
    is_active: Optional[bool] = None
    is_required: Optional[bool] = None


class ProjectAgentResponse(ProjectAgentBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    project_id: UUID
    agent_id: UUID
    is_active: bool
    project_requests: int
    project_errors: int
    project_uptime_minutes: int
    created_at: datetime
    updated_at: datetime
    assigned_at: datetime
    last_activity_at: Optional[datetime] = None


class ProjectAgentWithDetails(ProjectAgentResponse):
    agent: Optional[Dict[str, Any]] = None
