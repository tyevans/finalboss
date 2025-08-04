"""
AI Context abstraction layer.

This module provides a clean abstraction layer between the AI system and
the various component types in finalboss. It uses a provider pattern to
allow components to expose their data to the AI system without creating
direct dependencies.

Usage:
    # Register built-in providers (usually done at startup)
    from finalboss.ai.context import register_builtin_providers
    register_builtin_providers()
    
    # In the AI system, use the adapter to get context
    from finalboss.ai.context import AISystemAdapter
    adapter = AISystemAdapter(entity_manager, component_manager)
    context = await adapter.build_agent_context(entity, current_time)
"""

from .base import (
    AIContextProvider,
    AIContextRegistry, 
    AgentDataProvider,
    AISystemAdapter,
    ContextDataType,
    ContextMetadata
)

from .providers import register_builtin_providers

__all__ = [
    "AIContextProvider",
    "AIContextRegistry",
    "AgentDataProvider", 
    "AISystemAdapter",
    "ContextDataType",
    "ContextMetadata",
    "register_builtin_providers"
]
