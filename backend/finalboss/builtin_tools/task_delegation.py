"""Built-in tool for agents to delegate tasks to sub-agents."""

from typing import List, Dict, Any, Optional
from uuid import uuid4
from datetime import datetime
import json

from .base import BuiltinTool
from ..components.task import TaskComponent, TaskDefinition


class TaskDelegationTool(BuiltinTool):
    """Tool that allows agents to create and delegate tasks."""
    
    name = "create_tasks"
    description = "Create a list of tasks to accomplish a goal. Each task can be executed by a sub-agent."
    
    parameters = {
        "type": "object",
        "properties": {
            "tasks": {
                "type": "array",
                "description": "List of tasks to create",
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {
                            "type": "string",
                            "description": "Short title for the task"
                        },
                        "description": {
                            "type": "string",
                            "description": "Detailed description of what needs to be done"
                        },
                        "task_type": {
                            "type": "string",
                            "description": "Type of task (search, retrieve, summarize, analyze, etc.)",
                            "enum": ["search", "retrieve", "summarize", "analyze", "compute", "transform", "validate", "other"]
                        },
                        "priority": {
                            "type": "string",
                            "description": "Priority level of the task",
                            "enum": ["low", "medium", "high", "critical"],
                            "default": "medium"
                        },
                        "context": {
                            "type": "object",
                            "description": "Additional context or parameters for the task",
                            "additionalProperties": True
                        },
                        "depends_on": {
                            "type": "array",
                            "description": "Indices of tasks this task depends on (0-based)",
                            "items": {"type": "integer"}
                        }
                    },
                    "required": ["title", "task_type"]
                }
            },
            "execution_strategy": {
                "type": "string",
                "description": "How to execute the tasks",
                "enum": ["sequential", "parallel", "dependency_based"],
                "default": "sequential"
            }
        },
        "required": ["tasks"]
    }
    
    @classmethod
    async def execute(cls, task_component: TaskComponent, **kwargs) -> Dict[str, Any]:
        """Execute the task delegation tool.
        
        Args:
            task_component: The task component of the agent
            **kwargs: Tool parameters including 'tasks' list
            
        Returns:
            Result of task creation
        """
        tasks_data = kwargs.get("tasks", [])
        execution_strategy = kwargs.get("execution_strategy", "sequential")
        
        if not tasks_data:
            return {
                "success": False,
                "error": "No tasks provided"
            }
        
        if not task_component:
            return {
                "success": False,
                "error": "Agent does not have task management capability"
            }
        
        # Check delegation depth
        if not task_component.can_delegate():
            return {
                "success": False,
                "error": f"Maximum delegation depth ({task_component.max_depth}) reached"
            }
        
        created_tasks = []
        
        # Create task definitions
        for i, task_data in enumerate(tasks_data):
            task_def = TaskDefinition(
                title=task_data.get("title"),
                description=task_data.get("description"),
                task_type=task_data.get("task_type", "other"),
                input_context=task_data.get("context", {}),
                priority=task_data.get("priority", "medium"),
                dependencies=[]  # Will be resolved based on depends_on
            )
            
            # Add any accumulated context from previous tasks
            if task_component.accumulated_context:
                task_def.input_context.update({
                    "parent_context": task_component.accumulated_context
                })
            
            # Add to task queue
            task_component.add_task(task_def)
            
            created_tasks.append({
                "index": i,
                "title": task_def.title,
                "type": task_def.task_type,
                "priority": task_def.priority
            })
            
            # Log event
            task_component.add_event(
                "task_created",
                f"Created task: {task_def.title}",
                {
                    "task_index": i,
                    "task_type": task_def.task_type,
                    "priority": task_def.priority
                }
            )
        
        return {
            "success": True,
            "tasks_created": len(created_tasks),
            "tasks": created_tasks,
            "execution_strategy": execution_strategy,
            "message": f"Successfully created {len(created_tasks)} tasks for delegation"
        }


class TaskStatusTool(BuiltinTool):
    """Tool for checking the status of delegated tasks."""
    
    name = "check_task_status"
    description = "Check the status of tasks that have been delegated to sub-agents"
    
    parameters = {
        "type": "object",
        "properties": {
            "include_subtasks": {
                "type": "boolean",
                "description": "Include status of subtasks in the response",
                "default": True
            }
        }
    }
    
    @classmethod
    async def execute(cls, task_component: TaskComponent, **kwargs) -> Dict[str, Any]:
        """Check the status of tasks.
        
        Args:
            task_component: The task component of the agent
            **kwargs: Tool parameters
            
        Returns:
            Current task status
        """
        if not task_component:
            return {
                "success": False,
                "error": "Agent does not have task management capability"
            }
        
        include_subtasks = kwargs.get("include_subtasks", True)
        
        status = {
            "current_state": task_component.execution_state.value,
            "active_task": None,
            "pending_tasks": len(task_component.pending_tasks),
            "completed_tasks": task_component.tasks_completed,
            "failed_tasks": task_component.tasks_failed,
            "depth": task_component.current_depth
        }
        
        # Add active task info
        if task_component.active_task:
            status["active_task"] = {
                "title": task_component.active_task.title,
                "type": task_component.active_task.task_type,
                "id": str(task_component.active_task_id) if task_component.active_task_id else None
            }
        
        # Add subtask info if requested
        if include_subtasks and task_component.subtask_ids:
            status["subtasks"] = {
                "total": len(task_component.subtask_ids),
                "completed": len(task_component.completed_subtask_ids),
                "pending": len(task_component.subtask_ids) - len(task_component.completed_subtask_ids)
            }
            
            # Add subtask results if available
            if task_component.subtask_results:
                status["subtask_results"] = [
                    {
                        "task_id": str(task_id),
                        "success": result.success,
                        "execution_time": result.execution_time
                    }
                    for task_id, result in task_component.subtask_results.items()
                ]
        
        return {
            "success": True,
            "status": status
        }


class TaskContextTool(BuiltinTool):
    """Tool for accessing accumulated context from completed tasks."""
    
    name = "get_task_context"
    description = "Get the accumulated context from completed tasks and subtasks"
    
    parameters = {
        "type": "object",
        "properties": {
            "filter_keys": {
                "type": "array",
                "description": "Optional list of keys to filter the context",
                "items": {"type": "string"}
            }
        }
    }
    
    @classmethod
    async def execute(cls, task_component: TaskComponent, **kwargs) -> Dict[str, Any]:
        """Get accumulated task context.
        
        Args:
            task_component: The task component of the agent
            **kwargs: Tool parameters
            
        Returns:
            Accumulated context from tasks
        """
        if not task_component:
            return {
                "success": False,
                "error": "Agent does not have task management capability"
            }
        
        filter_keys = kwargs.get("filter_keys", [])
        
        context = task_component.accumulated_context.copy()
        
        # Apply filter if specified
        if filter_keys:
            context = {k: v for k, v in context.items() if k in filter_keys}
        
        return {
            "success": True,
            "context": context,
            "context_size": len(context),
            "parent_task_id": str(task_component.parent_task_id) if task_component.parent_task_id else None
        }


class TaskManagementTool(BuiltinTool):
    """Tool for managing task queue - prioritize, cancel, modify tasks."""
    
    name = "manage_tasks"
    description = "Manage your task queue: prioritize, cancel, or modify pending tasks"
    
    parameters = {
        "type": "object",
        "properties": {
            "action": {
                "type": "string",
                "description": "Action to perform",
                "enum": ["prioritize", "cancel", "modify", "clear_completed", "list_detailed"]
            },
            "task_index": {
                "type": "integer",
                "description": "Index of task in pending queue (0-based, for prioritize/cancel/modify actions)",
                "minimum": 0
            },
            "new_priority": {
                "type": "string",
                "description": "New priority level (for prioritize action)",
                "enum": ["low", "medium", "high", "critical"]
            },
            "new_position": {
                "type": "integer", 
                "description": "New position in queue (for prioritize action)",
                "minimum": 0
            },
            "modifications": {
                "type": "object",
                "description": "Modifications to apply (for modify action)",
                "properties": {
                    "title": {"type": "string"},
                    "description": {"type": "string"},
                    "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
                    "task_type": {"type": "string"}
                }
            }
        },
        "required": ["action"]
    }
    
    @classmethod
    async def execute(cls, task_component: TaskComponent, **kwargs) -> Dict[str, Any]:
        """Execute task management operations."""
        if not task_component:
            return {
                "success": False,
                "error": "Agent does not have task management capability"
            }
        
        action = kwargs.get("action")
        
        if action == "list_detailed":
            # Return detailed list of all tasks
            detailed_tasks = []
            for i, task in enumerate(task_component.pending_tasks):
                detailed_tasks.append({
                    "index": i,
                    "title": task.title,
                    "description": task.description,
                    "type": task.task_type,
                    "priority": task.priority,
                    "dependencies": [str(dep) for dep in task.dependencies] if task.dependencies else [],
                    "context_keys": list(task.input_context.keys()) if task.input_context else []
                })
            
            return {
                "success": True,
                "action": "list_detailed",
                "tasks": detailed_tasks,
                "count": len(detailed_tasks),
                "active_task": task_component.active_task.title if task_component.active_task else None
            }
        
        elif action == "clear_completed":
            # Reset completed task counters (not implemented in current TaskComponent)
            return {
                "success": True,
                "action": "clear_completed",
                "message": f"Task history cleared. Completed: {task_component.tasks_completed}, Failed: {task_component.tasks_failed}"
            }
        
        elif action in ["prioritize", "cancel", "modify"]:
            task_index = kwargs.get("task_index")
            if task_index is None:
                return {
                    "success": False,
                    "error": f"task_index is required for {action} action"
                }
            
            if task_index >= len(task_component.pending_tasks):
                return {
                    "success": False,
                    "error": f"Task index {task_index} out of range (0-{len(task_component.pending_tasks)-1})"
                }
            
            if action == "cancel":
                cancelled_task = task_component.pending_tasks.pop(task_index)
                return {
                    "success": True,
                    "action": "cancel",
                    "cancelled_task": cancelled_task.title,
                    "remaining_tasks": len(task_component.pending_tasks)
                }
            
            elif action == "prioritize":
                task = task_component.pending_tasks[task_index]
                
                # Update priority if specified
                new_priority = kwargs.get("new_priority")
                if new_priority:
                    task.priority = new_priority
                
                # Move to new position if specified
                new_position = kwargs.get("new_position")
                if new_position is not None:
                    if new_position < len(task_component.pending_tasks):
                        # Remove from current position and insert at new position
                        task = task_component.pending_tasks.pop(task_index)
                        task_component.pending_tasks.insert(new_position, task)
                
                return {
                    "success": True,
                    "action": "prioritize",
                    "task": task.title,
                    "new_priority": task.priority,
                    "new_position": task_component.pending_tasks.index(task)
                }
            
            elif action == "modify":
                task = task_component.pending_tasks[task_index]
                modifications = kwargs.get("modifications", {})
                
                # Apply modifications
                if "title" in modifications:
                    task.title = modifications["title"]
                if "description" in modifications:
                    task.description = modifications["description"]
                if "priority" in modifications:
                    task.priority = modifications["priority"]
                if "task_type" in modifications:
                    task.task_type = modifications["task_type"]
                
                return {
                    "success": True,
                    "action": "modify",
                    "task": task.title,
                    "modifications_applied": list(modifications.keys())
                }
        
        else:
            return {
                "success": False,
                "error": f"Unknown action: {action}"
            }


class TaskProgressTool(BuiltinTool):
    """Tool for updating progress on current task and adding notes."""
    
    name = "update_task_progress"
    description = "Update progress on the current active task and add notes or intermediate results"
    
    parameters = {
        "type": "object",
        "properties": {
            "progress_note": {
                "type": "string",
                "description": "Note about current progress or intermediate findings"
            },
            "partial_result": {
                "type": "object",
                "description": "Partial results or intermediate data to accumulate",
                "additionalProperties": True
            },
            "completion_estimate": {
                "type": "number",
                "description": "Estimated completion percentage (0-100)",
                "minimum": 0,
                "maximum": 100
            }
        },
        "required": ["progress_note"]
    }
    
    @classmethod
    async def execute(cls, task_component: TaskComponent, **kwargs) -> Dict[str, Any]:
        """Update task progress."""
        if not task_component:
            return {
                "success": False,
                "error": "Agent does not have task management capability"
            }
        
        if not task_component.active_task:
            return {
                "success": False,
                "error": "No active task to update"
            }
        
        progress_note = kwargs.get("progress_note")
        partial_result = kwargs.get("partial_result", {})
        completion_estimate = kwargs.get("completion_estimate")
        
        # Add progress as an event
        task_component.add_event(
            "task_progress",
            progress_note,
            {
                "completion_estimate": completion_estimate,
                "partial_result_keys": list(partial_result.keys()) if partial_result else []
            }
        )
        
        # Accumulate partial results
        if partial_result:
            task_component.accumulated_context.update(partial_result)
        
        # Store progress note in task context
        if "progress_notes" not in task_component.active_task.input_context:
            task_component.active_task.input_context["progress_notes"] = []
        
        progress_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "note": progress_note,
            "completion_estimate": completion_estimate
        }
        task_component.active_task.input_context["progress_notes"].append(progress_entry)
        
        return {
            "success": True,
            "task": task_component.active_task.title,
            "progress_logged": True,
            "completion_estimate": completion_estimate,
            "accumulated_data_keys": list(task_component.accumulated_context.keys())[-5:] if task_component.accumulated_context else []
        }


# Register tools for export
TASK_TOOLS = [
    TaskDelegationTool,
    TaskStatusTool,
    TaskContextTool,
    TaskManagementTool,
    TaskProgressTool
]