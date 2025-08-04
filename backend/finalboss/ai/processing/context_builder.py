"""Context building for AI agent decision making."""

from typing import Dict, Any
from ...components import GoalComponent, MemoryComponent
from ...components.position import PositionComponent
from ...mcp.components import MCPClientComponent
from ...core.component import ComponentManager
from ...core.entity import EntityManager
from ...utils.logging_config import get_system_logger

logger = get_system_logger("AI.ContextBuilder")


class ContextBuilder:
    """Builds context for agent decision making."""
    
    def build_agent_context(
        self, 
        entity, 
        entity_manager: EntityManager, 
        component_manager: ComponentManager, 
        agent_logger
    ) -> Dict[str, Any]:
        """Build context for agent decision making with agent-specific MCP tool filtering."""
        context = {}
        
        # Position
        if component_manager.has_component(entity.id, PositionComponent):
            position = component_manager.get_component(entity.id, PositionComponent)
            context['position'] = {
                'x': position.x,
                'y': position.y,
                'z': position.z
            }
        
        # Memory
        if component_manager.has_component(entity.id, MemoryComponent):
            memory = component_manager.get_component(entity.id, MemoryComponent)
            context['memory'] = {
                'short_term': list(memory.short_term_memory),
                'long_term': list(memory.long_term_memory)
            }
        
        # Goals
        if component_manager.has_component(entity.id, GoalComponent):
            goals = component_manager.get_component(entity.id, GoalComponent)
            context['goals'] = {
                'primary': goals.primary_goal,
                'secondary': goals.secondary_goals,
                'current': [goals.primary_goal] + goals.secondary_goals,
                'priorities': goals.goal_priorities,
                'progress': goals.goal_progress
            }
        
        # Get MCP tools - first collect all discovered tools, then filter for this agent
        all_discovered_tools = {}
        all_servers = {}
        
        # Collect all tools discovered across the system
        # Note: This requires matching entities to be passed in or obtained differently
        # For now, we'll work with what we have
        if hasattr(entity_manager, 'get_entities_with_component'):
            entities_with_ai = entity_manager.get_entities_with_component('AIComponent')
        else:
            # Fallback - iterate through all entities (less efficient)
            entities_with_ai = []
            for entity_id in entity_manager.entities:
                if component_manager.has_component(entity_id, MCPClientComponent):
                    entities_with_ai.append(entity_manager.entities[entity_id])
        
        for other_entity in entities_with_ai:
            if component_manager.has_component(other_entity.id, MCPClientComponent):
                mcp_client = component_manager.get_component(other_entity.id, MCPClientComponent)
                
                # Add tools from this agent to the global discovery pool
                all_discovered_tools.update(mcp_client.discovered_tools)
                
                # Add server information
                for config in mcp_client.server_configs:
                    if config.name not in all_servers:
                        all_servers[config.name] = {
                            'name': config.name,
                            'transport': config.transport_type,
                            'connected': mcp_client.connection_status.get(config.name, False),
                            'tool_count': len([t for t in mcp_client.discovered_tools.values() if t.server_name == config.name])
                        }
        
        # Filter tools based on current agent's permissions
        agent_tools = {}
        current_mcp_client = component_manager.get_component(entity.id, MCPClientComponent)
        
        if current_mcp_client:
            # Use agent-specific filtering
            filtered_tools = current_mcp_client.get_filtered_tools(all_discovered_tools)
            
            for tool_name, tool_schema in filtered_tools.items():
                agent_tools[tool_name] = {
                    'name': tool_name,
                    'description': tool_schema.description,
                    'category': tool_schema.category,
                    'server': tool_schema.server_name,
                    'parameters': tool_schema.parameters,
                    'usage_count': current_mcp_client.tool_usage_stats.get(tool_name, 0)
                }
            
            # Log tool filtering results
            total_tools = len(all_discovered_tools)
            allowed_tools = len(agent_tools)
            allowed_categories = current_mcp_client.get_allowed_categories()
            
            agent_logger.debug(
                "Tool filtering applied",
                total_discovered=total_tools,
                agent_allowed=allowed_tools,
                allowed_categories=allowed_categories,
                blocked_categories=current_mcp_client.blocked_tool_categories,
                blocked_tools=current_mcp_client.blocked_tool_names
            )
        else:
            # No MCP client - no tools available
            agent_logger.debug("No MCP client component - no tools available")
        
        # Group tools by category for easier access
        tools_by_category = {}
        for tool in agent_tools.values():
            category = tool['category']
            if category not in tools_by_category:
                tools_by_category[category] = []
            tools_by_category[category].append(tool)
        
        context['available_tools'] = agent_tools
        context['tools_by_category'] = tools_by_category
        context['mcp_servers'] = all_servers
        
        return context
    
    def summarize_context(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create a summary of context for logging."""
        summary = {}
        for key, value in context.items():
            if isinstance(value, dict):
                summary[key] = f"{len(value)} items"
            elif isinstance(value, list):
                summary[key] = f"{len(value)} items"
            else:
                summary[key] = str(type(value).__name__)
        return summary
