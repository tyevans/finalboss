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
        self._setup_backends()
        
    def _setup_backends(self):
        """Setup and register AI backends."""
        registry = get_registry()
        
        # Register built-in backends
        registry.register("dummy", DummyBackend)
        registry.register("ollama", OllamaBackend)
        
        logger.info("AI backends registered", backends=registry.list_backends())

    async def get_backend(self) -> Optional[AIBackend]:
        """Get the configured backend instance."""
        if self.backend_instance is None and self.backend_name:
            try:
                registry = get_registry()
                self.backend_instance = await registry.get_instance(self.backend_name)
                logger.info("AI backend loaded", backend=self.backend_name)
            except Exception as e:
                logger.error("Failed to load AI backend", backend=self.backend_name, error=str(e))
                # Fall back to no backend
                self.backend_name = None
        
        return self.backend_instance
