"""Agent state management for AI processing system."""

from ..components import AIComponent, AIState, GoalComponent
from ...components.message import MessageComponent
from ...core.component import ComponentManager
from ...utils.logging_config import get_system_logger

logger = get_system_logger("AI.AgentStateManager")


class AgentStateManager:
    """Manages agent state transitions based on current conditions."""
    
    def should_process_agent(self, ai_component: AIComponent, delta_time: float) -> bool:
        """Determine if an agent should be processed this cycle."""
        # For now, process all agents every cycle. In a real implementation,
        # you might want to track accumulated time or use timestamps
        return True
    
    def update_agent_state(self, ai_component: AIComponent, component_manager: ComponentManager, entity) -> None:
        """Update agent state based on current conditions."""
        # Check for incoming messages
        message = component_manager.get_component(entity.id, MessageComponent)
        if message and message.has_messages():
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
