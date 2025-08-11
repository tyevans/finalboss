"""Refactored AI processing system for agent cognition."""

import time
import traceback
from typing import Dict, Any, Optional

from .components import AIComponent, AIState, GoalComponent
from ..components.identity import IdentityComponent
from ..components.message import MessageComponent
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
    DecisionProcessor,
    AgentStateManager,
    AgentProcessor,
    ProcessingStatsManager
)

logger = get_system_logger("AI")


class AISystem(System, LoggingMixin):
    """Core AI processing system for agent cognition."""

    def __init__(self, priority: int = 50, backend_name: Optional[str] = None) -> None:
        super().__init__(priority)
        self.requires(AIComponent, IdentityComponent)
        self.llm_client = get_llm_client()
        
        # Initialize processing modules
        self.backend_manager = BackendManager(backend_name)
        self.tool_manager = ToolManager()
        self.context_builder = ContextBuilder()
        self.state_processor = StateProcessor()
        self.decision_processor = DecisionProcessor(self.tool_manager)
        self.agent_state_manager = AgentStateManager()
        self.stats_manager = ProcessingStatsManager()
        
        # Initialize agent processor with all required modules
        self.agent_processor = AgentProcessor(
            self.backend_manager,
            self.context_builder,
            self.decision_processor,
            self.state_processor,
            self.agent_state_manager
        )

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
            logger.debug("No entities to process in AI system")
            return

        logger.info(
            f"[AI_SYSTEM] Starting AI processing cycle",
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
                if not self.agent_state_manager.should_process_agent(ai_component, delta_time):
                    agent_logger.debug("Agent skipped - not ready for processing")
                    continue
                
                logger.info(
                    f"[AI_SYSTEM] Processing agent {identity.name}",
                    entity_id=str(entity.id),
                    state=ai_component.state.value if hasattr(ai_component.state, 'value') else str(ai_component.state)
                )

                # Process the agent
                decision_made = await self.agent_processor.process_agent(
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
        self.stats_manager.update_stats(agents_processed, decisions_made, total_time)

        if agents_processed > 0:
            logger.info(
                "AI processing cycle complete",
                agents_processed=agents_processed,
                decisions_made=decisions_made,
                processing_time_ms=f"{total_time:.2f}",
                avg_time_per_agent_ms=f"{total_time / agents_processed:.2f}" if agents_processed > 0 else 0
            )

    def get_processing_stats(self) -> Dict[str, Any]:
        """Get current processing statistics."""
        return self.stats_manager.get_stats()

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
