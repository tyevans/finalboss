"""Pydantic schemas for agent task management."""

from pydantic import BaseModel, Field, ConfigDict
from typing import List, Dict, Any, Optional
from uuid import UUID
from datetime import datetime
from enum import Enum


class TaskStatus(str, Enum):
    """Task execution status."""
    pending = "pending"
    in_progress = "in_progress"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    delegated = "delegated"


class TaskPriority(str, Enum):
    """Task priority levels."""
    low = "low"
    medium = "medium"
    high = "high"
    critical = "critical"


class TaskType(str, Enum):
    """Types of tasks."""
    search = "search"
    retrieve = "retrieve"
    summarize = "summarize"
    analyze = "analyze"
    compute = "compute"
    transform = "transform"
    validate = "validate"
    other = "other"


class TaskCreateRequest(BaseModel):
    """Request to create a new task."""
    title: str = Field(..., description="Task title")
    description: Optional[str] = Field(None, description="Detailed task description")
    task_type: TaskType = Field(TaskType.other, description="Type of task")
    priority: TaskPriority = Field(TaskPriority.medium, description="Task priority")
    input_context: Dict[str, Any] = Field(default_factory=dict, description="Input context for the task")
    parent_task_id: Optional[UUID] = Field(None, description="Parent task ID for subtasks")


class TaskBatchCreateRequest(BaseModel):
    """Request to create multiple tasks."""
    tasks: List[TaskCreateRequest] = Field(..., description="List of tasks to create")
    execution_strategy: str = Field("sequential", description="How to execute tasks (sequential, parallel, dependency_based)")


class TaskResponse(BaseModel):
    """Response for a single task."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    agent_id: UUID
    parent_task_id: Optional[UUID]
    title: str
    description: Optional[str]
    task_type: Optional[str]
    status: TaskStatus
    priority: TaskPriority
    sequence_order: int
    depth_level: int
    input_context: Optional[Dict[str, Any]]
    output_result: Optional[Dict[str, Any]]
    accumulated_context: Optional[Dict[str, Any]]
    assigned_to_agent_id: Optional[UUID]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]
    retry_count: int
    created_at: datetime
    updated_at: Optional[datetime]


class TaskTreeResponse(BaseModel):
    """Response for a task with its subtask tree."""
    task: TaskResponse
    subtasks: List['TaskTreeResponse'] = Field(default_factory=list)


class TaskEventResponse(BaseModel):
    """Response for task events."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    task_id: UUID
    agent_id: UUID
    event_type: str
    event_data: Optional[Dict[str, Any]]
    message: Optional[str]
    created_at: datetime


class TaskStatusResponse(BaseModel):
    """Response for task status check."""
    current_state: str
    active_task: Optional[Dict[str, Any]]
    pending_tasks: int
    completed_tasks: int
    failed_tasks: int
    depth: int
    subtasks: Optional[Dict[str, Any]]
    subtask_results: Optional[List[Dict[str, Any]]]


class TaskDelegationRequest(BaseModel):
    """Request to delegate tasks to sub-agents."""
    agent_id: UUID = Field(..., description="Agent ID that will delegate tasks")
    tasks: List[Dict[str, Any]] = Field(..., description="List of task definitions")
    execution_strategy: str = Field("sequential", description="Execution strategy")


class TaskDelegationResponse(BaseModel):
    """Response from task delegation."""
    success: bool
    tasks_created: int
    tasks: List[Dict[str, Any]]
    execution_strategy: str
    message: str


class TaskStreamEvent(BaseModel):
    """Event streamed during task execution."""
    type: str = Field(..., description="Event type")
    message: str = Field(..., description="Event message")
    data: Dict[str, Any] = Field(default_factory=dict, description="Event data")
    timestamp: str = Field(..., description="ISO timestamp")
    task_id: Optional[str] = Field(None, description="Related task ID")
    agent_id: Optional[str] = Field(None, description="Agent ID")
    depth: int = Field(0, description="Task depth in hierarchy")


# Allow recursive model definition
TaskTreeResponse.model_rebuild()