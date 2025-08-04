"""Inventory components package.

This module contains all component definitions for the inventory system,
including basic inventory management, item properties, and trading functionality.
"""

from .inventory import ItemComponent, ContainedComponent, InventoryComponent
from .trading import (
    TradeOfferComponent, 
    TradeParticipantComponent, 
    TradeAuditComponent,
    TradeStatus
)

__all__ = [
    # Basic inventory components
    "ItemComponent",
    "ContainedComponent", 
    "InventoryComponent",
    
    # Trading components
    "TradeOfferComponent",
    "TradeParticipantComponent", 
    "TradeAuditComponent",
    "TradeStatus",
]
