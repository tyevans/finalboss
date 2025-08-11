"""Task management component for agent task delegation system."""

from typing import List, Dict, Any, Optional, Set
from uuid import UUID
from datetime import datetime
from enum import Enum
from pydantic import Field, BaseModel

from ..core.component import Component


class TaskExecutionState(Enum):
    """Task execution states for the ECS system."""
    IDLE = "idle"
    PLANNING = "planning"
    EXECUTING = "executing"
    DELEGATING = "delegating"
    WAITING_FOR_SUBTASKS = "waiting_for_subtasks"
    AGGREGATING_RESULTS = "aggregating_results"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskDefinition(BaseModel):
    """Definition of a task to be executed."""
    title: str
    description: Optional[str] = None
    task_type: Optional[str] = None
    input_context: Dict[str, Any] = Field(default_factory=dict)
    priority: str = "medium"
    dependencies: List[UUID] = Field(default_factory=list)


class TaskResult(BaseModel):
    """Result from a completed task."""
    task_id: UUID
    success: bool
    output: Dict[str, Any]
    error_message: Optional[str] = None
    execution_time: float = 0.0
    subtask_results: List['TaskResult'] = Field(default_factory=list)


class TaskComponent(Component):
    """Component for managing agent tasks and delegation."""
    
    # Current tasks queue
    pending_tasks: List[TaskDefinition] = Field(default_factory=list)
    active_task: Optional[TaskDefinition] = None
    active_task_id: Optional[UUID] = None
    
    # Task execution state
    execution_state: TaskExecutionState = TaskExecutionState.IDLE
    
    # Subtask management
    subtask_ids: List[UUID] = Field(default_factory=list)
    completed_subtask_ids: Set[UUID] = Field(default_factory=set)
    subtask_results: Dict[UUID, TaskResult] = Field(default_factory=dict)
    pending_subtasks: List[TaskDefinition] = Field(default_factory=list)  # Subtasks waiting to be delegated
    
    # Context accumulation
    accumulated_context: Dict[str, Any] = Field(default_factory=dict)
    parent_task_id: Optional[UUID] = None
    
    # Performance tracking
    tasks_completed: int = 0
    tasks_failed: int = 0
    total_execution_time: float = 0.0
    
    # Task output streaming
    should_stream_events: bool = True
    pending_events: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Task delegation settings
    max_depth: int = 5  # Maximum depth of task delegation
    current_depth: int = 0
    allow_parallel_execution: bool = True
    max_concurrent_subtasks: int = 3
    
    def add_task(self, task: TaskDefinition) -> None:
        """Add a task to the pending queue."""
        self.pending_tasks.append(task)
    
    def get_next_task(self) -> Optional[TaskDefinition]:
        """Get the next task from the queue."""
        if self.pending_tasks and self.execution_state == TaskExecutionState.IDLE:
            return self.pending_tasks.pop(0)
        return None
    
    def start_task(self, task: TaskDefinition, task_id: UUID) -> None:
        """Start executing a task."""
        self.active_task = task
        self.active_task_id = task_id
        self.execution_state = TaskExecutionState.PLANNING
        self.subtask_ids.clear()
        self.completed_subtask_ids.clear()
        self.subtask_results.clear()
        self.pending_subtasks.clear()
    
    def add_subtask(self, subtask_id: UUID) -> None:
        """Register a subtask."""
        self.subtask_ids.append(subtask_id)
        self.execution_state = TaskExecutionState.WAITING_FOR_SUBTASKS
    
    def complete_subtask(self, subtask_id: UUID, result: TaskResult) -> None:
        """Mark a subtask as completed and store its result."""
        self.completed_subtask_ids.add(subtask_id)
        self.subtask_results[subtask_id] = result
        
        # Accumulate context from subtask
        if result.success and result.output:
            self.accumulated_context.update(result.output)
        
        # Check if all subtasks are complete
        if set(self.subtask_ids) == self.completed_subtask_ids:
            self.execution_state = TaskExecutionState.AGGREGATING_RESULTS
    
    def complete_task(self, result: TaskResult) -> None:
        """Mark the current task as completed."""
        self.active_task = None
        self.active_task_id = None
        self.execution_state = TaskExecutionState.COMPLETED
        
        if result.success:
            self.tasks_completed += 1
        else:
            self.tasks_failed += 1
        
        self.total_execution_time += result.execution_time
    
    def add_event(self, event_type: str, message: str, data: Optional[Dict[str, Any]] = None) -> None:
        """Add an event to be streamed to the frontend."""
        if self.should_stream_events:
            event = {
                "type": event_type,
                "message": message,
                "data": data or {},
                "timestamp": datetime.utcnow().isoformat(),
                "task_id": str(self.active_task_id) if self.active_task_id else None,
                "depth": self.current_depth
            }
            self.pending_events.append(event)
    
    def get_pending_events(self) -> List[Dict[str, Any]]:
        """Get and clear pending events."""
        events = self.pending_events.copy()
        self.pending_events.clear()
        return events
    
    def can_delegate(self) -> bool:
        """Check if the agent can delegate tasks to sub-agents."""
        return self.current_depth < self.max_depth
    
    def reset(self) -> None:
        """Reset the task component to initial state."""
        self.pending_tasks.clear()
        self.active_task = None
        self.active_task_id = None
        self.execution_state = TaskExecutionState.IDLE
        self.subtask_ids.clear()
        self.completed_subtask_ids.clear()
        self.subtask_results.clear()
        self.accumulated_context.clear()
        self.pending_events.clear()


# Enable forward references
TaskResult.model_rebuild()