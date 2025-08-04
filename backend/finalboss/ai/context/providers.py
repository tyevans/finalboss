"""
Built-in context providers for common component types.

This module provides context providers for the standard finalboss components,
allowing them to expose their data to the AI system through the abstraction layer.
"""

from typing import Any, Dict, List, Optional, Type, TYPE_CHECKING
import time

from .base import AIContextProvider, ContextMetadata, ContextDataType
from ...core.component import Component, ComponentManager
from ...core.entity import Entity, EntityManager

if TYPE_CHECKING:
    from .base import AIContextRegistry


class IdentityContextProvider(AIContextProvider):
    """Provides identity context from IdentityComponent."""
    
    def get_context_key(self) -> str:
        return "identity"
    
    def get_metadata(self) -> ContextMetadata:
        # Import dynamically to avoid circular dependencies
        try:
            from ...components.identity import IdentityComponent
            requires = [IdentityComponent]
        except ImportError:
            requires = []
            
        return ContextMetadata(
            data_type=ContextDataType.IDENTITY,
            priority=100,  # Identity is high priority
            requires_components=requires,
            cache_duration=5.0  # Identity doesn't change often
        )
    
    async def extract_context(
        self, 
        entity: Entity, 
        component_manager: ComponentManager,
        entity_manager: EntityManager
    ) -> Optional[Dict[str, Any]]:
        try:
            from ...components.identity import IdentityComponent
            
            identity = component_manager.get_component(entity.id, IdentityComponent)
            if not identity:
                return None
            
            return {
                "name": getattr(identity, "name", "Unknown"),
                "type": getattr(identity, "agent_type", "agent"),
                "role": getattr(identity, "role", ""),
                "description": getattr(identity, "description", ""),
                "tags": getattr(identity, "tags", [])
            }
        except ImportError:
            return None


class SpatialContextProvider(AIContextProvider):
    """Provides spatial context from PositionComponent and VelocityComponent."""
    
    def get_context_key(self) -> str:
        return "spatial"
    
    def get_metadata(self) -> ContextMetadata:
        try:
            from ...components.position import PositionComponent, VelocityComponent
            requires = [PositionComponent]  # Velocity is optional
        except ImportError:
            requires = []
            
        return ContextMetadata(
            data_type=ContextDataType.SPATIAL,
            priority=80,
            requires_components=requires,
            cache_duration=0.1  # Position changes frequently
        )
    
    async def extract_context(
        self, 
        entity: Entity, 
        component_manager: ComponentManager,
        entity_manager: EntityManager
    ) -> Optional[Dict[str, Any]]:
        try:
            from ...components.position import PositionComponent, VelocityComponent
            
            position = component_manager.get_component(entity.id, PositionComponent)
            if not position:
                return None
            
            context = {
                "position": {
                    "x": getattr(position, "x", 0.0),
                    "y": getattr(position, "y", 0.0),
                    "z": getattr(position, "z", 0.0)
                }
            }
            
            # Add velocity if available
            velocity = component_manager.get_component(entity.id, VelocityComponent)
            if velocity:
                context["velocity"] = {
                    "x": getattr(velocity, "x", 0.0),
                    "y": getattr(velocity, "y", 0.0),
                    "z": getattr(velocity, "z", 0.0)
                }
            
            return context
        except ImportError:
            return None


class MemoryContextProvider(AIContextProvider):
    """Provides memory context from MemoryComponent."""
    
    def get_context_key(self) -> str:
        return "memory"
    
    def get_metadata(self) -> ContextMetadata:
        try:
            from ...ai.components import MemoryComponent
            requires = [MemoryComponent]
        except ImportError:
            requires = []
            
        return ContextMetadata(
            data_type=ContextDataType.MEMORY,
            priority=90,
            requires_components=requires,
            cache_duration=2.0
        )
    
    async def extract_context(
        self, 
        entity: Entity, 
        component_manager: ComponentManager,
        entity_manager: EntityManager
    ) -> Optional[Dict[str, Any]]:
        try:
            from ...ai.components import MemoryComponent
            
            memory = component_manager.get_component(entity.id, MemoryComponent)
            if not memory:
                return None
            
            return {
                "short_term": list(getattr(memory, "short_term_memory", [])),
                "long_term": list(getattr(memory, "long_term_memory", [])),
                "episodic": list(getattr(memory, "episodic_memory", [])),
                "knowledge": dict(getattr(memory, "knowledge_base", {})),
                "capacity": {
                    "short_term": getattr(memory, "short_term_capacity", 0),
                    "long_term": getattr(memory, "long_term_capacity", 0)
                }
            }
        except ImportError:
            return None


class GoalContextProvider(AIContextProvider):
    """Provides goal context from GoalComponent."""
    
    def get_context_key(self) -> str:
        return "goals"
    
    def get_metadata(self) -> ContextMetadata:
        try:
            from ...ai.components import GoalComponent
            requires = [GoalComponent]
        except ImportError:
            requires = []
            
        return ContextMetadata(
            data_type=ContextDataType.GOALS,
            priority=95,  # Goals are very important for AI decisions
            requires_components=requires,
            cache_duration=1.0
        )
    
    async def extract_context(
        self, 
        entity: Entity, 
        component_manager: ComponentManager,
        entity_manager: EntityManager
    ) -> Optional[Dict[str, Any]]:
        try:
            from ...ai.components import GoalComponent
            
            goals = component_manager.get_component(entity.id, GoalComponent)
            if not goals:
                return None
            
            return {
                "primary": getattr(goals, "primary_goal", ""),
                "secondary": list(getattr(goals, "secondary_goals", [])),
                "completed": list(getattr(goals, "completed_goals", [])),
                "progress": dict(getattr(goals, "goal_progress", {})),
                "priorities": dict(getattr(goals, "goal_priorities", {})),
                "current": [getattr(goals, "primary_goal", "")] + list(getattr(goals, "secondary_goals", [])),
                "highest_priority": goals.get_highest_priority_goal() if hasattr(goals, "get_highest_priority_goal") else None
            }
        except ImportError:
            return None


class CommunicationContextProvider(AIContextProvider):
    """Provides communication context from MessageComponent and related components."""
    
    def get_context_key(self) -> str:
        return "communication"
    
    def get_metadata(self) -> ContextMetadata:
        # Communication components might not exist, so we don't require them
        return ContextMetadata(
            data_type=ContextDataType.COMMUNICATION,
            priority=70,
            requires_components=[],  # Don't require specific components
            cache_duration=0.5  # Messages change frequently
        )
    
    async def extract_context(
        self, 
        entity: Entity, 
        component_manager: ComponentManager,
        entity_manager: EntityManager
    ) -> Optional[Dict[str, Any]]:
        context = {
            "unread_messages": [],
            "channels": [],
            "capabilities": []
        }
        
        # Try to get MessageComponent (it might not exist yet)
        try:
            # Look for any component that might have unread messages
            # This is a more flexible approach since MessageComponent doesn't exist yet
            for component_type in component_manager.get_entity_components(entity.id):
                component = component_manager.get_component(entity.id, component_type)
                if hasattr(component, "get_unread_messages"):
                    context["unread_messages"] = component.get_unread_messages()
                    break
        except Exception:
            pass
        
        # Try to get A2A components
        try:
            from ...a2a.components import A2AClientComponent
            a2a_client = component_manager.get_component(entity.id, A2AClientComponent)
            if a2a_client:
                context["capabilities"].append("a2a_communication")
                # Add A2A specific capabilities
                if hasattr(a2a_client, "agent_card"):
                    card = a2a_client.agent_card
                    context["capabilities"].extend(getattr(card, "capabilities", []))
        except ImportError:
            pass
        
        return context if any(context.values()) else None


class InventoryContextProvider(AIContextProvider):
    """Provides inventory context from InventoryComponent."""
    
    def get_context_key(self) -> str:
        return "inventory"
    
    def get_metadata(self) -> ContextMetadata:
        try:
            from ...components.inventory import InventoryComponent
            requires = [InventoryComponent]
        except ImportError:
            requires = []
            
        return ContextMetadata(
            data_type=ContextDataType.INVENTORY,
            priority=60,
            requires_components=requires,
            cache_duration=1.0
        )
    
    async def extract_context(
        self, 
        entity: Entity, 
        component_manager: ComponentManager,
        entity_manager: EntityManager
    ) -> Optional[Dict[str, Any]]:
        try:
            from ...components.inventory import InventoryComponent
            
            inventory = component_manager.get_component(entity.id, InventoryComponent)
            if not inventory:
                return None
            
            items = []
            if hasattr(inventory, "items"):
                for item in inventory.items:
                    item_data = {
                        "name": getattr(item, "name", "Unknown"),
                        "quantity": getattr(item, "quantity", 1),
                        "type": getattr(item, "item_type", "item")
                    }
                    if hasattr(item, "value"):
                        item_data["value"] = item.value
                    items.append(item_data)
            
            return {
                "items": items,
                "capacity": getattr(inventory, "max_capacity", 0),
                "current_weight": getattr(inventory, "current_weight", 0),
                "resources": getattr(inventory, "resources", {})
            }
        except ImportError:
            return None


class ToolContextProvider(AIContextProvider):
    """Provides tool context from MCPClientComponent."""
    
    def get_context_key(self) -> str:
        return "tools"
    
    def get_metadata(self) -> ContextMetadata:
        try:
            from ...mcp.components import MCPClientComponent
            requires = [MCPClientComponent]
        except ImportError:
            requires = []
            
        return ContextMetadata(
            data_type=ContextDataType.TOOLS,
            priority=75,
            requires_components=requires,
            cache_duration=3.0  # Tools don't change very often
        )
    
    async def extract_context(
        self, 
        entity: Entity, 
        component_manager: ComponentManager,
        entity_manager: EntityManager
    ) -> Optional[Dict[str, Any]]:
        try:
            from ...mcp.components import MCPClientComponent
            
            mcp_client = component_manager.get_component(entity.id, MCPClientComponent)
            if not mcp_client:
                return None
            
            # Collect tools from all entities for discovery
            all_discovered_tools = {}
            all_servers = {}
            
            # Get all entities with MCP components
            for other_entity in entity_manager.get_all_entities():
                if component_manager.has_component(other_entity.id, MCPClientComponent):
                    other_mcp_client = component_manager.get_component(other_entity.id, MCPClientComponent)
                    
                    # Add tools from this agent to the global discovery pool
                    all_discovered_tools.update(getattr(other_mcp_client, "discovered_tools", {}))
                    
                    # Add server information
                    for config in getattr(other_mcp_client, "server_configs", []):
                        if config.name not in all_servers:
                            all_servers[config.name] = {
                                "name": config.name,
                                "transport": getattr(config, "transport_type", "unknown"),
                                "connected": getattr(other_mcp_client, "connection_status", {}).get(config.name, False),
                                "tool_count": len([t for t in all_discovered_tools.values() 
                                                 if getattr(t, "server_name", "") == config.name])
                            }
            
            # Filter tools based on current agent's permissions
            agent_tools = {}
            if hasattr(mcp_client, "get_filtered_tools"):
                filtered_tools = mcp_client.get_filtered_tools(all_discovered_tools)
                
                for tool_name, tool_schema in filtered_tools.items():
                    agent_tools[tool_name] = {
                        "name": tool_name,
                        "description": getattr(tool_schema, "description", ""),
                        "category": getattr(tool_schema, "category", "general"),
                        "server": getattr(tool_schema, "server_name", ""),
                        "parameters": getattr(tool_schema, "parameters", {}),
                        "usage_count": getattr(mcp_client, "tool_usage_stats", {}).get(tool_name, 0)
                    }
            else:
                # Fallback: use all discovered tools
                for tool_name, tool_schema in all_discovered_tools.items():
                    agent_tools[tool_name] = {
                        "name": tool_name,
                        "description": getattr(tool_schema, "description", ""),
                        "category": getattr(tool_schema, "category", "general"),
                        "server": getattr(tool_schema, "server_name", ""),
                        "parameters": getattr(tool_schema, "parameters", {}),
                        "usage_count": 0
                    }
            
            # Group tools by category
            tools_by_category = {}
            for tool in agent_tools.values():
                category = tool["category"]
                if category not in tools_by_category:
                    tools_by_category[category] = []
                tools_by_category[category].append(tool)
            
            return {
                "available": agent_tools,
                "by_category": tools_by_category,
                "servers": all_servers,
                "total_count": len(agent_tools),
                "categories": list(tools_by_category.keys())
            }
        except ImportError:
            return None


def register_builtin_providers(registry: Optional['AIContextRegistry'] = None) -> None:
    """Register all built-in context providers with the registry."""
    if registry is None:
        from .base import AIContextRegistry
        registry = AIContextRegistry.get_instance()
    
    providers = [
        IdentityContextProvider(),
        SpatialContextProvider(),
        MemoryContextProvider(),
        GoalContextProvider(),
        CommunicationContextProvider(),
        InventoryContextProvider(),
        ToolContextProvider()
    ]
    
    for provider in providers:
        try:
            registry.register_provider(provider)
        except ValueError:
            # Provider already registered, skip
            pass
