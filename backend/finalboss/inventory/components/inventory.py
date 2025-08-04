"""Basic inventory and item components for agent possessions."""

import time
from typing import List, Dict, Any, Optional, Type, TYPE_CHECKING
from uuid import UUID
from dataclasses import dataclass, field
from ...core.component import Component

if TYPE_CHECKING:
    from ...core.world import World


@dataclass
class ItemComponent(Component):
    """Marks an entity as an item that can be held in inventories.
    
    This component defines the basic properties of an item that can be stored,
    transferred, and managed within agent inventories.
    
    Attributes:
        name: Human-readable name of the item
        description: Optional detailed description of the item
        stackable: Whether multiple instances can be stacked together
        stack_size: Maximum number of items that can be stacked (if stackable)
    """
    name: str
    description: Optional[str] = None
    stackable: bool = False
    stack_size: int = 1

    def can_stack_with(self, other: "ItemComponent") -> bool:
        """Check if this item can stack with another item.
        
        Args:
            other: Another ItemComponent to check stacking compatibility
            
        Returns:
            True if items can be stacked together
        """
        return (
            self.stackable and 
            other.stackable and 
            self.name == other.name and
            self.description == other.description
        )


@dataclass  
class ContainedComponent(Component):
    """Indicates that an entity is currently contained within another entity's inventory.
    
    This component tracks the containment relationship and provides methods
    for querying containment status.
    
    Attributes:
        container_entity: UUID of the entity that contains this item
        contained_at: Timestamp when the item was placed in the container
    """
    container_entity: UUID
    contained_at: Optional[float] = None
    
    def __post_init__(self):
        """Set contained_at timestamp if not provided."""
        if self.contained_at is None:
            self.contained_at = time.time()
    
    def is_contained_by(self, entity_id: UUID) -> bool:
        """Check if this entity is contained by the specified entity.
        
        Args:
            entity_id: The entity ID to check against
            
        Returns:
            True if this entity is contained by the specified entity
        """
        return self.container_entity == entity_id

    def get_containment_duration(self) -> float:
        """Get how long this item has been contained.
        
        Returns:
            Duration in seconds since the item was contained
        """
        if self.contained_at is None:
            return 0.0
        return time.time() - self.contained_at


@dataclass
class InventoryComponent(Component):
    """Represents an entity's inventory of other entities.
    
    This component manages a collection of items owned by an entity,
    providing methods for adding, removing, and querying inventory contents.
    
    Attributes:
        item_entities: List of entity UUIDs representing owned items
        max_capacity: Maximum number of items this inventory can hold
    """
    item_entities: Optional[List[UUID]] = None
    max_capacity: int = 10

    def __post_init__(self):
        """Initialize item_entities list if not provided."""
        if self.item_entities is None:
            self.item_entities = []

    def add_item(self, entity_id: UUID, world: "World") -> bool:
        """Add an entity to this inventory.
        
        Args:
            entity_id: The ID of the entity to add
            world: The world instance to access components
            
        Returns:
            True if item was added successfully, False otherwise
        """
        # Check capacity
        if len(self.item_entities) >= self.max_capacity:
            return False
        
        # Check if item is already contained somewhere
        contained_comp = world.get_component(entity_id, ContainedComponent)
        if contained_comp is not None:
            return False
        
        # Add to inventory
        self.item_entities.append(entity_id)
        
        # Add ContainedComponent to the item
        container_entity = None
        for ent, inv_comp in world.query_components(InventoryComponent):
            if inv_comp is self:
                container_entity = ent.id
                break
        
        if container_entity:
            world.add_component(entity_id, ContainedComponent(container_entity=container_entity))
        
        return True

    def remove_item(self, entity_id: UUID, world: "World") -> bool:
        """Remove an entity from this inventory.
        
        Args:
            entity_id: The ID of the entity to remove
            world: The world instance to access components
            
        Returns:
            True if item was removed successfully, False otherwise
        """
        if entity_id not in self.item_entities:
            return False
        
        # Remove from inventory list
        self.item_entities.remove(entity_id)
        
        # Remove ContainedComponent from the item
        world.remove_component(entity_id, ContainedComponent)
        
        return True

    def has_item(self, entity_id: UUID) -> bool:
        """Check if this inventory contains the specified entity.
        
        Args:
            entity_id: The entity ID to check for
            
        Returns:
            True if the inventory contains the item
        """
        return entity_id in self.item_entities

    def find_items_with_component(self, component_type: Type[Component], world: "World") -> List[UUID]:
        """Find all items in inventory that have the specified component type.
        
        Args:
            component_type: The component type to search for
            world: The world instance to access components
            
        Returns:
            List of entity IDs that have the specified component
        """
        matching_items = []
        for entity_id in self.item_entities:
            if world.get_component(entity_id, component_type) is not None:
                matching_items.append(entity_id)
        return matching_items

    def get_item_count(self) -> int:
        """Get the current number of items in this inventory.
        
        Returns:
            Number of items currently in the inventory
        """
        return len(self.item_entities)

    def get_free_capacity(self) -> int:
        """Get the number of additional items this inventory can hold.
        
        Returns:
            Number of free inventory slots
        """
        return max(0, self.max_capacity - len(self.item_entities))

    def is_full(self) -> bool:
        """Check if the inventory is at maximum capacity.
        
        Returns:
            True if inventory is full
        """
        return len(self.item_entities) >= self.max_capacity

    def is_empty(self) -> bool:
        """Check if the inventory is empty.
        
        Returns:
            True if inventory contains no items
        """
        return len(self.item_entities) == 0

    def get_items_by_name(self, name: str, world: "World") -> List[UUID]:
        """Find all items in inventory with the specified name.
        
        Args:
            name: The item name to search for
            world: The world instance to access components
            
        Returns:
            List of entity IDs with matching item names
        """
        matching_items = []
        for entity_id in self.item_entities:
            item_comp = world.get_component(entity_id, ItemComponent)
            if item_comp and item_comp.name == name:
                matching_items.append(entity_id)
        return matching_items
