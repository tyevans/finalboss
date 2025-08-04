"""Inventory management system for finalboss.

This module provides components and systems for handling inventories,
items, and containment relationships between entities, as well as secure
trading between players.

The module is organized into:
- components: All component definitions for inventory and trading
- systems: All system implementations for inventory and trading management
"""

# Import all components
from .components import (
    # Basic inventory components
    ItemComponent,
    ContainedComponent, 
    InventoryComponent,
    
    # Trading components
    TradeOfferComponent,
    TradeParticipantComponent, 
    TradeAuditComponent,
    TradeStatus
)

# Import all systems
from .systems import (
    InventorySystem,
    TradingSystem
)

__all__ = [
    # Basic inventory components
    'InventoryComponent',
    'ItemComponent', 
    'ContainedComponent',
    
    # Trading components
    'TradeOfferComponent',
    'TradeParticipantComponent', 
    'TradeAuditComponent',
    'TradeStatus',
    
    # Systems
    'InventorySystem',
    'TradingSystem'
]