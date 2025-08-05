from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, JSON, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid


class AgentTool(Base):
    """
    Agent tool assignment model representing the relationship between agents and tools.
    This allows agents to have specific tools assigned with agent-specific configuration.
    """
    __tablename__ = "agent_tools"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Agent and Tool relationships
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    tool_id = Column(UUID(as_uuid=True), ForeignKey("tools.id"), nullable=False, index=True)
    
    # Assignment configuration
    is_enabled = Column(Boolean, default=True, nullable=False)
    is_required = Column(Boolean, default=False, nullable=False)  # Required for agent to function
    priority = Column(Integer, default=1, nullable=False)  # 1-10, higher is more priority
    
    # Tool configuration for this agent
    config_overrides = Column(JSON, nullable=True)  # Override default tool configuration
    environment_variables = Column(JSON, nullable=True)  # Agent-specific env vars for tool
    
    # Rate limiting and resource allocation
    max_uses_per_hour = Column(Integer, nullable=True)
    max_concurrent_uses = Column(Integer, nullable=True)
    timeout_override_seconds = Column(Integer, nullable=True)
    
    # Usage tracking
    total_uses = Column(Integer, default=0, nullable=False)
    successful_uses = Column(Integer, default=0, nullable=False)
    failed_uses = Column(Integer, default=0, nullable=False)
    total_execution_time_ms = Column(Integer, default=0, nullable=False)
    
    # Cost tracking
    total_cost_cents = Column(Integer, default=0, nullable=False)
    
    # Tool assignment metadata
    assigned_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    assignment_reason = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    assigned_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    agent = relationship("Agent")
    tool = relationship("Tool", back_populates="agent_assignments")
    assigned_by = relationship("User")
    
    # Ensure unique agent-tool pairs
    __table_args__ = (
        UniqueConstraint('agent_id', 'tool_id', name='uq_agent_tool'),
    )
    
    def __repr__(self):
        return f"<AgentTool(id={self.id}, agent_id={self.agent_id}, tool_id={self.tool_id})>"
    
    def to_dict(self):
        """Convert agent tool assignment to dictionary for API responses"""
        return {
            "id": str(self.id),
            "agent_id": str(self.agent_id),
            "tool_id": str(self.tool_id),
            "is_enabled": self.is_enabled,
            "is_required": self.is_required,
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
        """Calculate the success rate of the tool for this agent"""
        if self.total_uses == 0:
            return 0.0
        return (self.successful_uses / self.total_uses) * 100
    
    @property
    def failure_rate(self):
        """Calculate the failure rate of the tool for this agent"""
        if self.total_uses == 0:
            return 0.0
        return (self.failed_uses / self.total_uses) * 100
    
    @property
    def average_execution_time_ms(self):
        """Calculate the average execution time for this agent-tool combination"""
        if self.total_uses == 0:
            return 0
        return self.total_execution_time_ms // self.total_uses
    
    @property
    def average_cost_per_use_cents(self):
        """Calculate the average cost per use for this agent-tool combination"""
        if self.total_uses == 0:
            return 0
        return self.total_cost_cents // self.total_uses
    
    def is_available(self):
        """Check if the tool is available for this agent"""
        return self.is_enabled
    
    def update_usage_stats(self, execution_time_ms, success, cost_cents=0):
        """Update usage statistics for this agent-tool assignment"""
        from datetime import datetime, timezone
        
        self.total_uses += 1
        self.total_execution_time_ms += execution_time_ms
        self.total_cost_cents += cost_cents
        self.last_used_at = datetime.now(timezone.utc)
        
        if success:
            self.successful_uses += 1
        else:
            self.failed_uses += 1
