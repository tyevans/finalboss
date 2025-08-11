from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid


class ProjectTool(Base):
    """
    Project tool assignment model representing the relationship between projects and tools.
    This allows projects to have specific tools available with project-specific configuration.
    """
    __tablename__ = "project_tools"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Project and Tool relationships
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    tool_id = Column(UUID(as_uuid=True), ForeignKey("tools.id"), nullable=False, index=True)
    
    # Assignment configuration
    is_enabled = Column(Boolean, default=True, nullable=False)
    is_required = Column(Boolean, default=False, nullable=False)  # Required for project to function
    auto_assign_to_agents = Column(Boolean, default=True, nullable=False)  # Auto-assign to project agents
    
    # Tool configuration for this project
    config_overrides = Column(JSON, nullable=True)  # Override default tool configuration
    environment_variables = Column(JSON, nullable=True)  # Project-specific env vars for tool
    
    # Access control
    allowed_agent_roles = Column(JSON, nullable=True)  # Array of agent roles that can use this tool
    
    # Rate limiting and resource allocation
    max_uses_per_hour = Column(Integer, nullable=True)
    max_concurrent_uses = Column(Integer, nullable=True)
    timeout_override_seconds = Column(Integer, nullable=True)
    
    # Usage tracking
    total_uses = Column(Integer, default=0, nullable=False)
    successful_uses = Column(Integer, default=0, nullable=False)
    failed_uses = Column(Integer, default=0, nullable=False)
    total_execution_time_ms = Column(Integer, default=0, nullable=False)
    unique_agents_used = Column(Integer, default=0, nullable=False)
    
    # Cost tracking
    total_cost_cents = Column(Integer, default=0, nullable=False)
    monthly_budget_cents = Column(Integer, nullable=True)  # Monthly budget limit
    
    # Tool assignment metadata
    assigned_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    assignment_reason = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    assigned_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    project = relationship("Project")
    tool = relationship("Tool", back_populates="project_assignments")
    assigned_by = relationship("User")
    agent_assignments = relationship("ProjectAgentTool", back_populates="project_tool")
    
    # Ensure unique project-tool pairs
    __table_args__ = (
        UniqueConstraint('project_id', 'tool_id', name='uq_project_tool'),
    )
    
    def __repr__(self):
        return f"<ProjectTool(id={self.id}, project_id={self.project_id}, tool_id={self.tool_id})>"
    
    def to_dict(self):
        """Convert project tool assignment to dictionary for API responses"""
        return {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "tool_id": str(self.tool_id),
            "is_enabled": self.is_enabled,
            "is_required": self.is_required,
            "auto_assign_to_agents": self.auto_assign_to_agents,
            "config_overrides": self.config_overrides,
            "environment_variables": self.environment_variables,
            "allowed_agent_roles": self.allowed_agent_roles,
            "max_uses_per_hour": self.max_uses_per_hour,
            "max_concurrent_uses": self.max_concurrent_uses,
            "timeout_override_seconds": self.timeout_override_seconds,
            "total_uses": self.total_uses,
            "successful_uses": self.successful_uses,
            "failed_uses": self.failed_uses,
            "total_execution_time_ms": self.total_execution_time_ms,
            "unique_agents_used": self.unique_agents_used,
            "total_cost_cents": self.total_cost_cents,
            "monthly_budget_cents": self.monthly_budget_cents,
            "assigned_by_user_id": str(self.assigned_by_user_id) if self.assigned_by_user_id else None,
            "assignment_reason": self.assignment_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "assigned_at": self.assigned_at.isoformat() if self.assigned_at else None,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
        }
    
    @property
    def success_rate(self):
        """Calculate the success rate of the tool for this project"""
        if self.total_uses == 0:
            return 0.0
        return (self.successful_uses / self.total_uses) * 100
    
    @property
    def failure_rate(self):
        """Calculate the failure rate of the tool for this project"""
        if self.total_uses == 0:
            return 0.0
        return (self.failed_uses / self.total_uses) * 100
    
    @property
    def average_execution_time_ms(self):
        """Calculate the average execution time for this project-tool combination"""
        if self.total_uses == 0:
            return 0
        return self.total_execution_time_ms // self.total_uses
    
    @property
    def average_cost_per_use_cents(self):
        """Calculate the average cost per use for this project-tool combination"""
        if self.total_uses == 0:
            return 0
        return self.total_cost_cents // self.total_uses
    
    def is_available(self):
        """Check if the tool is available for this project"""
        return self.is_enabled
    
    def is_within_budget(self):
        """Check if the project tool is within its monthly budget"""
        if self.monthly_budget_cents is None:
            return True
        return self.total_cost_cents <= self.monthly_budget_cents


class ProjectAgentTool(Base):
    """
    Project agent tool assignment model representing tools available to agents within specific projects.
    This is the intersection of agent tools and project tools, allowing for project-specific overrides.
    """
    __tablename__ = "project_agent_tools"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Project, Agent, and Tool relationships
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    tool_id = Column(UUID(as_uuid=True), ForeignKey("tools.id"), nullable=False, index=True)
    
    # Optional relationships to existing assignments
    project_tool_id = Column(UUID(as_uuid=True), ForeignKey("project_tools.id"), nullable=True)
    agent_tool_id = Column(UUID(as_uuid=True), ForeignKey("agent_tools.id"), nullable=True)
    
    # Assignment source
    source = Column(String(50), nullable=False)  # 'agent', 'project', 'explicit'
    
    # Assignment configuration
    is_enabled = Column(Boolean, default=True, nullable=False)
    priority = Column(Integer, default=1, nullable=False)  # 1-10, higher is more priority
    
    # Project-specific tool configuration for this agent
    config_overrides = Column(JSON, nullable=True)  # Override tool configuration
    environment_variables = Column(JSON, nullable=True)  # Project-agent-specific env vars
    
    # Rate limiting for this specific combination
    max_uses_per_hour = Column(Integer, nullable=True)
    max_concurrent_uses = Column(Integer, nullable=True)
    timeout_override_seconds = Column(Integer, nullable=True)
    
    # Usage tracking specific to this project-agent-tool combination
    total_uses = Column(Integer, default=0, nullable=False)
    successful_uses = Column(Integer, default=0, nullable=False)
    failed_uses = Column(Integer, default=0, nullable=False)
    total_execution_time_ms = Column(Integer, default=0, nullable=False)
    
    # Cost tracking
    total_cost_cents = Column(Integer, default=0, nullable=False)
    
    # Assignment metadata
    assigned_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    assignment_reason = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    assigned_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    project = relationship("Project")
    agent = relationship("Agent", overlaps="project_tool_assignments")
    tool = relationship("Tool")
    project_tool = relationship("ProjectTool", back_populates="agent_assignments")
    agent_tool = relationship("AgentTool")
    assigned_by = relationship("User")
    
    # Ensure unique project-agent-tool combinations
    __table_args__ = (
        UniqueConstraint('project_id', 'agent_id', 'tool_id', name='uq_project_agent_tool'),
    )
    
    def __repr__(self):
        return f"<ProjectAgentTool(id={self.id}, project_id={self.project_id}, agent_id={self.agent_id}, tool_id={self.tool_id})>"
    
    def to_dict(self):
        """Convert project agent tool assignment to dictionary for API responses"""
        return {
            "id": str(self.id),
            "project_id": str(self.project_id),
            "agent_id": str(self.agent_id),
            "tool_id": str(self.tool_id),
            "project_tool_id": str(self.project_tool_id) if self.project_tool_id else None,
            "agent_tool_id": str(self.agent_tool_id) if self.agent_tool_id else None,
            "source": self.source,
            "is_enabled": self.is_enabled,
            "priority": self.priority,
            "config_overrides": self.config_overrides,
            "environment_variables": self.environment_variables,
            "max_uses_per_hour": self.max_uses_per_hour,
            "max_concurrent_uses": self.max_concurrent_uses,
            "timeout_override_seconds": self.timeout_override_seconds,
            "total_uses": self.total_uses,
            "successful_uses": self.successful_uses,
            "failed_uses": self.failed_uses,
            "total_execution_time_ms": self.total_execution_time_ms,
            "total_cost_cents": self.total_cost_cents,
            "assigned_by_user_id": str(self.assigned_by_user_id) if self.assigned_by_user_id else None,
            "assignment_reason": self.assignment_reason,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "assigned_at": self.assigned_at.isoformat() if self.assigned_at else None,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
        }
    
    @property
    def success_rate(self):
        """Calculate the success rate for this project-agent-tool combination"""
        if self.total_uses == 0:
            return 0.0
        return (self.successful_uses / self.total_uses) * 100
    
    @property
    def failure_rate(self):
        """Calculate the failure rate for this project-agent-tool combination"""
        if self.total_uses == 0:
            return 0.0
        return (self.failed_uses / self.total_uses) * 100
    
    @property
    def average_execution_time_ms(self):
        """Calculate the average execution time for this combination"""
        if self.total_uses == 0:
            return 0
        return self.total_execution_time_ms // self.total_uses
    
    @property
    def average_cost_per_use_cents(self):
        """Calculate the average cost per use for this combination"""
        if self.total_uses == 0:
            return 0
        return self.total_cost_cents // self.total_uses
    
    def is_available(self):
        """Check if the tool is available for this project-agent combination"""
        return self.is_enabled
    
    def update_usage_stats(self, execution_time_ms, success, cost_cents=0):
        """Update usage statistics for this project-agent-tool assignment"""
        from datetime import datetime, timezone
        
        self.total_uses += 1
        self.total_execution_time_ms += execution_time_ms
        self.total_cost_cents += cost_cents
        self.last_used_at = datetime.now(timezone.utc)
        
        if success:
            self.successful_uses += 1
        else:
            self.failed_uses += 1
