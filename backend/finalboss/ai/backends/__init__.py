"""AI backends for decision making."""

from .base import AIBackend
from .dummy import DummyBackend
from .ollama import OllamaBackend
from .registry import BackendRegistry, get_registry

# Register default backends
registry = get_registry()
registry.register("dummy", DummyBackend)
registry.register("ollama", OllamaBackend)

__all__ = [
    "AIBackend",
    "DummyBackend",
    "OllamaBackend",
    "BackendRegistry",
    "get_registry"
]
