"""AI module initialization and exports."""
from .events import AI_RESPONSE_EVENT_TYPE
from .backends.base import AIBackend
from .backends.registry import get_registry, BackendRegistry
from .backends.dummy import DummyBackend
from .backends.ollama import OllamaBackend

__all__ = [
    "AI_RESPONSE_EVENT_TYPE",
    "AIBackend",
    "get_registry",
    "BackendRegistry",
    "DummyBackend",
    "OllamaBackend",
]
