"""Entity management for the ECS architecture."""

from typing import Dict, Set, Optional, Iterator
from uuid import uuid4, UUID
import weakref


class Entity:
    """A unique identifier for game objects/agents in the ECS."""

    def __init__(self, entity_id: Optional[UUID] = None) -> None:
        self.id: UUID = entity_id or uuid4()
        self.active: bool = True

    def __eq__(self, other: object) -> bool:
        if isinstance(other, Entity):
            return self.id == other.id
        return False

    def __hash__(self) -> int:
        return hash(self.id)

    def __repr__(self) -> str:
        return f"Entity(id={self.id}, active={self.active})"


class EntityManager:
    """Manages all entities in the ECS world."""

    def __init__(self) -> None:
        self._entities: Dict[UUID, Entity] = {}
        self._component_masks: Dict[UUID, Set[type]] = {}

    def create_entity(self) -> Entity:
        """Create a new entity and register it."""
        entity = Entity()
        self._entities[entity.id] = entity
        self._component_masks[entity.id] = set()
        return entity

    def destroy_entity(self, entity: Entity) -> None:
        """Mark an entity for destruction."""
        if entity.id in self._entities:
            entity.active = False

    def cleanup_destroyed_entities(self) -> int:
        """Remove all inactive entities from the manager."""
        destroyed = [
            entity_id for entity_id, entity in self._entities.items()
            if not entity.active
        ]
        for entity_id in destroyed:
            del self._entities[entity_id]
            del self._component_masks[entity_id]

        return len(destroyed)

    def get_entity(self, entity_id: UUID) -> Optional[Entity]:
        """Get an entity by its ID."""
        return self._entities.get(entity_id)

    def get_entities_with_components(self, *component_types: type) -> Iterator[Entity]:
        """Get all entities that have all specified component types."""
        required_types = set(component_types)
        for entity_id, mask in self._component_masks.items():
            if required_types.issubset(mask):
                entity = self._entities.get(entity_id)
                if entity and entity.active:
                    yield entity

    def add_component_to_mask(self, entity: Entity, component_type: type) -> None:
        """Add a component type to an entity's mask."""
        if entity.id in self._component_masks:
            self._component_masks[entity.id].add(component_type)

    def remove_component_from_mask(self, entity: Entity, component_type: type) -> None:
        """Remove a component type from an entity's mask."""
        if entity.id in self._component_masks:
            self._component_masks[entity.id].discard(component_type)

    def get_all_entities(self) -> Iterator[Entity]:
        """Get all active entities."""
        for entity in self._entities.values():
            if entity.active:
                yield entity

    def entity_count(self) -> int:
        """Get the number of active entities."""
        return sum(1 for entity in self._entities.values() if entity.active)
