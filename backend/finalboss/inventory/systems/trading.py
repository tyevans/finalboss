"""System for managing secure trading between entities."""

import structlog
import time
from typing import List, Dict, Optional, UUID, TYPE_CHECKING
from uuid import uuid4
from ...core.system import System
from ...core.entity import EntityManager
from ...core.component import ComponentManager
from ..components.inventory import InventoryComponent, ItemComponent, ContainedComponent
from ..components.trading import (
    TradeOfferComponent, 
    TradeParticipantComponent, 
    TradeAuditComponent,
    TradeStatus
)

if TYPE_CHECKING:
    from ...core.world import World

logger = structlog.get_logger()


class TradingSystem(System):
    """System for processing secure trades between entities.
    
    This system handles the complete lifecycle of trades, including:
    - Creating and validating trade offers
    - Processing acceptances and acknowledgments
    - Auto-executing completed trades
    - Handling trade expirations and cancellations
    - Maintaining audit logs
    """
    
    def __init__(self, priority: int = 25) -> None:
        super().__init__(priority)
        self.requires(TradeOfferComponent)

    async def process(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Process all active trades, checking for expirations and auto-executing accepted trades.
        
        Args:
            entity_manager: Manager for entity lifecycle
            component_manager: Manager for component operations
            delta_time: Time elapsed since last processing cycle
        """
        entities = self.get_matching_entities(entity_manager)
        
        for entity in entities:
            trade_offer = component_manager.get_component(entity.id, TradeOfferComponent)
            if not trade_offer:
                continue
            
            # Check for expired trades
            if trade_offer.is_expired() and trade_offer.status == TradeStatus.PENDING:
                await self._expire_trade(entity.id, trade_offer, component_manager)
                continue
            
            # Auto-execute fully accepted trades
            if (trade_offer.status == TradeStatus.PENDING and 
                trade_offer.is_fully_accepted() and
                self._validate_all_acknowledgments(trade_offer)):
                
                trade_offer.status = TradeStatus.ACCEPTED
                success = await self._execute_trade_internal(entity.id, trade_offer, component_manager)
                
                if success:
                    trade_offer.status = TradeStatus.COMPLETED
                    logger.info("Trade completed successfully", trade_id=str(trade_offer.trade_id))
                    
                    # Clean up participant components
                    await self._cleanup_trade_participants(trade_offer, component_manager)
                else:
                    trade_offer.status = TradeStatus.FAILED
                    logger.error("Trade execution failed", trade_id=str(trade_offer.trade_id))

    async def create_trade_offer(
        self,
        initiator_id: UUID,
        participants: List[UUID],
        offers: Dict[UUID, List[UUID]],
        world: "World",
        expires_in_seconds: Optional[float] = None
    ) -> UUID:
        """Create a new trade offer.
        
        Args:
            initiator_id: Entity creating the trade
            participants: All entities participating in the trade
            offers: Items each participant is offering {participant_id: [item_ids]}
            world: World instance
            expires_in_seconds: Optional expiration time in seconds
            
        Returns:
            UUID of the created trade offer
            
        Raises:
            ValueError: If validation fails for participants or items
        """
        trade_id = uuid4()
        
        # Validate participants
        if initiator_id not in participants:
            participants.append(initiator_id)
        
        # Validate that all offered items exist and are owned by the offering participants
        for participant_id, item_ids in offers.items():
            if participant_id not in participants:
                raise ValueError(f"Participant {participant_id} not in participant list")
            
            participant_inventory = world.get_component(participant_id, InventoryComponent)
            if not participant_inventory:
                raise ValueError(f"Participant {participant_id} has no inventory")
            
            for item_id in item_ids:
                if not participant_inventory.has_item(item_id):
                    raise ValueError(f"Participant {participant_id} does not own item {item_id}")
                
                # Verify item exists and has ItemComponent
                item_comp = world.get_component(item_id, ItemComponent)
                if not item_comp:
                    raise ValueError(f"Item {item_id} is not a valid item")
        
        # Calculate expiration time
        expires_at = None
        if expires_in_seconds is not None:
            expires_at = time.time() + expires_in_seconds
        
        # Create trade offer entity
        trade_entity = world.create_entity()
        trade_offer = TradeOfferComponent(
            trade_id=trade_id,
            initiator_entity=initiator_id,
            participants=participants,
            offers=offers,
            expires_at=expires_at
        )
        world.add_component(trade_entity.id, trade_offer)
        
        # Add participant components to all participants
        for participant_id in participants:
            participant_comp = TradeParticipantComponent(trade_id=trade_id)
            world.add_component(participant_id, participant_comp)
        
        # Create audit log entry
        audit_entity = world.create_entity()
        audit_log = TradeAuditComponent(
            trade_id=trade_id,
            event_type="created",
            participant_id=initiator_id,
            details={
                "participants": [str(p) for p in participants],
                "total_items": sum(len(items) for items in offers.values()),
                "expires_at": expires_at
            }
        )
        world.add_component(audit_entity.id, audit_log)
        
        logger.info(
            "Trade offer created",
            trade_id=str(trade_id),
            initiator=str(initiator_id),
            participants=[str(p) for p in participants],
            total_items=sum(len(items) for items in offers.values()),
            expires_in=expires_in_seconds
        )
        
        return trade_id

    async def accept_trade(
        self,
        trade_id: UUID,
        participant_id: UUID,
        acknowledge_loss: bool,
        world: "World"
    ) -> bool:
        """Accept a trade offer.
        
        Args:
            trade_id: ID of the trade to accept
            participant_id: Entity accepting the trade
            acknowledge_loss: Whether participant acknowledges giving something for nothing
            world: World instance
            
        Returns:
            True if acceptance was successful
        """
        # Find trade offer
        trade_offer_entity, trade_offer = self._find_trade_offer(trade_id, world)
        if not trade_offer:
            logger.warning("Trade not found", trade_id=str(trade_id))
            return False
        
        # Validate participant
        if participant_id not in trade_offer.participants:
            logger.warning(
                "Accept failed - not a participant",
                trade_id=str(trade_id),
                participant=str(participant_id)
            )
            return False
        
        # Check if trade is still acceptable
        if trade_offer.status != TradeStatus.PENDING:
            logger.warning(
                "Accept failed - trade not pending",
                trade_id=str(trade_id),
                status=trade_offer.status.value
            )
            return False
        
        if trade_offer.is_expired():
            logger.warning("Accept failed - trade expired", trade_id=str(trade_id))
            return False
        
        # Check acknowledgment requirement
        if trade_offer.requires_acknowledgment(participant_id) and not acknowledge_loss:
            logger.warning(
                "Accept failed - acknowledgment required but not provided",
                trade_id=str(trade_id),
                participant=str(participant_id)
            )
            return False
        
        # Update acceptance and acknowledgment
        trade_offer.acceptances[participant_id] = True
        if acknowledge_loss:
            trade_offer.acknowledgments[participant_id] = True
        
        # Update participant component
        participant_comp = world.get_component(participant_id, TradeParticipantComponent)
        if participant_comp and participant_comp.trade_id == trade_id:
            participant_comp.has_accepted = True
            participant_comp.has_acknowledged_loss = acknowledge_loss
        
        # Create audit log entry
        audit_entity = world.create_entity()
        audit_log = TradeAuditComponent(
            trade_id=trade_id,
            event_type="accepted",
            participant_id=participant_id,
            details={
                "acknowledged_loss": acknowledge_loss,
                "requires_acknowledgment": trade_offer.requires_acknowledgment(participant_id),
                "all_accepted": trade_offer.is_fully_accepted()
            }
        )
        world.add_component(audit_entity.id, audit_log)
        
        logger.info(
            "Trade accepted by participant",
            trade_id=str(trade_id),
            participant=str(participant_id),
            acknowledged_loss=acknowledge_loss,
            all_accepted=trade_offer.is_fully_accepted()
        )
        
        return True

    async def cancel_trade(
        self,
        trade_id: UUID,
        cancelling_entity: UUID,
        world: "World"
    ) -> bool:
        """Cancel a trade offer.
        
        Args:
            trade_id: ID of the trade to cancel
            cancelling_entity: Entity requesting cancellation
            world: World instance
            
        Returns:
            True if cancellation was successful
        """
        # Find trade offer
        trade_offer_entity, trade_offer = self._find_trade_offer(trade_id, world)
        if not trade_offer:
            logger.warning("Trade not found for cancellation", trade_id=str(trade_id))
            return False
        
        # Only participants or system can cancel
        if cancelling_entity not in trade_offer.participants:
            logger.warning(
                "Cancel failed - not a participant",
                trade_id=str(trade_id),
                cancelling_entity=str(cancelling_entity)
            )
            return False
        
        # Cannot cancel completed trades
        if trade_offer.status in [TradeStatus.COMPLETED, TradeStatus.CANCELLED]:
            logger.warning(
                "Cancel failed - trade already finalized",
                trade_id=str(trade_id),
                status=trade_offer.status.value
            )
            return False
        
        # Update status
        trade_offer.status = TradeStatus.CANCELLED
        
        # Remove participant components
        await self._cleanup_trade_participants(trade_offer, world)
        
        # Create audit log entry
        audit_entity = world.create_entity()
        audit_log = TradeAuditComponent(
            trade_id=trade_id,
            event_type="cancelled",
            participant_id=cancelling_entity,
            details={"reason": "user_requested"}
        )
        world.add_component(audit_entity.id, audit_log)
        
        logger.info(
            "Trade cancelled",
            trade_id=str(trade_id),
            cancelled_by=str(cancelling_entity)
        )
        
        return True

    def _find_trade_offer(self, trade_id: UUID, world: "World") -> tuple[Optional[UUID], Optional[TradeOfferComponent]]:
        """Find a trade offer by ID.
        
        Args:
            trade_id: The trade ID to search for
            world: World instance
            
        Returns:
            Tuple of (entity_id, trade_offer_component) or (None, None) if not found
        """
        for entity, trade_offer in world.query_components(TradeOfferComponent):
            if trade_offer.trade_id == trade_id:
                return entity.id, trade_offer
        return None, None

    def _validate_all_acknowledgments(self, trade_offer: TradeOfferComponent) -> bool:
        """Validate that all required acknowledgments are present.
        
        Args:
            trade_offer: The trade offer to validate
            
        Returns:
            True if all required acknowledgments are present
        """
        for participant_id in trade_offer.participants:
            if trade_offer.requires_acknowledgment(participant_id):
                if not trade_offer.acknowledgments.get(participant_id, False):
                    return False
        return True

    async def _execute_trade_internal(
        self,
        trade_entity_id: UUID,
        trade_offer: TradeOfferComponent,
        component_manager: ComponentManager
    ) -> bool:
        """Execute a fully accepted trade.
        
        Args:
            trade_entity_id: Entity ID of the trade offer
            trade_offer: The trade offer component
            component_manager: Component manager instance
            
        Returns:
            True if trade execution was successful
        """
        try:
            # Create mock world for inventory operations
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
                    return []
            
            mock_world = MockWorld(component_manager)
            
            # Collect all item transfers to perform
            transfers = []
            for offering_participant, offered_items in trade_offer.offers.items():
                for receiving_participant in trade_offer.participants:
                    if offering_participant != receiving_participant:
                        for item_id in offered_items:
                            transfers.append((offering_participant, receiving_participant, item_id))
            
            # Validate all transfers can be completed before executing any
            for from_participant, to_participant, item_id in transfers:
                from_inv = component_manager.get_component(from_participant, InventoryComponent)
                to_inv = component_manager.get_component(to_participant, InventoryComponent)
                
                if not from_inv or not to_inv:
                    logger.error(f"Missing inventory for transfer validation: {from_participant} -> {to_participant}")
                    return False
                
                if not from_inv.has_item(item_id):
                    logger.error(f"Item {item_id} not in source inventory {from_participant}")
                    return False
                
                if to_inv.is_full():
                    logger.error(f"Destination inventory {to_participant} is full")
                    return False
            
            # Execute all transfers
            for from_participant, to_participant, item_id in transfers:
                from_inv = component_manager.get_component(from_participant, InventoryComponent)
                to_inv = component_manager.get_component(to_participant, InventoryComponent)
                
                # Remove from source
                if not from_inv.remove_item(item_id, mock_world):
                    logger.error(f"Failed to remove item {item_id} from {from_participant}")
                    return False
                
                # Add to destination
                if not to_inv.add_item(item_id, mock_world):
                    logger.error(f"Failed to add item {item_id} to {to_participant}")
                    # Attempt rollback
                    from_inv.add_item(item_id, mock_world)
                    return False
            
            logger.info(
                "Trade execution completed",
                trade_id=str(trade_offer.trade_id),
                transfers_count=len(transfers)
            )
            return True
            
        except Exception as e:
            logger.error(
                "Trade execution failed with exception",
                trade_id=str(trade_offer.trade_id),
                error=str(e)
            )
            return False

    async def _expire_trade(
        self,
        trade_entity_id: UUID,
        trade_offer: TradeOfferComponent,
        component_manager: ComponentManager
    ) -> None:
        """Handle trade expiration.
        
        Args:
            trade_entity_id: Entity ID of the trade offer
            trade_offer: The trade offer component
            component_manager: Component manager instance
        """
        trade_offer.status = TradeStatus.EXPIRED
        
        # Remove participant components
        await self._cleanup_trade_participants(trade_offer, component_manager)
        
        logger.info("Trade expired", trade_id=str(trade_offer.trade_id))

    async def _cleanup_trade_participants(
        self,
        trade_offer: TradeOfferComponent,
        component_manager
    ) -> None:
        """Clean up participant components for a finished trade.
        
        Args:
            trade_offer: The trade offer component
            component_manager: Component manager instance
        """
        for participant_id in trade_offer.participants:
            participant_comp = component_manager.get_component(participant_id, TradeParticipantComponent)
            if participant_comp and participant_comp.trade_id == trade_offer.trade_id:
                component_manager.remove_component(participant_id, TradeParticipantComponent)
