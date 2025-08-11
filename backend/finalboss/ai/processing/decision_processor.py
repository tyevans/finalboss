"""Decision processing and tool execution for AI agents."""

from typing import Dict, Any, List
from ..components import AIComponent, AIState, GoalComponent
from ...components.message import MessageComponent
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
            # Get tool parameters if available
            tool_parameters = decision.get('tool_parameters', None)
            await self.execute_tool_calls(entity, tool_calls, ai_component, component_manager, agent_logger, tool_parameters)
        
        # Handle messages
        message = decision.get('message')
        if message:
            agent_logger.debug("Backend wants to send message", message=message)
            # Send message through the message component
            message_comp = component_manager.get_component(entity.id, MessageComponent)
            if message_comp:
                # Add message to outbox with session metadata if available
                metadata = decision.get('message_metadata', {})
                # Check if we have session context from a recent inbox message
                if message_comp.inbox:
                    latest_msg = message_comp.inbox[-1]
                    if latest_msg.metadata and 'session_id' in latest_msg.metadata:
                        metadata['session_id'] = latest_msg.metadata['session_id']
                
                message_comp.add_message("assistant", message, metadata=metadata)
                agent_logger.info("Message added to outbox", message_preview=message[:100])
        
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
        agent_logger,
        tool_parameters: Dict[str, Any] = None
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
                
                # Check if we have specific parameters for this tool
                parameters = {}
                if tool_parameters and tool_name in tool_parameters:
                    parameters = tool_parameters[tool_name]
                else:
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
                    
                    # Add tool execution to message history for persistence
                    message_comp = component_manager.get_component(entity.id, MessageComponent)
                    if message_comp:
                        from ...components.message import Message
                        from datetime import datetime
                        
                        # Add the tool call as an assistant message
                        tool_call_message = f"I executed tool '{tool_name}' with parameters: {parameters}"
                        tool_call_msg = Message(
                            sender="assistant",
                            content=tool_call_message,
                            timestamp=datetime.utcnow(),
                            metadata={
                                "tool_call": True,
                                "tool_name": tool_name,
                                "tool_parameters": parameters
                            }
                        )
                        message_comp.message_history.append(tool_call_msg)
                        
                        # Add the tool result as a system message  
                        result_message = f"Tool '{tool_name}' result: {str(result.result)}"
                        tool_result_msg = Message(
                            sender="system",
                            content=result_message,
                            timestamp=datetime.utcnow(),
                            metadata={
                                "tool_result": True,
                                "tool_name": tool_name,
                                "execution_time": result.execution_time,
                                "success": True
                            }
                        )
                        message_comp.message_history.append(tool_result_msg)
                        
                        # Trim history if needed
                        if len(message_comp.message_history) > message_comp.max_history_size:
                            message_comp.message_history = message_comp.message_history[-message_comp.max_history_size:]
                        
                        agent_logger.debug("Added tool execution to message history", tool=tool_name)
                    
                    # Update agent's current thought with tool result
                    ai_component.current_thought = f"Used {tool_name}: {str(result.result)[:200]}..."
                        
                else:
                    agent_logger.warning(
                        "Tool execution failed",
                        tool=tool_name,
                        error=result.error
                    )
                    
                    # Add failed tool execution to message history
                    message_comp = component_manager.get_component(entity.id, MessageComponent)
                    if message_comp:
                        from ...components.message import Message
                        from datetime import datetime
                        
                        # Add the tool call as an assistant message
                        tool_call_message = f"I tried to execute tool '{tool_name}' with parameters: {parameters}"
                        tool_call_msg = Message(
                            sender="assistant",
                            content=tool_call_message,
                            timestamp=datetime.utcnow(),
                            metadata={
                                "tool_call": True,
                                "tool_name": tool_name,
                                "tool_parameters": parameters
                            }
                        )
                        message_comp.message_history.append(tool_call_msg)
                        
                        # Add the error as a system message
                        error_message = f"Tool '{tool_name}' failed: {result.error}"
                        error_msg = Message(
                            sender="system",
                            content=error_message,
                            timestamp=datetime.utcnow(),
                            metadata={
                                "tool_result": True,
                                "tool_name": tool_name,
                                "success": False,
                                "error": result.error
                            }
                        )
                        message_comp.message_history.append(error_msg)
                        
                        # Trim history if needed
                        if len(message_comp.message_history) > message_comp.max_history_size:
                            message_comp.message_history = message_comp.message_history[-message_comp.max_history_size:]
                        
                        agent_logger.debug("Added failed tool execution to message history", tool=tool_name)
                    
            except Exception as e:
                agent_logger.error(
                    "Error executing tool",
                    tool=tool_name,
                    error=str(e)
                )
                
                # Add exception to message history
                message_comp = component_manager.get_component(entity.id, MessageComponent)
                if message_comp:
                    from ...components.message import Message
                    from datetime import datetime
                    
                    # Add the tool call attempt as an assistant message
                    tool_call_message = f"I attempted to execute tool '{tool_name}' but encountered an error"
                    tool_call_msg = Message(
                        sender="assistant",
                        content=tool_call_message,
                        timestamp=datetime.utcnow(),
                        metadata={
                            "tool_call": True,
                            "tool_name": tool_name,
                            "tool_parameters": parameters if 'parameters' in locals() else {}
                        }
                    )
                    message_comp.message_history.append(tool_call_msg)
                    
                    # Add the exception as a system message
                    exception_message = f"Tool '{tool_name}' execution failed with exception: {str(e)}"
                    exception_msg = Message(
                        sender="system",
                        content=exception_message,
                        timestamp=datetime.utcnow(),
                        metadata={
                            "tool_result": True,
                            "tool_name": tool_name,
                            "success": False,
                            "exception": str(e)
                        }
                    )
                    message_comp.message_history.append(exception_msg)
                    
                    # Trim history if needed
                    if len(message_comp.message_history) > message_comp.max_history_size:
                        message_comp.message_history = message_comp.message_history[-message_comp.max_history_size:]
                    
                    agent_logger.debug("Added tool execution exception to message history", tool=tool_name)

    def _infer_tool_parameters(
        self, 
        tool_name: str, 
        entity, 
        component_manager: ComponentManager, 
        agent_logger
    ) -> Dict[str, Any]:
        """Infer parameters for tool execution based on tool name and context."""
        parameters = {}
        
        if tool_name == "create_tasks":
            # Create basic task list based on current goal
            goal = component_manager.get_component(entity.id, GoalComponent)
            if goal and goal.primary_goal:
                # Create a simple task breakdown for the goal
                parameters = {
                    "tasks": [
                        {
                            "title": f"Research: {goal.primary_goal}",
                            "description": f"Gather information about {goal.primary_goal}",
                            "task_type": "search"
                        },
                        {
                            "title": f"Analyze findings",
                            "description": f"Analyze the research results for {goal.primary_goal}",
                            "task_type": "analyze"
                        },
                        {
                            "title": f"Summarize results",
                            "description": f"Create a summary of findings about {goal.primary_goal}",
                            "task_type": "summarize"
                        }
                    ],
                    "execution_strategy": "sequential"
                }
            else:
                # Default task structure
                parameters = {
                    "tasks": [
                        {
                            "title": "Initial exploration",
                            "description": "Explore the problem space",
                            "task_type": "search"
                        }
                    ],
                    "execution_strategy": "sequential"
                }
                
        elif tool_name == "mcp_duckduckgo_search":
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
