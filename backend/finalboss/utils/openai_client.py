"""OpenAI client for connecting to OpenAI API."""

import logging
from typing import Dict, Any, Optional, List, Callable
import openai
import json
import os

logger = logging.getLogger(__name__)


class OpenAIClient:
    """Client for connecting to OpenAI API for AI inference."""

    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini", base_url: Optional[str] = None):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.base_url = base_url
        
        if not self.api_key:
            raise ValueError("OpenAI API key is required. Set OPENAI_API_KEY environment variable or pass api_key parameter.")
        
        self.client = openai.AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
        self.tools = {}

    def register_tool(self, name: str, func: Callable, description: str):
        """Register a tool that agents can use."""
        self.tools[name] = {
            "function": func,
            "description": description
        }

    async def chat_with_tools(self, messages: List[Dict[str, str]], available_tools: Optional[List[str]] = None, temperature: float = 0.7) -> Dict[str, Any]:
        """Chat with access to tools using OpenAI's function calling."""
        if available_tools is None:
            available_tools = list(self.tools.keys())

        # Convert tools to OpenAI function format
        openai_tools = []
        for tool_name in available_tools:
            if tool_name in self.tools:
                openai_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool_name,
                        "description": self.tools[tool_name]['description'],
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "params": {
                                    "type": "string",
                                    "description": "Parameters for the tool"
                                }
                            },
                            "required": ["params"]
                        }
                    }
                })

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                tools=openai_tools if openai_tools else None,
                tool_choice="auto" if openai_tools else None
            )

            message = response.choices[0].message

            # Check if there are tool calls
            if message.tool_calls:
                tool_call = message.tool_calls[0]
                function_name = tool_call.function.name
                
                if function_name in self.tools and function_name in available_tools:
                    try:
                        # Parse parameters from the function call
                        params_data = json.loads(tool_call.function.arguments)
                        params = params_data.get("params", "")
                        
                        # Execute the tool
                        result = await self.tools[function_name]["function"](params)
                        return {
                            "type": "tool_call",
                            "tool": function_name,
                            "params": params,
                            "result": result,
                            "original_response": message.content or f"Called {function_name}"
                        }
                    except Exception as e:
                        logger.warning(f"Tool execution failed: {function_name}, error: {str(e)}")
                        return {
                            "type": "error",
                            "message": f"Tool {function_name} failed: {str(e)}",
                            "original_response": message.content or ""
                        }

            return {
                "type": "message",
                "content": message.content or ""
            }

        except Exception as e:
            logger.warning(f"OpenAI inference failed: {str(e)}")
            return {
                "type": "error",
                "message": f"OpenAI API error: {str(e)}",
                "original_response": ""
            }

    async def chat(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> str:
        """Send a chat request to OpenAI."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature
            )
            return response.choices[0].message.content or ""

        except Exception as e:
            logger.warning(f"OpenAI inference failed: {str(e)}")
            return f"[AI thinking...] OpenAI API error: {str(e)}"

    async def stream_chat(self, messages: List[Dict[str, str]], temperature: float = 0.7):
        """Send a streaming chat request to OpenAI and yield parts of the response as they arrive."""
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                stream=True
            )
            
            async for chunk in stream:
                content = chunk.choices[0].delta.content
                if content:
                    yield content
                    
        except Exception as e:
            logger.warning(f"OpenAI streaming failed: {str(e)}")
            yield f"[AI thinking...] OpenAI streaming error: {str(e)}"

    async def generate_thought(self, context: Dict[str, Any], agent_name: str) -> str:
        """Generate an AI thought based on context."""
        messages = [
            {
                "role": "system",
                "content": f"You are {agent_name}, an AI agent in a simulation. Think about your situation and respond with a brief thought or observation."
            },
            {
                "role": "user",
                "content": f"Current situation: {context}. What are you thinking?"
            }
        ]
        return await self.chat(messages, temperature=0.8)

    async def make_decision(self, context: Dict[str, Any], goals: List[str], agent_name: str) -> str:
        """Make a decision based on context and goals."""
        messages = [
            {
                "role": "system",
                "content": f"You are {agent_name}, an AI agent. Based on your goals and current situation, decide on a single action to take. Respond with just the action name."
            },
            {
                "role": "user",
                "content": f"Goals: {goals}\nSituation: {context}\nWhat action should you take? (choose: explore, communicate, build, move, idle)"
            }
        ]
        decision = await self.chat(messages, temperature=0.6)
        # Extract just the action word
        action = decision.lower().strip()
        for valid_action in ["explore", "communicate", "build", "move", "idle"]:
            if valid_action in action:
                return valid_action
        return "idle"

    async def make_decision_with_tools(self, context: Dict[str, Any], goals: List[str], agent_name: str, available_tools: Optional[List[str]] = None) -> Dict[str, Any]:
        """Make a decision with access to tools."""
        messages = [
            {
                "role": "system",
                "content": f"You are {agent_name}, an AI agent. You can use tools to interact with the world. Based on your goals and situation, decide what to do."
            },
            {
                "role": "user",
                "content": f"Goals: {goals}\nSituation: {context}\nWhat action should you take?"
            }
        ]
        return await self.chat_with_tools(messages, available_tools, temperature=0.6)

    async def close(self):
        """Close the client."""
        await self.client.close()


# Global OpenAI client instance
_openai_client: Optional[OpenAIClient] = None

def get_openai_client() -> OpenAIClient:
    """Get the global OpenAI client instance."""
    global _openai_client
    if _openai_client is None:
        _openai_client = OpenAIClient()
    return _openai_client
