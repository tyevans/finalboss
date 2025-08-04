from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, JSON, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid
import enum


class ToolType(str, enum.Enum):
    """Types of tools supported by the platform"""
    BUILT_IN = "built_in"     # Core system tools
    MCP = "mcp"               # Tools from MCP servers
    OPENAPI = "openapi"       # Tools from OpenAPI specs (future)
    CUSTOM = "custom"         # Custom user-defined tools (future)


class ToolStatus(str, enum.Enum):
    """Tool status states"""
    ACTIVE = "active"         # Tool is available for use
    DEPRECATED = "deprecated" # Tool is deprecated but still available
    DISABLED = "disabled"     # Tool is temporarily disabled
    ARCHIVED = "archived"     # Tool has been archived


class ToolCategory(str, enum.Enum):
    """Tool categories for organization"""
    COMMUNICATION = "communication"   # Email, messaging, notifications
    DATA = "data"                    # Database, file operations, data processing
    INTEGRATION = "integration"      # Third-party API integrations
    AUTOMATION = "automation"        # Workflow and task automation
    ANALYSIS = "analysis"            # Analytics and reporting
    MEDIA = "media"                  # Image, video, audio processing
    SYSTEM = "system"                # System operations and monitoring
    DEVELOPMENT = "development"      # Development and deployment tools
    BUSINESS = "business"            # Business logic and operations
    UTILITY = "utility"              # General utility functions
    OTHER = "other"                  # Uncategorized tools


class Tool(Base):
    """
    Base model for all tools in the platform.
    Tools can be built-in, from MCP servers, or other sources.
    """
    __tablename__ = "tools"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Organization relationship (tools can be org-specific)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True, index=True)
    
    # Tool identification
    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(100), nullable=False, index=True)  # URL-friendly name
    description = Column(Text, nullable=True)
    version = Column(String(50), nullable=False, default="1.0.0")
    
    # Tool classification
    tool_type = Column(Enum(ToolType), nullable=False, index=True)
    category = Column(Enum(ToolCategory), nullable=False, default=ToolCategory.OTHER)
    status = Column(Enum(ToolStatus), nullable=False, default=ToolStatus.ACTIVE)
    
    # Tool metadata
    author = Column(String(255), nullable=True)
    documentation_url = Column(String(500), nullable=True)
    source_url = Column(String(500), nullable=True)
    tags = Column(JSON, nullable=True)  # Array of strings
    
    # Tool schema and configuration
    input_schema = Column(JSON, nullable=True)  # JSON schema for tool parameters
    output_schema = Column(JSON, nullable=True)  # JSON schema for tool output
    config_schema = Column(JSON, nullable=True)  # JSON schema for tool configuration
    default_config = Column(JSON, nullable=True)  # Default configuration values
    
    # Tool capabilities and requirements
    requires_auth = Column(Boolean, default=False, nullable=False)
    is_async = Column(Boolean, default=False, nullable=False)
    supports_streaming = Column(Boolean, default=False, nullable=False)
    
    # Rate limiting and performance
    max_requests_per_minute = Column(Integer, nullable=True)
    max_concurrent_requests = Column(Integer, nullable=True)
    timeout_seconds = Column(Integer, default=30, nullable=False)
    estimated_cost_per_use = Column(Integer, nullable=True)  # Cost in cents
    
    # Usage statistics
    total_uses = Column(Integer, default=0, nullable=False)
    successful_uses = Column(Integer, default=0, nullable=False)
    failed_uses = Column(Integer, default=0, nullable=False)
    average_execution_time_ms = Column(Integer, nullable=True)
    
    # Tool lifecycle
    is_enabled = Column(Boolean, default=True, nullable=False)
    is_public = Column(Boolean, default=False, nullable=False)  # Available to all orgs
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    organization = relationship("Organization")
    agent_assignments = relationship("AgentTool", back_populates="tool")
    project_assignments = relationship("ProjectTool", back_populates="tool")
    
    def __repr__(self):
        return f"<Tool(id={self.id}, name='{self.name}', type='{self.tool_type}', status='{self.status}')>"
    
    def to_dict(self):
        """Convert tool to dictionary for API responses"""
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id) if self.organization_id else None,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "version": self.version,
            "tool_type": self.tool_type.value,
            "category": self.category.value,
            "status": self.status.value,
            "author": self.author,
            "documentation_url": self.documentation_url,
            "source_url": self.source_url,
            "tags": self.tags,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "config_schema": self.config_schema,
            "default_config": self.default_config,
            "requires_auth": self.requires_auth,
            "is_async": self.is_async,
            "supports_streaming": self.supports_streaming,
            "max_requests_per_minute": self.max_requests_per_minute,
            "max_concurrent_requests": self.max_concurrent_requests,
            "timeout_seconds": self.timeout_seconds,
            "estimated_cost_per_use": self.estimated_cost_per_use,
            "total_uses": self.total_uses,
            "successful_uses": self.successful_uses,
            "failed_uses": self.failed_uses,
            "average_execution_time_ms": self.average_execution_time_ms,
            "is_enabled": self.is_enabled,
            "is_public": self.is_public,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
        }
    
    @property
    def success_rate(self):
        """Calculate the success rate of the tool"""
        if self.total_uses == 0:
            return 0.0
        return (self.successful_uses / self.total_uses) * 100
    
    @property
    def failure_rate(self):
        """Calculate the failure rate of the tool"""
        if self.total_uses == 0:
            return 0.0
        return (self.failed_uses / self.total_uses) * 100
    
    def is_available(self):
        """Check if the tool is available for use"""
        return self.is_enabled and self.status == ToolStatus.ACTIVE


class BuiltInTool(Base):
    """
    Configuration for built-in system tools.
    Built-in tools are implemented as Python classes within the system.
    """
    __tablename__ = "builtin_tools"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Link to base tool
    tool_id = Column(UUID(as_uuid=True), ForeignKey("tools.id"), unique=True, nullable=False)
    
    # Built-in tool specific configuration
    implementation_class = Column(String(500), nullable=False)  # Python class path
    module_path = Column(String(500), nullable=False)  # Python module path
    
    # Tool capabilities
    supports_parallel_execution = Column(Boolean, default=True, nullable=False)
    requires_sandbox = Column(Boolean, default=False, nullable=False)
    
    # Performance settings
    memory_limit_mb = Column(Integer, nullable=True)
    cpu_limit_percent = Column(Integer, nullable=True)
    
    # Built-in tool lifecycle
    is_core = Column(Boolean, default=False, nullable=False)  # Core tools cannot be disabled
    auto_update = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    tool = relationship("Tool")
    
    def __repr__(self):
        return f"<BuiltInTool(id={self.id}, tool_id={self.tool_id}, class='{self.implementation_class}')>"
    
    def to_dict(self):
        """Convert built-in tool to dictionary for API responses"""
        return {
            "id": str(self.id),
            "tool_id": str(self.tool_id),
            "implementation_class": self.implementation_class,
            "module_path": self.module_path,
            "supports_parallel_execution": self.supports_parallel_execution,
            "requires_sandbox": self.requires_sandbox,
            "memory_limit_mb": self.memory_limit_mb,
            "cpu_limit_percent": self.cpu_limit_percent,
            "is_core": self.is_core,
            "auto_update": self.auto_update,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
