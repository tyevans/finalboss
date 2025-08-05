"""Unified LLM client that supports multiple providers (Ollama, OpenAI)."""

import logging
from typing import Dict, Any, Optional, List, Callable, Union
from enum import Enum
import os

logger = logging.getLogger(__name__)


class LLMProvider(str, Enum):
    """Supported LLM providers."""
    OLLAMA = "ollama"
    OPENAI = "openai"


class UnifiedLLMClient:
    """Unified client that can use different LLM providers."""

    def __init__(
        self, 
        provider: LLMProvider = LLMProvider.OLLAMA,
        **kwargs
    ):
        self.provider = provider
        self.client = None
        self.tools = {}
        
        if provider == LLMProvider.OLLAMA:
            from finalboss.utils.llm_client import OllamaClient
            self.client = OllamaClient(
                host=kwargs.get("host", "http://192.168.1.14:11434"),
                model=kwargs.get("model", "gemma3:12b")
            )
        elif provider == LLMProvider.OPENAI:
            from finalboss.utils.openai_client import OpenAIClient
            self.client = OpenAIClient(
                api_key=kwargs.get("api_key"),
                model=kwargs.get("model", "gpt-4o-mini"),
                base_url=kwargs.get("base_url")
            )
        else:
            raise ValueError(f"Unsupported provider: {provider}")

    def register_tool(self, name: str, func: Callable, description: str):
        """Register a tool that agents can use."""
        self.tools[name] = {
            "function": func,
            "description": description
        }
        if self.client:
            self.client.register_tool(name, func, description)

    async def chat_with_tools(self, messages: List[Dict[str, str]], available_tools: Optional[List[str]] = None, temperature: float = 0.7) -> Dict[str, Any]:
        """Chat with access to tools."""
        if not self.client:
            raise ValueError("No client initialized")
        return await self.client.chat_with_tools(messages, available_tools, temperature)

    async def chat(self, messages: List[Dict[str, str]], temperature: float = 0.7) -> str:
        """Send a chat request."""
        if not self.client:
            raise ValueError("No client initialized")
        return await self.client.chat(messages, temperature)

    async def stream_chat(self, messages: List[Dict[str, str]], temperature: float = 0.7):
        """Send a streaming chat request and yield parts of the response as they arrive."""
        if not self.client:
            raise ValueError("No client initialized")
        async for chunk in self.client.stream_chat(messages, temperature):
            yield chunk

    async def generate_thought(self, context: Dict[str, Any], agent_name: str) -> str:
        """Generate an AI thought based on context."""
        if not self.client:
            raise ValueError("No client initialized")
        return await self.client.generate_thought(context, agent_name)

    async def make_decision(self, context: Dict[str, Any], goals: List[str], agent_name: str) -> str:
        """Make a decision based on context and goals."""
        if not self.client:
            raise ValueError("No client initialized")
        return await self.client.make_decision(context, goals, agent_name)

    async def make_decision_with_tools(self, context: Dict[str, Any], goals: List[str], agent_name: str, available_tools: Optional[List[str]] = None) -> Dict[str, Any]:
        """Make a decision with access to tools."""
        if not self.client:
            raise ValueError("No client initialized")
        return await self.client.make_decision_with_tools(context, goals, agent_name, available_tools)

    async def close(self):
        """Close the client."""
        if self.client:
            await self.client.close()

    @property
    def model(self) -> str:
        """Get the current model name."""
        if not self.client:
            return "unknown"
        return getattr(self.client, 'model', 'unknown')

    @classmethod
    def from_config(cls, config: Dict[str, Any]) -> 'UnifiedLLMClient':
        """Create client from configuration dictionary."""
        provider_str = config.get("provider", "ollama").lower()
        
        if provider_str == "ollama":
            provider = LLMProvider.OLLAMA
        elif provider_str == "openai":
            provider = LLMProvider.OPENAI
        else:
            raise ValueError(f"Unsupported provider in config: {provider_str}")
        
        return cls(provider=provider, **config.get("params", {}))


# Global unified LLM client instance
_unified_client: Optional[UnifiedLLMClient] = None

def get_unified_llm_client(provider: Optional[LLMProvider] = None, **kwargs) -> UnifiedLLMClient:
    """Get the global unified LLM client instance."""
    global _unified_client
    if _unified_client is None or (provider and _unified_client.provider != provider):
        # Determine provider from environment if not specified
        if provider is None:
            provider_env = os.getenv("LLM_PROVIDER", "ollama").lower()
            if provider_env == "openai":
                provider = LLMProvider.OPENAI
            else:
                provider = LLMProvider.OLLAMA
        
        _unified_client = UnifiedLLMClient(provider=provider, **kwargs)
    return _unified_client

def get_llm_client() -> UnifiedLLMClient:
    """Get the default LLM client (backwards compatibility)."""
    return get_unified_llm_client()
