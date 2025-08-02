from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, JSON, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid
import enum


class ProjectTemplateType(str, enum.Enum):
    """Types of project templates supported by the platform"""
    WORLD_2D = "2d_world"                    # 2D world with canvas rendering
    CHAT_BOT = "chat_bot"                    # Conversational bot interface
    EVENT_PROCESSOR = "event_processor"      # Async event processing system
    WEB_APP = "web_app"                      # Web application project
    API_SERVICE = "api_service"              # REST/GraphQL API service
    DATA_PIPELINE = "data_pipeline"          # Data processing pipeline
    GAME = "game"                            # Game development project
    WORKFLOW = "workflow"                    # Workflow automation
    CUSTOM = "custom"                        # Custom project type


class ProjectTemplate(Base):
    """
    Project template model defining the structure and configuration
    for different types of projects that can be created.
    """
    __tablename__ = "project_templates"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Template identification
    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(100), unique=True, nullable=False, index=True)  # URL-friendly name
    description = Column(Text, nullable=True)
    version = Column(String(50), nullable=False, default="1.0.0")
    
    # Template type and category
    template_type = Column(Enum(ProjectTemplateType), nullable=False)
    category = Column(String(100), nullable=True)  # Additional categorization
    
    # Template metadata
    icon_url = Column(String(500), nullable=True)
    preview_image_url = Column(String(500), nullable=True)
    documentation_url = Column(String(500), nullable=True)
    
    # Template configuration
    default_config = Column(JSON, nullable=True)  # Default project configuration
    required_resources = Column(JSON, nullable=True)  # Required resource types
    optional_resources = Column(JSON, nullable=True)  # Optional resource types
    
    # Agent configuration
    default_agents = Column(JSON, nullable=True)  # Default agent configurations
    supported_agent_types = Column(JSON, nullable=True)  # Supported agent types
    
    # Template capabilities and features
    features = Column(JSON, nullable=True)  # List of features this template provides
    requirements = Column(JSON, nullable=True)  # System requirements
    
    # Deployment configuration
    deployment_config = Column(JSON, nullable=True)  # Default deployment settings
    environment_variables = Column(JSON, nullable=True)  # Required environment variables
    
    # Resource limits
    min_memory_mb = Column(Integer, nullable=True)
    max_memory_mb = Column(Integer, nullable=True)
    min_cpu_cores = Column(Integer, nullable=True)
    max_cpu_cores = Column(Integer, nullable=True)
    
    # Template status
    is_active = Column(Boolean, default=True, nullable=False)
    is_public = Column(Boolean, default=True, nullable=False)  # Public or private template
    
    # Usage statistics
    usage_count = Column(Integer, default=0, nullable=False)  # Number of projects created
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    projects = relationship("Project", back_populates="template")
    
    def __repr__(self):
        return f"<ProjectTemplate(id={self.id}, name='{self.name}', type='{self.template_type}')>"
    
    def to_dict(self):
        """Convert project template to dictionary for API responses"""
        return {
            "id": str(self.id),
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "version": self.version,
            "template_type": self.template_type.value,
            "category": self.category,
            "icon_url": self.icon_url,
            "preview_image_url": self.preview_image_url,
            "documentation_url": self.documentation_url,
            "default_config": self.default_config,
            "required_resources": self.required_resources,
            "optional_resources": self.optional_resources,
            "default_agents": self.default_agents,
            "supported_agent_types": self.supported_agent_types,
            "features": self.features,
            "requirements": self.requirements,
            "deployment_config": self.deployment_config,
            "environment_variables": self.environment_variables,
            "min_memory_mb": self.min_memory_mb,
            "max_memory_mb": self.max_memory_mb,
            "min_cpu_cores": self.min_cpu_cores,
            "max_cpu_cores": self.max_cpu_cores,
            "is_active": self.is_active,
            "is_public": self.is_public,
            "usage_count": self.usage_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
    
    def increment_usage(self):
        """Increment the usage count for this template"""
        self.usage_count += 1
