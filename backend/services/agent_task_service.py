"""Service layer for agent task management."""

from typing import List, Dict, Any, Optional
from uuid import UUID, uuid4
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_

from models.agent_task import AgentTask, TaskEvent, TaskTemplate, TaskStatus, TaskPriority
from models.agent import Agent
from schemas.agent_task import (
    TaskCreateRequest,
    TaskBatchCreateRequest,
    TaskResponse,
    TaskTreeResponse,
    TaskEventResponse,
    TaskDelegationRequest,
    TaskDelegationResponse,
    TaskStreamEvent
)
from finalboss.components.task import TaskDefinition


class AgentTaskService:
    """Service for managing agent tasks."""
    
    def __init__(self, db: Session):
        self.db = db
    
    async def create_task(
        self,
        agent_id: UUID,
        task_definition: TaskDefinition,
        task_id: Optional[UUID] = None,
        parent_task_id: Optional[UUID] = None,
        depth: int = 0
    ) -> AgentTask:
        """Create a new task in the database.
        
        Args:
            agent_id: ID of the agent creating the task
            task_definition: Task definition from ECS
            task_id: Optional pre-generated task ID
            parent_task_id: ID of parent task if this is a subtask
            depth: Depth level in task hierarchy
            
        Returns:
            Created task model
        """
        task = AgentTask(
            id=task_id or uuid4(),
            agent_id=agent_id,
            parent_task_id=parent_task_id,
            title=task_definition.title,
            description=task_definition.description,
            task_type=task_definition.task_type,
            status=TaskStatus.PENDING,
            priority=TaskPriority(task_definition.priority),
            depth_level=depth,
            input_context=task_definition.input_context
        )
        
        self.db.add(task)
        self.db.commit()
        self.db.refresh(task)
        
        # Create initial event
        self._create_event(
            task.id,
            agent_id,
            "task_created",
            {"title": task.title, "type": task.task_type},
            f"Task created: {task.title}"
        )
        
        return task
    
    async def create_batch_tasks(
        self,
        agent_id: UUID,
        request: TaskBatchCreateRequest
    ) -> List[AgentTask]:
        """Create multiple tasks for an agent.
        
        Args:
            agent_id: ID of the agent
            request: Batch task creation request
            
        Returns:
            List of created tasks
        """
        tasks = []
        
        for i, task_req in enumerate(request.tasks):
            task = AgentTask(
                agent_id=agent_id,
                title=task_req.title,
                description=task_req.description,
                task_type=task_req.task_type.value,
                status=TaskStatus.PENDING,
                priority=task_req.priority,
                sequence_order=i,
                input_context=task_req.input_context,
                parent_task_id=task_req.parent_task_id
            )
            
            self.db.add(task)
            tasks.append(task)
        
        self.db.commit()
        
        # Create events for all tasks
        for task in tasks:
            self._create_event(
                task.id,
                agent_id,
                "task_created",
                {"title": task.title},
                f"Task created: {task.title}"
            )
        
        return tasks
    
    async def get_task(self, task_id: UUID) -> Optional[AgentTask]:
        """Get a task by ID.
        
        Args:
            task_id: Task ID
            
        Returns:
            Task if found
        """
        return self.db.query(AgentTask).filter(AgentTask.id == task_id).first()
    
    async def get_agent_tasks(
        self,
        agent_id: UUID,
        status: Optional[TaskStatus] = None,
        include_subtasks: bool = True
    ) -> List[AgentTask]:
        """Get all tasks for an agent.
        
        Args:
            agent_id: Agent ID
            status: Optional status filter
            include_subtasks: Whether to include subtasks
            
        Returns:
            List of tasks
        """
        query = self.db.query(AgentTask).filter(AgentTask.agent_id == agent_id)
        
        if status:
            query = query.filter(AgentTask.status == status)
        
        if not include_subtasks:
            query = query.filter(AgentTask.parent_task_id.is_(None))
        
        return query.order_by(AgentTask.sequence_order).all()
    
    async def get_task_tree(self, task_id: UUID) -> Optional[TaskTreeResponse]:
        """Get a task with its full subtask tree.
        
        Args:
            task_id: Root task ID
            
        Returns:
            Task tree response
        """
        task = await self.get_task(task_id)
        if not task:
            return None
        
        return self._build_task_tree(task)
    
    def _build_task_tree(self, task: AgentTask) -> TaskTreeResponse:
        """Recursively build task tree response.
        
        Args:
            task: Root task
            
        Returns:
            Task tree response
        """
        subtasks = self.db.query(AgentTask).filter(
            AgentTask.parent_task_id == task.id
        ).order_by(AgentTask.sequence_order).all()
        
        subtask_trees = [self._build_task_tree(st) for st in subtasks]
        
        return TaskTreeResponse(
            task=TaskResponse.model_validate(task),
            subtasks=subtask_trees
        )
    
    async def update_task_status(
        self,
        task_id: UUID,
        status: TaskStatus,
        output_result: Optional[Dict[str, Any]] = None,
        error_message: Optional[str] = None
    ) -> Optional[AgentTask]:
        """Update task status.
        
        Args:
            task_id: Task ID
            status: New status
            output_result: Task output (for completed tasks)
            error_message: Error message (for failed tasks)
            
        Returns:
            Updated task
        """
        task = await self.get_task(task_id)
        if not task:
            return None
        
        task.status = status
        
        if status == TaskStatus.IN_PROGRESS and not task.started_at:
            task.started_at = datetime.utcnow()
        elif status in [TaskStatus.COMPLETED, TaskStatus.FAILED]:
            task.completed_at = datetime.utcnow()
        
        if output_result:
            task.output_result = output_result
        
        if error_message:
            task.error_message = error_message
        
        self.db.commit()
        self.db.refresh(task)
        
        # Create status event
        self._create_event(
            task.id,
            task.agent_id,
            f"task_{status.value}",
            {"status": status.value},
            f"Task {status.value}: {task.title}"
        )
        
        return task
    
    async def complete_task(
        self,
        task_id: UUID,
        result: Any
    ) -> Optional[AgentTask]:
        """Mark a task as completed with results.
        
        Args:
            task_id: Task ID
            result: Task execution result
            
        Returns:
            Updated task
        """
        output = {
            "success": result.success,
            "output": result.output,
            "execution_time": result.execution_time
        }
        
        if result.subtask_results:
            output["subtask_count"] = len(result.subtask_results)
        
        status = TaskStatus.COMPLETED if result.success else TaskStatus.FAILED
        
        return await self.update_task_status(
            task_id,
            status,
            output_result=output,
            error_message=result.error_message
        )
    
    async def assign_task_to_agent(
        self,
        task_id: UUID,
        agent_id: UUID
    ) -> Optional[AgentTask]:
        """Assign a task to a specific agent.
        
        Args:
            task_id: Task ID
            agent_id: Agent ID to assign to
            
        Returns:
            Updated task
        """
        task = await self.get_task(task_id)
        if not task:
            return None
        
        task.assigned_to_agent_id = agent_id
        task.status = TaskStatus.DELEGATED
        
        self.db.commit()
        self.db.refresh(task)
        
        self._create_event(
            task.id,
            task.agent_id,
            "task_assigned",
            {"assigned_to": str(agent_id)},
            f"Task assigned to agent {agent_id}"
        )
        
        return task
    
    async def get_task_events(
        self,
        task_id: UUID,
        limit: int = 100
    ) -> List[TaskEventResponse]:
        """Get events for a task.
        
        Args:
            task_id: Task ID
            limit: Maximum number of events
            
        Returns:
            List of task events
        """
        events = self.db.query(TaskEvent).filter(
            TaskEvent.task_id == task_id
        ).order_by(TaskEvent.created_at.desc()).limit(limit).all()
        
        return [TaskEventResponse.model_validate(e) for e in events]
    
    async def get_agent_events(
        self,
        agent_id: UUID,
        since: Optional[datetime] = None,
        limit: int = 100
    ) -> List[TaskEventResponse]:
        """Get all task events for an agent.
        
        Args:
            agent_id: Agent ID
            since: Optional timestamp to get events after
            limit: Maximum number of events
            
        Returns:
            List of task events
        """
        query = self.db.query(TaskEvent).filter(TaskEvent.agent_id == agent_id)
        
        if since:
            query = query.filter(TaskEvent.created_at > since)
        
        events = query.order_by(TaskEvent.created_at.desc()).limit(limit).all()
        
        return [TaskEventResponse.model_validate(e) for e in events]
    
    def _create_event(
        self,
        task_id: UUID,
        agent_id: UUID,
        event_type: str,
        event_data: Optional[Dict[str, Any]] = None,
        message: Optional[str] = None
    ) -> TaskEvent:
        """Create a task event.
        
        Args:
            task_id: Task ID
            agent_id: Agent ID
            event_type: Type of event
            event_data: Event data
            message: Event message
            
        Returns:
            Created event
        """
        event = TaskEvent(
            task_id=task_id,
            agent_id=agent_id,
            event_type=event_type,
            event_data=event_data or {},
            message=message
        )
        
        self.db.add(event)
        self.db.commit()
        
        return event
    
    async def create_template(
        self,
        name: str,
        description: str,
        task_structure: Dict[str, Any],
        priority: TaskPriority = TaskPriority.MEDIUM
    ) -> TaskTemplate:
        """Create a reusable task template.
        
        Args:
            name: Template name
            description: Template description
            task_structure: JSON structure defining tasks
            priority: Default priority
            
        Returns:
            Created template
        """
        template = TaskTemplate(
            name=name,
            description=description,
            task_structure=task_structure,
            default_priority=priority
        )
        
        self.db.add(template)
        self.db.commit()
        self.db.refresh(template)
        
        return template
    
    async def get_template(self, template_id: UUID) -> Optional[TaskTemplate]:
        """Get a task template.
        
        Args:
            template_id: Template ID
            
        Returns:
            Template if found
        """
        return self.db.query(TaskTemplate).filter(
            TaskTemplate.id == template_id
        ).first()
    
    async def list_templates(self) -> List[TaskTemplate]:
        """List all available task templates.
        
        Returns:
            List of templates
        """
        return self.db.query(TaskTemplate).order_by(
            TaskTemplate.usage_count.desc()
        ).all()
    
    async def apply_template(
        self,
        agent_id: UUID,
        template_id: UUID,
        context: Optional[Dict[str, Any]] = None
    ) -> List[AgentTask]:
        """Apply a task template to create tasks.
        
        Args:
            agent_id: Agent ID
            template_id: Template ID
            context: Optional context to inject
            
        Returns:
            Created tasks
        """
        template = await self.get_template(template_id)
        if not template:
            raise ValueError(f"Template {template_id} not found")
        
        # Update usage stats
        template.usage_count += 1
        template.last_used_at = datetime.utcnow()
        
        # Create tasks from template structure
        tasks = []
        task_structure = template.task_structure
        
        for task_def in task_structure.get("tasks", []):
            task = AgentTask(
                agent_id=agent_id,
                title=task_def.get("title"),
                description=task_def.get("description"),
                task_type=task_def.get("type", "other"),
                priority=task_def.get("priority", template.default_priority),
                input_context=context or {}
            )
            
            self.db.add(task)
            tasks.append(task)
        
        self.db.commit()
        
        return tasks