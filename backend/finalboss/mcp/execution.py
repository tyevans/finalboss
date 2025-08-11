"""MCP tool execution system."""
import asyncio
from typing import Dict, Any, Type, Optional

from jsonschema import validate, ValidationError as JSONValidationError

from finalboss.core.system import System
from finalboss.core.entity import EntityManager
from finalboss.core.component import ComponentManager
from .components import (
    MCPClientComponent, ToolResult, ToolSchema,
    ConnectionError, ToolNotFoundError, ToolExecutionError, ValidationError
)
from ..ai.components import AIComponent
from ..builtin_tools.base import BuiltinTool
from ..builtin_tools.registry import builtin_tool_registry
from ..components.task import TaskComponent
from finalboss.utils.logging_config import LoggingMixin, get_system_logger

logger = get_system_logger("MCP.Execution")


class MCPToolSystem(System, LoggingMixin):
    """System for executing MCP tools."""
    
    def __init__(self, priority: int = 45):
        super().__init__(priority)
        self.requires(MCPClientComponent, AIComponent)
        
        # Execution statistics
        self._execution_stats = {
            'tools_executed': 0,
            'successful_executions': 0,
            'failed_executions': 0,
            'total_execution_time': 0.0
        }
        
        logger.info("MCP Tool System initialized", priority=priority)
    
    async def process(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Process entities that may need tool execution."""
        # This system primarily provides the execute_tool method
        # It doesn't actively process entities in each cycle
        # Tool execution is triggered by AI backends or other systems
        pass
    
    def register_builtin_tool(self, entity_id, tool_class: Type[BuiltinTool], component_manager: Optional[ComponentManager] = None) -> None:
        """Register a built-in tool for an entity.
        
        Args:
            entity_id: The entity ID
            tool_class: The built-in tool class to register
            component_manager: Optional component manager to update MCP component
        """
        # Register with the registry
        builtin_tool_registry.register_tool_for_entity(entity_id, tool_class)
        
        # Also register with MCP component if available
        if component_manager:
            mcp_client = component_manager.get_component(entity_id, MCPClientComponent)
            if mcp_client:
                # Convert builtin tool schema to MCP ToolSchema
                builtin_schema = tool_class.get_schema()
                mcp_schema = ToolSchema(
                    name=builtin_schema.name,
                    description=builtin_schema.description,
                    parameters=builtin_schema.parameters,
                    category=builtin_schema.category,
                    server_name=builtin_schema.server_name
                )
                mcp_client.register_builtin_tool(mcp_schema)
        
        logger.info(f"Registered built-in tool {tool_class.name} for entity {entity_id}")
    
    async def execute_tool(
        self,
        entity,
        tool_name: str,
        parameters: Dict[str, Any],
        component_manager: ComponentManager
    ) -> ToolResult:
        """Execute a specific tool for an entity."""
        
        logger.debug(
            "Starting tool execution",
            entity_id=str(entity.id),
            tool_name=tool_name,
            parameters=parameters
        )
        
        # Check if it's a built-in tool first
        logger.debug(
            "Checking for built-in tool",
            entity_id=str(entity.id),
            tool_name=tool_name,
            registered_tools=list(builtin_tool_registry.get_entity_tools(entity.id).keys())
        )
        
        builtin_tool = builtin_tool_registry.get_tool(entity.id, tool_name)
        if builtin_tool:
            logger.debug(
                "Found built-in tool, executing",
                entity_id=str(entity.id),
                tool_name=tool_name,
                tool_class=builtin_tool.__name__
            )
            return await self._execute_builtin_tool(
                entity,
                tool_name,
                parameters,
                component_manager
            )
        else:
            logger.debug(
                "Built-in tool not found, checking MCP tools",
                entity_id=str(entity.id),
                tool_name=tool_name
            )
        
        mcp_client = component_manager.get_component(entity.id, MCPClientComponent)
        
        # Find the tool
        tool_schema = mcp_client.discovered_tools.get(tool_name)
        if not tool_schema:
            logger.error(
                "Tool not found in discovered tools",
                tool_name=tool_name,
                available_tools=list(mcp_client.discovered_tools.keys())
            )
            raise ToolNotFoundError(f"Tool '{tool_name}' not found")
        
        logger.debug(
            "Tool found, validating parameters",
            tool_name=tool_name,
            server=tool_schema.server_name,
            tool_category=tool_schema.category
        )
        
        # Validate parameters
        self._validate_parameters(parameters, tool_schema)
        
        # Get connection for the server
        connection = mcp_client.active_connections.get(tool_schema.server_name)
        if not connection or not connection.is_connected:
            logger.error(
                "No active connection to server",
                server=tool_schema.server_name,
                connection_exists=connection is not None,
                is_connected=connection.is_connected if connection else False
            )
            raise ConnectionError(f"No connection to server '{tool_schema.server_name}'")
        
        logger.debug(
            "Connection confirmed, executing tool",
            tool_name=tool_name,
            server=tool_schema.server_name,
            timeout=tool_schema.timeout
        )
        
        # Execute the tool
        try:
            result = await asyncio.wait_for(
                connection.execute_tool(tool_name, parameters),
                timeout=tool_schema.timeout
            )
            
            # Update statistics
            self._execution_stats['tools_executed'] += 1
            self._execution_stats['total_execution_time'] += result.execution_time
            
            if result.success:
                self._execution_stats['successful_executions'] += 1
                mcp_client.increment_tool_usage(tool_name)
            else:
                self._execution_stats['failed_executions'] += 1
            
            logger.debug(
                "Tool executed",
                tool_name=tool_name,
                server=tool_schema.server_name,
                success=result.success,
                execution_time=f"{result.execution_time:.3f}s"
            )
            
            return result
            
        except asyncio.TimeoutError:
            self._execution_stats['failed_executions'] += 1
            raise ToolExecutionError(f"Tool '{tool_name}' execution timed out after {tool_schema.timeout}s")
        
        except Exception as e:
            self._execution_stats['failed_executions'] += 1
            raise ToolExecutionError(f"Tool '{tool_name}' execution failed: {str(e)}")
    
    def _validate_parameters(self, parameters: Dict[str, Any], tool_schema: ToolSchema) -> None:
        """Validate parameters against tool schema."""
        logger.debug(
            "Validating tool parameters",
            tool_name=tool_schema.name,
            parameters=parameters,
            has_schema=tool_schema.parameters is not None,
            schema_keys=list(tool_schema.parameters.keys()) if tool_schema.parameters else None
        )
        
        try:
            if tool_schema.parameters:
                validate(instance=parameters, schema=tool_schema.parameters)
                logger.debug(
                    "Parameter validation passed",
                    tool_name=tool_schema.name
                )
        except JSONValidationError as e:
            logger.error(
                "Parameter validation failed",
                tool_name=tool_schema.name,
                validation_error=e.message,
                parameters=parameters,
                schema=tool_schema.parameters
            )
            raise ValidationError(f"Parameter validation failed: {e.message}")
    
    async def _execute_builtin_tool(
        self,
        entity,
        tool_name: str,
        parameters: Dict[str, Any],
        component_manager: ComponentManager
    ) -> ToolResult:
        """Execute a built-in tool for an entity.
        
        Args:
            entity: The entity executing the tool
            tool_name: Name of the tool
            parameters: Tool parameters
            component_manager: Component manager for accessing entity components
            
        Returns:
            ToolResult with execution outcome
        """
        logger.debug(f"Executing built-in tool {tool_name} for entity {entity.id}")
        
        # Build context for tool execution
        context = {}
        
        # Add task component if tool needs it
        task_component = component_manager.get_component(entity.id, TaskComponent)
        if task_component:
            context['task_component'] = task_component
        
        # Execute the tool
        try:
            result = await builtin_tool_registry.execute_tool(
                entity.id,
                tool_name,
                parameters,
                context
            )
            
            # Update statistics
            self._execution_stats['tools_executed'] += 1
            if result.get('success', False):
                self._execution_stats['successful_executions'] += 1
            else:
                self._execution_stats['failed_executions'] += 1
            
            return ToolResult(
                tool_name=tool_name,
                success=result.get('success', False),
                result=result,
                error=result.get('error'),
                server_name="builtin"
            )
            
        except Exception as e:
            logger.error(f"Error executing built-in tool {tool_name}: {e}")
            self._execution_stats['tools_executed'] += 1
            self._execution_stats['failed_executions'] += 1
            
            return ToolResult(
                tool_name=tool_name,
                success=False,
                result={},
                error=str(e),
                server_name="builtin"
            )
    
    def get_execution_stats(self) -> Dict[str, Any]:
        """Get execution statistics."""
        stats = self._execution_stats.copy()
        if stats['tools_executed'] > 0:
            stats['average_execution_time'] = stats['total_execution_time'] / stats['tools_executed']
            stats['success_rate'] = stats['successful_executions'] / stats['tools_executed']
        else:
            stats['average_execution_time'] = 0.0
            stats['success_rate'] = 0.0
        
        return stats
