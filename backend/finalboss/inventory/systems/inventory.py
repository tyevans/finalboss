"""System for managing agent inventories and item transfers."""

import structlog
from typing import Optional, TYPE_CHECKING
from ...core.system import System
from ...core.entity import EntityManager
from ...core.component import ComponentManager
from ..components.inventory import InventoryComponent, ItemComponent, ContainedComponent
from ...components.identity import IdentityComponent

if TYPE_CHECKING:
    from ...core.world import World

logger = structlog.get_logger()


class InventorySystem(System):
    """Processes inventory actions for agents.
    
    This system handles all inventory-related operations, including:
    - Periodic inventory status logging
    - Item transfers between entities
    - Inventory validation and cleanup
    """
    
    def __init__(self, priority: int = 30) -> None:
        super().__init__(priority)
        self.requires(InventoryComponent)

    async def process(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Process inventory-related logic for all entities with inventories.
        
        Args:
            entity_manager: Manager for entity lifecycle
            component_manager: Manager for component operations
            delta_time: Time elapsed since last processing cycle
        """
        entities = self.get_matching_entities(entity_manager)
        for entity in entities:
            inv = component_manager.get_component(entity.id, InventoryComponent)
            id_comp = component_manager.get_component(entity.id, IdentityComponent)
            if inv and id_comp:
                # Log inventory status for debugging and monitoring
                logger.debug(
                    "Inventory status",
                    agent=id_comp.name if hasattr(id_comp, "name") else str(entity.id),
                    item_count=inv.get_item_count(),
                    capacity=inv.max_capacity,
                    free_slots=inv.get_free_capacity(),
                    is_full=inv.is_full(),
                    is_empty=inv.is_empty()
                )

    async def transfer_item(
        self,
        from_entity_id,
        to_entity_id,
        item_entity_id,
        component_manager: ComponentManager
    ) -> bool:
        """Transfer an item from one entity's inventory to another's.
        
        Args:
            from_entity_id: Entity ID of the source inventory
            to_entity_id: Entity ID of the destination inventory  
            item_entity_id: Entity ID of the item to transfer
            component_manager: Component manager instance
            
        Returns:
            True if transfer was successful, False otherwise
        """
        from_inv = component_manager.get_component(from_entity_id, InventoryComponent)
        to_inv = component_manager.get_component(to_entity_id, InventoryComponent)
        
        if not from_inv or not to_inv:
            logger.warning(
                "Transfer failed - missing inventory component",
                from_entity=from_entity_id,
                to_entity=to_entity_id,
                has_from_inv=from_inv is not None,
                has_to_inv=to_inv is not None
            )
            return False
        
        if not from_inv.has_item(item_entity_id):
            logger.warning(
                "Transfer failed - item not in source inventory",
                item=item_entity_id,
                from_entity=from_entity_id
            )
            return False
        
        # Check if destination has capacity
        if to_inv.is_full():
            logger.warning(
                "Transfer failed - destination inventory is full",
                item=item_entity_id,
                to_entity=to_entity_id,
                capacity=to_inv.max_capacity
            )
            return False
        
        # Create a mock world object for the inventory operations
        # TODO: This should be refactored to use proper world access
        class MockWorld:
            def __init__(self, component_manager):
                self.component_manager = component_manager
                
            def get_component(self, entity_id, component_type):
                return self.component_manager.get_component(entity_id, component_type)
                
            def add_component(self, entity_id, component):
                return self.component_manager.add_component(entity_id, component)
                
            def remove_component(self, entity_id, component_type):
                return self.component_manager.remove_component(entity_id, component_type)
                
            def query_components(self, component_type):
                # This is a simplified version - real implementation would need entity manager
                return []
        
        mock_world = MockWorld(component_manager)
        
        # Remove from source inventory
        if from_inv.remove_item(item_entity_id, mock_world):
            # Add to destination inventory
            if to_inv.add_item(item_entity_id, mock_world):
                logger.info(
                    "Item transferred successfully",
                    item=item_entity_id,
                    from_entity=from_entity_id,
                    to_entity=to_entity_id
                )
                return True
            else:
                # Rollback - add back to source inventory
                from_inv.add_item(item_entity_id, mock_world)
                logger.warning(
                    "Transfer failed - could not add to destination inventory",
                    item=item_entity_id,
                    to_entity=to_entity_id
                )
        else:
            logger.warning(
                "Transfer failed - could not remove from source inventory",
                item=item_entity_id,
                from_entity=from_entity_id
            )
        
        return False

    async def validate_inventory_integrity(
        self,
        entity_id,
        component_manager: ComponentManager
    ) -> bool:
        """Validate that an inventory's contents are properly contained.
        
        Args:
            entity_id: Entity ID of the inventory to validate
            component_manager: Component manager instance
            
        Returns:
            True if inventory integrity is valid
        """
        inv = component_manager.get_component(entity_id, InventoryComponent)
        if not inv:
            return False
        
        # Check that all items in inventory have proper ContainedComponent
        for item_id in inv.item_entities:
            contained_comp = component_manager.get_component(item_id, ContainedComponent)
            if not contained_comp:
                logger.error(
                    "Inventory integrity violation - item missing ContainedComponent",
                    inventory_entity=entity_id,
                    item_entity=item_id
                )
                return False
            
            if not contained_comp.is_contained_by(entity_id):
                logger.error(
                    "Inventory integrity violation - item contained by wrong entity",
                    inventory_entity=entity_id,
                    item_entity=item_id,
                    actual_container=contained_comp.container_entity
                )
                return False
        
        return True

    async def cleanup_orphaned_contained_components(
        self,
        component_manager: ComponentManager,
        entity_manager: EntityManager
    ) -> int:
        """Clean up ContainedComponents that reference non-existent containers.
        
        Args:
            component_manager: Component manager instance
            entity_manager: Entity manager instance
            
        Returns:
            Number of orphaned components cleaned up
        """
        cleanup_count = 0
        
        # Find all entities with ContainedComponent
        for entity in entity_manager.get_all_entities():
            contained_comp = component_manager.get_component(entity.id, ContainedComponent)
            if contained_comp:
                # Check if container entity still exists
                container_entity = entity_manager.get_entity(contained_comp.container_entity)
                if not container_entity:
                    logger.info(
                        "Cleaning up orphaned ContainedComponent",
                        item_entity=entity.id,
                        missing_container=contained_comp.container_entity
                    )
                    component_manager.remove_component(entity.id, ContainedComponent)
                    cleanup_count += 1
                else:
                    # Check if container still has inventory with this item
                    container_inv = component_manager.get_component(contained_comp.container_entity, InventoryComponent)
                    if container_inv and not container_inv.has_item(entity.id):
                        logger.info(
                            "Cleaning up ContainedComponent for item not in container inventory",
                            item_entity=entity.id,
                            container_entity=contained_comp.container_entity
                        )
                        component_manager.remove_component(entity.id, ContainedComponent)
                        cleanup_count += 1
        
        if cleanup_count > 0:
            logger.info(f"Cleaned up {cleanup_count} orphaned ContainedComponents")
        
        return cleanup_count
