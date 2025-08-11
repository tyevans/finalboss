"""Identity component for agent identification."""

from typing import Set, Optional
from uuid import UUID, uuid4
from pydantic import Field

from ..core.component import Component


class IdentityComponent(Component):
    """Component that defines an agent's identity and capabilities."""
    
    # Core identity
    name: str
    agent_type: str = "generic"
    description: str = ""
    
    # Unique identifiers
    agent_id: UUID = Field(default_factory=uuid4)
    
    # Capabilities and tags
    capabilities: Set[str] = Field(default_factory=set)
    tags: Set[str] = Field(default_factory=set)
    
    # Metadata
    version: str = "1.0.0"
    created_by: Optional[str] = None
    organization_id: Optional[UUID] = None
    
    def add_capability(self, capability: str) -> None:
        """Add a capability to the agent."""
        self.capabilities.add(capability)
    
    def remove_capability(self, capability: str) -> None:
        """Remove a capability from the agent."""
        self.capabilities.discard(capability)
    
    def has_capability(self, capability: str) -> bool:
        """Check if the agent has a specific capability."""
        return capability in self.capabilities
    
    def add_tag(self, tag: str) -> None:
        """Add a tag to the agent."""
        self.tags.add(tag)
    
    def remove_tag(self, tag: str) -> None:
        """Remove a tag from the agent."""
        self.tags.discard(tag)
    
    def has_tag(self, tag: str) -> bool:
        """Check if the agent has a specific tag."""
        return tag in self.tags
    
    def __str__(self) -> str:
        """String representation of the identity."""
        return f"{self.name} ({self.agent_type})"