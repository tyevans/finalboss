"""Backend management for AI processing system."""

from typing import Optional
from ...ai.backends.registry import get_registry
from ...ai.backends.base import AIBackend
from ...ai.backends.dummy import DummyBackend
from ...ai.backends.ollama import OllamaBackend
from ...utils.logging_config import get_system_logger

logger = get_system_logger("AI.BackendManager")


class BackendManager:
    """Manages AI backends for the AI system."""
    
    def __init__(self, backend_name: Optional[str] = None):
        """Initialize backend manager with optional backend name."""
        self.backend_name = backend_name
        self.backend_instance = None
        self.backend_cache = {}  # Cache backends by type
        self._setup_backends()
        
    def _setup_backends(self):
        """Setup and register AI backends."""
        registry = get_registry()
        
        # Register built-in backends matching database BackendType enum
        registry.register("dummy", DummyBackend)
        registry.register("ollama", OllamaBackend)
        
        # Register placeholder backends for other types (they'll use dummy for now)
        # These can be implemented later
        for backend_type in ["openai", "deepseek", "gemini", "grok", "anthropic"]:
            if backend_type not in registry.list_backends():
                registry.register(backend_type, DummyBackend)
        
        logger.info("AI backends registered", backends=registry.list_backends())

    async def get_backend(self, backend_type: Optional[str] = None) -> Optional[AIBackend]:
        """Get a backend instance, either agent-specific or default."""
        # If agent has a specific backend type, use it
        if backend_type:
            if backend_type not in self.backend_cache:
                try:
                    registry = get_registry()
                    self.backend_cache[backend_type] = await registry.get_instance(backend_type)
                    logger.info("AI backend loaded for agent", backend=backend_type)
                except Exception as e:
                    logger.error("Failed to load agent backend", backend=backend_type, error=str(e))
                    # Fall back to dummy
                    try:
                        self.backend_cache[backend_type] = await registry.get_instance("dummy")
                        logger.info("Fell back to dummy backend for agent")
                    except Exception as e2:
                        logger.error("Failed to load dummy backend", error=str(e2))
                        return None
            return self.backend_cache.get(backend_type)
        
        # Otherwise use the global backend (if configured) or dummy
        if self.backend_instance is None:
            effective_backend = self.backend_name or "dummy"
            try:
                registry = get_registry()
                self.backend_instance = await registry.get_instance(effective_backend)
                logger.info("Global AI backend loaded", backend=effective_backend)
            except Exception as e:
                logger.error("Failed to load global AI backend", backend=effective_backend, error=str(e))
                # Try to fall back to dummy backend
                try:
                    self.backend_instance = await registry.get_instance("dummy")
                    logger.info("Fell back to dummy backend")
                except Exception as e2:
                    logger.error("Failed to load dummy backend", error=str(e2))
                    self.backend_instance = None
        
        return self.backend_instance
