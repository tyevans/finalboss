"""Core identity component for agent identification.

This module provides the IdentityComponent for managing agent identity, capabilities, and social standing
within the multi-agent system. It includes both intrinsic properties (personality, skills)
and extrinsic social metrics (reputation, connections).

.. note::
   Trust values between specific agents should be stored in dedicated relationship
   components, not in this identity component.
"""

from typing import Set, Dict, Any
from ..core.component import Component


class IdentityComponent(Component):
    """Core identity information for agents.
    
    This component defines the fundamental characteristics, capabilities, and social standing
    of an agent within the multi-agent system. It serves as the primary identity record
    containing both intrinsic properties and extrinsic social metrics.
    
    Attributes:
        name (str): Human-readable identifier for the agent
        agent_type (str): Classification of agent (e.g., "ai_assistant", "human", "service")
        description (str): Narrative description of the agent's purpose and role
        personality_traits (Dict[str, float]): Trait names mapped to values (-1.0 to 1.0)
        behavioral_parameters (Dict[str, Any]): Configuration for behavioral systems
        capabilities (Set[str]): High-level abilities the agent possesses
        skills (Dict[str, float]): Specific skills mapped to proficiency levels (0.0-1.0)
        reputation (float): Public/community-wide reputation score (unbounded)
        trust_level (float): Inherent trustworthiness rating (0.0-1.0)
        social_connections (Set[str]): Set of known agent IDs for network topology
        
    Note:
        The ``reputation`` and ``trust_level`` fields are NOT agent-to-agent trust values.
        Bidirectional trust relationships should be stored in separate relationship components.
        
        - ``reputation``: Global reputation aggregated from all interactions
        - ``trust_level``: Intrinsic trustworthiness independent of interactions
        - ``social_connections``: Basic network topology without relationship quality data
    
    Example:
        >>> identity = IdentityComponent()
        >>> identity.name = "Assistant-Alpha"
        >>> identity.agent_type = "ai_assistant"
        >>> identity.add_capability("natural_language")
        >>> identity.set_skill("python", 0.85)
        >>> identity.update_reputation(5.0)
    """

    # Core identity attributes
    name: str = ""  # Human-readable identifier for the agent
    agent_type: str = "generic"  # Classification of agent (e.g., "ai_assistant", "human", "service")
    description: str = ""  # Narrative description of the agent's purpose and role

    # Personality and behavioral modeling
    personality_traits: Dict[str, float] = {}  # Trait names -> values (-1.0 to 1.0, e.g., "aggression": 0.2)
    behavioral_parameters: Dict[str, Any] = {}  # Configuration for behavioral systems (risk_tolerance, response_style, etc.)

    # Functional capabilities and competencies
    capabilities: Set[str] = set()  # High-level abilities ("natural_language", "data_analysis", "code_generation")
    skills: Dict[str, float] = {}  # Specific skills -> proficiency levels (0.0-1.0, e.g., "python": 0.85)

    # Social standing and intrinsic trustworthiness
    # NOTE: These are NOT agent-to-agent trust values, which should be bidirectional 
    # and stored in relationship/social components between specific agent pairs
    reputation: float = 0.0  # Public/community-wide reputation score (-∞ to +∞)
                            # Aggregated from all past interactions and community feedback
                            # Similar to karma systems, credit scores, or public ratings
                            # Used by unknown agents to assess this agent's general standing
    
    trust_level: float = 0.5  # Inherent trustworthiness/reliability rating (0.0-1.0)
                             # Base characteristic independent of interactions or reputation
                             # Could represent security clearance, design reliability, or policy adherence
                             # Influences how much this agent trusts others by default
                             # 0.5 = neutral starting point, 0.0 = inherently untrustworthy, 1.0 = maximally reliable
    
    social_connections: Set[str] = set()  # Set of known agent IDs for basic social graph topology
                                         # Does NOT store relationship quality, trust levels, or interaction history
                                         # Just tracks "who knows who" for network analysis and routing

    def add_capability(self, capability: str) -> None:
        """Add a capability to the agent.
        
        Args:
            capability: The capability name to add (e.g., "natural_language", "data_analysis")
        """
        self.capabilities.add(capability)

    def remove_capability(self, capability: str) -> None:
        """Remove a capability from the agent.
        
        Args:
            capability: The capability name to remove
        """
        self.capabilities.discard(capability)

    def has_capability(self, capability: str) -> bool:
        """Check if agent has a specific capability.
        
        Args:
            capability: The capability name to check for
            
        Returns:
            bool: True if the agent has the capability, False otherwise
        """
        return capability in self.capabilities

    def set_skill(self, skill: str, proficiency: float) -> None:
        """Set skill proficiency level.
        
        Args:
            skill: The skill name (e.g., "python", "communication")
            proficiency: Proficiency level from 0.0 (novice) to 1.0 (expert)
                        Values outside this range are clamped to bounds
        """
        self.skills[skill] = max(0.0, min(1.0, proficiency))

    def get_skill(self, skill: str) -> float:
        """Get skill proficiency level.
        
        Args:
            skill: The skill name to query
            
        Returns:
            float: Proficiency level (0.0-1.0), or 0.0 if skill is unknown
        """
        return self.skills.get(skill, 0.0)

    def update_reputation(self, delta: float) -> None:
        """Update agent reputation.
        
        Args:
            delta: Change in reputation score. Can be positive (reputation improvement)
                  or negative (reputation damage). No bounds enforcement - reputation
                  can theoretically go to positive or negative infinity.
        """
        self.reputation += delta

    def add_social_connection(self, connection: str) -> None:
        """Add a social connection.
        
        This only tracks basic connectivity in the social graph - "who knows who".
        Does NOT store relationship quality, trust levels, or interaction history.
        For detailed relationship data, use dedicated relationship components.
        
        Args:
            connection: Agent ID to add to the social network topology
        """
        self.social_connections.add(connection)
