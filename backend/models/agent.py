from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, ForeignKey, JSON, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid
import enum


class AgentStatus(str, enum.Enum):
    """Agent status states"""
    INACTIVE = "inactive"     # Agent is created but not running
    STARTING = "starting"     # Agent is initializing
    ACTIVE = "active"         # Agent is running and available
    BUSY = "busy"            # Agent is processing a task
    PAUSED = "paused"        # Agent is temporarily paused
    ERROR = "error"          # Agent encountered an error
    STOPPING = "stopping"    # Agent is shutting down
    STOPPED = "stopped"      # Agent has been stopped


class AgentType(str, enum.Enum):
    """Types of agents supported by the platform"""
    CONVERSATIONAL = "conversational"    # Chat-based agents
    TASK_EXECUTOR = "task_executor"      # Task automation agents
    MONITOR = "monitor"                  # Monitoring and alerting agents
    ORCHESTRATOR = "orchestrator"        # Workflow coordination agents
    ANALYTICS = "analytics"              # Data analysis agents
    INTEGRATION = "integration"          # Third-party integration agents
    CUSTOM = "custom"                    # Custom agent types


class Agent(Base):
    """
    Agent model representing AI agents within the platform.
    Agents belong to organizations and can be deployed across different environments.
    """
    __tablename__ = "agents"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Organization relationship
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    
    # Agent identification
    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(100), nullable=False, index=True)  # URL-friendly name
    description = Column(Text, nullable=True)
    
    # Agent configuration
    agent_type = Column(Enum(AgentType), nullable=False, default=AgentType.CONVERSATIONAL)
    version = Column(String(50), nullable=False, default="1.0.0")
    
    # Agent settings and configuration
    config = Column(JSON, nullable=True)  # Agent-specific configuration
    environment_variables = Column(JSON, nullable=True)  # Environment variables
    
    # Inference backend relationship
    inference_backend_id = Column(UUID(as_uuid=True), ForeignKey("inference_backends.id"), nullable=True, index=True)
    
    # Resource limits
    max_memory_mb = Column(Integer, nullable=True, default=1024)
    max_cpu_cores = Column(Integer, nullable=True, default=1)
    max_concurrent_tasks = Column(Integer, nullable=True, default=10)
    
    # Agent status and health
    status = Column(Enum(AgentStatus), nullable=False, default=AgentStatus.INACTIVE)
    health_check_url = Column(String(500), nullable=True)
    last_health_check = Column(DateTime(timezone=True), nullable=True)
    
    # Deployment information
    deployment_url = Column(String(500), nullable=True)
    deployment_environment = Column(String(100), nullable=True, default="development")
    
    # Statistics and metrics
    total_requests = Column(Integer, default=0, nullable=False)
    successful_requests = Column(Integer, default=0, nullable=False)
    failed_requests = Column(Integer, default=0, nullable=False)
    average_response_time_ms = Column(Integer, nullable=True)
    
    # Agent lifecycle
    is_active = Column(Boolean, default=True, nullable=False)
    auto_restart = Column(Boolean, default=True, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_deployed_at = Column(DateTime(timezone=True), nullable=True)
    last_activity_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    organization = relationship("Organization", back_populates="agents")
    inference_backend = relationship("InferenceBackend", back_populates="agents")
    project_assignments = relationship("ProjectAgent", back_populates="agent", cascade="all, delete-orphan")
    queries = relationship("AgentQuery", back_populates="agent", cascade="all, delete-orphan")
    tool_assignments = relationship("AgentTool", back_populates="agent", cascade="all, delete-orphan")
    project_tool_assignments = relationship("ProjectAgentTool", cascade="all, delete-orphan")
    chat_sessions = relationship("AgentChatSession", back_populates="agent", cascade="all, delete-orphan")
    tasks = relationship("AgentTask", foreign_keys="[AgentTask.agent_id]", back_populates="agent", cascade="all, delete-orphan")
    workspace_access = relationship("WorkspaceAccess", back_populates="agent", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Agent(id={self.id}, name='{self.name}', type='{self.agent_type}', status='{self.status}')>"
    
    def to_dict(self):
        """Convert agent to dictionary for API responses"""
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "agent_type": self.agent_type.value,
            "version": self.version,
            "config": self.config,
            "environment_variables": self.environment_variables,
            "inference_backend_id": str(self.inference_backend_id) if self.inference_backend_id else None,
            "max_memory_mb": self.max_memory_mb,
            "max_cpu_cores": self.max_cpu_cores,
            "max_concurrent_tasks": self.max_concurrent_tasks,
            "status": self.status.value,
            "health_check_url": self.health_check_url,
            "last_health_check": self.last_health_check.isoformat() if self.last_health_check else None,
            "deployment_url": self.deployment_url,
            "deployment_environment": self.deployment_environment,
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "average_response_time_ms": self.average_response_time_ms,
            "is_active": self.is_active,
            "auto_restart": self.auto_restart,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_deployed_at": self.last_deployed_at.isoformat() if self.last_deployed_at else None,
            "last_activity_at": self.last_activity_at.isoformat() if self.last_activity_at else None,
        }
    
    @property
    def success_rate(self):
        """Calculate the success rate of the agent"""
        if self.total_requests == 0:
            return 0.0
        return (self.successful_requests / self.total_requests) * 100
    
    @property
    def error_rate(self):
        """Calculate the error rate of the agent"""
        if self.total_requests == 0:
            return 0.0
        return (self.failed_requests / self.total_requests) * 100
    
    def is_healthy(self):
        """Check if the agent is considered healthy"""
        if self.status == AgentStatus.ERROR:
            return False
        if self.last_health_check is None:
            return self.status in [AgentStatus.ACTIVE, AgentStatus.BUSY]
        # Consider healthy if last health check was within the last 5 minutes
        import datetime
        return (datetime.datetime.now(datetime.timezone.utc) - self.last_health_check).total_seconds() < 300
