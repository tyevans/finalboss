"""
Shared utility for building consistent prompts across the system.

This module provides a standardized way to build prompts for LLM interactions,
ensuring consistency between ECS AI backends and regular inference services.
"""

from typing import Dict, List, Any, Optional
import json


class PromptBuilder:
    """Builds consistent prompts for LLM interactions."""
    
    @staticmethod
    def build_messages(
        agent_name: str,
        agent_description: Optional[str] = None,
        system_prompt: Optional[str] = None,
        user_message: str = "",
        context: Optional[Dict[str, Any]] = None,
        available_tools: Optional[List[Dict[str, Any]]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
        current_state: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, str]]:
        """
        Build a standardized message array for LLM interactions.
        
        Args:
            agent_name: Name of the agent
            agent_description: Description of the agent's role/purpose
            system_prompt: Custom system prompt from agent config
            user_message: The current user message/query
            context: Additional context (goals, environment, etc.)
            available_tools: List of available tools with their descriptions
            conversation_history: Previous messages in the conversation
            current_state: Current agent state (for ECS agents)
            
        Returns:
            List of message dictionaries with 'role' and 'content' keys
        """
        messages = []
        
        # Build system message
        system_content = PromptBuilder.build_system_prompt(
            agent_name=agent_name,
            agent_description=agent_description,
            system_prompt=system_prompt,
            available_tools=available_tools,
            current_state=current_state
        )
        
        messages.append({
            "role": "system",
            "content": system_content
        })
        
        # Add context as a system message if provided
        if context:
            context_content = PromptBuilder.build_context_prompt(context)
            if context_content:
                messages.append({
                    "role": "system",
                    "content": context_content
                })
        
        # Add conversation history
        if conversation_history:
            for msg in conversation_history:
                if isinstance(msg, dict) and "role" in msg and "content" in msg:
                    # Only add user and assistant messages from history
                    if msg["role"] in ["user", "assistant"]:
                        messages.append({
                            "role": msg["role"],
                            "content": msg["content"]
                        })
        
        # Add the current user message
        if user_message:
            messages.append({
                "role": "user",
                "content": user_message
            })
        
        return messages
    
    @staticmethod
    def build_system_prompt(
        agent_name: str,
        agent_description: Optional[str] = None,
        system_prompt: Optional[str] = None,
        available_tools: Optional[List[Dict[str, Any]]] = None,
        current_state: Optional[Dict[str, Any]] = None
    ) -> str:
        """Build a consistent system prompt."""
        
        parts = []
        
        # Agent identity
        identity = f"You are {agent_name}"
        if agent_description:
            identity += f", {agent_description}"
        parts.append(identity + ".")
        
        # Custom system prompt
        if system_prompt:
            parts.append("")
            parts.append(system_prompt)
        
        # Available tools
        if available_tools:
            parts.append("")
            parts.append(PromptBuilder.build_tools_prompt(available_tools))
        
        # Current state (for ECS agents)
        if current_state:
            parts.append("")
            parts.append("=== CURRENT STATE ===")
            parts.append(f"State: {current_state.get('state', 'unknown')}")
            if current_state.get('thought'):
                parts.append(f"Current thought: {current_state['thought']}")
            if current_state.get('action'):
                parts.append(f"Current action: {current_state['action']}")
            if current_state.get('confidence') is not None:
                parts.append(f"Confidence level: {current_state['confidence']}")
        
        return "\n".join(parts)
    
    @staticmethod
    def build_tools_prompt(available_tools: List[Dict[str, Any]]) -> str:
        """Build a consistent tools description prompt."""
        
        if not available_tools:
            return ""
        
        parts = ["=== AVAILABLE TOOLS ==="]
        parts.append("You have access to the following tools. Use them when needed to help answer questions or complete tasks.")
        
        for tool in available_tools:
            tool_name = tool.get('slug', tool.get('name', 'unknown'))
            display_name = tool.get('display_name', tool.get('name', tool_name))
            description = tool.get('description', tool.get('purpose', 'No description'))
            
            parts.append("")
            parts.append(f"TOOL: {tool_name}")
            if display_name != tool_name:
                parts.append(f"DISPLAY NAME: {display_name}")
            parts.append(f"PURPOSE: {description}")
            
            # Parameters
            params = tool.get('parameters', {})
            if isinstance(params, dict):
                # Handle both formats: direct properties or nested in properties key
                properties = params.get('properties', params)
                required = params.get('required', [])
                
                if properties:
                    parts.append("PARAMETERS:")
                    for param_name, param_info in properties.items():
                        if isinstance(param_info, dict):
                            param_type = param_info.get('type', 'any')
                            param_desc = param_info.get('description', '')
                            is_required = param_name in required
                            req_marker = " (required)" if is_required else " (optional)"
                            parts.append(f"  - {param_name} ({param_type}){req_marker}: {param_desc}")
            
            # Example usage
            example = tool.get('example')
            if not example:
                example = f"USE_TOOL: {tool_name}\nPARAMETERS: {{}}"
            parts.append(f"EXAMPLE:\n{example}")
        
        # Tool usage instructions
        parts.extend([
            "",
            "=== HOW TO USE TOOLS ===",
            "When you need to use a tool, use this format:",
            "",
            "USE_TOOL: tool_name",
            "PARAMETERS: {\"param1\": \"value1\", \"param2\": \"value2\"}",
            "",
            "Important:",
            "- Use the exact tool name (slug) shown after 'TOOL:' above",
            "- Parameters must be valid JSON",
            "- Only use parameters listed for each tool",
            "- You can call multiple tools in sequence if needed"
        ])
        
        return "\n".join(parts)
    
    @staticmethod
    def build_context_prompt(context: Dict[str, Any]) -> str:
        """Build a context prompt from various context sources."""
        
        if not context:
            return ""
        
        parts = ["=== CONTEXT ==="]
        
        # Handle different context keys
        for key, value in context.items():
            if key == "conversation_history":
                # Skip - handled separately in build_messages
                continue
            elif key == "goals" and value:
                parts.append(f"Goals: {json.dumps(value) if isinstance(value, (dict, list)) else str(value)}")
            elif key == "environment" and value:
                parts.append(f"Environment: {json.dumps(value) if isinstance(value, dict) else str(value)}")
            elif key == "memory" and value:
                parts.append(f"Memory: {json.dumps(value) if isinstance(value, (dict, list)) else str(value)}")
            elif key == "messages" and isinstance(value, dict):
                # Handle message context for ECS
                if value.get('has_unread'):
                    parts.append("You have unread messages")
                if value.get('recent'):
                    parts.append(f"Recent messages: {value['recent']}")
            elif key == "tasks" and isinstance(value, dict):
                # Handle task context with detailed formatting
                parts.append("=== TASK MANAGEMENT ===")
                
                # Current execution state
                parts.append(f"Current state: {value.get('execution_state', 'unknown')}")
                
                # Active task
                if value.get('active_task'):
                    active = value['active_task']
                    parts.append(f"Active task: '{active.get('title', 'Unknown')}' ({active.get('type', 'unknown')} - {active.get('priority', 'medium')})")
                    if active.get('description'):
                        parts.append(f"  Description: {active['description']}")
                
                # Pending tasks queue
                if value.get('pending_count', 0) > 0:
                    parts.append(f"Pending tasks: {value['pending_count']}")
                    if value.get('pending_tasks'):
                        for i, task in enumerate(value['pending_tasks'][:3], 1):  # Show first 3
                            parts.append(f"  {i}. {task.get('title', 'Untitled')} ({task.get('type', 'unknown')} - {task.get('priority', 'medium')})")
                        if len(value['pending_tasks']) > 3:
                            parts.append(f"  ... and {len(value['pending_tasks']) - 3} more")
                else:
                    parts.append("No pending tasks")
                
                # Subtask status
                if value.get('subtasks'):
                    subtasks = value['subtasks']
                    parts.append(f"Subtasks: {subtasks.get('completed_count', 0)}/{subtasks.get('total_count', 0)} completed")
                    if subtasks.get('failed_count', 0) > 0:
                        parts.append(f"  {subtasks['failed_count']} failed")
                
                # Task delegation capability
                if not value.get('can_delegate', True):
                    parts.append(f"Maximum delegation depth ({value.get('current_depth', 0)}/{value.get('max_depth', 5)}) reached")
                else:
                    parts.append(f"Can delegate tasks (depth: {value.get('current_depth', 0)}/{value.get('max_depth', 5)})")
                
                # Accumulated context keys (if any)
                if value.get('context_keys'):
                    parts.append(f"Available context keys: {', '.join(value['context_keys'][:5])}")
                    if len(value['context_keys']) > 5:
                        parts.append(f"  ... and {len(value['context_keys']) - 5} more")
                
                # Performance summary
                if value.get('performance'):
                    perf = value['performance']
                    if perf.get('tasks_completed', 0) + perf.get('tasks_failed', 0) > 0:
                        parts.append(f"Task performance: {perf.get('tasks_completed', 0)} completed, {perf.get('tasks_failed', 0)} failed (success rate: {perf.get('success_rate', 0):.1f}%)")
            elif value:  # Only add non-empty values
                parts.append(f"{key.replace('_', ' ').title()}: {json.dumps(value) if isinstance(value, (dict, list)) else str(value)}")
        
        return "\n".join(parts) if len(parts) > 1 else ""
    
    @staticmethod
    def format_tool_response(tool_name: str, result: Any, error: Optional[str] = None) -> str:
        """Format a tool execution result for inclusion in conversation."""
        
        if error:
            return f"Tool '{tool_name}' failed with error: {error}"
        
        if isinstance(result, dict):
            # Format structured results nicely
            formatted_parts = [f"Tool '{tool_name}' returned:"]
            for key, value in result.items():
                if isinstance(value, (dict, list)):
                    formatted_parts.append(f"  {key}: {json.dumps(value, indent=2)}")
                else:
                    formatted_parts.append(f"  {key}: {value}")
            return "\n".join(formatted_parts)
        else:
            return f"Tool '{tool_name}' returned: {result}"
    
    @staticmethod
    def extract_tool_calls(response: str) -> List[Dict[str, Any]]:
        """
        Extract tool calls from an LLM response.
        
        Handles both formats:
        1. USE_TOOL: tool_name\nPARAMETERS: {...}
        2. JSON with tool_calls array
        
        Returns:
            List of dicts with 'tool' and 'parameters' keys
        """
        tool_calls = []
        
        # Try to parse as JSON first (for structured responses)
        try:
            response_json = json.loads(response)
            if isinstance(response_json, dict):
                if 'tool_calls' in response_json:
                    # Handle tool_calls array
                    for tool in response_json['tool_calls']:
                        if isinstance(tool, str):
                            tool_calls.append({'tool': tool, 'parameters': {}})
                        elif isinstance(tool, dict):
                            tool_calls.append({
                                'tool': tool.get('tool', tool.get('name', '')),
                                'parameters': tool.get('parameters', {})
                            })
                return tool_calls
        except (json.JSONDecodeError, ValueError):
            pass
        
        # Parse USE_TOOL format
        lines = response.split('\n')
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if line.startswith('USE_TOOL:'):
                tool_name = line.replace('USE_TOOL:', '').strip()
                parameters = {}
                
                # Look for PARAMETERS on the next line
                if i + 1 < len(lines):
                    next_line = lines[i + 1].strip()
                    if next_line.startswith('PARAMETERS:'):
                        param_str = next_line.replace('PARAMETERS:', '').strip()
                        try:
                            parameters = json.loads(param_str)
                        except (json.JSONDecodeError, ValueError):
                            # Try to parse as a simple key=value format
                            pass
                
                tool_calls.append({'tool': tool_name, 'parameters': parameters})
                i += 2  # Skip the PARAMETERS line
            else:
                i += 1
        
        return tool_calls