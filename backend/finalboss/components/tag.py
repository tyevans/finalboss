"""Tag component for entity tagging and grouping."""

from typing import Set
from pydantic import Field

from ..core.component import Component


class TagComponent(Component):
    """Component for tagging entities with labels for grouping and filtering."""
    
    tags: Set[str] = Field(default_factory=set)
    
    def add_tag(self, tag: str) -> None:
        """Add a tag to the entity."""
        self.tags.add(tag)
    
    def remove_tag(self, tag: str) -> None:
        """Remove a tag from the entity."""
        self.tags.discard(tag)
    
    def has_tag(self, tag: str) -> bool:
        """Check if the entity has a specific tag."""
        return tag in self.tags
    
    def has_any_tag(self, tags: Set[str]) -> bool:
        """Check if the entity has any of the specified tags."""
        return bool(self.tags.intersection(tags))
    
    def has_all_tags(self, tags: Set[str]) -> bool:
        """Check if the entity has all of the specified tags."""
        return tags.issubset(self.tags)
    
    def clear_tags(self) -> None:
        """Remove all tags from the entity."""
        self.tags.clear()
    
    def __len__(self) -> int:
        """Return the number of tags."""
        return len(self.tags)
    
    def __contains__(self, tag: str) -> bool:
        """Check if a tag is present."""
        return tag in self.tags