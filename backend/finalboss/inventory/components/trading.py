"""Trading components for secure item exchanges between entities."""

import time
from typing import List, Dict, Optional, UUID
from dataclasses import dataclass, field
from enum import Enum
from ...core.component import Component


class TradeStatus(Enum):
    """Status of a trade offer.
    
    Defines the possible states a trade can be in throughout its lifecycle.
    """
    PENDING = "pending"
    ACCEPTED = "accepted"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    EXPIRED = "expired"
    FAILED = "failed"


@dataclass
class TradeOfferComponent(Component):
    """Represents a trade offer between multiple parties.
    
    This component manages the complete state of a trade offer, including
    participants, items being offered, acceptances, and acknowledgments.
    
    Attributes:
        trade_id: Unique identifier for this trade
        initiator_entity: Entity that created the trade offer
        participants: List of all entities participating in the trade
        offers: Items each participant is offering {participant_id: [item_ids]}
        acceptances: Acceptance status for each participant
        acknowledgments: Acknowledgment status for participants giving items for nothing
        status: Current status of the trade
        created_at: Timestamp when the trade was created
        expires_at: Optional expiration timestamp
    """
    trade_id: UUID = field(default_factory=lambda: UUID())
    initiator_entity: UUID = None
    participants: List[UUID] = field(default_factory=list)
    offers: Dict[UUID, List[UUID]] = field(default_factory=dict)
    acceptances: Dict[UUID, bool] = field(default_factory=dict)
    acknowledgments: Dict[UUID, bool] = field(default_factory=dict)
    status: TradeStatus = TradeStatus.PENDING
    created_at: float = field(default_factory=time.time)
    expires_at: Optional[float] = None

    def __post_init__(self):
        """Initialize acceptance and acknowledgment tracking for all participants."""
        if self.trade_id is None:
            self.trade_id = UUID()
        
        # Initialize tracking dictionaries for all participants
        for participant in self.participants:
            if participant not in self.acceptances:
                self.acceptances[participant] = False
            if participant not in self.acknowledgments:
                self.acknowledgments[participant] = False
            if participant not in self.offers:
                self.offers[participant] = []

    def is_fully_accepted(self) -> bool:
        """Check if all participants have accepted the trade.
        
        Returns:
            True if all participants have accepted the trade
        """
        return all(self.acceptances.get(p, False) for p in self.participants)

    def requires_acknowledgment(self, participant_id: UUID) -> bool:
        """Check if a participant needs to acknowledge giving something for nothing.
        
        Args:
            participant_id: The participant to check
            
        Returns:
            True if the participant is giving items but receiving nothing
        """
        participant_offers = self.offers.get(participant_id, [])
        participant_receives = []
        
        # Calculate what this participant receives from other participants
        for other_participant, other_offers in self.offers.items():
            if other_participant != participant_id:
                participant_receives.extend(other_offers)
        
        # If participant offers items but receives nothing, acknowledgment is required
        return len(participant_offers) > 0 and len(participant_receives) == 0

    def get_offering_participants(self) -> List[UUID]:
        """Get list of participants who are offering items.
        
        Returns:
            List of participant UUIDs who have items in their offers
        """
        return [p for p, items in self.offers.items() if len(items) > 0]

    def get_receiving_participants(self) -> List[UUID]:
        """Get list of participants who will receive items.
        
        Returns:
            List of participant UUIDs who will receive items from others
        """
        receiving = set()
        for participant in self.participants:
            for other_participant, items in self.offers.items():
                if other_participant != participant and len(items) > 0:
                    receiving.add(participant)
                    break
        return list(receiving)

    def is_expired(self) -> bool:
        """Check if the trade offer has expired.
        
        Returns:
            True if the current time is past the expiration time
        """
        if self.expires_at is None:
            return False
        return time.time() > self.expires_at

    def can_modify_offers(self) -> bool:
        """Check if offers can still be modified (no one has accepted yet).
        
        Returns:
            True if offers can still be modified
        """
        return not any(self.acceptances.values()) and self.status == TradeStatus.PENDING

    def get_total_items_offered(self) -> int:
        """Get total number of items being offered in this trade.
        
        Returns:
            Total count of items across all participants' offers
        """
        return sum(len(items) for items in self.offers.values())

    def get_trade_age(self) -> float:
        """Get the age of this trade in seconds.
        
        Returns:
            Number of seconds since the trade was created
        """
        return time.time() - self.created_at

    def get_time_until_expiry(self) -> Optional[float]:
        """Get the time remaining until this trade expires.
        
        Returns:
            Number of seconds until expiry, or None if no expiration set
        """
        if self.expires_at is None:
            return None
        return max(0.0, self.expires_at - time.time())


@dataclass
class TradeParticipantComponent(Component):
    """Marks an entity as currently participating in a trade.
    
    This component tracks an entity's participation status and state
    within a specific trade offer.
    
    Attributes:
        trade_id: ID of the trade this entity is participating in
        has_accepted: Whether this participant has accepted the trade
        has_acknowledged_loss: Whether participant acknowledged giving items for nothing
        joined_at: Timestamp when this participant joined the trade
    """
    trade_id: UUID
    has_accepted: bool = False
    has_acknowledged_loss: bool = False
    joined_at: float = field(default_factory=time.time)

    def should_acknowledge_loss(self, trade_offer: TradeOfferComponent) -> bool:
        """Check if this participant should acknowledge giving something for nothing.
        
        Args:
            trade_offer: The trade offer to check against
            
        Returns:
            True if acknowledgment is required
        """
        return trade_offer.requires_acknowledgment(self.get_entity_id())

    def can_accept_trade(self, trade_offer: TradeOfferComponent) -> bool:
        """Check if this participant can accept the trade.
        
        Args:
            trade_offer: The trade offer to check against
            
        Returns:
            True if the participant can accept the trade
        """
        if self.has_accepted:
            return False
        
        if trade_offer.status != TradeStatus.PENDING:
            return False
        
        if trade_offer.is_expired():
            return False
        
        # If acknowledgment is required but not provided, cannot accept
        entity_id = self.get_entity_id()
        if trade_offer.requires_acknowledgment(entity_id) and not self.has_acknowledged_loss:
            return False
        
        return True

    def get_participation_duration(self) -> float:
        """Get how long this entity has been participating in the trade.
        
        Returns:
            Duration in seconds since joining the trade
        """
        return time.time() - self.joined_at


@dataclass
class TradeAuditComponent(Component):
    """Audit log entry for trade-related events.
    
    This component provides a complete audit trail for all trade activities,
    allowing for debugging, analytics, and compliance tracking.
    
    Attributes:
        trade_id: ID of the trade this audit entry relates to
        event_type: Type of event (created, accepted, completed, etc.)
        participant_id: ID of the participant involved in this event
        details: Additional context and metadata for the event
        timestamp: When this event occurred
    """
    trade_id: UUID
    event_type: str  # "created", "accepted", "completed", "cancelled", "expired"
    participant_id: Optional[UUID] = None
    details: Dict = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def to_log_entry(self) -> Dict:
        """Convert to a structured log entry.
        
        Returns:
            Dictionary representation suitable for logging systems
        """
        return {
            "trade_id": str(self.trade_id),
            "event_type": self.event_type,
            "participant_id": str(self.participant_id) if self.participant_id else None,
            "details": self.details,
            "timestamp": self.timestamp
        }

    def get_event_age(self) -> float:
        """Get the age of this audit event in seconds.
        
        Returns:
            Number of seconds since this event was recorded
        """
        return time.time() - self.timestamp
