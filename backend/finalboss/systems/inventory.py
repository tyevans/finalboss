"""System for managing agent inventories and item transfers.

DEPRECATED: This module has been moved to finalboss.inventory.systems.
Please update your imports to use the new location.
"""

# Re-export from the new location for backward compatibility
from ..inventory.systems import InventorySystem

__all__ = ["InventorySystem"]

