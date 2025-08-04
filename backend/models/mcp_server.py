from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, JSON, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid
import enum


class MCPServerStatus(str, enum.Enum):
    """Status of MCP servers"""
    CONFIGURING = "configuring"    # Server is being configured
    CONNECTING = "connecting"      # Attempting to connect
    CONNECTED = "connected"        # Successfully connected
    DISCONNECTED = "disconnected"  # Disconnected but can retry
    ERROR = "error"               # Connection or configuration error
    DISABLED = "disabled"         # Manually disabled


class MCPAuthType(str, enum.Enum):
    """Authentication types for MCP servers"""
    NONE = "none"                 # No authentication
    API_KEY = "api_key"          # API key authentication
    BEARER_TOKEN = "bearer_token" # Bearer token authentication
    BASIC = "basic"              # Basic authentication
    OAUTH2 = "oauth2"            # OAuth2 authentication
    CUSTOM = "custom"            # Custom authentication


class MCPServerConfig(Base):
    """
    Configuration for Model Context Protocol (MCP) servers.
    MCP servers expose tools that can be used by agents.
    """
    __tablename__ = "mcp_server_configs"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Organization relationship
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    
    # Server identification
    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(100), nullable=False, index=True)  # URL-friendly name
    description = Column(Text, nullable=True)
    version = Column(String(50), nullable=True)
    
    # Connection configuration
    base_url = Column(String(500), nullable=False)
    transport = Column(String(50), default="http", nullable=False)  # http, websocket, stdio
    
    # Authentication configuration
    auth_type = Column(Enum(MCPAuthType), default=MCPAuthType.NONE, nullable=False)
    auth_config = Column(JSON, nullable=True)  # Authentication details (encrypted)
    
    # Connection settings
    timeout_seconds = Column(Integer, default=30, nullable=False)
    max_retries = Column(Integer, default=3, nullable=False)
    retry_delay_seconds = Column(Integer, default=5, nullable=False)
    
    # Server status and health
    status = Column(Enum(MCPServerStatus), nullable=False, default=MCPServerStatus.CONFIGURING)
    last_health_check = Column(DateTime(timezone=True), nullable=True)
    health_check_interval_seconds = Column(Integer, default=300, nullable=False)  # 5 minutes
    consecutive_failures = Column(Integer, default=0, nullable=False)
    
    # Server capabilities
    supports_tools = Column(Boolean, default=True, nullable=False)
    supports_resources = Column(Boolean, default=False, nullable=False)
    supports_prompts = Column(Boolean, default=False, nullable=False)
    
    # Tool discovery
    auto_discover_tools = Column(Boolean, default=True, nullable=False)
    last_tool_discovery = Column(DateTime(timezone=True), nullable=True)
    discovered_tool_count = Column(Integer, default=0, nullable=False)
    
    # Usage statistics
    total_requests = Column(Integer, default=0, nullable=False)
    successful_requests = Column(Integer, default=0, nullable=False)
    failed_requests = Column(Integer, default=0, nullable=False)
    total_tools_used = Column(Integer, default=0, nullable=False)
    
    # Server configuration
    is_enabled = Column(Boolean, default=True, nullable=False)
    is_shared = Column(Boolean, default=False, nullable=False)  # Can be shared across org
    
    # Additional metadata
    vendor = Column(String(255), nullable=True)  # Server vendor/provider
    server_metadata = Column(JSON, nullable=True)  # Additional server information
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_connected_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    organization = relationship("Organization")
    tools = relationship("MCPTool", back_populates="mcp_server")
    
    def __repr__(self):
        return f"<MCPServerConfig(id={self.id}, name='{self.name}', status='{self.status}')>"
    
    def to_dict(self):
        """Convert MCP server config to dictionary for API responses"""
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "version": self.version,
            "base_url": self.base_url,
            "transport": self.transport,
            "auth_type": self.auth_type.value,
            "timeout_seconds": self.timeout_seconds,
            "max_retries": self.max_retries,
            "retry_delay_seconds": self.retry_delay_seconds,
            "status": self.status.value,
            "last_health_check": self.last_health_check.isoformat() if self.last_health_check else None,
            "health_check_interval_seconds": self.health_check_interval_seconds,
            "consecutive_failures": self.consecutive_failures,
            "supports_tools": self.supports_tools,
            "supports_resources": self.supports_resources,
            "supports_prompts": self.supports_prompts,
            "auto_discover_tools": self.auto_discover_tools,
            "last_tool_discovery": self.last_tool_discovery.isoformat() if self.last_tool_discovery else None,
            "discovered_tool_count": self.discovered_tool_count,
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "total_tools_used": self.total_tools_used,
            "is_enabled": self.is_enabled,
            "is_shared": self.is_shared,
            "vendor": self.vendor,
            "server_metadata": self.server_metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_connected_at": self.last_connected_at.isoformat() if self.last_connected_at else None,
        }
    
    @property
    def success_rate(self):
        """Calculate the success rate of the MCP server"""
        if self.total_requests == 0:
            return 0.0
        return (self.successful_requests / self.total_requests) * 100
    
    def is_healthy(self):
        """Check if the MCP server is healthy"""
        return (
            self.status == MCPServerStatus.CONNECTED and 
            self.consecutive_failures < 3 and
            self.is_enabled
        )


class MCPTool(Base):
    """
    Tools exposed by MCP servers.
    These are dynamically discovered from MCP servers.
    """
    __tablename__ = "mcp_tools"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Link to base tool and MCP server
    tool_id = Column(UUID(as_uuid=True), ForeignKey("tools.id"), unique=True, nullable=False)
    mcp_server_id = Column(UUID(as_uuid=True), ForeignKey("mcp_server_configs.id"), nullable=False, index=True)
    
    # MCP-specific tool information
    mcp_tool_name = Column(String(255), nullable=False)  # Tool name as reported by MCP server
    mcp_tool_version = Column(String(50), nullable=True)
    
    # Tool discovery information
    discovered_at = Column(DateTime(timezone=True), nullable=False)
    last_verified_at = Column(DateTime(timezone=True), nullable=True)
    is_available = Column(Boolean, default=True, nullable=False)
    
    # MCP tool metadata
    mcp_description = Column(Text, nullable=True)  # Description from MCP server
    mcp_input_schema = Column(JSON, nullable=True)  # Schema as reported by MCP server
    mcp_metadata = Column(JSON, nullable=True)  # Additional metadata from MCP server
    
    # Tool synchronization
    schema_hash = Column(String(64), nullable=True)  # Hash of the tool schema for change detection
    last_schema_update = Column(DateTime(timezone=True), nullable=True)
    
    # Usage tracking specific to MCP
    mcp_execution_count = Column(Integer, default=0, nullable=False)
    mcp_error_count = Column(Integer, default=0, nullable=False)
    last_mcp_execution = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    tool = relationship("Tool")
    mcp_server = relationship("MCPServerConfig", back_populates="tools")
    
    def __repr__(self):
        return f"<MCPTool(id={self.id}, tool_id={self.tool_id}, mcp_tool_name='{self.mcp_tool_name}')>"
    
    def to_dict(self):
        """Convert MCP tool to dictionary for API responses"""
        return {
            "id": str(self.id),
            "tool_id": str(self.tool_id),
            "mcp_server_id": str(self.mcp_server_id),
            "mcp_tool_name": self.mcp_tool_name,
            "mcp_tool_version": self.mcp_tool_version,
            "discovered_at": self.discovered_at.isoformat() if self.discovered_at else None,
            "last_verified_at": self.last_verified_at.isoformat() if self.last_verified_at else None,
            "is_available": self.is_available,
            "mcp_description": self.mcp_description,
            "mcp_input_schema": self.mcp_input_schema,
            "mcp_metadata": self.mcp_metadata,
            "schema_hash": self.schema_hash,
            "last_schema_update": self.last_schema_update.isoformat() if self.last_schema_update else None,
            "mcp_execution_count": self.mcp_execution_count,
            "mcp_error_count": self.mcp_error_count,
            "last_mcp_execution": self.last_mcp_execution.isoformat() if self.last_mcp_execution else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
    
    @property
    def mcp_success_rate(self):
        """Calculate the success rate for MCP executions"""
        if self.mcp_execution_count == 0:
            return 0.0
        successful_executions = self.mcp_execution_count - self.mcp_error_count
        return (successful_executions / self.mcp_execution_count) * 100
