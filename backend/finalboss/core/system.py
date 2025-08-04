"""System architecture for ECS logic processing."""

from typing import List, Type, Set, Optional, Dict, Any
from abc import ABC, abstractmethod
import asyncio
from uuid import UUID

from .entity import Entity, EntityManager
from .component import Component, ComponentManager


class System(ABC):
    """Base class for all systems in the ECS."""

    def __init__(self, priority: int = 0) -> None:
        self.priority = priority
        self.enabled = True
        self._required_components: Set[Type[Component]] = set()

    @property
    def required_components(self) -> Set[Type[Component]]:
        """Components required by this system."""
        return self._required_components

    def requires(self, *component_types: Type[Component]) -> 'System':
        """Specify which components this system requires."""
        self._required_components.update(component_types)
        return self

    @abstractmethod
    async def process(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Process entities that match this system's requirements."""
        pass

    def get_matching_entities(
        self,
        entity_manager: EntityManager
    ) -> List[Entity]:
        """Get all entities that have the required components."""
        if not self._required_components:
            return list(entity_manager.get_all_entities())

        return list(entity_manager.get_entities_with_components(
            *self._required_components
        ))

    async def initialize(self) -> None:
        """Called when the system is added to the world."""
        pass

    async def cleanup(self) -> None:
        """Called when the system is removed from the world."""
        pass


class SystemManager:
    """Manages all systems in the ECS world."""

    def __init__(self) -> None:
        self._systems: List[System] = []
        self._system_lookup: Dict[Type[System], System] = {}

    def add_system(self, system: System) -> None:
        """Add a system to the manager."""
        self._systems.append(system)
        self._system_lookup[type(system)] = system
        # Sort by priority (higher priority runs first)
        self._systems.sort(key=lambda s: s.priority, reverse=True)

    def remove_system(self, system_type: Type[System]) -> Optional[System]:
        """Remove a system from the manager."""
        system = self._system_lookup.pop(system_type, None)
        if system and system in self._systems:
            self._systems.remove(system)
        return system

    def get_system(self, system_type: Type[System]) -> Optional[System]:
        """Get a system by its type."""
        return self._system_lookup.get(system_type)

    def has_system(self, system_type: Type[System]) -> bool:
        """Check if a system type is registered."""
        return system_type in self._system_lookup

    async def process_all_systems(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Process all enabled systems in priority order."""
        tasks = []
        for system in self._systems:
            if system.enabled:
                task = asyncio.create_task(
                    system.process(entity_manager, component_manager, delta_time)
                )
                tasks.append(task)

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def initialize_all_systems(self) -> None:
        """Initialize all systems."""
        for system in self._systems:
            await system.initialize()

    async def cleanup_all_systems(self) -> None:
        """Cleanup all systems."""
        for system in self._systems:
            await system.cleanup()

    def get_all_systems(self) -> List[System]:
        """Get all registered systems."""
        return self._systems.copy()

    def enable_system(self, system_type: Type[System]) -> None:
        """Enable a system."""
        system = self.get_system(system_type)
        if system:
            system.enabled = True

    def disable_system(self, system_type: Type[System]) -> None:
        """Disable a system."""
        system = self.get_system(system_type)
        if system:
            system.enabled = False
