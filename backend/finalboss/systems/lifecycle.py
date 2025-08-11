"""Lifecycle management system for entity creation, destruction, and state management."""

import asyncio
import structlog
from typing import Dict, Any, List, Set
from uuid import UUID
from ..core.system import System
from ..core.entity import EntityManager
from ..core.component import ComponentManager
from ..ai.components.cognitive import AIComponent, MemoryComponent
from ..components.identity import IdentityComponent
from ..components.message import MessageComponent

logger = structlog.get_logger()


class LifecycleSystem(System):
    """Manages entity lifecycle events and cleanup."""

    def __init__(self, priority: int = 10) -> None:
        super().__init__(priority)
        # This system processes all entities regardless of components
        self._pending_spawns: List[Dict[str, Any]] = []
        self._pending_destructions: Set[UUID] = set()

    async def process(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Process lifecycle events for all entities."""
        # Process pending spawns
        await self._process_spawns(entity_manager, component_manager)

        # Process pending destructions
        await self._process_destructions(entity_manager, component_manager)

        # Perform regular maintenance
        await self._perform_maintenance(entity_manager, component_manager)

    async def _process_spawns(self, entity_manager, component_manager):
        """Process pending entity spawns."""
        for spawn_data in self._pending_spawns:
            entity = entity_manager.create_entity()

            # Add specified components
            for component in spawn_data.get('components', []):
                component_manager.add_component(entity.id, component)
                entity_manager.add_component_to_mask(entity, type(component))

            logger.info(
                "Entity spawned",
                entity_id=entity.id,
                component_count=len(spawn_data.get('components', []))
            )

        self._pending_spawns.clear()

    async def _process_destructions(self, entity_manager, component_manager):
        """Process pending entity destructions."""
        for entity_id in self._pending_destructions:
            entity = entity_manager.get_entity(entity_id)
            if entity:
                # Cleanup components first
                component_manager.remove_all_components_for_entity(entity_id)

                # Mark entity for destruction
                entity_manager.destroy_entity(entity)

                logger.info("Entity destroyed", entity_id=entity_id)

        self._pending_destructions.clear()

    async def _perform_maintenance(self, entity_manager, component_manager):
        """Perform regular maintenance tasks."""
        # Clean up destroyed entities
        entity_manager.cleanup_destroyed_entities()

        # Memory cleanup for agents
        entities = entity_manager.get_entities_with_components(MemoryComponent)
        for entity in entities:
            memory_comp = component_manager.get_component(entity.id, MemoryComponent)
            if memory_comp:
                await self._cleanup_memory(memory_comp)

    async def _cleanup_memory(self, memory_comp):
        """Clean up old memories based on decay rate."""
        # Simple memory decay - remove oldest memories if over capacity
        if len(memory_comp.short_term_memory) > memory_comp.short_term_capacity:
            excess = len(memory_comp.short_term_memory) - memory_comp.short_term_capacity
            memory_comp.short_term_memory = memory_comp.short_term_memory[excess:]

        if len(memory_comp.long_term_memory) > memory_comp.long_term_capacity:
            excess = len(memory_comp.long_term_memory) - memory_comp.long_term_capacity
            memory_comp.long_term_memory = memory_comp.long_term_memory[excess:]

    def schedule_spawn(self, components: List[Any]) -> None:
        """Schedule an entity to be spawned with the given components."""
        self._pending_spawns.append({'components': components})

    def schedule_destruction(self, entity_id: UUID) -> None:
        """Schedule an entity for destruction."""
        self._pending_destructions.add(entity_id)
