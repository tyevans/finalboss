"""Refactored AI processing system for agent cognition."""

import time
import traceback
from typing import Dict, Any, Optional

from ..components import AIComponent, AIState, MessageComponent, GoalComponent
from ..components.identity import IdentityComponent
from ..mcp.components import MCPClientComponent
from ..core.component import ComponentManager
from ..core.entity import EntityManager
from ..core.system import System
from ..utils import get_llm_client
from ..utils.logging_config import LoggingMixin, get_system_logger

# Import processing modules
from .processing import (
    BackendManager,
    ToolManager,
    ContextBuilder,
    StateProcessor,
    DecisionProcessor
)

logger = get_system_logger("AI")


class AISystem(System, LoggingMixin):
    """Core AI processing system for agent cognition."""

    def __init__(self, priority: int = 50, backend_name: Optional[str] = None) -> None:
        super().__init__(priority)
        self.requires(AIComponent, IdentityComponent)
        self.llm_client = get_llm_client()
        
        # Initialize processing stats
        self._processing_stats = {
            'agents_processed': 0,
            'decisions_made': 0,
            'llm_calls': 0,
            'total_processing_time': 0.0
        }

        # Initialize processing modules
        self.backend_manager = BackendManager(backend_name)
        self.tool_manager = ToolManager()
        self.context_builder = ContextBuilder()
        self.state_processor = StateProcessor(self._processing_stats)
        self.decision_processor = DecisionProcessor(self.tool_manager)

        logger.info("AI System initialized", priority=priority, backend=backend_name or "default")

    async def initialize(self) -> None:
        """Initialize the AI system and get references to other systems."""
        await super().initialize()
        
        # Get reference to MCP tool system for tool execution
        # This will be called after all systems are added to the world
        from ..mcp import MCPToolSystem
        # Note: We can't get the system reference here since it might not be added yet
        # We'll get it lazily in the process method
        logger.debug("AI system initialization complete")

    def set_tool_system(self, tool_system):
        """Set the tool system reference (called by the framework)."""
        self.tool_manager.set_tool_system(tool_system)

    async def process(
            self,
            entity_manager: EntityManager,
            component_manager: ComponentManager,
            delta_time: float
    ) -> None:
        """Process AI for all entities with AI components."""
        process_start = time.perf_counter()
        entities = self.get_matching_entities(entity_manager)

        if not entities:
            return

        logger.debug(
            "Starting AI processing cycle",
            entity_count=len(entities),
            delta_time=delta_time
        )

        agents_processed = 0
        decisions_made = 0

        for entity in entities:
            try:
                agent_start = time.perf_counter()

                # Get required components
                ai_component = component_manager.get_component(entity.id, AIComponent)
                identity = component_manager.get_component(entity.id, IdentityComponent)

                if not ai_component or not identity:
                    continue

                # Create agent-specific logger
                agent_logger = logger.bind(
                    agent_id=str(entity.id),
                    agent_name=identity.name,
                    agent_type=identity.agent_type
                )

                # Log agent state before processing
                agent_logger.debug(
                    "Processing agent",
                    state=ai_component.state.value,
                    last_decision_time=ai_component.last_decision_time,
                    processing_interval=ai_component.decision_frequency
                )

                # Check if agent needs processing
                if not self._should_process_agent(ai_component, delta_time):
                    agent_logger.debug("Agent skipped - not ready for processing")
                    continue

                # Process the agent
                decision_made = await self._process_agent(
                    entity, ai_component, identity, entity_manager,
                    component_manager, agent_logger
                )

                if decision_made:
                    decisions_made += 1

                agents_processed += 1
                agent_time = (time.perf_counter() - agent_start) * 1000

                agent_logger.debug(
                    "Agent processing complete",
                    processing_time_ms=f"{agent_time:.2f}",
                    decision_made=decision_made,
                    new_state=ai_component.state.value
                )

            except Exception as e:
                logger.error(
                    "Error processing agent AI",
                    entity_id=str(entity.id),
                    error=str(e),
                    traceback=traceback.format_exc()
                )

        # Update processing stats
        total_time = (time.perf_counter() - process_start) * 1000
        self._processing_stats.update({
            'agents_processed': agents_processed,
            'decisions_made': decisions_made,
            'total_processing_time': total_time
        })

        if agents_processed > 0:
            logger.info(
                "AI processing cycle complete",
                agents_processed=agents_processed,
                decisions_made=decisions_made,
                processing_time_ms=f"{total_time:.2f}",
                avg_time_per_agent_ms=f"{total_time / agents_processed:.2f}" if agents_processed > 0 else 0
            )

    def _should_process_agent(self, ai_component: AIComponent, delta_time: float) -> bool:
        """Determine if an agent should be processed this cycle."""
        # For now, process all agents every cycle. In a real implementation,
        # you might want to track accumulated time or use timestamps
        return True

    async def _process_agent(
            self,
            entity,
            ai_component: AIComponent,
            identity: IdentityComponent,
            entity_manager: EntityManager,
            component_manager: ComponentManager,
            agent_logger
    ) -> bool:
        """Process a single agent's AI."""

        # Update agent state based on current conditions
        old_state = ai_component.state
        self._update_agent_state(ai_component, component_manager, entity)

        if old_state != ai_component.state:
            agent_logger.info(
                "Agent state changed",
                from_state=old_state.value,
                to_state=ai_component.state.value
            )

        # Get current context for the agent
        context = self.context_builder.build_agent_context(
            entity, entity_manager, component_manager, agent_logger
        )

        # Try to use AI backend if available
        backend = await self.backend_manager.get_backend()
        
        if backend:
            try:
                decision = await backend.process_agent(
                    entity, ai_component, identity, context, component_manager
                )
                
                # Apply the backend decision
                if decision:
                    await self.decision_processor.apply_backend_decision(
                        entity, ai_component, decision, component_manager, agent_logger
                    )
                    return True
                    
            except Exception as e:
                agent_logger.warning(
                    "Backend processing failed, falling back to default behavior",
                    backend=backend.name,
                    error=str(e)
                )

        # Fallback to default state-based processing
        decision_made = False

        if ai_component.state == AIState.IDLE:
            decision_made = await self.state_processor.process_idle_state(
                entity, ai_component, context, agent_logger
            )
        elif ai_component.state == AIState.THINKING:
            decision_made = await self.state_processor.process_thinking_state(
                entity, ai_component, context, agent_logger
            )
        elif ai_component.state == AIState.ACTING:
            decision_made = await self.state_processor.process_acting_state(
                entity, ai_component, context, agent_logger
            )
        elif ai_component.state == AIState.COMMUNICATING:
            decision_made = await self.state_processor.process_communicating_state(
                entity, ai_component, context, agent_logger
            )

        # Update decision timing
        ai_component.last_decision_time = 0.0  # Reset for next cycle

        return decision_made

    def _update_agent_state(self, ai_component: AIComponent, component_manager: ComponentManager, entity) -> None:
        """Update agent state based on current conditions."""
        # Check for incoming messages
        message = component_manager.get_component(entity.id, MessageComponent)
        if message and message.get_unread_messages():
            if ai_component.state != AIState.COMMUNICATING:
                ai_component.state = AIState.COMMUNICATING
                return

        # Check goals
        goal = component_manager.get_component(entity.id, GoalComponent)
        if goal and (goal.primary_goal or goal.secondary_goals):
            if ai_component.state == AIState.IDLE:
                ai_component.state = AIState.THINKING
        else:
            if ai_component.state in [AIState.THINKING, AIState.ACTING]:
                ai_component.state = AIState.IDLE

    def get_processing_stats(self) -> Dict[str, Any]:
        """Get current processing statistics."""
        return self._processing_stats.copy()

    # Delegate methods for backward compatibility
    @property
    def available_tools(self):
        """Get available tools from tool manager."""
        return self.tool_manager.available_tools

    def _get_tool_system(self, world=None):
        """Get the MCPToolSystem reference lazily."""
        return self.tool_manager.get_tool_system(world)

    def _summarize_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create a summary of context for logging."""
        return self.context_builder.summarize_context(context)
