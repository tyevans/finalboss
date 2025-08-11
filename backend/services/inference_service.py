"""
Service for handling inference requests with different backend types.
"""

import asyncio
import json
import logging
import ollama
from typing import Dict, Any, Optional, Tuple, List
from sqlalchemy.orm import Session
from uuid import UUID

from models.inference_backend import InferenceBackend, BackendType, OllamaBackendConfig
from models.backend_configs import (
    DeepSeekBackendConfig, GeminiBackendConfig, GrokBackendConfig, AnthropicBackendConfig
)
from models.agent import Agent
from models.tool import Tool, ToolType
from models.agent_tool import AgentTool
from schemas.agent_query import AgentQueryRequest
from finalboss.utils.llm_client import OllamaClient
from finalboss.utils.openai_client import OpenAIClient
from services.tool_service import ToolService

logger = logging.getLogger(__name__)


class InferenceService:
    """Service for handling inference requests with different backend types."""
    
    def __init__(self, db: Session):
        self.db = db
        self._ollama_clients: Dict[str, OllamaClient] = {}
        self._openai_clients: Dict[str, OpenAIClient] = {}
        self.tool_service = ToolService(db)
    
    async def process_query(
        self, 
        agent: Agent, 
        backend: InferenceBackend, 
        request: AgentQueryRequest
    ) -> Tuple[str, Optional[int], Optional[float]]:
        """
        Process an inference query with the appropriate backend.
        
        Returns:
            Tuple of (response_text, tokens_used, cost)
        """
        if backend.backend_type == BackendType.OLLAMA:
            return await self._process_ollama_query(agent, backend, request)
        elif backend.backend_type == BackendType.OPENAI:
            return await self._process_openai_query(agent, backend, request)
        elif backend.backend_type == BackendType.DUMMY:
            return await self._process_dummy_query(agent, backend, request)
        else:
            # For other backends (DeepSeek, etc.), return a placeholder
            # These would need their own implementations
            return await self._process_placeholder_query(agent, backend, request)
    
    async def _process_ollama_query(
        self, 
        agent: Agent, 
        backend: InferenceBackend, 
        request: AgentQueryRequest
    ) -> Tuple[str, Optional[int], Optional[float]]:
        """Process query using Ollama backend."""
        
        try:
            # Get Ollama configuration
            config = self.db.query(OllamaBackendConfig).filter(
                OllamaBackendConfig.inference_backend_id == backend.id
            ).first()
            
            if not config:
                raise ValueError(f"No configuration found for Ollama backend {backend.name}")
            
            # Get or create Ollama client for this backend
            client_key = f"{config.base_url}_{config.model_name}"
            if client_key not in self._ollama_clients:
                logger.info(f"Creating new Ollama client for {config.base_url} with model {config.model_name}")
                self._ollama_clients[client_key] = OllamaClient(
                    host=config.base_url,
                    model=config.model_name
                )
            
            client = self._ollama_clients[client_key]
            
            # Get available tools for the agent
            available_tools = self.tool_service.get_available_tools_for_agent(agent.id)
            formatted_tools = self._format_tools_for_ollama(available_tools)
            
            # Build messages with tool context
            messages = self._build_messages(agent, request, formatted_tools)
            logger.info(f"Built messages for agent {agent.name}: {len(messages)} messages")
            logger.info(f"Messages: {messages}")
            # Extract temperature from config or request
            temperature = float(request.temperature) if request.temperature else float(config.temperature or "0.7")
            
            # Make the inference call
            if request.stream:
                # For streaming, we would need to implement streaming response
                # For now, just use regular chat
                logger.info(f"Processing query for agent {agent.name} with streaming (using regular chat)")
                response_text = await client.chat(messages, temperature)
            else:
                logger.info(f"Processing query for agent {agent.name}")
                response_text = await client.chat(messages, temperature)
            
            # Calculate tokens used (rough estimation)
            input_tokens = sum(len(msg["content"].split()) for msg in messages)
            output_tokens = len(response_text.split())
            total_tokens = input_tokens + output_tokens
            
            # Calculate cost (placeholder - would depend on the model)
            cost = total_tokens * 0.0001  # Example cost per token
            
            logger.info(f"Successfully processed query for agent {agent.name}. Tokens: {total_tokens}, Cost: {cost}")
            logger.info(f"Response text: {response_text}...")  # Log first 100 chars
            return response_text, total_tokens, cost
            
        except Exception as e:
            logger.error(f"Ollama inference failed for agent {agent.name}: {str(e)}")
            raise RuntimeError(f"Ollama inference failed: {str(e)}")
    
    async def _process_openai_query(
        self, 
        agent: Agent, 
        backend: InferenceBackend, 
        request: AgentQueryRequest
    ) -> Tuple[str, Optional[int], Optional[float]]:
        """Process query using OpenAI backend."""
        
        try:
            # Get OpenAI configuration
            from models.inference_backend import OpenAIBackendConfig
            config = self.db.query(OpenAIBackendConfig).filter(
                OpenAIBackendConfig.inference_backend_id == backend.id
            ).first()
            
            if not config:
                raise ValueError(f"No configuration found for OpenAI backend {backend.name}")
            
            # Get or create OpenAI client for this backend
            client_key = f"{config.api_key[:10]}_{config.model_name}"  # Use partial key for identification
            if client_key not in self._openai_clients:
                logger.info(f"Creating new OpenAI client with model {config.model_name}")
                self._openai_clients[client_key] = OpenAIClient(
                    api_key=config.api_key,
                    model=config.model_name
                )
            
            client = self._openai_clients[client_key]
            
            # Get available tools for the agent
            available_tools = self.tool_service.get_available_tools_for_agent(agent.id)
            formatted_tools = self._format_tools_for_openai(available_tools)
            
            # Build messages with tool context
            messages = self._build_messages(agent, request, formatted_tools)
            logger.info(f"Built messages for agent {agent.name}: {len(messages)} messages")
            
            # Extract temperature from config or request
            temperature = float(request.temperature) if request.temperature else float(config.temperature or "0.7")
            
            # Make the inference call
            if request.stream:
                # For streaming, we would need to implement streaming response
                # For now, just use regular chat
                logger.info(f"Processing query for agent {agent.name} with streaming (using regular chat)")
                response_text = await client.chat(messages, temperature)
            else:
                logger.info(f"Processing query for agent {agent.name}")
                response_text = await client.chat(messages, temperature)
            
            # Calculate tokens used (rough estimation)
            input_tokens = sum(len(msg["content"].split()) for msg in messages)
            output_tokens = len(response_text.split())
            total_tokens = input_tokens + output_tokens
            
            # Calculate cost based on OpenAI pricing (approximate)
            # These are rough estimates and should be updated with actual pricing
            if "gpt-4" in config.model_name:
                cost = (input_tokens * 0.00003) + (output_tokens * 0.00006)  # GPT-4 pricing
            else:
                cost = (input_tokens * 0.0000015) + (output_tokens * 0.000002)  # GPT-3.5 pricing
            
            logger.info(f"Successfully processed query for agent {agent.name}. Tokens: {total_tokens}, Cost: {cost}")
            return response_text, total_tokens, cost
            
        except Exception as e:
            logger.error(f"OpenAI inference failed for agent {agent.name}: {str(e)}")
            raise RuntimeError(f"OpenAI inference failed: {str(e)}")

    async def _process_dummy_query(
        self, 
        agent: Agent, 
        backend: InferenceBackend, 
        request: AgentQueryRequest
    ) -> Tuple[str, Optional[int], Optional[float]]:
        """Process query using dummy backend for testing."""
        
        # Get dummy configuration if available
        from models.inference_backend import DummyBackendConfig
        config = self.db.query(DummyBackendConfig).filter(
            DummyBackendConfig.inference_backend_id == backend.id
        ).first()
        
        # Simulate processing delay
        delay_ms = config.response_delay_ms if config else 1000
        await asyncio.sleep(delay_ms / 1000.0)
        
        # Generate dummy response
        response_text = config.default_response if config else f"Dummy response from {agent.name} using {backend.name}: {request.message}"
        
        # Simulate token usage
        tokens_used = len(request.message.split()) + len(response_text.split())
        cost = tokens_used * 0.001  # Mock cost
        
        return response_text, tokens_used, cost
    
    async def _process_placeholder_query(
        self, 
        agent: Agent, 
        backend: InferenceBackend, 
        request: AgentQueryRequest
    ) -> Tuple[str, Optional[int], Optional[float]]:
        """Placeholder for other backend types that aren't implemented yet."""
        
        await asyncio.sleep(0.1)  # Small delay to simulate processing
        
        response_text = f"Placeholder response from {agent.name} using {backend.name} ({backend.backend_type}): {request.message}"
        tokens_used = len(request.message.split()) + len(response_text.split())
        cost = tokens_used * 0.001  # Mock cost
        
        return response_text, tokens_used, cost
    
    def _build_messages(self, agent: Agent, request: AgentQueryRequest, available_tools: Optional[Dict[str, Any]] = None) -> list[dict[str, str]]:
        """Build message array for the inference request."""
        
        messages = []
        
        # Add system message with agent context
        system_content = f"You are {agent.name}"
        if agent.description:
            system_content += f", {agent.description}"
        
        # Check if there's a system prompt in the agent config
        if agent.config and isinstance(agent.config, dict):
            system_prompt = agent.config.get('system_prompt')
            if system_prompt:
                system_content += f"\n\n{system_prompt}"
        
        # Add available tools to system prompt with detailed instructions
        if available_tools and available_tools.get('tools'):
            tools_list = available_tools['tools']
            if tools_list:
                system_content += "\n\n=== AVAILABLE TOOLS ==="
                system_content += "\nYou have access to the following tools. Use them actively to gather information before providing responses."
                system_content += "\n\nIMPORTANT RESEARCH METHODOLOGY:"
                system_content += "\n- When asked a question, gather relevant information using multiple tools BEFORE answering"
                system_content += "\n- Make follow-up tool calls to verify information or gather additional context"
                system_content += "\n- Continue using tools until you have sufficient supporting information"
                system_content += "\n- Don't rely on your training data alone - use tools to get current, accurate information"
                system_content += "\n- If initial search results are insufficient, try different search terms or additional tools"
                system_content += "\n- Cross-reference information from multiple sources when possible"
                
                for tool in tools_list:
                    tool_name = tool['name']  # This should be the slug (e.g., "web-search")
                    display_name = tool.get('display_name', tool_name)  # Human readable name
                    system_content += f"\n\nTOOL: {tool_name}"
                    system_content += f"\nDISPLAY NAME: {display_name}"
                    system_content += f"\nPURPOSE: {tool.get('purpose', tool.get('description', 'Tool functionality'))}"
                    
                    # Display parameters in simple format
                    params = tool.get('parameters', {})
                    if params.get('required'):
                        system_content += "\nREQUIRED:"
                        for param in params['required']:
                            param_desc = param.get('description', '')
                            system_content += f"\n  - {param['name']} ({param['type']}): {param_desc}"
                    
                    if params.get('optional'):
                        system_content += "\nOPTIONAL:"
                        for param in params['optional']:
                            param_desc = param.get('description', '')
                            default = f", default: {param['default']}" if 'default' in param else ""
                            system_content += f"\n  - {param['name']} ({param['type']}): {param_desc}{default}"
                    
                    default_example = f"USE_TOOL: {tool_name}\nPARAMETERS: {{}}"
                    system_content += f"\nEXAMPLE:\n{tool.get('example', default_example)}"
                
                system_content += "\n\n=== HOW TO USE TOOLS ==="
                system_content += "\nWhen you need to use a tool, use this simple format:"
                system_content += "\n\nUSE_TOOL: tool_slug"
                system_content += "\nPARAMETERS: {\"param1\": \"value1\", \"param2\": \"value2\"}"
                system_content += "\n\nThat's it! Just two lines:"
                system_content += "\n1. USE_TOOL: followed by the EXACT tool slug shown after 'TOOL:' above"
                system_content += "\n2. PARAMETERS: followed by JSON with your parameters"
                
                system_content += "\n\nCRITICAL - USE THE SLUG, NOT THE DISPLAY NAME:"
                system_content += "\n- ✅ CORRECT: USE_TOOL: web-search (this is the slug)"
                system_content += "\n- ❌ WRONG: USE_TOOL: Web Search (this is the display name)"
                system_content += "\n- ✅ CORRECT: USE_TOOL: web-fetch (this is the slug)"
                system_content += "\n- ❌ WRONG: USE_TOOL: Web Fetch (this is the display name)"
                system_content += "\n\nREMEMBER:"
                system_content += "\n- Tool slugs are lowercase with hyphens (web-search, web-fetch)"
                system_content += "\n- Display names have spaces and capitals (Web Search, Web Fetch)"
                system_content += "\n- ALWAYS use the slug in USE_TOOL commands"
                system_content += "\n- Use valid JSON for parameters"
                system_content += "\n- Only use parameters listed above for each tool"
                system_content += "\n- Use EXACT parameter names as shown (e.g., 'title' not 'task_name')"
                system_content += "\n- Parameter names are case-sensitive"
                
                system_content += "\n\n=== MULTI-STAGE INFORMATION GATHERING WORKFLOW ==="
                system_content += "\nUse a strategic, sequential approach to tool usage:"
                system_content += "\n\nSTAGE 1 - INITIAL RECONNAISSANCE:"
                system_content += "\n• Start with 1-2 targeted tool calls to understand the landscape"
                system_content += "\n• Don't try to use every tool at once - be strategic"
                system_content += "\n• Analyze initial results to plan your next moves"
                system_content += "\n\nSTAGE 2 - FOCUSED INVESTIGATION:"
                system_content += "\n• Based on Stage 1 findings, make follow-up tool calls"
                system_content += "\n• Dig deeper into promising leads from your initial search"
                system_content += "\n• Each tool call should build upon what you learned previously"
                system_content += "\n\nSTAGE 3 - VERIFICATION & COMPLETION:"
                system_content += "\n• Cross-reference information from multiple sources if needed"
                system_content += "\n• Fill any remaining gaps with targeted searches"
                system_content += "\n• Ensure you have sufficient evidence before responding"
                system_content += "\n\nEXAMPLE MULTI-STAGE APPROACH:"
                system_content += "\nUser asks: \"What's the latest on company X's new AI product?\""
                system_content += "\n\nStage 1: USE_TOOL: web-search → Search \"company X AI product 2024\""
                system_content += "\n[Analyze results: Found product name and launch announcement]"
                system_content += "\n\nStage 2: USE_TOOL: web-fetch → Get details from the official announcement"
                system_content += "\n[Analyze: Got features, but missing reception info]"
                system_content += "\n\nStage 3: USE_TOOL: web-search → Search \"[product name] reviews feedback\""
                system_content += "\n[Now have comprehensive info to provide complete answer]"
                system_content += "\n\nKEY PRINCIPLES:"
                system_content += "\n• SEQUENTIAL not SIMULTANEOUS - Let each tool call inform the next"
                system_content += "\n• BUILD UPON PREVIOUS RESULTS - Use findings to refine subsequent searches"
                system_content += "\n• QUALITY OVER QUANTITY - Better to make fewer, well-targeted calls"
                system_content += "\n• ANALYZE BETWEEN CALLS - Don't just execute tools blindly"
                system_content += "\n\nCONFIDENCE BUILDING:"
                system_content += "\n• Low confidence = Plan your next tool call based on what you've learned"
                system_content += "\n• High confidence = You have sufficient evidence from your multi-stage approach"
                system_content += "\n• Always explain your reasoning and cite sources from your research"
        
        messages.append({
            "role": "system",
            "content": system_content
        })
        
        # Add any context from the request
        if request.context:
            # Handle conversation history if present
            if isinstance(request.context, dict) and "conversation_history" in request.context:
                conversation_history = request.context["conversation_history"]
                if isinstance(conversation_history, list):
                    for msg in conversation_history:
                        if isinstance(msg, dict) and "role" in msg and "content" in msg:
                            messages.append({
                                "role": msg["role"],
                                "content": msg["content"]
                            })
            
            # Handle other context
            context_content = "Context: "
            if isinstance(request.context, dict):
                context_parts = []
                for key, value in request.context.items():
                    if key != "conversation_history":  # Skip conversation history as it's already added
                        context_parts.append(f"{key}: {value}")
                if context_parts:
                    context_content += "; ".join(context_parts)
                    messages.append({
                        "role": "system", 
                        "content": context_content
                    })
            else:
                context_content += str(request.context)
                messages.append({
                    "role": "system", 
                    "content": context_content
                })
        
        # Always add the user message - this ensures the LLM knows what's being asked
        # Even if there's conversation history, we need the current request to be clear
        messages.append({
            "role": "user",
            "content": request.message
        })
        
        return messages
    
    def _format_tools_for_ollama(self, tools: List[Tool]) -> Dict[str, Any]:
        """Format tools for use by Ollama backend with simple, clear structure."""
        if not tools:
            return {"tools": []}
        
        formatted_tools = []
        tool_definitions = {}
        
        for tool in tools:
            # Create simple tool definition optimized for LLM understanding
            tool_def = {
                "name": tool.slug,  # Use slug as the tool identifier (e.g., "web-search")
                "display_name": tool.name,  # Keep display name for reference (e.g., "Web Search") 
                "purpose": self._create_simple_tool_purpose(tool),
                "parameters": self._create_simple_parameter_list(tool.input_schema),
                "example": self._create_tool_usage_example(tool)
            }
            
            # Add execution information for different tool types
            if tool.tool_type == ToolType.BUILT_IN:
                tool_def["execution_type"] = "builtin"
                # Get built-in tool details
                from models.tool import BuiltInTool
                builtin_config = self.db.query(BuiltInTool).filter(
                    BuiltInTool.tool_id == tool.id
                ).first()
                if builtin_config:
                    tool_def["implementation_class"] = builtin_config.implementation_class
                    tool_def["module_path"] = builtin_config.module_path
                    
            elif tool.tool_type == ToolType.MCP:
                tool_def["execution_type"] = "mcp"
                # Get MCP tool details
                from models.mcp_server import MCPTool
                mcp_tool = self.db.query(MCPTool).filter(MCPTool.tool_id == tool.id).first()
                if mcp_tool:
                    tool_def["mcp_server_id"] = str(mcp_tool.mcp_server_id)
                    tool_def["mcp_tool_name"] = mcp_tool.mcp_tool_name
                    
            else:
                tool_def["execution_type"] = "external"
            
            formatted_tools.append(tool_def)
            tool_definitions[tool.slug] = tool_def
        
        return {
            "tools": formatted_tools,
            "tool_definitions": tool_definitions,
            "available_tool_names": [tool.slug for tool in tools]
        }
    
    def _create_simple_tool_purpose(self, tool: Tool) -> str:
        """Create a simple, one-line purpose statement for the tool."""
        # Extract core purpose from description or infer from name
        if "web" in tool.slug.lower():
            if "fetch" in tool.slug.lower():
                return "Get content from web pages"
            elif "search" in tool.slug.lower():
                return "Search the internet"
        elif "file" in tool.slug.lower():
            return "Work with files"
        elif "code" in tool.slug.lower():
            return "Execute or analyze code"
        elif "database" in tool.slug.lower():
            return "Query database"
        elif "email" in tool.slug.lower():
            return "Send emails"
        else:
            # Use first sentence of description or fallback
            desc = tool.description or f"Use {tool.name}"
            return desc.split('.')[0]
    
    def _create_simple_parameter_list(self, input_schema: Any) -> Dict[str, Any]:
        """Create a simple parameter list that's easy for LLMs to understand."""
        if not input_schema or not isinstance(input_schema, dict):
            return {"required": [], "optional": []}
        
        required_params = []
        optional_params = []
        
        if "properties" in input_schema:
            properties = input_schema["properties"]
            required = input_schema.get("required", [])
            
            for prop_name, prop_def in properties.items():
                param_info = {
                    "name": prop_name,
                    "type": prop_def.get("type", "string"),
                    "description": prop_def.get("description", "")
                }
                
                # Add default value if present
                if "default" in prop_def:
                    param_info["default"] = prop_def["default"]
                
                if prop_name in required:
                    required_params.append(param_info)
                else:
                    optional_params.append(param_info)
        
        return {
            "required": required_params,
            "optional": optional_params
        }
    
    def _create_tool_usage_example(self, tool: Tool) -> str:
        """Create a simple usage example for the tool."""
        # Create example parameters based on schema
        example_params = {}
        
        if tool.input_schema and isinstance(tool.input_schema, dict):
            properties = tool.input_schema.get("properties", {})
            required = tool.input_schema.get("required", [])
            
            for prop_name, prop_def in properties.items():
                if prop_name in required:
                    prop_type = prop_def.get("type", "string")
                    if prop_type == "string":
                        if "url" in prop_name.lower():
                            example_params[prop_name] = "https://example.com"
                        elif "query" in prop_name.lower():
                            example_params[prop_name] = "search query"
                        elif "file" in prop_name.lower():
                            example_params[prop_name] = "filename.txt"
                        else:
                            example_params[prop_name] = "value"
                    elif prop_type == "integer":
                        example_params[prop_name] = 10
                    elif prop_type == "boolean":
                        example_params[prop_name] = True
        
        params_str = json.dumps(example_params) if example_params else "{}"
        return f"USE_TOOL: {tool.slug}\nPARAMETERS: {params_str}"
    
    def _format_tools_for_openai(self, tools: List[Tool]) -> Dict[str, Any]:
        """Format tools for use by OpenAI backend in function calling format."""
        if not tools:
            return {"tools": []}
        
        formatted_tools = []
        tool_definitions = {}
        
        for tool in tools:
            # Create OpenAI function definition
            function_def = {
                "name": tool.slug,
                "description": self._create_simple_tool_purpose(tool),
                "parameters": self._convert_schema_to_openai_format(tool.input_schema)
            }
            
            tool_def = {
                "type": "function",
                "function": function_def,
                # Fields needed for system prompt construction
                "name": tool.slug,  # Use slug as the tool identifier (e.g., "web-search")
                "display_name": tool.name,  # Keep display name for reference (e.g., "Web Search")
                "purpose": self._create_simple_tool_purpose(tool),
                "parameters": self._create_simple_parameter_list(tool.input_schema),
                "example": self._create_tool_usage_example(tool),
                # Additional metadata for internal use
                "tool_id": str(tool.id),
                "tool_type": tool.tool_type.value,
                "category": tool.category.value,
                "requires_auth": tool.requires_auth,
                "timeout_seconds": tool.timeout_seconds,
                "supports_streaming": tool.supports_streaming,
                "is_async": tool.is_async,
                "estimated_cost_per_use": tool.estimated_cost_per_use
            }
            
            formatted_tools.append(tool_def)
            tool_definitions[tool.slug] = tool_def
        
        return {
            "tools": formatted_tools,
            "tool_definitions": tool_definitions,
            "available_tool_names": [tool.slug for tool in tools]
        }
    
    def _convert_schema_to_openai_format(self, input_schema: Any) -> Dict[str, Any]:
        """Convert input schema to OpenAI function parameters format."""
        if not input_schema:
            return {
                "type": "object",
                "properties": {},
                "required": []
            }
        
        if isinstance(input_schema, dict) and "properties" in input_schema:
            return {
                "type": "object",
                "properties": input_schema["properties"],
                "required": input_schema.get("required", [])
            }
        
        # Default fallback
        return {
            "type": "object",
            "properties": {
                "params": {
                    "type": "string",
                    "description": "Parameters for the tool"
                }
            },
            "required": ["params"]
        }
    
    async def health_check(self, backend: InferenceBackend) -> bool:
        """
        Check if a backend is healthy and responding.
        
        Returns:
            True if backend is healthy, False otherwise
        """
        try:
            if backend.backend_type == BackendType.OLLAMA:
                return await self._health_check_ollama(backend)
            elif backend.backend_type == BackendType.DUMMY:
                return True  # Dummy backend is always healthy
            else:
                # For other backends, implement specific health checks
                return False
        except Exception:
            return False
    
    async def _health_check_ollama(self, backend: InferenceBackend) -> bool:
        """Health check for Ollama backend."""
        try:
            config = self.db.query(OllamaBackendConfig).filter(
                OllamaBackendConfig.inference_backend_id == backend.id
            ).first()
            
            if not config:
                return False
            
            # Create a temporary client for health check
            client = ollama.AsyncClient(host=config.base_url)
            
            # Try to list models to check if server is responding
            response = await client.list()
            return True
            
        except Exception:
            return False
    
    async def cleanup(self):
        """Clean up resources."""
        for client in self._ollama_clients.values():
            await client.close()
        self._ollama_clients.clear()
        
        for client in self._openai_clients.values():
            await client.close()
        self._openai_clients.clear()
    
    async def stream_query(
        self, 
        agent: Agent, 
        backend: InferenceBackend, 
        request: AgentQueryRequest
    ):
        """Stream query response from an inference backend."""
        if backend.backend_type == BackendType.OLLAMA:
            async for chunk in self._stream_ollama_query(agent, backend, request):
                yield chunk
        elif backend.backend_type == BackendType.OPENAI:
            async for chunk in self._stream_openai_query(agent, backend, request):
                yield chunk
        else:
            # For non-streaming backends, yield the full response as one chunk
            response_text, _, _ = await self.process_query(agent, backend, request)
            yield response_text
    
    async def _stream_ollama_query(
        self, 
        agent: Agent, 
        backend: InferenceBackend, 
        request: AgentQueryRequest
    ):
        """Stream query using Ollama backend."""
        try:
            # Get Ollama configuration
            config = self.db.query(OllamaBackendConfig).filter(
                OllamaBackendConfig.inference_backend_id == backend.id
            ).first()
            
            if not config:
                raise ValueError(f"No configuration found for Ollama backend {backend.name}")
            
            # Get or create Ollama client for this backend
            client_key = f"{config.base_url}_{config.model_name}"
            if client_key not in self._ollama_clients:
                logger.info(f"Creating new Ollama client for streaming: {config.base_url} with model {config.model_name}")
                self._ollama_clients[client_key] = OllamaClient(
                    host=config.base_url,
                    model=config.model_name
                )
            
            client = self._ollama_clients[client_key]
            
            # Get available tools for the agent
            tools = self.tool_service.get_available_tools_for_agent(agent.id)
            available_tools = {"tools": [tool.to_dict() for tool in tools]} if tools else None
            
            # Build messages for the conversation
            messages = self._build_messages(agent, request, available_tools)
            logger.info(f"Streaming messages: {messages}")
            
            # Extract temperature from config or request
            temperature = float(request.temperature) if request.temperature else float(config.temperature or "0.7")
            
            # Stream the response
            logger.info(f"Starting streaming query for agent {agent.name}")
            async for chunk in client.stream_chat(messages, temperature):
                if chunk:  # Only yield non-empty chunks
                    yield chunk
                    
        except Exception as e:
            logger.error(f"Ollama streaming inference failed for agent {agent.name}: {str(e)}")
            raise RuntimeError(f"Ollama streaming inference failed: {str(e)}")

    async def _stream_openai_query(
        self, 
        agent: Agent, 
        backend: InferenceBackend, 
        request: AgentQueryRequest
    ):
        """Stream query using OpenAI backend."""
        try:
            # Get OpenAI configuration
            from models.inference_backend import OpenAIBackendConfig
            config = self.db.query(OpenAIBackendConfig).filter(
                OpenAIBackendConfig.inference_backend_id == backend.id
            ).first()
            
            if not config:
                raise ValueError(f"No configuration found for OpenAI backend {backend.name}")
            
            # Get or create OpenAI client for this backend
            client_key = f"{config.api_key[:10]}_{config.model_name}"  # Use partial key for identification
            if client_key not in self._openai_clients:
                logger.info(f"Creating new OpenAI client for streaming with model {config.model_name}")
                self._openai_clients[client_key] = OpenAIClient(
                    api_key=config.api_key,
                    model=config.model_name
                )
            
            client = self._openai_clients[client_key]
            
            # Get available tools for the agent
            tools = self.tool_service.get_available_tools_for_agent(agent.id)
            available_tools = {"tools": [tool.to_dict() for tool in tools]} if tools else None
            
            # Build messages for the conversation
            messages = self._build_messages(agent, request, available_tools)
            logger.info(f"Streaming OpenAI messages: {messages}")
            
            # Extract temperature from config or request
            temperature = float(request.temperature) if request.temperature else float(config.temperature or "0.7")
            
            # Stream the response
            logger.info(f"Starting OpenAI streaming query for agent {agent.name}")
            async for chunk in client.stream_chat(messages, temperature):
                if chunk:  # Only yield non-empty chunks
                    yield chunk
                    
        except Exception as e:
            logger.error(f"OpenAI streaming inference failed for agent {agent.name}: {str(e)}")
            raise RuntimeError(f"OpenAI streaming inference failed: {str(e)}")
