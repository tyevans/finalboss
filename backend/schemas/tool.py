from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime
from enum import Enum


class ToolType(str, Enum):
    """Types of tools supported by the platform"""
    BUILT_IN = "built_in"
    MCP = "mcp"
    OPENAPI = "openapi"
    CUSTOM = "custom"


class ToolStatus(str, Enum):
    """Tool status states"""
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    DISABLED = "disabled"
    ARCHIVED = "archived"


class ToolCategory(str, Enum):
    """Tool categories for organization"""
    COMMUNICATION = "communication"
    DATA = "data"
    INTEGRATION = "integration"
    AUTOMATION = "automation"
    ANALYSIS = "analysis"
    MEDIA = "media"
    SYSTEM = "system"
    DEVELOPMENT = "development"
    BUSINESS = "business"
    UTILITY = "utility"
    OTHER = "other"


# Base Tool Schemas
class ToolBase(BaseModel):
    """Base schema for tool data"""
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    version: str = Field(default="1.0.0", max_length=50)
    tool_type: ToolType
    category: ToolCategory = ToolCategory.OTHER
    status: ToolStatus = ToolStatus.ACTIVE
    author: Optional[str] = Field(None, max_length=255)
    documentation_url: Optional[str] = Field(None, max_length=500)
    source_url: Optional[str] = Field(None, max_length=500)
    tags: Optional[List[str]] = None
    input_schema: Optional[Dict[str, Any]] = None
    output_schema: Optional[Dict[str, Any]] = None
    config_schema: Optional[Dict[str, Any]] = None
    default_config: Optional[Dict[str, Any]] = None
    requires_auth: bool = False
    is_async: bool = False
    supports_streaming: bool = False
    max_requests_per_minute: Optional[int] = Field(None, gt=0)
    max_concurrent_requests: Optional[int] = Field(None, gt=0)
    timeout_seconds: int = Field(default=30, gt=0)
    estimated_cost_per_use: Optional[int] = Field(None, ge=0)
    is_enabled: bool = True
    is_public: bool = False


class ToolCreate(ToolBase):
    """Schema for creating a new tool"""
    organization_id: Optional[UUID] = None


class ToolUpdate(BaseModel):
    """Schema for updating a tool"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    slug: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    version: Optional[str] = Field(None, max_length=50)
    category: Optional[ToolCategory] = None
    status: Optional[ToolStatus] = None
    author: Optional[str] = Field(None, max_length=255)
    documentation_url: Optional[str] = Field(None, max_length=500)
    source_url: Optional[str] = Field(None, max_length=500)
    tags: Optional[List[str]] = None
    input_schema: Optional[Dict[str, Any]] = None
    output_schema: Optional[Dict[str, Any]] = None
    config_schema: Optional[Dict[str, Any]] = None
    default_config: Optional[Dict[str, Any]] = None
    requires_auth: Optional[bool] = None
    is_async: Optional[bool] = None
    supports_streaming: Optional[bool] = None
    max_requests_per_minute: Optional[int] = Field(None, gt=0)
    max_concurrent_requests: Optional[int] = Field(None, gt=0)
    timeout_seconds: Optional[int] = Field(None, gt=0)
    estimated_cost_per_use: Optional[int] = Field(None, ge=0)
    is_enabled: Optional[bool] = None
    is_public: Optional[bool] = None


class ToolResponse(ToolBase):
    """Schema for tool responses"""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    organization_id: Optional[UUID] = None
    total_uses: int = 0
    successful_uses: int = 0
    failed_uses: int = 0
    average_execution_time_ms: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    last_used_at: Optional[datetime] = None
    success_rate: float
    failure_rate: float


class ToolMetrics(BaseModel):
    """Schema for tool performance metrics"""
    tool_id: UUID
    total_uses: int
    successful_uses: int
    failed_uses: int
    success_rate: float
    failure_rate: float
    average_execution_time_ms: Optional[int]
    last_used_at: Optional[datetime]


class ToolUsageUpdate(BaseModel):
    """Schema for updating tool usage statistics"""
    execution_time_ms: int = Field(..., ge=0)
    success: bool
    cost_cents: int = Field(default=0, ge=0)


# Built-in Tool Schemas
class BuiltInToolBase(BaseModel):
    """Base schema for built-in tool data"""
    implementation_class: str = Field(..., max_length=500)
    module_path: str = Field(..., max_length=500)
    supports_parallel_execution: bool = True
    requires_sandbox: bool = False
    memory_limit_mb: Optional[int] = Field(None, gt=0)
    cpu_limit_percent: Optional[int] = Field(None, gt=0, le=100)
    is_core: bool = False
    auto_update: bool = True


class BuiltInToolCreate(BuiltInToolBase):
    """Schema for creating a built-in tool"""
    tool_id: UUID


class BuiltInToolUpdate(BaseModel):
    """Schema for updating a built-in tool"""
    implementation_class: Optional[str] = Field(None, max_length=500)
    module_path: Optional[str] = Field(None, max_length=500)
    supports_parallel_execution: Optional[bool] = None
    requires_sandbox: Optional[bool] = None
    memory_limit_mb: Optional[int] = Field(None, gt=0)
    cpu_limit_percent: Optional[int] = Field(None, gt=0, le=100)
    is_core: Optional[bool] = None
    auto_update: Optional[bool] = None


class BuiltInToolResponse(BuiltInToolBase):
    """Schema for built-in tool responses"""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    tool_id: UUID
    created_at: datetime
    updated_at: datetime


# Tool Assignment Schemas
class AgentToolAssignmentBase(BaseModel):
    """Base schema for agent tool assignments"""
    is_enabled: bool = True
    is_required: bool = False
    priority: int = Field(default=1, ge=1, le=10)
    config_overrides: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, Any]] = None
    max_uses_per_hour: Optional[int] = Field(None, gt=0)
    max_concurrent_uses: Optional[int] = Field(None, gt=0)
    timeout_override_seconds: Optional[int] = Field(None, gt=0)
    assignment_reason: Optional[str] = None


class AgentToolAssignmentCreate(AgentToolAssignmentBase):
    """Schema for creating agent tool assignments"""
    agent_id: UUID
    tool_id: UUID


class AgentToolAssignmentUpdate(BaseModel):
    """Schema for updating agent tool assignments"""
    is_enabled: Optional[bool] = None
    is_required: Optional[bool] = None
    priority: Optional[int] = Field(None, ge=1, le=10)
    config_overrides: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, Any]] = None
    max_uses_per_hour: Optional[int] = Field(None, gt=0)
    max_concurrent_uses: Optional[int] = Field(None, gt=0)
    timeout_override_seconds: Optional[int] = Field(None, gt=0)
    assignment_reason: Optional[str] = None


class AgentToolAssignmentResponse(AgentToolAssignmentBase):
    """Schema for agent tool assignment responses"""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    agent_id: UUID
    tool_id: UUID
    total_uses: int = 0
    successful_uses: int = 0
    failed_uses: int = 0
    total_execution_time_ms: int = 0
    total_cost_cents: int = 0
    assigned_by_user_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime
    assigned_at: datetime
    last_used_at: Optional[datetime] = None
    success_rate: float
    failure_rate: float
    average_execution_time_ms: int
    average_cost_per_use_cents: int
    tool: Optional["ToolResponse"] = None  # Include the tool details


class ProjectToolAssignmentBase(BaseModel):
    """Base schema for project tool assignments"""
    is_enabled: bool = True
    is_required: bool = False
    auto_assign_to_agents: bool = True
    config_overrides: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, Any]] = None
    allowed_agent_roles: Optional[List[str]] = None
    max_uses_per_hour: Optional[int] = Field(None, gt=0)
    max_concurrent_uses: Optional[int] = Field(None, gt=0)
    timeout_override_seconds: Optional[int] = Field(None, gt=0)
    monthly_budget_cents: Optional[int] = Field(None, ge=0)
    assignment_reason: Optional[str] = None


class ProjectToolAssignmentCreate(ProjectToolAssignmentBase):
    """Schema for creating project tool assignments"""
    project_id: UUID
    tool_id: UUID


class ProjectToolAssignmentUpdate(BaseModel):
    """Schema for updating project tool assignments"""
    is_enabled: Optional[bool] = None
    is_required: Optional[bool] = None
    auto_assign_to_agents: Optional[bool] = None
    config_overrides: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, Any]] = None
    allowed_agent_roles: Optional[List[str]] = None
    max_uses_per_hour: Optional[int] = Field(None, gt=0)
    max_concurrent_uses: Optional[int] = Field(None, gt=0)
    timeout_override_seconds: Optional[int] = Field(None, gt=0)
    monthly_budget_cents: Optional[int] = Field(None, ge=0)
    assignment_reason: Optional[str] = None


class ProjectToolAssignmentResponse(ProjectToolAssignmentBase):
    """Schema for project tool assignment responses"""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    project_id: UUID
    tool_id: UUID
    total_uses: int = 0
    successful_uses: int = 0
    failed_uses: int = 0
    total_execution_time_ms: int = 0
    unique_agents_used: int = 0
    total_cost_cents: int = 0
    assigned_by_user_id: Optional[UUID] = None
    created_at: datetime
    updated_at: datetime
    assigned_at: datetime
    last_used_at: Optional[datetime] = None
    success_rate: float
    failure_rate: float
    average_execution_time_ms: int
    average_cost_per_use_cents: int


# MCP Tool Schemas
class MCPToolResponse(BaseModel):
    """Schema for MCP tool responses"""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    tool_id: UUID
    mcp_server_id: UUID
    mcp_tool_name: str
    mcp_tool_version: Optional[str] = None
    discovered_at: datetime
    last_verified_at: Optional[datetime] = None
    is_available: bool = True
    mcp_description: Optional[str] = None
    mcp_input_schema: Optional[Dict[str, Any]] = None
    mcp_metadata: Optional[Dict[str, Any]] = None
    schema_hash: Optional[str] = None
    last_schema_update: Optional[datetime] = None
    mcp_execution_count: int = 0
    mcp_error_count: int = 0
    last_mcp_execution: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    mcp_success_rate: float
