from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID
from enum import Enum

from models.project_template import ProjectTemplateType


class ProjectTemplateBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100, pattern="^[a-z0-9-]+$")
    description: Optional[str] = None
    version: str = Field("1.0.0", max_length=50)
    template_type: ProjectTemplateType
    category: Optional[str] = Field(None, max_length=100)
    icon_url: Optional[str] = Field(None, max_length=500)
    preview_image_url: Optional[str] = Field(None, max_length=500)
    documentation_url: Optional[str] = Field(None, max_length=500)
    default_config: Optional[Dict[str, Any]] = None
    required_resources: Optional[List[str]] = None
    optional_resources: Optional[List[str]] = None
    default_agents: Optional[List[Dict[str, Any]]] = None
    supported_agent_types: Optional[List[str]] = None
    features: Optional[List[str]] = None
    requirements: Optional[Dict[str, Any]] = None
    deployment_config: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, str]] = None
    min_memory_mb: Optional[int] = Field(None, ge=0)
    max_memory_mb: Optional[int] = Field(None, ge=0)
    min_cpu_cores: Optional[int] = Field(None, ge=0)
    max_cpu_cores: Optional[int] = Field(None, ge=0)
    is_public: bool = True


class ProjectTemplateCreate(ProjectTemplateBase):
    pass


class ProjectTemplateUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    version: Optional[str] = Field(None, max_length=50)
    template_type: Optional[ProjectTemplateType] = None
    category: Optional[str] = Field(None, max_length=100)
    icon_url: Optional[str] = Field(None, max_length=500)
    preview_image_url: Optional[str] = Field(None, max_length=500)
    documentation_url: Optional[str] = Field(None, max_length=500)
    default_config: Optional[Dict[str, Any]] = None
    required_resources: Optional[List[str]] = None
    optional_resources: Optional[List[str]] = None
    default_agents: Optional[List[Dict[str, Any]]] = None
    supported_agent_types: Optional[List[str]] = None
    features: Optional[List[str]] = None
    requirements: Optional[Dict[str, Any]] = None
    deployment_config: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, str]] = None
    min_memory_mb: Optional[int] = Field(None, ge=0)
    max_memory_mb: Optional[int] = Field(None, ge=0)
    min_cpu_cores: Optional[int] = Field(None, ge=0)
    max_cpu_cores: Optional[int] = Field(None, ge=0)
    is_active: Optional[bool] = None
    is_public: Optional[bool] = None


class ProjectTemplateResponse(ProjectTemplateBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    is_active: bool
    usage_count: int
    created_at: datetime
    updated_at: datetime
