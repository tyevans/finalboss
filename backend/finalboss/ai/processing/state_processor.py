"""State processing for different AI agent states."""

from typing import Dict, Any
from ..components import AIComponent, AIState
from ...utils.logging_config import get_system_logger

logger = get_system_logger("AI.StateProcessor")


class StateProcessor:
    """Processes different AI agent states."""
    
    def __init__(self):
        """Initialize state processor."""
        self.processing_stats = {
            'llm_calls': 0,
            'state_transitions': 0
        }
    
    async def process_idle_state(
        self, 
        entity, 
        ai_component: AIComponent, 
        context: Dict[str, Any],
        agent_logger
    ) -> bool:
        """Process agent in idle state."""
        agent_logger.debug("Processing idle state")

        # In idle state, agent might:
        # 1. Look for new goals
        # 2. Explore environment
        # 3. Initiate communication

        # For now, simple logic - transition to thinking if there are goals
        if context.get('goals', {}).get('current'):
            ai_component.state = AIState.THINKING
            agent_logger.info("Agent transitioning from idle to thinking", reason="goals_available")
            return True

        return False

    async def process_thinking_state(
        self, 
        entity, 
        ai_component: AIComponent, 
        context: Dict[str, Any],
        agent_logger
    ) -> bool:
        """Process agent in thinking state."""
        agent_logger.debug("Processing thinking state", context_summary=self._summarize_context(context))

        # Check if we have messages to respond to
        has_messages = context.get('messages', {}).get('has_unread', False)
        has_goals = bool(context.get('goals', {}).get('current'))
        
        if has_messages or has_goals:
            agent_logger.info(
                "Agent thinking about response",
                has_messages=has_messages,
                has_goals=has_goals,
                available_context=list(context.keys())
            )
            
            # If we have messages, prioritize communication
            if has_messages:
                ai_component.state = AIState.COMMUNICATING
                agent_logger.info("Agent transitioning to communication", reason="unread_messages")
            else:
                # Otherwise focus on goals
                ai_component.state = AIState.ACTING
                agent_logger.info("Agent decided to act", decision="pursue_current_goal")
            
            return True

        # No immediate actions needed, return to idle
        ai_component.state = AIState.IDLE
        return False

    async def process_acting_state(
        self, 
        entity, 
        ai_component: AIComponent, 
        context: Dict[str, Any],
        agent_logger
    ) -> bool:
        """Process agent in acting state."""
        agent_logger.debug("Processing acting state")

        # Execute the decided action
        # This could involve:
        # 1. Moving to a location
        # 2. Interacting with objects
        # 3. Using tools

        agent_logger.info("Agent executing action", action_type="goal_pursuit")

        # After action, return to thinking or idle
        ai_component.state = AIState.THINKING
        return True

    async def process_communicating_state(
        self, 
        entity, 
        ai_component: AIComponent, 
        context: Dict[str, Any],
        agent_logger
    ) -> bool:
        """Process agent in communicating state."""
        agent_logger.debug("Processing communication state")

        # Handle incoming messages and generate responses
        agent_logger.info("Agent processing communications")

        # After communication, return to previous state
        ai_component.state = AIState.THINKING
        return True
    
    def _summarize_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create a summary of context for logging."""
        summary = {}
        for key, value in context.items():
            if isinstance(value, dict):
                summary[key] = f"{len(value)} items"
            elif isinstance(value, list):
                summary[key] = f"{len(value)} items"
            else:
                summary[key] = str(type(value).__name__)
        return summary
