"""Registry for AI backends."""

from typing import Dict, Type, Any, List, Optional
from .base import AIBackend
from ...utils.logging_config import get_system_logger

logger = get_system_logger("AI.BackendRegistry")


class BackendRegistry:
    """Registry for managing AI backend implementations."""

    def __init__(self):
        self._backends: Dict[str, Type[AIBackend]] = {}
        self._instances: Dict[str, AIBackend] = {}

    def register(self, name: str, backend_class: Type[AIBackend]) -> None:
        """Register a backend implementation."""
        if not issubclass(backend_class, AIBackend):
            raise TypeError(f"Backend class must inherit from AIBackend")
        
        self._backends[name] = backend_class
        logger.info("AI backend registered", backend_name=name, backend_class=backend_class.__name__)

    def get_class(self, name: str) -> Type[AIBackend]:
        """Get a backend class by name."""
        if name not in self._backends:
            raise ValueError(f"Backend '{name}' not found. Available: {list(self._backends.keys())}")
        return self._backends[name]

    async def get_instance(self, name: str, **kwargs) -> AIBackend:
        """Get or create a backend instance."""
        if name not in self._instances:
            backend_class = self.get_class(name)
            instance = backend_class(name=name, **kwargs)
            await instance.initialize()
            self._instances[name] = instance
            logger.info("AI backend instance created", backend_name=name)
        
        return self._instances[name]

    def create(self, backend_type: str, **kwargs) -> AIBackend:
        """Create a new backend instance with the given parameters."""
        backend_class = self.get_class(backend_type)
        return backend_class(**kwargs)

    def list_backends(self) -> List[str]:
        """List all registered backend names."""
        return list(self._backends.keys())

    async def get_backends_for_state(self, state) -> List[str]:
        """Get list of backend names that support the given state."""
        supported = []
        for name, instance in self._instances.items():
            if hasattr(instance, 'supports_state'):
                try:
                    if await instance.supports_state(state):
                        supported.append(name)
                except Exception:
                    continue
        return supported

    async def cleanup_all(self) -> None:
        """Cleanup all backend instances."""
        for name, instance in self._instances.items():
            try:
                await instance.cleanup()
                logger.info("AI backend cleaned up", backend_name=name)
            except Exception as e:
                logger.warning("Error cleaning up backend", backend_name=name, error=str(e))
        
        self._instances.clear()


# Global registry instance
_registry = BackendRegistry()

def get_registry() -> BackendRegistry:
    """Get the global backend registry."""
    return _registry
