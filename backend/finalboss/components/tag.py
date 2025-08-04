"""Flexible tagging component for entity categorization.

This module provides the TagComponent for categorizing and annotating entities
with arbitrary tags and metadata. Tags are case-insensitive and stored in
lowercase for consistency.
"""

from typing import Set, Dict, Any
from ..core.component import Component


class TagComponent(Component):
    """Flexible tagging system for categorizing entities.
    
    This component provides a flexible way to categorize and annotate entities
    with arbitrary tags and metadata. Tags are case-insensitive and stored in
    lowercase for consistency.
    
    Attributes:
        tags (Set[str]): Set of lowercase tag strings for categorization
        metadata (Dict[str, Any]): Arbitrary key-value pairs for additional data
        
    Example:
        >>> tag_comp = TagComponent()
        >>> tag_comp.add_tag("AI-Assistant")
        >>> tag_comp.add_tag("Production")
        >>> tag_comp.has_tag("ai-assistant")  # True (case-insensitive)
        >>> tag_comp.set_metadata("version", "1.2.3")
        >>> tag_comp.get_metadata("version")  # "1.2.3"
    """

    tags: Set[str] = set()
    metadata: Dict[str, Any] = {}

    def add_tag(self, tag: str) -> None:
        """Add a tag to the entity.
        
        Tags are automatically converted to lowercase for consistency.
        
        Args:
            tag: Tag string to add
        """
        self.tags.add(tag.lower())

    def remove_tag(self, tag: str) -> None:
        """Remove a tag from the entity.
        
        Args:
            tag: Tag string to remove (case-insensitive)
        """
        self.tags.discard(tag.lower())

    def has_tag(self, tag: str) -> bool:
        """Check if entity has a specific tag.
        
        Args:
            tag: Tag string to check for (case-insensitive)
            
        Returns:
            bool: True if the entity has the tag, False otherwise
        """
        return tag.lower() in self.tags

    def has_any_tag(self, tags: Set[str]) -> bool:
        """Check if entity has any of the specified tags.
        
        Args:
            tags: Set of tag strings to check for (case-insensitive)
            
        Returns:
            bool: True if the entity has at least one of the tags, False otherwise
        """
        return bool(self.tags.intersection({tag.lower() for tag in tags}))

    def has_all_tags(self, tags: Set[str]) -> bool:
        """Check if entity has all of the specified tags.
        
        Args:
            tags: Set of tag strings to check for (case-insensitive)
            
        Returns:
            bool: True if the entity has all of the tags, False otherwise
        """
        return {tag.lower() for tag in tags}.issubset(self.tags)

    def set_metadata(self, key: str, value: Any) -> None:
        """Set a metadata key-value pair.
        
        Args:
            key: Metadata key
            value: Metadata value (can be any type)
        """
        self.metadata[key] = value

    def get_metadata(self, key: str, default: Any = None) -> Any:
        """Get a metadata value by key.
        
        Args:
            key: Metadata key to retrieve
            default: Default value to return if key is not found
            
        Returns:
            Any: The metadata value, or the default if key is not found
        """
        return self.metadata.get(key, default)
