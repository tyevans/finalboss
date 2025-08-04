"""Ollama AI backend implementation."""

import json
from typing import Dict, Any, List, Optional
from ...components.ai import AIComponent, AIState, GoalComponent, MemoryComponent
from ...components.identity import IdentityComponent
from ...components.inventory import InventoryComponent
from ...components.position import PositionComponent
from ...components.communication import MessageComponent
from ...core.entity import Entity
from ...core.component import ComponentManager
from ...utils import get_llm_client
from ...utils.logging_config import get_system_logger
from .base import AIBackend

logger = get_system_logger("AI.OllamaBackend")


class OllamaBackend(AIBackend):
    """AI backend using Ollama for decision making."""

    def __init__(self, name: str = "ollama", model: str = None):
        super().__init__(name)
        self.model = model or "qwen2.5-coder:32b"
        self.llm_client = None
        
    async def initialize(self) -> None:
        """Initialize the Ollama backend."""
        self.llm_client = get_llm_client()
        logger.info("Ollama backend initialized", model=self.model)

    async def supports_state(self, state: AIState) -> bool:
        """Check if this backend supports the given state."""
        # Ollama backend supports all states
        return True

    async def process_agent(
        self,
        entity: Entity,
        ai_component: AIComponent,
        identity: IdentityComponent,
        context: Dict[str, Any],
        component_manager: ComponentManager
    ) -> Dict[str, Any]:
        """Process an agent using Ollama."""
        try:
            # Build conversation context
            messages = await self._build_messages(
                entity, ai_component, identity, context, component_manager
            )
            
            # Get available tools
            available_tools = self._get_available_tools(context)
            
            # Make the LLM call
            response_data = await self.llm_client.chat_with_tools(
                messages=messages,
                available_tools=available_tools,
                temperature=ai_component.temperature
            )
            
            # Extract content from response if it's a dictionary
            if isinstance(response_data, dict) and 'content' in response_data:
                response_text = response_data['content']
            else:
                response_text = str(response_data)
            
            # Log the raw response for debugging
            logger.info(f"Raw LLM Response for {identity.name}:\n{response_text}")
            
            # Parse the response
            decision = await self._parse_response(response_text, ai_component.state)
            
            logger.debug(
                "Ollama backend decision made",
                agent_name=identity.name,
                current_state=ai_component.state.value,
                new_state=decision.get('new_state', ai_component.state).value,
                action=decision.get('action', 'none'),
                confidence=decision.get('confidence', 0.0)
            )
            
            return decision
            
        except Exception as e:
            logger.error(
                "Error in Ollama backend processing",
                agent_name=identity.name,
            )
            # Return a safe fallback decision
            return {
                'action': 'wait',
                'new_state': AIState.IDLE,
                'reasoning': f'Error occurred: {str(e)[:100]}',
                'confidence': 0.0
            }

    async def _build_messages(
        self,
        entity: Entity,
        ai_component: AIComponent,
        identity: IdentityComponent,
        context: Dict[str, Any],
        component_manager: ComponentManager
    ) -> List[Dict[str, str]]:
        """Build the conversation messages for the LLM."""
        
        # System message
        system_prompt = await self._build_system_prompt(identity, context)
        
        # User message with current context
        user_prompt = await self._build_user_prompt(ai_component, context, component_manager, entity)
        
        # Log the prompts for debugging
        logger.info(f"System Prompt for {identity.name}:\n{system_prompt}")
        logger.info(f"User Prompt for {identity.name}:\n{user_prompt}")
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        return messages

    async def _build_system_prompt(self, identity: IdentityComponent, context: Dict[str, Any]) -> str:
        """Build the system prompt for the agent."""
        
        prompt_parts = [
            f"You are {identity.name}, {identity.description}.",
            f"Agent type: {identity.agent_type}",
            "",
            "Your task is to make decisions based on your current situation.",
            "Respond with your decision in this JSON format:",
            "{",
            '  "action": "description of what you want to do",',
            '  "reasoning": "why you made this decision",',
            '  "confidence": 0.8,',
            '  "new_state": "thinking|acting|communicating|idle",',
            '  "message": "optional message to send",',
            '  "tool_calls": ["tool_name_1", "tool_name_2"]',
            "}",
            "",
            "States:",
            "- idle: doing nothing, waiting",
            "- thinking: considering options and planning",
            "- acting: taking physical action",
            "- communicating: talking to others",
            "",
        ]
        
        # Add MCP tools information if available
        available_tools = context.get('available_tools', {})
        if available_tools:
            prompt_parts.extend([
                "AVAILABLE MCP TOOLS:",
                "You have access to the following MCP (Model Context Protocol) tools:",
                ""
            ])
            
            # Group tools by category for better organization
            tools_by_category = {}
            for tool_name, tool_info in available_tools.items():
                category = tool_info.get('category', 'other')
                if category not in tools_by_category:
                    tools_by_category[category] = []
                tools_by_category[category].append((tool_name, tool_info))
            
            # Add each category
            for category, tools in tools_by_category.items():
                prompt_parts.append(f"{category.upper()} TOOLS:")
                for tool_name, tool_info in tools:
                    description = tool_info.get('description', 'No description')
                    server = tool_info.get('server', 'unknown')
                    usage_count = tool_info.get('usage_count', 0)
                    
                    prompt_parts.append(f"- {tool_name}: {description}")
                    prompt_parts.append(f"  Server: {server} | Usage: {usage_count} times")
                    
                    # Add parameter information if available
                    parameters = tool_info.get('parameters', {})
                    if parameters and isinstance(parameters, dict):
                        props = parameters.get('properties', {})
                        required = parameters.get('required', [])
                        if props:
                            param_strs = []
                            for param_name, param_info in props.items():
                                param_type = param_info.get('type', 'any')
                                is_required = param_name in required
                                req_marker = " (required)" if is_required else " (optional)"
                                param_strs.append(f"{param_name}: {param_type}{req_marker}")
                            prompt_parts.append(f"  Parameters: {', '.join(param_strs)}")
                
                prompt_parts.append("")
            
            # Add MCP server status
            mcp_servers = context.get('mcp_servers', {})
            if mcp_servers:
                prompt_parts.extend([
                    "MCP SERVER STATUS:",
                    ""
                ])
                for server_name, server_info in mcp_servers.items():
                    status = server_info.get('status', 'unknown')
                    tool_count = server_info.get('tool_count', 0)
                    status_icon = "✅" if status == 'connected' else "❌"
                    prompt_parts.append(f"{status_icon} {server_name}: {status} ({tool_count} tools)")
                prompt_parts.append("")
            
            prompt_parts.extend([
                "TOOL USAGE INSTRUCTIONS:",
                "- Include tool names in the 'tool_calls' array when you want to use them",
                "- Tools will be executed with appropriate parameters based on your action",
                "- Use tools strategically to accomplish your goals",
                "- Consider tool usage history when selecting tools",
                ""
            ])
        
        return "\n".join(prompt_parts)

    async def _build_user_prompt(
        self,
        ai_component: AIComponent,
        context: Dict[str, Any],
        component_manager: ComponentManager,
        entity: Entity
    ) -> str:
        """Build the user prompt with current context."""
        
        prompt_parts = [
            f"Current state: {ai_component.state.value}",
            f"Current thought: {ai_component.current_thought or 'None'}",
            f"Current action: {ai_component.current_action or 'None'}",
            f"Confidence level: {ai_component.confidence_level}",
            ""
        ]
        
        # Add context
        if 'position' in context:
            pos = context['position']
            prompt_parts.append(f"Position: ({pos['x']}, {pos['y']}, {pos['z']})")
        
        if 'inventory' in context:
            inv = context['inventory']
            prompt_parts.append(f"Inventory: {inv['items']} ({inv['used_capacity']}/{inv['capacity']})")
        
        if 'goals' in context:
            goals = context['goals']
            if goals.get('current'):
                prompt_parts.append(f"Current goals: {', '.join(goals['current'])}")
            if goals.get('completed', 0) > 0:
                prompt_parts.append(f"Completed goals: {goals['completed']}")
        
        if 'memory' in context:
            memory = context['memory']
            if memory.get('recent_events'):
                prompt_parts.append("Recent events:")
                for event in memory['recent_events']:
                    prompt_parts.append(f"- {event}")
        
        # Add MCP tool availability summary
        available_tools = context.get('available_tools', {})
        if available_tools:
            prompt_parts.append("")
            prompt_parts.append("AVAILABLE TOOLS SUMMARY:")
            
            # Group by category for overview
            tool_categories = {}
            for tool_name, tool_info in available_tools.items():
                category = tool_info.get('category', 'other')
                if category not in tool_categories:
                    tool_categories[category] = []
                tool_categories[category].append(tool_name)
            
            for category, tools in tool_categories.items():
                prompt_parts.append(f"- {category.title()}: {', '.join(tools)}")
            
            # Show recently used tools
            recent_tools = [
                (name, info['usage_count']) 
                for name, info in available_tools.items() 
                if info.get('usage_count', 0) > 0
            ]
            if recent_tools:
                recent_tools.sort(key=lambda x: x[1], reverse=True)
                top_tools = [name for name, count in recent_tools[:3]]
                prompt_parts.append(f"Recently used: {', '.join(top_tools)}")
        
        prompt_parts.append("")
        prompt_parts.append("What do you want to do next?")
        
        return "\n".join(prompt_parts)

    def _get_available_tools(self, context: Dict[str, Any]) -> List[str]:
        """Get list of available tools for this agent."""
        # Start with basic tools always available
        tools = [
            "view_inventory",
            "send_message", 
            "move"
        ]
        
        # Add inventory tools if agent has items
        inventory = context.get('inventory', {})
        items = inventory.get('items') if inventory else None
        if items and isinstance(items, list) and len(items) > 0:
            tools.extend(["view_other_inventory", "propose_trade"])
        
        # Add MCP tools from context
        available_tools = context.get('available_tools', {})
        if available_tools:
            mcp_tools = list(available_tools.keys())
            tools.extend(mcp_tools)
            logger.debug(
                "Added MCP tools to available tools",
                mcp_tool_count=len(mcp_tools),
                mcp_tools=mcp_tools
            )
        
        return tools

    async def _parse_response(self, response_text: str, current_state: AIState) -> Dict[str, Any]:
        """Parse the LLM response into a decision structure."""
        
        try:
            # Try to extract JSON from the response
            response_text = response_text.strip()
            
            # Handle markdown code blocks
            if '```json' in response_text:
                # Extract JSON from markdown code block
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                if end != -1:
                    json_text = response_text[start:end].strip()
                else:
                    # Fallback if closing ``` is missing
                    json_text = response_text[start:].strip()
            elif '{' in response_text and '}' in response_text:
                # Look for JSON block without markdown
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                json_text = response_text[start:end]
            else:
                # No JSON found, use fallback parsing
                return self._fallback_parse(response_text, current_state)
                
            parsed = json.loads(json_text)
            
            # Validate and convert state
            new_state_str = parsed.get('new_state', current_state.value)
            try:
                new_state = AIState(new_state_str)
            except ValueError:
                new_state = current_state
            
            # Ensure tool_calls is a list
            tool_calls = parsed.get('tool_calls', [])
            if not isinstance(tool_calls, list):
                tool_calls = []
            
            decision = {
                'action': parsed.get('action', 'wait'),
                'new_state': new_state,
                'reasoning': parsed.get('reasoning', 'No reasoning provided'),
                'confidence': float(parsed.get('confidence', 0.5)),
                'message': parsed.get('message'),
                'tool_calls': tool_calls
            }
            
            logger.debug(
                "Successfully parsed LLM response",
                action=decision['action'],
                new_state=decision['new_state'].value,
                tool_calls=decision['tool_calls'],
                confidence=decision['confidence']
            )
            
            return decision
                
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            logger.warning(
                "Failed to parse LLM response as JSON",
                response=response_text[:200],
                error=str(e)
            )
        
        # Fallback: simple text analysis
        return self._fallback_parse(response_text, current_state)

    def _fallback_parse(self, response_text: str, current_state: AIState) -> Dict[str, Any]:
        """Fallback parsing when JSON parsing fails."""
        
        response_lower = response_text.lower()
        
        # Determine action from keywords
        action = "wait"
        new_state = AIState.IDLE
        
        if any(word in response_lower for word in ["move", "go", "walk", "run"]):
            action = "move"
            new_state = AIState.ACTING
        elif any(word in response_lower for word in ["say", "tell", "ask", "speak", "talk"]):
            action = "communicate"
            new_state = AIState.COMMUNICATING
        elif any(word in response_lower for word in ["think", "consider", "plan", "decide"]):
            action = "think"
            new_state = AIState.THINKING
        elif any(word in response_lower for word in ["trade", "buy", "sell", "give"]):
            action = "trade"
            new_state = AIState.ACTING
        
        return {
            'action': action,
            'new_state': new_state,
            'reasoning': response_text[:200],  # Use first part of response as reasoning
            'confidence': 0.3,  # Lower confidence for fallback parsing
        }

    def get_required_tools(self) -> List[str]:
        """Get required tools for this backend."""
        return [
            "view_inventory",
            "send_message",
            "move",
            "view_other_inventory", 
            "propose_trade",
            "accept_trade"
        ]

    def get_priority(self) -> int:
        """Get priority of this backend."""
        return 10  # Higher than default


# For backward compatibility
OllamaAIBackend = OllamaBackend
