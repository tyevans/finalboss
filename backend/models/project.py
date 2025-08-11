from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, JSON, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid
import enum


class ProjectStatus(str, enum.Enum):
    """Project status states"""
    DRAFT = "draft"                    # Project is being configured
    INITIALIZING = "initializing"      # Project is being set up
    ACTIVE = "active"                  # Project is running
    PAUSED = "paused"                  # Project is temporarily paused
    STOPPED = "stopped"                # Project has been stopped
    ERROR = "error"                    # Project encountered an error
    ARCHIVED = "archived"              # Project has been archived


class ProjectType(str, enum.Enum):
    """Types of projects supported by the platform"""
    WORLD_2D = "2d_world"                    # 2D world with canvas rendering
    CHAT_BOT = "chat_bot"                    # Conversational bot interface
    EVENT_PROCESSOR = "event_processor"      # Async event processing system
    WEB_APP = "web_app"                      # Web application project
    API_SERVICE = "api_service"              # REST/GraphQL API service
    DATA_PIPELINE = "data_pipeline"          # Data processing pipeline
    GAME = "game"                            # Game development project
    WORKFLOW = "workflow"                    # Workflow automation
    CUSTOM = "custom"                        # Custom project type


class Project(Base):
    """
    Project model representing a configured project instance.
    Projects belong to organizations and contain agents and resources.
    """
    __tablename__ = "projects"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Organization relationship
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    
    # Project type
    project_type = Column(Enum(ProjectType), nullable=False, default=ProjectType.CUSTOM)
    
    # Project identification
    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(100), nullable=False, index=True)  # URL-friendly name
    description = Column(Text, nullable=True)
    version = Column(String(50), nullable=False, default="1.0.0")
    
    # Project metadata
    icon_url = Column(String(500), nullable=True)
    tags = Column(JSON, nullable=True)  # Project tags for organization
    
    # Project configuration
    config = Column(JSON, nullable=True)  # Project-specific configuration
    environment_variables = Column(JSON, nullable=True)  # Project environment variables
    
    # Project status and deployment
    status = Column(Enum(ProjectStatus), nullable=False, default=ProjectStatus.DRAFT)
    deployment_url = Column(String(500), nullable=True)
    deployment_environment = Column(String(100), nullable=True, default="development")
    
    # Resource allocation
    allocated_memory_mb = Column(Integer, nullable=True)
    allocated_cpu_cores = Column(Integer, nullable=True)
    storage_quota_gb = Column(Integer, nullable=True)
    
    # Project statistics
    agent_count = Column(Integer, default=0, nullable=False)
    resource_count = Column(Integer, default=0, nullable=False)
    total_requests = Column(Integer, default=0, nullable=False)
    total_uptime_minutes = Column(Integer, default=0, nullable=False)
    
    # Project lifecycle
    is_active = Column(Boolean, default=True, nullable=False)
    auto_start = Column(Boolean, default=False, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_deployed_at = Column(DateTime(timezone=True), nullable=True)
    last_activity_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    organization = relationship("Organization", back_populates="projects")
    agents = relationship("ProjectAgent", back_populates="project")
    resources = relationship("ProjectResource", back_populates="project")
    workspaces = relationship("Workspace", back_populates="project")
    
    def __repr__(self):
        return f"<Project(id={self.id}, name='{self.name}', status='{self.status}')>"
    
    def to_dict(self):
        """Convert project to dictionary for API responses"""
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "project_type": self.project_type.value,
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "version": self.version,
            "icon_url": self.icon_url,
            "tags": self.tags,
            "config": self.config,
            "environment_variables": self.environment_variables,
            "status": self.status.value,
            "deployment_url": self.deployment_url,
            "deployment_environment": self.deployment_environment,
            "allocated_memory_mb": self.allocated_memory_mb,
            "allocated_cpu_cores": self.allocated_cpu_cores,
            "storage_quota_gb": self.storage_quota_gb,
            "agent_count": self.agent_count,
            "resource_count": self.resource_count,
            "total_requests": self.total_requests,
            "total_uptime_minutes": self.total_uptime_minutes,
            "is_active": self.is_active,
            "auto_start": self.auto_start,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_deployed_at": self.last_deployed_at.isoformat() if self.last_deployed_at else None,
            "last_activity_at": self.last_activity_at.isoformat() if self.last_activity_at else None,
        }
    
    def update_agent_count(self):
        """Update the agent count based on associated agents"""
        self.agent_count = len(self.agents)
    
    def update_resource_count(self):
        """Update the resource count based on associated resources"""
        self.resource_count = len(self.resources)
    
    def is_healthy(self):
        """Check if the project is considered healthy"""
        if self.status in [ProjectStatus.ERROR, ProjectStatus.ARCHIVED]:
            return False
        return self.status in [ProjectStatus.ACTIVE, ProjectStatus.PAUSED]
