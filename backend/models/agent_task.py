"""Database models for agent task delegation system."""

from sqlalchemy import Column, String, ForeignKey, Text, Integer, JSON, Enum as SQLEnum, DateTime, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from database import Base


class TaskStatus(enum.Enum):
    """Status of a task in the execution pipeline."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    DELEGATED = "delegated"


class TaskPriority(enum.Enum):
    """Priority levels for task execution."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AgentTask(Base):
    """Model for agent tasks that can be delegated to sub-agents."""
    
    __tablename__ = "agent_tasks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False)
    parent_task_id = Column(UUID(as_uuid=True), ForeignKey("agent_tasks.id", ondelete="CASCADE"), nullable=True)
    
    # Task metadata
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    task_type = Column(String(100), nullable=True)  # e.g., "search", "retrieve", "summarize", "analyze"
    
    # Task status and priority
    status = Column(SQLEnum(TaskStatus), default=TaskStatus.PENDING, nullable=False)
    priority = Column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM, nullable=False)
    
    # Task ordering and depth
    sequence_order = Column(Integer, default=0)  # Order within parent's subtasks
    depth_level = Column(Integer, default=0)  # How deep in the task tree (0 = root)
    
    # Task input/output
    input_context = Column(JSON, nullable=True)  # Input data/context for the task
    output_result = Column(JSON, nullable=True)  # Result from task execution
    accumulated_context = Column(JSON, nullable=True)  # Context from completed sibling tasks
    
    # Execution details
    assigned_to_agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    agent = relationship("Agent", foreign_keys=[agent_id], back_populates="tasks")
    assigned_agent = relationship("Agent", foreign_keys=[assigned_to_agent_id])
    parent_task = relationship("AgentTask", remote_side=[id], backref="subtasks")
    
    # Task events for streaming
    events = relationship("TaskEvent", back_populates="task", cascade="all, delete-orphan")


class TaskEvent(Base):
    """Events generated during task execution for streaming to frontend."""
    
    __tablename__ = "task_events"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    task_id = Column(UUID(as_uuid=True), ForeignKey("agent_tasks.id", ondelete="CASCADE"), nullable=False)
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=False)
    
    event_type = Column(String(50), nullable=False)  # "task_created", "task_started", "task_progress", "task_completed", etc.
    event_data = Column(JSON, nullable=True)
    message = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    task = relationship("AgentTask", back_populates="events")
    agent = relationship("Agent")


class TaskTemplate(Base):
    """Reusable task templates for common operations."""
    
    __tablename__ = "task_templates"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    
    # Template structure
    task_structure = Column(JSON, nullable=False)  # JSON structure defining the task tree
    default_priority = Column(SQLEnum(TaskPriority), default=TaskPriority.MEDIUM)
    
    # Usage tracking
    usage_count = Column(Integer, default=0)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())