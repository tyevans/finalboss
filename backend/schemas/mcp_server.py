from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from enum import Enum


class MCPServerStatus(str, Enum):
    """Status of MCP servers"""
    CONFIGURING = "configuring"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    DISABLED = "disabled"


class MCPAuthType(str, Enum):
    """Authentication types for MCP servers"""
    NONE = "none"
    API_KEY = "api_key"
    BEARER_TOKEN = "bearer_token"
    BASIC = "basic"
    OAUTH2 = "oauth2"
    CUSTOM = "custom"


# MCP Server Schemas
class MCPServerBase(BaseModel):
    """Base schema for MCP server data"""
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    version: Optional[str] = Field(None, max_length=50)
    base_url: str = Field(..., max_length=500)
    transport: str = Field(default="http", max_length=50)
    auth_type: MCPAuthType = MCPAuthType.NONE
    auth_config: Optional[Dict[str, Any]] = None
    transport_config: Optional[Dict[str, Any]] = None
    timeout_seconds: int = Field(default=30, gt=0)
    max_retries: int = Field(default=3, ge=0)
    retry_delay_seconds: int = Field(default=5, ge=0)
    health_check_interval_seconds: int = Field(default=300, gt=0)
    supports_tools: bool = True
    supports_resources: bool = False
    supports_prompts: bool = False
    auto_discover_tools: bool = True
    is_enabled: bool = True
    is_shared: bool = False
    vendor: Optional[str] = Field(None, max_length=255)
    server_metadata: Optional[Dict[str, Any]] = None


class MCPServerCreate(MCPServerBase):
    """Schema for creating a new MCP server"""
    organization_id: UUID


class MCPServerUpdate(BaseModel):
    """Schema for updating an MCP server"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    slug: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    version: Optional[str] = Field(None, max_length=50)
    base_url: Optional[str] = Field(None, max_length=500)
    transport: Optional[str] = Field(None, max_length=50)
    auth_type: Optional[MCPAuthType] = None
    auth_config: Optional[Dict[str, Any]] = None
    timeout_seconds: Optional[int] = Field(None, gt=0)
    max_retries: Optional[int] = Field(None, ge=0)
    retry_delay_seconds: Optional[int] = Field(None, ge=0)
    health_check_interval_seconds: Optional[int] = Field(None, gt=0)
    supports_tools: Optional[bool] = None
    supports_resources: Optional[bool] = None
    supports_prompts: Optional[bool] = None
    auto_discover_tools: Optional[bool] = None
    is_enabled: Optional[bool] = None
    is_shared: Optional[bool] = None
    vendor: Optional[str] = Field(None, max_length=255)
    server_metadata: Optional[Dict[str, Any]] = None


class MCPServerResponse(MCPServerBase):
    """Schema for MCP server responses"""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    organization_id: UUID
    status: MCPServerStatus
    last_health_check: Optional[datetime] = None
    consecutive_failures: int = 0
    last_tool_discovery: Optional[datetime] = None
    discovered_tool_count: int = 0
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    total_tools_used: int = 0
    created_at: datetime
    updated_at: datetime
    last_connected_at: Optional[datetime] = None
    success_rate: float


class MCPServerStatusUpdate(BaseModel):
    """Schema for updating MCP server status"""
    status: MCPServerStatus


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
