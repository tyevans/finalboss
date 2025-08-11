"""Dummy AI backend for testing and fallback behavior."""

from typing import Dict, Any, List
from ...ai.components import AIComponent, AIState
from ...components.message import MessageComponent
from ...components.identity import IdentityComponent
from ...core.entity import Entity
from ...core.component import ComponentManager
from ...utils.logging_config import get_system_logger
from .base import AIBackend

logger = get_system_logger("AI.DummyBackend")


class DummyBackend(AIBackend):
    """Simple dummy backend for testing and basic behavior."""

    def __init__(self, name: str = "dummy"):
        super().__init__(name)
        self.decision_count = 0
        
    async def initialize(self) -> None:
        """Initialize the dummy backend."""
        await super().initialize()
        logger.info("Dummy backend initialized")

    async def supports_state(self, state: AIState) -> bool:
        """Dummy backend supports all states."""
        return True

    async def process_agent(
        self,
        entity: Entity,
        ai_component: AIComponent,
        context: Dict[str, Any],
        component_manager: ComponentManager
    ) -> Dict[str, Any]:
        """Process an agent with simple rule-based logic."""
        
        self.decision_count += 1
        current_state = ai_component.state
        
        logger.info(
            f"Dummy backend processing agent",
            entity_id=str(entity.id),
            current_state=current_state.value if hasattr(current_state, 'value') else str(current_state),
            context_keys=list(context.keys())
        )
        
        # Simple state-based decisions
        if current_state == AIState.IDLE:
            # If we have goals, start thinking - handle malformed context gracefully
            goals = context.get('goals', {})
            if isinstance(goals, dict) and goals.get('current'):
                decision = {
                    'action': 'start_thinking_about_goals',
                    'new_state': AIState.THINKING,
                    'reasoning': 'Have goals to work on, starting to think',
                    'confidence': 0.8
                }
            else:
                # Stay idle or explore
                decision = {
                    'action': 'wait_and_observe',
                    'new_state': AIState.IDLE,
                    'reasoning': 'No current goals, waiting for something to happen',
                    'confidence': 0.6
                }
                
        elif current_state == AIState.THINKING:
            # Think for a bit then decide to act
            if ai_component.current_thought is None:
                decision = {
                    'action': 'analyze_situation',
                    'new_state': AIState.THINKING,
                    'reasoning': 'Starting to analyze current situation',
                    'confidence': 0.7
                }
            else:
                decision = {
                    'action': 'take_action_based_on_analysis',
                    'new_state': AIState.ACTING,
                    'reasoning': 'Finished thinking, time to act',
                    'confidence': 0.9
                }
                
        elif current_state == AIState.ACTING:
            # After acting, go back to thinking or idle
            decision = {
                'action': 'complete_current_action',
                'new_state': AIState.THINKING,
                'reasoning': 'Completed action, reflecting on results',
                'confidence': 0.8
            }
            
        elif current_state == AIState.COMMUNICATING:
            # Generate a response to messages
            message_comp = component_manager.get_component(entity.id, MessageComponent)
            logger.info(
                f"Processing COMMUNICATING state",
                has_component=message_comp is not None,
                has_messages=message_comp.has_messages() if message_comp else False,
                inbox_size=len(message_comp.inbox) if message_comp else 0,
                outbox_size=len(message_comp.outbox) if message_comp else 0
            )
            
            if message_comp and message_comp.has_messages():
                # Get the last message to respond to
                last_message = message_comp.inbox[-1] if message_comp.inbox else None
                if last_message:
                    logger.info(
                        f"Found message to respond to",
                        message_content=last_message.content[:100],
                        message_sender=last_message.sender,
                        message_metadata=last_message.metadata
                    )
                    
                    # Generate a simple response
                    response_content = f"I understand you said: '{last_message.content[:50]}...'. I'm currently a simple test agent. How can I help you?"
                    
                    # Add response to outbox with proper metadata
                    message_comp.send_message(
                        content=response_content,
                        metadata=last_message.metadata  # Preserve metadata including session_id
                    )
                    
                    logger.info(
                        f"Added response to outbox",
                        response_content=response_content[:100],
                        outbox_size=len(message_comp.outbox),
                        metadata=last_message.metadata
                    )
                    
                    # Clear the processed message from inbox
                    message_comp.clear_inbox()
                    
                    decision = {
                        'action': 'respond_to_message',
                        'new_state': AIState.IDLE,
                        'reasoning': 'Responded to message',
                        'confidence': 0.9,
                        'response': response_content
                    }
                else:
                    logger.warning("No last message found in inbox")
                    decision = {
                        'action': 'finish_communication',
                        'new_state': AIState.THINKING,
                        'reasoning': 'No messages to respond to',
                        'confidence': 0.8
                    }
            else:
                logger.warning(
                    f"No messages to process",
                    has_component=message_comp is not None,
                    has_messages=message_comp.has_messages() if message_comp else False
                )
                decision = {
                    'action': 'finish_communication',
                    'new_state': AIState.THINKING,
                    'reasoning': 'No message component or messages',
                    'confidence': 0.8
                }
            
        else:
            # Fallback to idle
            decision = {
                'action': 'reset_to_idle',
                'new_state': AIState.IDLE,
                'reasoning': 'Unknown state, resetting to idle',
                'confidence': 0.4
            }
        
        # Get identity for logging
        identity = component_manager.get_component(entity.id, IdentityComponent)
        agent_name = identity.name if identity else "Unknown"
        
        logger.debug(
            "Dummy backend decision made",
            agent_name=agent_name,
            decision_count=self.decision_count,
            current_state=current_state.value if hasattr(current_state, 'value') else str(current_state),
            new_state=decision['new_state'].value,
            action=decision['action']
        )
        
        return decision

    def get_required_tools(self) -> List[str]:
        """Dummy backend doesn't require any specific tools."""
        return []

    def get_priority(self) -> int:
        """Lowest priority - fallback backend."""
        return 1
