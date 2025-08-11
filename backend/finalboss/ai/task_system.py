"""Task execution system for agent task delegation and sub-agent orchestration."""

import asyncio
import time
import traceback
from typing import Dict, Any, List, Optional, Set
from uuid import UUID, uuid4
from datetime import datetime

from ..core.system import System
from ..core.entity import EntityManager, Entity
from ..core.component import ComponentManager
from ..components.task import TaskComponent, TaskExecutionState, TaskDefinition, TaskResult
from .components import AIComponent
from ..components.identity import IdentityComponent
from ..components.message import MessageComponent
from ..utils.logging_config import get_system_logger
from ..orchestration.orchestrator import AgentOrchestrator

logger = get_system_logger("TaskSystem")


class TaskExecutionSystem(System):
    """System for executing agent tasks and managing sub-agent delegation."""
    
    def __init__(self, priority: int = 40, orchestrator: Optional[AgentOrchestrator] = None):
        """Initialize the task execution system.
        
        Args:
            priority: System execution priority (lower runs first)
            orchestrator: Agent orchestrator for spawning sub-agents
        """
        super().__init__(priority)
        self.requires(TaskComponent, AIComponent, IdentityComponent)
        self.orchestrator = orchestrator
        self.active_sub_agents: Dict[UUID, UUID] = {}  # task_id -> sub_agent_entity_id
        self.task_db_service = None  # Will be injected
        
    def set_task_service(self, task_service):
        """Set the database task service for persistence."""
        self.task_db_service = task_service
        
    async def process(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Process task execution for all agents with task components."""
        entities = self.get_matching_entities(entity_manager)
        
        for entity in entities:
            try:
                await self._process_agent_tasks(
                    entity,
                    entity_manager,
                    component_manager
                )
            except Exception as e:
                logger.error(
                    "Error processing tasks for agent",
                    entity_id=str(entity.id),
                    error=str(e),
                    traceback=traceback.format_exc()
                )
    
    async def _process_agent_tasks(
        self,
        entity: Entity,
        entity_manager: EntityManager,
        component_manager: ComponentManager
    ) -> None:
        """Process tasks for a single agent."""
        task_comp = component_manager.get_component(entity.id, TaskComponent)
        ai_comp = component_manager.get_component(entity.id, AIComponent)
        identity = component_manager.get_component(entity.id, IdentityComponent)
        
        if not task_comp or not ai_comp or not identity:
            return
        
        agent_logger = logger.bind(
            agent_id=str(entity.id),
            agent_name=identity.name,
            state=task_comp.execution_state.value
        )
        
        # Handle different task execution states
        if task_comp.execution_state == TaskExecutionState.IDLE:
            await self._handle_idle_state(entity, task_comp, agent_logger)
            
        elif task_comp.execution_state == TaskExecutionState.PLANNING:
            await self._handle_planning_state(
                entity, task_comp, ai_comp, identity,
                entity_manager, component_manager, agent_logger
            )
            
        elif task_comp.execution_state == TaskExecutionState.DELEGATING:
            await self._handle_delegating_state(
                entity, task_comp, entity_manager,
                component_manager, agent_logger
            )
            
        elif task_comp.execution_state == TaskExecutionState.WAITING_FOR_SUBTASKS:
            await self._handle_waiting_state(
                entity, task_comp, entity_manager,
                component_manager, agent_logger
            )
            
        elif task_comp.execution_state == TaskExecutionState.AGGREGATING_RESULTS:
            await self._handle_aggregation_state(
                entity, task_comp, ai_comp,
                component_manager, agent_logger
            )
    
    async def _handle_idle_state(
        self,
        entity: Entity,
        task_comp: TaskComponent,
        logger
    ) -> None:
        """Handle idle state - check for new tasks."""
        next_task = task_comp.get_next_task()
        if next_task:
            task_id = uuid4()
            task_comp.start_task(next_task, task_id)
            
            # Persist to database if service available
            if self.task_db_service:
                await self.task_db_service.create_task(
                    agent_id=entity.id,
                    task_definition=next_task,
                    task_id=task_id,
                    parent_task_id=task_comp.parent_task_id,
                    depth=task_comp.current_depth
                )
            
            task_comp.add_event(
                "task_started",
                f"Starting task: {next_task.title}",
                {"task_id": str(task_id), "title": next_task.title}
            )
            
            logger.info(
                "Started new task",
                task_id=str(task_id),
                title=next_task.title
            )
    
    async def _handle_planning_state(
        self,
        entity: Entity,
        task_comp: TaskComponent,
        ai_comp: AIComponent,
        identity: IdentityComponent,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        logger
    ) -> None:
        """Handle planning state - agent decides if to delegate or execute."""
        
        # Check if the agent should create subtasks
        should_delegate = await self._should_delegate_task(
            task_comp.active_task,
            task_comp,
            ai_comp,
            identity
        )
        
        if should_delegate and task_comp.can_delegate():
            # Generate subtasks
            subtasks = await self._generate_subtasks(
                task_comp.active_task,
                task_comp.accumulated_context,
                ai_comp,
                identity
            )
            
            if subtasks:
                task_comp.execution_state = TaskExecutionState.DELEGATING
                
                # Store subtasks for delegation
                task_comp.pending_subtasks = subtasks
                
                task_comp.add_event(
                    "task_delegating",
                    f"Delegating task to {len(subtasks)} sub-agents",
                    {"subtask_count": len(subtasks)}
                )
                
                logger.info(
                    "Task will be delegated",
                    task_id=str(task_comp.active_task_id),
                    subtask_count=len(subtasks)
                )
            else:
                # No subtasks generated, execute directly
                task_comp.execution_state = TaskExecutionState.EXECUTING
        else:
            # Execute task directly
            task_comp.execution_state = TaskExecutionState.EXECUTING
            
            # Add task execution request to agent's message queue
            msg_comp = component_manager.get_component(entity.id, MessageComponent)
            if msg_comp:
                msg_comp.add_message(
                    "system",
                    f"Execute task: {task_comp.active_task.title}\n"
                    f"Description: {task_comp.active_task.description}\n"
                    f"Context: {task_comp.active_task.input_context}"
                )
    
    async def _handle_delegating_state(
        self,
        entity: Entity,
        task_comp: TaskComponent,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        logger
    ) -> None:
        """Handle delegating state - spawn sub-agents for subtasks."""
        
        if not task_comp.pending_subtasks:
            task_comp.execution_state = TaskExecutionState.EXECUTING
            return
        
        subtasks = task_comp.pending_subtasks
        task_comp.pending_subtasks = []  # Clear after processing
        
        for i, subtask in enumerate(subtasks):
            # Create sub-agent for this subtask
            sub_agent_entity = await self._spawn_sub_agent(
                parent_entity=entity,
                subtask=subtask,
                task_index=i,
                parent_task_id=task_comp.active_task_id,
                depth=task_comp.current_depth + 1,
                entity_manager=entity_manager,
                component_manager=component_manager
            )
            
            if sub_agent_entity:
                subtask_id = uuid4()
                task_comp.add_subtask(subtask_id)
                self.active_sub_agents[subtask_id] = sub_agent_entity.id
                
                # Persist subtask to database
                if self.task_db_service:
                    await self.task_db_service.create_task(
                        agent_id=sub_agent_entity.id,
                        task_definition=subtask,
                        task_id=subtask_id,
                        parent_task_id=task_comp.active_task_id,
                        depth=task_comp.current_depth + 1
                    )
                
                logger.info(
                    "Spawned sub-agent for subtask",
                    subtask_id=str(subtask_id),
                    sub_agent_id=str(sub_agent_entity.id),
                    title=subtask.title
                )
        
        task_comp.add_event(
            "subtasks_created",
            f"Created {len(subtasks)} sub-agents",
            {"count": len(subtasks)}
        )
    
    async def _handle_waiting_state(
        self,
        entity: Entity,
        task_comp: TaskComponent,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        logger
    ) -> None:
        """Handle waiting state - check subtask completion."""
        
        # Check each subtask for completion
        for subtask_id in task_comp.subtask_ids:
            if subtask_id in task_comp.completed_subtask_ids:
                continue
                
            sub_agent_id = self.active_sub_agents.get(subtask_id)
            if not sub_agent_id:
                continue
                
            sub_agent_entity = entity_manager.get_entity(sub_agent_id)
            if not sub_agent_entity:
                continue
                
            sub_task_comp = component_manager.get_component(sub_agent_id, TaskComponent)
            if not sub_task_comp:
                continue
                
            # Check if subtask is completed
            if sub_task_comp.execution_state == TaskExecutionState.COMPLETED:
                # Get the result
                result = TaskResult(
                    task_id=subtask_id,
                    success=True,
                    output=sub_task_comp.accumulated_context,
                    execution_time=sub_task_comp.total_execution_time
                )
                
                task_comp.complete_subtask(subtask_id, result)
                
                # Clean up sub-agent
                entity_manager.destroy_entity(sub_agent_entity)
                del self.active_sub_agents[subtask_id]
                
                task_comp.add_event(
                    "subtask_completed",
                    f"Subtask completed",
                    {"subtask_id": str(subtask_id)}
                )
                
                logger.info(
                    "Subtask completed",
                    subtask_id=str(subtask_id),
                    sub_agent_id=str(sub_agent_id)
                )
            elif sub_task_comp.execution_state == TaskExecutionState.FAILED:
                # Handle failed subtask
                result = TaskResult(
                    task_id=subtask_id,
                    success=False,
                    output={},
                    error_message="Subtask failed"
                )
                
                task_comp.complete_subtask(subtask_id, result)
                
                # Clean up sub-agent
                entity_manager.destroy_entity(sub_agent_entity)
                del self.active_sub_agents[subtask_id]
                
                logger.warning(
                    "Subtask failed",
                    subtask_id=str(subtask_id),
                    sub_agent_id=str(sub_agent_id)
                )
    
    async def _handle_aggregation_state(
        self,
        entity: Entity,
        task_comp: TaskComponent,
        ai_comp: AIComponent,
        component_manager: ComponentManager,
        logger
    ) -> None:
        """Handle aggregation state - combine subtask results."""
        
        # Aggregate all subtask results
        aggregated_output = {}
        total_time = 0.0
        all_success = True
        
        for subtask_id, result in task_comp.subtask_results.items():
            if result.success:
                aggregated_output.update(result.output)
                total_time += result.execution_time
            else:
                all_success = False
        
        # Create final task result
        final_result = TaskResult(
            task_id=task_comp.active_task_id,
            success=all_success,
            output=aggregated_output,
            execution_time=total_time,
            subtask_results=list(task_comp.subtask_results.values())
        )
        
        # Update task component
        task_comp.complete_task(final_result)
        task_comp.accumulated_context.update(aggregated_output)
        
        # Add to agent's context for response generation
        msg_comp = component_manager.get_component(entity.id, MessageComponent)
        if msg_comp:
            msg_comp.add_message(
                "system",
                f"Task completed: {task_comp.active_task.title}\n"
                f"Results: {aggregated_output}"
            )
        
        # Persist completion to database
        if self.task_db_service:
            await self.task_db_service.complete_task(
                task_comp.active_task_id,
                final_result
            )
        
        task_comp.add_event(
            "task_completed",
            f"Task completed successfully",
            {"task_id": str(task_comp.active_task_id), "output": aggregated_output}
        )
        
        logger.info(
            "Task completed",
            task_id=str(task_comp.active_task_id),
            success=all_success,
            execution_time=total_time
        )
        
        # Reset to idle for next task
        task_comp.execution_state = TaskExecutionState.IDLE
    
    async def _should_delegate_task(
        self,
        task: TaskDefinition,
        task_comp: TaskComponent,
        ai_comp: AIComponent,
        identity: IdentityComponent
    ) -> bool:
        """Determine if a task should be delegated to sub-agents.
        
        This is where the AI decides if the task is complex enough
        to warrant delegation.
        """
        # Simple heuristic for now - can be replaced with LLM decision
        # Tasks with certain types are always delegated
        delegatable_types = {"search", "research", "analyze", "multi-step"}
        
        if task.task_type and task.task_type.lower() in delegatable_types:
            return True
        
        # Check if task description suggests multiple steps
        if task.description:
            multi_step_keywords = ["multiple", "several", "list of", "each", "all"]
            description_lower = task.description.lower()
            if any(keyword in description_lower for keyword in multi_step_keywords):
                return True
        
        return False
    
    async def _generate_subtasks(
        self,
        task: TaskDefinition,
        context: Dict[str, Any],
        ai_comp: AIComponent,
        identity: IdentityComponent
    ) -> List[TaskDefinition]:
        """Generate subtasks for a given task.
        
        This is where the AI breaks down a complex task into subtasks.
        """
        # Example implementation - in production this would use the LLM
        subtasks = []
        
        if task.task_type == "search":
            # Example: Break search into retrieve and summarize
            subtasks = [
                TaskDefinition(
                    title=f"Retrieve results for: {task.title}",
                    description="Retrieve relevant information",
                    task_type="retrieve",
                    input_context=task.input_context
                ),
                TaskDefinition(
                    title=f"Summarize results for: {task.title}",
                    description="Summarize retrieved information",
                    task_type="summarize",
                    input_context={}  # Will be filled with results from retrieve
                )
            ]
        elif task.task_type == "research":
            # Example: Break research into multiple searches
            subtasks = [
                TaskDefinition(
                    title=f"Search primary sources for: {task.title}",
                    description="Search for primary information",
                    task_type="search",
                    input_context=task.input_context
                ),
                TaskDefinition(
                    title=f"Search related topics for: {task.title}",
                    description="Search for related information",
                    task_type="search",
                    input_context=task.input_context
                ),
                TaskDefinition(
                    title=f"Analyze findings for: {task.title}",
                    description="Analyze all gathered information",
                    task_type="analyze",
                    input_context={}
                )
            ]
        
        return subtasks
    
    async def _spawn_sub_agent(
        self,
        parent_entity: Entity,
        subtask: TaskDefinition,
        task_index: int,
        parent_task_id: UUID,
        depth: int,
        entity_manager: EntityManager,
        component_manager: ComponentManager
    ) -> Optional[Entity]:
        """Spawn a sub-agent to handle a subtask."""
        
        # Create new entity for sub-agent
        sub_entity = entity_manager.create_entity()
        
        # Get parent's identity for context
        parent_identity = component_manager.get_component(parent_entity.id, IdentityComponent)
        parent_ai = component_manager.get_component(parent_entity.id, AIComponent)
        
        # Create identity for sub-agent
        sub_identity = IdentityComponent(
            name=f"{parent_identity.name}_sub_{task_index}",
            agent_type="task_executor",
            description=f"Sub-agent for: {subtask.title}"
        )
        component_manager.add_component(sub_entity, sub_identity)
        
        # Create AI component for sub-agent (inherit settings from parent)
        sub_ai = AIComponent(
            reasoning_model=parent_ai.reasoning_model if parent_ai else "gpt-4",
            temperature=parent_ai.temperature if parent_ai else 0.7,
            max_tokens=parent_ai.max_tokens if parent_ai else 2000,
            backend_type=parent_ai.backend_type if parent_ai else "dummy",
            backend_config=parent_ai.backend_config.copy() if parent_ai and parent_ai.backend_config else {},
            inference_backend_id=parent_ai.inference_backend_id if parent_ai else None
        )
        component_manager.add_component(sub_entity, sub_ai)
        
        # Create task component for sub-agent
        sub_task_comp = TaskComponent(
            current_depth=depth,
            parent_task_id=parent_task_id,
            accumulated_context=subtask.input_context.copy()
        )
        sub_task_comp.add_task(subtask)
        component_manager.add_component(sub_entity, sub_task_comp)
        
        # Create message component for communication
        msg_comp = MessageComponent()
        component_manager.add_component(sub_entity, msg_comp)
        
        logger.info(
            "Spawned sub-agent",
            sub_agent_id=str(sub_entity.id),
            parent_agent_id=str(parent_entity.id),
            task_title=subtask.title,
            depth=depth
        )
        
        return sub_entity