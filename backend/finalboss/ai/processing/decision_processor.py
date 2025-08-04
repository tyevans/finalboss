"""Decision processing and tool execution for AI agents."""

from typing import Dict, Any, List
from ...components import AIComponent, AIState, GoalComponent
from ...mcp.components import MCPClientComponent
from ...core.component import ComponentManager
from ...utils.logging_config import get_system_logger

logger = get_system_logger("AI.DecisionProcessor")


class DecisionProcessor:
    """Processes AI backend decisions and executes tool calls."""
    
    def __init__(self, tool_manager):
        """Initialize decision processor with tool manager reference."""
        self.tool_manager = tool_manager
    
    async def apply_backend_decision(
        self,
        entity,
        ai_component: AIComponent,
        decision: Dict[str, Any],
        component_manager: ComponentManager,
        agent_logger
    ) -> None:
        """Apply a decision from an AI backend."""
        
        # Update AI component state
        new_state = decision.get('new_state')
        if new_state and isinstance(new_state, AIState):
            ai_component.state = new_state
        
        # Update thoughts and actions
        if 'reasoning' in decision:
            ai_component.current_thought = decision['reasoning']
        
        if 'action' in decision:
            ai_component.current_action = decision['action']
        
        if 'confidence' in decision:
            ai_component.confidence_level = decision['confidence']
        
        # Handle tool calls
        tool_calls = decision.get('tool_calls', [])
        if tool_calls:
            agent_logger.debug("Backend requested tool calls", tools=tool_calls)
            await self.execute_tool_calls(entity, tool_calls, ai_component, component_manager, agent_logger)
        
        # Handle messages
        message = decision.get('message')
        if message:
            agent_logger.debug("Backend wants to send message", message=message)
            # TODO: Implement message sending
        
        # Update decision timing
        ai_component.last_decision_time = 0.0
        
        agent_logger.debug(
            "Applied backend decision",
            action=decision.get('action'),
            new_state=ai_component.state.value,
            confidence=ai_component.confidence_level
        )

    async def execute_tool_calls(
        self,
        entity,
        tool_calls: List[str],
        ai_component: AIComponent,
        component_manager: ComponentManager,
        agent_logger
    ) -> None:
        """Execute MCP tool calls requested by the backend."""
        if not tool_calls:
            return

        # Check if entity has MCP client component
        mcp_client = component_manager.get_component(entity.id, MCPClientComponent)
        if not mcp_client:
            agent_logger.warning("Entity has no MCP client component, cannot execute tools")
            return

        # Try to get tool system from tool manager
        tool_system = self.tool_manager.get_tool_system()
        if not tool_system:
            try:
                from ...mcp import MCPToolSystem
                tool_system = MCPToolSystem()
                agent_logger.debug("Created temporary tool system for execution")
            except ImportError:
                agent_logger.warning("MCPToolSystem not available, cannot execute tools")
                return

        # Execute each requested tool
        for tool_name in tool_calls:
            try:
                agent_logger.debug("Attempting to execute tool", tool=tool_name)
                
                # For now, use empty parameters - in future versions, parameters 
                # could be extracted from the agent's context or decision
                parameters = {}
                
                # Basic parameter inference based on tool name and context
                parameters = self._infer_tool_parameters(tool_name, entity, component_manager, agent_logger)
                if parameters is None:
                    continue  # Skip this tool

                # Execute the tool
                result = await tool_system.execute_tool(
                    entity, tool_name, parameters, component_manager
                )
                
                if result.success:
                    agent_logger.info(
                        "Tool executed successfully",
                        tool=tool_name,
                        execution_time=f"{result.execution_time:.3f}s",
                        result_preview=str(result.result)[:100] + "..." if len(str(result.result)) > 100 else str(result.result)
                    )
                    
                    # Update agent's current thought with tool result
                    ai_component.current_thought = f"Used {tool_name}: {str(result.result)[:200]}..."
                        
                else:
                    agent_logger.warning(
                        "Tool execution failed",
                        tool=tool_name,
                        error=result.error
                    )
                    
            except Exception as e:
                agent_logger.error(
                    "Error executing tool",
                    tool=tool_name,
                    error=str(e)
                )

    def _infer_tool_parameters(
        self, 
        tool_name: str, 
        entity, 
        component_manager: ComponentManager, 
        agent_logger
    ) -> Dict[str, Any]:
        """Infer parameters for tool execution based on tool name and context."""
        parameters = {}
        
        if tool_name == "mcp_duckduckgo_search":
            # Try to infer search query from agent's goals or thoughts
            goal = component_manager.get_component(entity.id, GoalComponent)
            if goal and goal.primary_goal:
                parameters = {"query": goal.primary_goal, "max_results": 5}
            else:
                parameters = {"query": "research topic", "max_results": 5}
                
        elif tool_name == "mcp_fetch_fetch":
            # Would need a URL from previous search results
            # For now, skip if no URL is available
            agent_logger.debug("Skipping fetch tool - no URL available")
            return None
            
        elif tool_name.startswith("mcp_filesystem"):
            # Would need specific file paths
            agent_logger.debug("Skipping filesystem tool - no path specified")
            return None
            
        elif tool_name.startswith("mcp_memory"):
            # Would need specific memory operations
            agent_logger.debug("Skipping memory tool - no operation specified")
            return None
        
        return parameters
