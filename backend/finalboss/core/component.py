"""Component system for ECS architecture."""

from typing import Dict, Type, TypeVar, Optional, Iterator, Any
from abc import ABC, abstractmethod
from uuid import UUID
from pydantic import BaseModel, ConfigDict


T = TypeVar('T', bound='Component')


class Component(BaseModel):
    """Base class for all components in the ECS."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    @classmethod
    def get_type_name(cls) -> str:
        """Get the component type name."""
        return cls.__name__


class ComponentManager:
    """Manages all components for entities in the ECS."""

    def __init__(self) -> None:
        # Maps component type to entity_id to component instance
        self._components: Dict[Type[Component], Dict[UUID, Component]] = {}

    def add_component(self, entity_id: UUID, component: Component) -> None:
        """Add a component to an entity."""
        component_type = type(component)

        if component_type not in self._components:
            self._components[component_type] = {}

        self._components[component_type][entity_id] = component

    def remove_component(self, entity_id: UUID, component_type: Type[T]) -> Optional[T]:
        """Remove a component from an entity and return it."""
        if component_type in self._components:
            component_store = self._components[component_type]
            return component_store.pop(entity_id, None)
        return None

    def get_component(self, entity_id: UUID, component_type: Type[T]) -> Optional[T]:
        """Get a specific component for an entity."""
        if component_type in self._components:
            return self._components[component_type].get(entity_id)
        return None

    def has_component(self, entity_id: UUID, component_type: Type[Component]) -> bool:
        """Check if an entity has a specific component type."""
        if component_type in self._components:
            return entity_id in self._components[component_type]
        return False

    def get_all_components_for_entity(self, entity_id: UUID) -> Dict[Type[Component], Component]:
        """Get all components for a specific entity."""
        result = {}
        for component_type, component_store in self._components.items():
            if entity_id in component_store:
                result[component_type] = component_store[entity_id]
        return result

    def get_entities_with_component(self, component_type: Type[Component]) -> Iterator[UUID]:
        """Get all entity IDs that have a specific component type."""
        if component_type in self._components:
            yield from self._components[component_type].keys()

    def remove_all_components_for_entity(self, entity_id: UUID) -> None:
        """Remove all components for an entity (used when entity is destroyed)."""
        for component_store in self._components.values():
            component_store.pop(entity_id, None)

    def get_component_count(self, component_type: Type[Component]) -> int:
        """Get the number of entities with a specific component type."""
        if component_type in self._components:
            return len(self._components[component_type])
        return 0

    def get_all_component_types(self) -> Iterator[Type[Component]]:
        """Get all registered component types."""
        yield from self._components.keys()
