"""Tool management for AI processing system."""

from typing import Dict, Any, Callable
from ...utils.logging_config import get_system_logger

logger = get_system_logger("AI.ToolManager")


class ToolManager:
    """Manages trading tools and other agent tools."""
    
    def __init__(self):
        """Initialize tool manager."""
        self.available_tools = {}
        self._tool_system = None
        self._register_trading_tools()
        
    def _register_trading_tools(self):
        """Register trading tools that agents can use."""
        logger.debug("Registering AI tools for agents")

        async def view_inventory(params: str) -> str:
            """Tool to view an agent's own inventory."""
            return "view_inventory tool registered"

        async def view_other_inventory(params: str) -> str:
            """Tool to view another agent's inventory."""
            return "view_other_inventory tool registered"

        async def propose_trade(params: str) -> str:
            """Tool to propose a trade with another agent."""
            return "propose_trade tool registered"

        async def accept_trade(params: str) -> str:
            """Tool to accept a trade proposal."""
            return "accept_trade tool registered"

        async def send_message(params: str) -> str:
            """Tool to send a message to another agent."""
            return "send_message tool registered"

        # Store tool references for later binding
        self.available_tools = {
            'view_inventory': view_inventory,
            'view_other_inventory': view_other_inventory,
            'propose_trade': propose_trade,
            'accept_trade': accept_trade,
            'send_message': send_message
        }

        logger.info("AI tools registered", tool_count=len(self.available_tools))

    def get_tool_system(self, world=None):
        """Get the MCPToolSystem reference lazily."""
        if self._tool_system is None:
            # Try to get the system from the world's system manager
            # This is a bit of a hack since systems don't have direct access to the world
            # In practice, this will be set by the framework when systems are initialized
            pass
        return self._tool_system

    def set_tool_system(self, tool_system):
        """Set the tool system reference (called by the framework)."""
        from ...mcp import MCPToolSystem
        if isinstance(tool_system, MCPToolSystem):
            self._tool_system = tool_system
            logger.debug("Tool system reference set")
