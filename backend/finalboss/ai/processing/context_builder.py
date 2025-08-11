"""Context building for AI agent decision making."""

from typing import Dict, Any
from ..components import GoalComponent, MemoryComponent
from ...components.identity import IdentityComponent
from ...components.message import MessageComponent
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
        
        # Identity - critical for agent awareness
        if component_manager.has_component(entity.id, IdentityComponent):
            identity = component_manager.get_component(entity.id, IdentityComponent)
            context['identity'] = {
                'name': identity.name,
                'agent_type': identity.agent_type,
                'description': identity.description
            }
        
        # Messages - include recent messages for conversation context
        if component_manager.has_component(entity.id, MessageComponent):
            message_comp = component_manager.get_component(entity.id, MessageComponent)
            # Get recent messages from inbox and outbox
            recent_messages = []
            
            # Add recent inbox messages
            for msg in list(message_comp.inbox)[-5:]:  # Last 5 messages
                recent_messages.append({
                    'role': msg.sender,
                    'content': msg.content,
                    'timestamp': msg.timestamp
                })
            
            # Add recent outbox messages
            for msg in list(message_comp.outbox)[-5:]:  # Last 5 messages
                recent_messages.append({
                    'role': 'assistant',
                    'content': msg.content,
                    'timestamp': msg.timestamp
                })
            
            # Sort by timestamp
            recent_messages.sort(key=lambda x: x['timestamp'])
            
            context['messages'] = {
                'recent': recent_messages,
                'inbox_count': len(message_comp.inbox),
                'outbox_count': len(message_comp.outbox),
                'has_unread': len(message_comp.inbox) > 0
            }
        
        # Position - commented out as PositionComponent doesn't exist yet
        # TODO: Uncomment when PositionComponent is implemented
        # if component_manager.has_component(entity.id, PositionComponent):
        #     position = component_manager.get_component(entity.id, PositionComponent)
        #     context['position'] = {
        #         'x': position.x,
        #         'y': position.y,
        #         'z': position.z
        #     }
        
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
        
        # Task queue and management
        from ...components.task import TaskComponent
        if component_manager.has_component(entity.id, TaskComponent):
            task_comp = component_manager.get_component(entity.id, TaskComponent)
            if task_comp:
                # Build comprehensive task context
                task_context = {
                    'execution_state': task_comp.execution_state.value,
                    'current_depth': task_comp.current_depth,
                    'max_depth': task_comp.max_depth,
                    'can_delegate': task_comp.can_delegate(),
                    'performance': {
                        'tasks_completed': task_comp.tasks_completed,
                        'tasks_failed': task_comp.tasks_failed,
                        'total_execution_time': task_comp.total_execution_time,
                        'success_rate': task_comp.tasks_completed / max(1, task_comp.tasks_completed + task_comp.tasks_failed) * 100
                    }
                }
                
                # Current active task
                if task_comp.active_task:
                    task_context['active_task'] = {
                        'id': str(task_comp.active_task_id) if task_comp.active_task_id else None,
                        'title': task_comp.active_task.title,
                        'description': task_comp.active_task.description,
                        'type': task_comp.active_task.task_type,
                        'priority': task_comp.active_task.priority,
                        'context': task_comp.active_task.input_context
                    }
                
                # Pending task queue
                if task_comp.pending_tasks:
                    task_context['pending_tasks'] = [
                        {
                            'title': task.title,
                            'description': task.description,
                            'type': task.task_type,
                            'priority': task.priority,
                            'dependencies': [str(dep) for dep in task.dependencies] if task.dependencies else []
                        }
                        for task in task_comp.pending_tasks
                    ]
                    task_context['pending_count'] = len(task_comp.pending_tasks)
                else:
                    task_context['pending_tasks'] = []
                    task_context['pending_count'] = 0
                
                # Subtask information
                if task_comp.subtask_ids:
                    task_context['subtasks'] = {
                        'total_count': len(task_comp.subtask_ids),
                        'completed_count': len(task_comp.completed_subtask_ids),
                        'pending_count': len(task_comp.subtask_ids) - len(task_comp.completed_subtask_ids),
                        'success_count': len([r for r in task_comp.subtask_results.values() if r.success]),
                        'failed_count': len([r for r in task_comp.subtask_results.values() if not r.success])
                    }
                    
                    # Recent subtask results
                    if task_comp.subtask_results:
                        recent_results = list(task_comp.subtask_results.values())[-3:]  # Last 3 results
                        task_context['recent_subtask_results'] = [
                            {
                                'success': result.success,
                                'execution_time': result.execution_time,
                                'error': result.error_message if not result.success else None,
                                'output_keys': list(result.output.keys()) if result.output else []
                            }
                            for result in recent_results
                        ]
                
                # Accumulated context from completed tasks
                if task_comp.accumulated_context:
                    # Summarize context to avoid overwhelming the prompt
                    context_summary = {}
                    for key, value in task_comp.accumulated_context.items():
                        if isinstance(value, (dict, list)):
                            context_summary[key] = f"{type(value).__name__} with {len(value)} items"
                        else:
                            context_summary[key] = str(value)[:100] + "..." if len(str(value)) > 100 else str(value)
                    
                    task_context['accumulated_context'] = context_summary
                    task_context['context_keys'] = list(task_comp.accumulated_context.keys())
                
                context['tasks'] = task_context
                
                agent_logger.debug(
                    "Task context built",
                    execution_state=task_context['execution_state'],
                    active_task=task_context.get('active_task', {}).get('title', 'None'),
                    pending_count=task_context['pending_count'],
                    subtasks_status=f"{task_context.get('subtasks', {}).get('completed_count', 0)}/{task_context.get('subtasks', {}).get('total_count', 0)}"
                )
        
        # Get agent-assigned tools from database first
        agent_tools = {}
        
        # Import database models (we need a way to get database session)
        # Try to get the database session from a global context or service
        try:
            from database import SessionLocal
            from ...core.entity import Entity
            from models.agent_tool import AgentTool
            from models.tool import Tool
            from sqlalchemy.orm import joinedload
            
            # Get the database agent ID from entity (stored in identity component)
            agent_db_id = None
            identity_comp = component_manager.get_component(entity.id, IdentityComponent)
            if identity_comp and hasattr(identity_comp, 'agent_id'):
                agent_db_id = identity_comp.agent_id
            
            if agent_db_id:
                with SessionLocal() as db:
                    # Get assigned tools for this agent
                    agent_tool_assignments = db.query(AgentTool).options(
                        joinedload(AgentTool.tool)
                    ).filter(
                        AgentTool.agent_id == agent_db_id,
                        AgentTool.is_enabled == True
                    ).all()
                    
                    for assignment in agent_tool_assignments:
                        tool = assignment.tool
                        if tool and tool.is_enabled:
                            # Convert database tool to agent tool format
                            agent_tools[tool.slug] = {
                                'name': tool.slug,
                                'display_name': tool.name,
                                'description': tool.description,
                                'category': tool.category.value if hasattr(tool.category, 'value') else str(tool.category),
                                'parameters': tool.input_schema if tool.input_schema else {},
                                'server': 'builtin',  # Built-in tools
                                'usage_count': assignment.total_uses,
                                'is_builtin': tool.tool_type.value == 'BUILT_IN' if hasattr(tool.tool_type, 'value') else tool.tool_type == 'built_in',
                                'priority': assignment.priority,
                                'config_overrides': assignment.config_overrides or {}
                            }
                    
                    agent_logger.debug(
                        "Agent assigned tools retrieved",
                        agent_id=str(agent_db_id),
                        tool_count=len(agent_tools)
                    )
        except Exception as e:
            agent_logger.warning(
                "Failed to retrieve agent assigned tools",
                error=str(e)
            )
        
        # Get MCP tools - collect all discovered tools, then filter for this agent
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
            for entity_id in entity_manager._entities:
                if component_manager.has_component(entity_id, MCPClientComponent):
                    entities_with_ai.append(entity_manager._entities[entity_id])
        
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
        
        # Add MCP tools based on current agent's permissions
        current_mcp_client = component_manager.get_component(entity.id, MCPClientComponent)
        
        if current_mcp_client:
            # Use agent-specific filtering
            filtered_tools = current_mcp_client.get_filtered_tools(all_discovered_tools)
            
            for tool_name, tool_schema in filtered_tools.items():
                # Don't overwrite builtin tools with MCP tools of the same name
                if tool_name not in agent_tools:
                    agent_tools[tool_name] = {
                        'name': tool_name,
                        'description': tool_schema.description,
                        'category': tool_schema.category,
                        'server': tool_schema.server_name,
                        'parameters': tool_schema.parameters,
                        'usage_count': current_mcp_client.tool_usage_stats.get(tool_name, 0),
                        'is_builtin': False
                    }
            
            # Log tool filtering results
            total_discovered = len(all_discovered_tools)
            builtin_tools = len([t for t in agent_tools.values() if t.get('is_builtin', False)])
            mcp_tools = len([t for t in agent_tools.values() if not t.get('is_builtin', False)])
            allowed_categories = current_mcp_client.get_allowed_categories()
            
            agent_logger.debug(
                "Tool filtering applied",
                total_discovered=total_discovered,
                builtin_tools=builtin_tools,
                mcp_tools=mcp_tools,
                total_agent_tools=len(agent_tools),
                allowed_categories=allowed_categories,
                blocked_categories=current_mcp_client.blocked_tool_categories,
                blocked_tools=current_mcp_client.blocked_tool_names
            )
        else:
            # No MCP client - only built-in tools available
            builtin_count = len(agent_tools)
            agent_logger.debug(
                "No MCP client component - only builtin tools available",
                builtin_tool_count=builtin_count
            )
        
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
