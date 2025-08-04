"""
Service for handling inference requests with different backend types.
"""

import asyncio
import logging
import ollama
from typing import Dict, Any, Optional, Tuple
from sqlalchemy.orm import Session
from uuid import UUID

from models.inference_backend import InferenceBackend, BackendType, OllamaBackendConfig
from models.backend_configs import (
    DeepSeekBackendConfig, GeminiBackendConfig, GrokBackendConfig, AnthropicBackendConfig
)
from models.agent import Agent
from schemas.agent_query import AgentQueryRequest
from finalboss.utils.llm_client import OllamaClient

logger = logging.getLogger(__name__)


class InferenceService:
    """Service for handling inference requests with different backend types."""
    
    def __init__(self, db: Session):
        self.db = db
        self._ollama_clients: Dict[str, OllamaClient] = {}
    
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
        elif backend.backend_type == BackendType.DUMMY:
            return await self._process_dummy_query(agent, backend, request)
        else:
            # For other backends (OpenAI, DeepSeek, etc.), return a placeholder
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
            
            # Build messages
            messages = self._build_messages(agent, request)
            logger.debug(f"Built messages for agent {agent.name}: {len(messages)} messages")
            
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
            return response_text, total_tokens, cost
            
        except Exception as e:
            logger.error(f"Ollama inference failed for agent {agent.name}: {str(e)}")
            raise RuntimeError(f"Ollama inference failed: {str(e)}")
    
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
    
    def _build_messages(self, agent: Agent, request: AgentQueryRequest) -> list[dict[str, str]]:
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
        
        messages.append({
            "role": "system",
            "content": system_content
        })
        
        # Add any context from the request
        if request.context:
            context_content = "Context: "
            if isinstance(request.context, dict):
                context_parts = []
                for key, value in request.context.items():
                    context_parts.append(f"{key}: {value}")
                context_content += "; ".join(context_parts)
            else:
                context_content += str(request.context)
            
            messages.append({
                "role": "system", 
                "content": context_content
            })
        
        # Add the user message
        messages.append({
            "role": "user",
            "content": request.message
        })
        
        return messages
    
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
