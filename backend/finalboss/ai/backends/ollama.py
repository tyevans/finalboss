"""Ollama AI backend implementation."""

import json
import re
from typing import Dict, Any, List, Optional
from ...ai.components import AIComponent, AIState, GoalComponent, MemoryComponent
from ...components.message import MessageComponent
from ...core.entity import Entity
from ...core.component import ComponentManager
from ...utils import get_llm_client
from ...utils.logging_config import get_system_logger
from ...utils.prompt_builder import PromptBuilder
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
        context: Dict[str, Any],
        component_manager: ComponentManager
    ) -> Dict[str, Any]:
        """Process an agent using Ollama."""
        try:
            # Get identity from context
            identity = context.get('identity', {})
            agent_name = identity.get('name', 'Agent')
            
            # Build conversation context
            messages = await self._build_messages(
                entity, ai_component, context, component_manager
            )
            
            # Get available tools
            available_tools = self._format_tools_for_llm(context)
            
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
            logger.debug(f"Raw LLM Response for {agent_name}: {response_text}")
            
            # Parse the response
            decision = await self._parse_response(response_text, ai_component.state, component_manager, entity)
            
            logger.debug(
                "Ollama backend decision made",
                agent_name=agent_name,
                current_state=ai_component.state.value,
                new_state=decision.get('new_state', ai_component.state).value,
                action=decision.get('action', 'none'),
                confidence=decision.get('confidence', 0.0)
            )
            
            return decision
            
        except Exception as e:
            logger.error(
                "Error in Ollama backend processing",
                agent_name=agent_name if 'agent_name' in locals() else 'Unknown',
                error=str(e)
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
        context: Dict[str, Any],
        component_manager: ComponentManager
    ) -> List[Dict[str, str]]:
        """Build the conversation messages for the LLM using industry-standard format."""
        
        # Extract identity info
        identity = context.get('identity', {})
        agent_name = identity.get('name', 'Agent')
        agent_description = identity.get('description')
        
        # Get system prompt from AI component config if available
        system_prompt = None
        if hasattr(ai_component, 'backend_config') and ai_component.backend_config:
            system_prompt = ai_component.backend_config.get('system_prompt')
        
        # If no custom system prompt, create one using industry-standard format
        if not system_prompt:
            system_prompt = f"""You are {agent_name}, an autonomous AI agent.
{f'Description: {agent_description}' if agent_description else ''}

Your current cognitive state: {ai_component.state.value}
You are capable of thinking, acting, communicating, and learning.

RESPONSE FORMAT:
You should think step-by-step about what to do, then provide a structured response.

First, explain your reasoning about the current situation.
Then, decide what action to take.
Finally, if you need to use tools or communicate, do so.

AVAILABLE STATES:
- idle: No active task, waiting for input
- thinking: Processing and planning
- acting: Executing actions or using tools
- communicating: Interacting with users or other agents
- learning: Absorbing new information

When you need to use a tool, use this exact format:
USE_TOOL: tool_name
PARAMETERS: {{"param1": "value1", "param2": "value2"}}

When communicating, provide natural conversational responses.
When thinking, show your reasoning process.
When acting, be clear about what you're doing.

Remember: You're an autonomous agent. Make decisions based on your goals and context."""
        
        messages = [{
            "role": "system",
            "content": system_prompt
        }]
        
        # Add available tools information if present
        tools_context = context.get('available_tools', {})
        if tools_context:
            tools_prompt = "\n\nAVAILABLE TOOLS:\n"
            for tool_name, tool_info in tools_context.items():
                tools_prompt += f"\nTOOL: {tool_name}"
                tools_prompt += f"\nPURPOSE: {tool_info.get('description', 'No description')}"
                
                # Add parameter information
                params = tool_info.get('parameters', {})
                if params:
                    if isinstance(params, dict) and 'properties' in params:
                        props = params['properties']
                        required = params.get('required', [])
                        if props:
                            tools_prompt += "\nPARAMETERS:"
                            for param_name, param_info in props.items():
                                req_marker = " (required)" if param_name in required else " (optional)"
                                param_type = param_info.get('type', 'any')
                                param_desc = param_info.get('description', '')
                                tools_prompt += f"\n  - {param_name}{req_marker}: {param_type}"
                                if param_desc:
                                    tools_prompt += f" - {param_desc}"
                
                # Add example if available
                if tool_info.get('example'):
                    tools_prompt += f"\nEXAMPLE:\n{tool_info['example']}"
                else:
                    tools_prompt += f"\nEXAMPLE:\nUSE_TOOL: {tool_name}\nPARAMETERS: {{}}"
                
                tools_prompt += "\n"
            
            messages.append({
                "role": "system",
                "content": tools_prompt
            })
        
        # Add agent state and context as system messages
        system_context_parts = []
        
        # Add current thought if present
        if ai_component.current_thought:
            system_context_parts.append(f"Your last thought: {ai_component.current_thought}")
        
        # Add goals
        goals = context.get('goals', {})
        if goals.get('current'):
            system_context_parts.append(f"Current goal: {goals['current']}")
        
        # Add agent state context as system message if we have any
        if system_context_parts:
            messages.append({
                "role": "system",
                "content": f"=== CURRENT STATE ===\n" + "\n".join(f"- {part}" for part in system_context_parts)
            })
        
        # Process messages and build conversation context
        message_comp = component_manager.get_component(entity.id, MessageComponent)
        has_new_user_message = False
        
        # First, process any pending messages from inbox to history
        if message_comp and message_comp.has_messages():
            # Process all pending messages and move them to history
            while message_comp.has_messages():
                new_message = message_comp.get_next_message()
                if new_message and new_message.sender == 'user':
                    has_new_user_message = True
        
        # Add conversation history (now includes any newly processed messages)
        if message_comp and message_comp.message_history:
            for msg in message_comp.message_history[-20:]:  # Last 20 messages for better context
                role = 'user' if msg.sender == 'user' else 'assistant'
                messages.append({
                    'role': role,
                    'content': msg.content
                })
        
        # If no recent user message in history, add a system prompt to guide the agent
        # Check if the last few messages contain any user input
        recent_user_messages = []
        if message_comp and message_comp.message_history:
            recent_user_messages = [
                msg for msg in message_comp.message_history[-5:] 
                if msg.sender == 'user'
            ]
        
        if not recent_user_messages:
            messages.append({
                "role": "system", 
                "content": "You are in autonomous mode. Consider your current state and goals, then decide what action to take. Think step-by-step about what you should do next."
            })
        
        logger.debug(f"Built {len(messages)} messages for {agent_name}")
        
        return messages

    def _format_tools_for_llm(self, context: Dict[str, Any]) -> List[str]:
        """Format available tools for the LLM."""
        tools = []
        
        # Add MCP tools from context
        available_tools = context.get('available_tools', {})
        if available_tools:
            tools.extend(list(available_tools.keys()))
        
        return tools

    async def _parse_response(
        self, 
        response_text: str, 
        current_state: AIState,
        component_manager: ComponentManager,
        entity: Entity
    ) -> Dict[str, Any]:
        """Parse the LLM response with robust pattern matching."""
        
        decision = {
            'action': 'continue',
            'new_state': current_state,
            'reasoning': '',
            'confidence': 0.7,
            'tool_calls': [],
            'response': None
        }
        
        # Extract reasoning (everything before tool calls or structured output)
        reasoning_match = re.search(r'^(.*?)(?:USE_TOOL:|```|{)', response_text, re.DOTALL)
        if reasoning_match:
            decision['reasoning'] = reasoning_match.group(1).strip()
        
        # Extract tool calls using improved pattern matching
        lines = response_text.split('\n')
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if line.startswith('USE_TOOL:'):
                tool_name = line.replace('USE_TOOL:', '').strip()
                
                # Look for PARAMETERS on the next line(s)
                parameters = {}
                if i + 1 < len(lines) and lines[i + 1].strip().startswith('PARAMETERS:'):
                    param_line = lines[i + 1].strip()
                    param_str = param_line.replace('PARAMETERS:', '').strip()
                    
                    # If it starts with { or [, try to parse as JSON
                    if param_str.startswith(('{', '[')):
                        # Continue reading lines until we have a complete JSON
                        complete_json = param_str
                        j = i + 2
                        
                        # Simple bracket counting to find complete JSON
                        open_braces = param_str.count('{') - param_str.count('}')
                        open_brackets = param_str.count('[') - param_str.count(']')
                        
                        while j < len(lines) and (open_braces > 0 or open_brackets > 0):
                            next_line = lines[j].strip()
                            if next_line and not next_line.startswith('USE_TOOL:'):
                                complete_json += next_line
                                open_braces += next_line.count('{') - next_line.count('}')
                                open_brackets += next_line.count('[') - next_line.count(']')
                                j += 1
                            else:
                                break
                        
                        try:
                            parameters = json.loads(complete_json)
                        except json.JSONDecodeError:
                            logger.warning(f"Failed to parse JSON parameters for tool {tool_name}: {complete_json}")
                            parameters = {}
                
                decision['tool_calls'].append(tool_name)
                if 'tool_parameters' not in decision:
                    decision['tool_parameters'] = {}
                decision['tool_parameters'][tool_name] = parameters
                
                i += 2  # Skip the PARAMETERS line
            else:
                i += 1
        
        # Try to extract JSON if present (for backward compatibility)
        json_match = re.search(r'```json\s*(.*?)\s*```', response_text, re.DOTALL)
        if not json_match:
            json_match = re.search(r'({[^}]+})', response_text)
        
        if json_match:
            try:
                json_data = json.loads(json_match.group(1))
                
                # Extract fields from JSON
                if 'action' in json_data:
                    action_str = json_data['action']
                    # Check for embedded USE_TOOL pattern
                    if isinstance(action_str, str) and action_str.startswith('USE_TOOL:'):
                        tool_name = action_str.replace('USE_TOOL:', '').strip()
                        if tool_name not in decision['tool_calls']:
                            decision['tool_calls'].append(tool_name)
                    else:
                        decision['action'] = action_str
                
                if 'new_state' in json_data:
                    state_str = json_data['new_state']
                    state_map = {
                        'idle': AIState.IDLE,
                        'thinking': AIState.THINKING,
                        'acting': AIState.ACTING,
                        'communicating': AIState.COMMUNICATING,
                        'learning': AIState.LEARNING,
                        'error': AIState.ERROR
                    }
                    decision['new_state'] = state_map.get(state_str, current_state)
                
                if 'confidence' in json_data:
                    decision['confidence'] = float(json_data['confidence'])
                
                if 'reasoning' in json_data and not decision['reasoning']:
                    decision['reasoning'] = json_data['reasoning']
                
                if 'response' in json_data:
                    decision['response'] = json_data['response']
                
                # Handle tool_calls in JSON
                if 'tool_calls' in json_data and isinstance(json_data['tool_calls'], list):
                    for tool in json_data['tool_calls']:
                        if tool not in decision['tool_calls']:
                            decision['tool_calls'].append(tool)
                
                # Handle tools array with parameters
                if 'tools' in json_data and isinstance(json_data['tools'], list):
                    for tool_item in json_data['tools']:
                        if isinstance(tool_item, dict) and 'name' in tool_item:
                            tool_name = tool_item['name']
                            if tool_name not in decision['tool_calls']:
                                decision['tool_calls'].append(tool_name)
                            if 'parameters' in tool_item:
                                if 'tool_parameters' not in decision:
                                    decision['tool_parameters'] = {}
                                decision['tool_parameters'][tool_name] = tool_item['parameters']
                        elif isinstance(tool_item, str):
                            if tool_item not in decision['tool_calls']:
                                decision['tool_calls'].append(tool_item)
                
            except json.JSONDecodeError:
                logger.debug("No valid JSON found in response, using text analysis")
        
        # Infer state from response content if not explicitly set
        if decision['new_state'] == current_state:
            response_lower = response_text.lower()
            
            if decision['tool_calls']:
                decision['new_state'] = AIState.ACTING
            elif any(word in response_lower for word in ['think', 'consider', 'analyze', 'plan']):
                decision['new_state'] = AIState.THINKING
            elif any(word in response_lower for word in ['say', 'tell', 'respond', 'answer', 'ask']):
                decision['new_state'] = AIState.COMMUNICATING
            elif any(word in response_lower for word in ['learn', 'remember', 'understand']):
                decision['new_state'] = AIState.LEARNING
            elif any(word in response_lower for word in ['wait', 'idle', 'nothing']):
                decision['new_state'] = AIState.IDLE
        
        # Set action based on state if not set
        if decision['action'] == 'continue':
            if decision['tool_calls']:
                decision['action'] = f"execute_tools"
            elif decision['new_state'] == AIState.THINKING:
                decision['action'] = 'think'
            elif decision['new_state'] == AIState.COMMUNICATING:
                decision['action'] = 'communicate'
            elif decision['new_state'] == AIState.ACTING:
                decision['action'] = 'act'
        
        # Handle agent output - ALWAYS display agent thoughts and responses
        message_comp = component_manager.get_component(entity.id, MessageComponent)
        if message_comp:
            # Determine what content to display
            display_content = None
            metadata = {}
            
            # Check if responding to user message
            if message_comp.has_messages():
                last_message = message_comp.inbox[-1]
                metadata = last_message.metadata.copy() if last_message.metadata else {}
                
                # If agent is communicating, create a clean response
                if current_state == AIState.COMMUNICATING or decision['new_state'] == AIState.COMMUNICATING:
                    if not decision.get('response'):
                        # Remove tool calls and JSON from response
                        clean_response = re.sub(r'USE_TOOL:.*?PARAMETERS:.*?(?=\n\n|\Z)', '', response_text, flags=re.DOTALL)
                        clean_response = re.sub(r'```json.*?```', '', clean_response, flags=re.DOTALL)
                        clean_response = re.sub(r'{[^}]+}', '', clean_response)
                        decision['response'] = clean_response.strip()
                    
                    display_content = decision.get('response')
                    message_comp.clear_inbox()
            
            # For autonomous operation or when no specific response, show reasoning/thoughts
            if not display_content and decision.get('reasoning'):
                display_content = decision['reasoning']
                metadata['autonomous'] = True
                metadata['action'] = decision.get('action', 'thinking')
                metadata['state'] = decision.get('new_state', current_state).value if hasattr(decision.get('new_state', current_state), 'value') else str(decision.get('new_state', current_state))
                
                # Add tool execution info if present
                if decision.get('tool_calls'):
                    metadata['tools_used'] = decision['tool_calls']
            
            # Always display agent output if we have content
            if display_content and display_content.strip():
                # Ensure session metadata is preserved for WebSocket streaming
                if not metadata.get('session_id'):
                    # Try to get session_id from recent message history or component state
                    if hasattr(message_comp, 'message_history') and message_comp.message_history:
                        for msg in reversed(message_comp.message_history[-5:]):
                            if msg.metadata and msg.metadata.get('session_id'):
                                metadata['session_id'] = msg.metadata['session_id']
                                break
                
                message_comp.send_message(
                    content=display_content,
                    metadata=metadata
                )
                logger.info(f"Added agent output to outbox: {display_content[:100]}...")
                
                # Log what type of output this is
                if metadata.get('autonomous'):
                    logger.debug(f"Displaying autonomous agent output: {metadata.get('action', 'thinking')}")
                else:
                    logger.debug("Displaying response to user message")
            else:
                logger.debug("No agent output to display")
        
        # Ensure reasoning is not empty
        if not decision['reasoning']:
            decision['reasoning'] = response_text[:200] if len(response_text) > 200 else response_text
        
        return decision

    def get_required_tools(self) -> List[str]:
        """Ollama backend can use any available tools."""
        return []

    def get_priority(self) -> int:
        """High priority - preferred backend when available."""
        return 10