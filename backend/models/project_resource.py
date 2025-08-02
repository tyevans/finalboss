from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, JSON, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid
import enum


class ResourceType(str, enum.Enum):
    """Types of resources that can be associated with projects"""
    DATABASE = "database"              # Database connection/instance
    STORAGE = "storage"                # File storage bucket/volume
    QUEUE = "queue"                    # Message queue (SQS, RabbitMQ, etc.)
    CACHE = "cache"                    # Cache service (Redis, Memcached)
    API_ENDPOINT = "api_endpoint"      # External API endpoint
    WEBHOOK = "webhook"                # Webhook endpoint
    CANVAS = "canvas"                  # 2D canvas for rendering
    STREAM = "stream"                  # Data stream or event stream
    SECRET = "secret"                  # Secrets and credentials
    CONFIG = "config"                  # Configuration files/data
    CUSTOM = "custom"                  # Custom resource type


class ResourceStatus(str, enum.Enum):
    """Resource status states"""
    CONFIGURING = "configuring"       # Resource is being configured
    AVAILABLE = "available"            # Resource is ready for use
    IN_USE = "in_use"                 # Resource is actively being used
    UNAVAILABLE = "unavailable"       # Resource is temporarily unavailable
    ERROR = "error"                   # Resource encountered an error
    ARCHIVED = "archived"             # Resource has been archived


class ProjectResource(Base):
    """
    Project resource model representing resources available to projects.
    Resources can be databases, storage, queues, APIs, etc.
    """
    __tablename__ = "project_resources"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Project relationship
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    
    # Resource identification
    name = Column(String(255), nullable=False, index=True)
    slug = Column(String(100), nullable=False, index=True)  # URL-friendly name
    description = Column(Text, nullable=True)
    
    # Resource type and configuration
    resource_type = Column(Enum(ResourceType), nullable=False)
    status = Column(Enum(ResourceStatus), nullable=False, default=ResourceStatus.CONFIGURING)
    
    # Resource connection and configuration
    config = Column(JSON, nullable=True)  # Resource-specific configuration
    connection_string = Column(String(1000), nullable=True)  # Connection details
    credentials = Column(JSON, nullable=True)  # Encrypted credentials
    
    # Resource metadata
    version = Column(String(50), nullable=True)
    provider = Column(String(100), nullable=True)  # Cloud provider or service
    region = Column(String(100), nullable=True)    # Geographic region
    
    # Resource limits and quotas
    max_connections = Column(Integer, nullable=True)
    storage_limit_gb = Column(Integer, nullable=True)
    bandwidth_limit_mbps = Column(Integer, nullable=True)
    request_limit_per_minute = Column(Integer, nullable=True)
    
    # Resource monitoring
    health_check_url = Column(String(500), nullable=True)
    last_health_check = Column(DateTime(timezone=True), nullable=True)
    uptime_percentage = Column(Integer, nullable=True)  # 0-100
    
    # Usage statistics
    total_requests = Column(Integer, default=0, nullable=False)
    data_transferred_gb = Column(Integer, default=0, nullable=False)
    error_count = Column(Integer, default=0, nullable=False)
    
    # Resource lifecycle
    is_active = Column(Boolean, default=True, nullable=False)
    is_shared = Column(Boolean, default=False, nullable=False)  # Can be shared across projects
    auto_provision = Column(Boolean, default=False, nullable=False)
    
    # Cost tracking (for future billing)
    monthly_cost_usd = Column(Integer, nullable=True)  # Cost in cents
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    project = relationship("Project", back_populates="resources")
    
    def __repr__(self):
        return f"<ProjectResource(id={self.id}, name='{self.name}', type='{self.resource_type}')>"
    
    def to_dict(self):
        """Convert project resource to dictionary for API responses"""
        return {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "name": self.name,
            "slug": self.slug,
            "description": self.description,
            "resource_type": self.resource_type.value,
            "status": self.status.value,
            "config": self.config,
            "connection_string": self.connection_string,
            # Don't expose credentials in API responses
            "credentials": None,
            "version": self.version,
            "provider": self.provider,
            "region": self.region,
            "max_connections": self.max_connections,
            "storage_limit_gb": self.storage_limit_gb,
            "bandwidth_limit_mbps": self.bandwidth_limit_mbps,
            "request_limit_per_minute": self.request_limit_per_minute,
            "health_check_url": self.health_check_url,
            "last_health_check": self.last_health_check.isoformat() if self.last_health_check else None,
            "uptime_percentage": self.uptime_percentage,
            "total_requests": self.total_requests,
            "data_transferred_gb": self.data_transferred_gb,
            "error_count": self.error_count,
            "is_active": self.is_active,
            "is_shared": self.is_shared,
            "auto_provision": self.auto_provision,
            "monthly_cost_usd": self.monthly_cost_usd,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
        }
    
    def is_healthy(self):
        """Check if the resource is considered healthy"""
        if self.status == ResourceStatus.ERROR:
            return False
        if self.status == ResourceStatus.UNAVAILABLE:
            return False
        return self.status in [ResourceStatus.AVAILABLE, ResourceStatus.IN_USE]
    
    def get_error_rate(self):
        """Calculate the error rate for this resource"""
        if self.total_requests == 0:
            return 0.0
        return (self.error_count / self.total_requests) * 100
