"""Registry for managing built-in tools."""

from typing import Dict, Type, Optional, List, Any
from uuid import UUID
import logging

from .base import BuiltinTool, BuiltinToolSchema
from ..mcp.components import ToolSchema

logger = logging.getLogger(__name__)


class BuiltinToolRegistry:
    """Registry for managing built-in tools available to agents."""
    
    def __init__(self):
        # Global registry of all available built-in tools
        self._tools: Dict[str, Type[BuiltinTool]] = {}
        
        # Per-entity tool registrations
        self._entity_tools: Dict[UUID, Dict[str, Type[BuiltinTool]]] = {}
        
        # Tool execution statistics
        self._execution_stats: Dict[str, Dict[str, int]] = {}
    
    def register_tool(self, tool_class: Type[BuiltinTool]) -> None:
        """Register a built-in tool class globally.
        
        Args:
            tool_class: The tool class to register
        """
        if not issubclass(tool_class, BuiltinTool):
            raise ValueError(f"{tool_class} must inherit from BuiltinTool")
        
        tool_name = tool_class.name
        if tool_name in self._tools:
            logger.warning(f"Tool {tool_name} is already registered, overwriting")
        
        self._tools[tool_name] = tool_class
        logger.info(f"Registered built-in tool: {tool_name}")
    
    def register_tool_for_entity(self, entity_id: UUID, tool_class: Type[BuiltinTool]) -> None:
        """Register a built-in tool for a specific entity.
        
        Args:
            entity_id: The entity to register the tool for
            tool_class: The tool class to register
        """
        if entity_id not in self._entity_tools:
            self._entity_tools[entity_id] = {}
        
        tool_name = tool_class.name
        self._entity_tools[entity_id][tool_name] = tool_class
        
        # Initialize stats
        if entity_id not in self._execution_stats:
            self._execution_stats[entity_id] = {}
        if tool_name not in self._execution_stats[entity_id]:
            self._execution_stats[entity_id][tool_name] = 0
        
        logger.debug(f"Registered tool {tool_name} for entity {entity_id}")
    
    def get_tool(self, entity_id: UUID, tool_name: str) -> Optional[Type[BuiltinTool]]:
        """Get a built-in tool for an entity.
        
        Args:
            entity_id: The entity requesting the tool
            tool_name: Name of the tool
            
        Returns:
            The tool class if found, None otherwise
        """
        # Check entity-specific tools first
        if entity_id in self._entity_tools:
            if tool_name in self._entity_tools[entity_id]:
                return self._entity_tools[entity_id][tool_name]
        
        # Fall back to global registry
        return self._tools.get(tool_name)
    
    def get_entity_tools(self, entity_id: UUID) -> Dict[str, Type[BuiltinTool]]:
        """Get all tools available to an entity.
        
        Args:
            entity_id: The entity ID
            
        Returns:
            Dictionary of tool names to tool classes
        """
        return self._entity_tools.get(entity_id, {})
    
    def get_tool_schemas_for_entity(self, entity_id: UUID) -> Dict[str, ToolSchema]:
        """Get tool schemas for all tools available to an entity.
        
        Args:
            entity_id: The entity ID
            
        Returns:
            Dictionary of tool names to ToolSchema objects
        """
        tools = self.get_entity_tools(entity_id)
        schemas = {}
        
        for tool_name, tool_class in tools.items():
            # Convert BuiltinToolSchema to ToolSchema
            builtin_schema = tool_class.get_schema()
            schemas[tool_name] = ToolSchema(
                name=builtin_schema.name,
                description=builtin_schema.description,
                parameters=builtin_schema.parameters,
                category=builtin_schema.category,
                server_name=builtin_schema.server_name
            )
        
        return schemas
    
    async def execute_tool(
        self, 
        entity_id: UUID, 
        tool_name: str, 
        parameters: Dict[str, Any],
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute a built-in tool for an entity.
        
        Args:
            entity_id: The entity executing the tool
            tool_name: Name of the tool to execute
            parameters: Tool parameters
            context: Optional execution context
            
        Returns:
            Tool execution result
        """
        tool_class = self.get_tool(entity_id, tool_name)
        if not tool_class:
            return {
                "success": False,
                "error": f"Tool {tool_name} not found for entity {entity_id}"
            }
        
        # Validate parameters
        if not tool_class.validate_parameters(parameters):
            return {
                "success": False,
                "error": f"Invalid parameters for tool {tool_name}"
            }
        
        try:
            # Update stats
            if entity_id not in self._execution_stats:
                self._execution_stats[entity_id] = {}
            if tool_name not in self._execution_stats[entity_id]:
                self._execution_stats[entity_id][tool_name] = 0
            self._execution_stats[entity_id][tool_name] += 1
            
            # Execute the tool
            result = await tool_class.execute(**parameters, **(context or {}))
            
            logger.debug(f"Executed tool {tool_name} for entity {entity_id}")
            return result
            
        except Exception as e:
            logger.error(f"Error executing tool {tool_name}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_execution_stats(self, entity_id: UUID) -> Dict[str, int]:
        """Get execution statistics for an entity.
        
        Args:
            entity_id: The entity ID
            
        Returns:
            Dictionary of tool names to execution counts
        """
        return self._execution_stats.get(entity_id, {})
    
    def clear_entity(self, entity_id: UUID) -> None:
        """Clear all tool registrations for an entity.
        
        Args:
            entity_id: The entity ID to clear
        """
        if entity_id in self._entity_tools:
            del self._entity_tools[entity_id]
        if entity_id in self._execution_stats:
            del self._execution_stats[entity_id]
        logger.debug(f"Cleared tools for entity {entity_id}")


# Global registry instance
builtin_tool_registry = BuiltinToolRegistry()