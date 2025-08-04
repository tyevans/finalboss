"""Abstract base class for AI backends."""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from ...components.ai import AIComponent, AIState
from ...components.identity import IdentityComponent
from ...core.entity import Entity
from ...core.component import ComponentManager


class AIBackend(ABC):
    """
    Abstract base class for AI decision-making backends.

    Backends are responsible for processing agent states and making decisions
    based on the agent's context (goals, memory, environment, etc.).
    """

    def __init__(self, name: str = "base"):
        self.name = name
        self.initialized = False
        self.cleaned_up = False

    @abstractmethod
    async def process_agent(
        self,
        entity: Entity,
        ai_component: AIComponent,
        identity: IdentityComponent,
        context: Dict[str, Any],
        component_manager: ComponentManager
    ) -> Dict[str, Any]:
        """
        Process an agent and return a decision.

        Args:
            entity: The entity being processed
            ai_component: The AI component containing current state and parameters
            identity: The identity component with agent info
            context: Dictionary containing agent context (goals, memory, position, etc.)
            component_manager: Component manager for accessing other components

        Returns:
            Dictionary containing:
            - action: The action to take (str)
            - new_state: The new AI state to transition to (AIState)
            - reasoning: Explanation of the decision (str, optional)
            - confidence: Confidence level (0.0 to 1.0, optional)
            - message: Message to send if communicating (str, optional)
            - tool_calls: List of tool calls to execute (list, optional)
        """
        pass

    @abstractmethod
    async def supports_state(self, state: AIState) -> bool:
        """
        Check if this backend supports processing the given state.

        Args:
            state: The AI state to check

        Returns:
            bool: True if this backend can process the state
        """
        pass

    async def initialize(self) -> None:
        """Initialize the backend. Called once when the backend is registered."""
        self.initialized = True

    async def cleanup(self) -> None:
        """Cleanup the backend. Called when shutting down."""
        self.initialized = False
        self.cleaned_up = True

    def get_required_tools(self) -> List[str]:
        """
        Get list of tool names this backend requires.
        
        Returns:
            List of required tool names
        """
        return []

    def get_priority(self) -> int:
        """
        Get the priority of this backend. Higher priority backends are tried first.
        
        Returns:
            Priority value (default: 0)
        """
        return 0
