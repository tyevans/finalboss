"""LLM client for connecting to Ollama server."""

import logging
from typing import Dict, Any, Optional, List, Callable
import ollama
import json

logger = logging.getLogger(__name__)


class OllamaClient:
    """Client for connecting to Ollama server for AI inference."""

    def __init__(self, host: str = "http://192.168.1.14:11434", model: str = "gemma3:12b"):
        self.host = host
        self.model = model
        self.client = ollama.AsyncClient(host=host)
        self.tools = {}

    def register_tool(self, name: str, func: Callable, description: str):
        """Register a tool that agents can use."""
        self.tools[name] = {
            "function": func,
            "description": description
        }

    async def chat_with_tools(self, messages: List[Dict[str, str]], available_tools: Optional[List[str]] = None, temperature: float = 0.7) -> Dict[str, Any]:
        """Chat with access to tools."""
        if available_tools is None:
            available_tools = list(self.tools.keys())

        # Create tool descriptions for the prompt
        tool_descriptions = []
        for tool_name in available_tools:
            if tool_name in self.tools:
                tool_descriptions.append(f"- {tool_name}: {self.tools[tool_name]['description']}")

        # Enhance system message with tool information
        if tool_descriptions and messages:
            system_msg = messages[0]["content"]
            enhanced_system = f"{system_msg}\n\nAvailable tools:\n" + "\n".join(tool_descriptions)
            enhanced_system += "\n\nTo use a tool, respond with: TOOL: <tool_name> <parameters>"
            messages[0]["content"] = enhanced_system

        logging.info(f"Chat messages with tools: {json.dumps(messages, indent=2)}")
        response = await self.chat(messages, temperature)

        # Check if the response contains a tool call
        if "TOOL:" in response:
            tool_call = response.split("TOOL:")[1].strip()
            parts = tool_call.split(" ", 1)
            tool_name = parts[0]
            params = parts[1] if len(parts) > 1 else ""

            if tool_name in self.tools and tool_name in available_tools:
                try:
                    # Execute the tool
                    result = await self.tools[tool_name]["function"](params)
                    return {
                        "type": "tool_call",
                        "tool": tool_name,
                        "params": params,
                        "result": result,
                        "original_response": response
                    }
                except Exception as e:
                    logger.warning(f"Tool execution failed: {tool_name}, error: {str(e)}")
                    return {
                        "type": "error",
                        "message": f"Tool {tool_name} failed: {str(e)}",
                        "original_response": response
                    }

        return {
            "type": "message",
            "content": response
        }

    async def chat(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> str:
        """Send a chat request to Ollama."""
        try:
            response = await self.client.chat(
                model=self.model,
                messages=messages,
                options={
                    "temperature": temperature
                }
            )
            return response['message']['content']

        except Exception as e:
            logger.warning(f"LLM inference failed: {str(e)}")
            return f"[AI thinking...] Simple logic fallback"

    async def stream_chat(self, messages: List[Dict[str, str]], temperature: float = 0.7):
        """Send a streaming chat request to Ollama and yield parts of the response as they arrive."""
        try:
            # request streaming chat
            stream = await self.client.chat(
                model=self.model,
                messages=messages,
                options={"temperature": temperature},
                stream=True
            )
            # yield each chunk of message content
            async for part in stream:
                # extract content safely
                content = part.get('message', {}).get('content', '')
                yield content
        except Exception as e:
            logger.warning(f"LLM streaming failed: {str(e)}")
            # fallback yields a simple message
            yield "[AI thinking...] Simple logic fallback"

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
        """Close the client (no-op for ollama client)."""
        pass


# Global LLM client instance
_ollama_client: Optional[OllamaClient] = None

def get_llm_client() -> OllamaClient:
    """Get the global LLM client instance."""
    global _ollama_client
    if _ollama_client is None:
        _ollama_client = OllamaClient()
    return _ollama_client
