from sqlalchemy import Column, String, DateTime, Boolean, JSON, ForeignKey, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid


class ProjectAgent(Base):
    """
    Project agent model representing the relationship between projects and agents.
    This allows agents to be assigned to specific projects with project-specific configuration.
    """
    __tablename__ = "project_agents"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Project and Agent relationships
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Agent role within the project
    role = Column(String(100), nullable=True)  # e.g., "coordinator", "worker", "monitor"
    description = Column(String(500), nullable=True)
    
    # Project-specific agent configuration
    project_config = Column(JSON, nullable=True)  # Override agent config for this project
    environment_variables = Column(JSON, nullable=True)  # Project-specific env vars
    
    # Agent deployment within project
    deployment_config = Column(JSON, nullable=True)  # Project-specific deployment settings
    resource_allocation = Column(JSON, nullable=True)  # Specific resource limits for this project
    
    # Agent priority and scheduling
    priority = Column(Integer, default=1, nullable=False)  # 1-10, higher is more priority
    auto_start = Column(Boolean, default=True, nullable=False)
    
    # Agent status within project
    is_active = Column(Boolean, default=True, nullable=False)
    is_required = Column(Boolean, default=False, nullable=False)  # Required for project to function
    
    # Performance tracking within project
    project_requests = Column(Integer, default=0, nullable=False)
    project_errors = Column(Integer, default=0, nullable=False)
    project_uptime_minutes = Column(Integer, default=0, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    assigned_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_activity_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    project = relationship("Project", back_populates="agents")
    agent = relationship("Agent")  # No back_populates to avoid circular import issues
    
    def __repr__(self):
        return f"<ProjectAgent(id={self.id}, project_id={self.project_id}, agent_id={self.agent_id})>"
    
    def to_dict(self):
        """Convert project agent to dictionary for API responses"""
        return {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "agent_id": str(self.agent_id),
            "role": self.role,
            "description": self.description,
            "project_config": self.project_config,
            "environment_variables": self.environment_variables,
            "deployment_config": self.deployment_config,
            "resource_allocation": self.resource_allocation,
            "priority": self.priority,
            "auto_start": self.auto_start,
            "is_active": self.is_active,
            "is_required": self.is_required,
            "project_requests": self.project_requests,
            "project_errors": self.project_errors,
            "project_uptime_minutes": self.project_uptime_minutes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "assigned_at": self.assigned_at.isoformat() if self.assigned_at else None,
            "last_activity_at": self.last_activity_at.isoformat() if self.last_activity_at else None,
        }
    
    def get_project_success_rate(self):
        """Calculate the success rate of the agent within this project"""
        if self.project_requests == 0:
            return 0.0
        successful_requests = self.project_requests - self.project_errors
        return (successful_requests / self.project_requests) * 100
    
    def get_project_error_rate(self):
        """Calculate the error rate of the agent within this project"""
        if self.project_requests == 0:
            return 0.0
        return (self.project_errors / self.project_requests) * 100
    
    def update_activity(self):
        """Update the last activity timestamp"""
        from datetime import datetime, timezone
        self.last_activity_at = datetime.now(timezone.utc)
