"""Agent processing orchestrator for AI system."""

import time
import traceback
from typing import Dict, Any
from ..components import AIComponent, AIState
from ...components.identity import IdentityComponent
from ...core.component import ComponentManager
from ...core.entity import EntityManager, Entity
from ...utils.logging_config import get_system_logger

logger = get_system_logger("AI.AgentProcessor")


class AgentProcessor:
    """Orchestrates individual agent processing."""
    
    def __init__(self, backend_manager, context_builder, decision_processor, state_processor, agent_state_manager):
        """Initialize with required processing modules."""
        self.backend_manager = backend_manager
        self.context_builder = context_builder
        self.decision_processor = decision_processor
        self.state_processor = state_processor
        self.agent_state_manager = agent_state_manager
    
    async def process_agent(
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
        self.agent_state_manager.update_agent_state(ai_component, component_manager, entity)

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

        # Try to use agent-specific backend if configured
        backend_type = getattr(ai_component, 'backend_type', None)
        backend = await self.backend_manager.get_backend(backend_type)
        
        if backend_type:
            agent_logger.info(
                f"Using backend for agent",
                backend_type=backend_type,
                backend_available=backend is not None
            )
        
        if backend:
            try:
                decision = await backend.process_agent(
                    entity, ai_component, context, component_manager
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
