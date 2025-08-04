"""
Core abstractions for AI context providers.

This module defines the base interfaces for the AI system's component abstraction layer.
These interfaces allow different component types to provide data to the AI system
without creating direct dependencies.
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Type, Set
from dataclasses import dataclass
from enum import Enum

from ...core.component import Component, ComponentManager
from ...core.entity import Entity, EntityManager


class ContextDataType(Enum):
    """Types of context data that can be provided to the AI system."""
    IDENTITY = "identity"
    SPATIAL = "spatial"
    MEMORY = "memory"
    GOALS = "goals"
    COMMUNICATION = "communication"
    INVENTORY = "inventory"
    TOOLS = "tools"
    CUSTOM = "custom"


@dataclass
class ContextMetadata:
    """Metadata about context data provided by a provider."""
    data_type: ContextDataType
    priority: int = 50  # Higher = more important
    requires_components: List[Type[Component]] = None
    cache_duration: float = 1.0  # seconds to cache this data
    
    def __post_init__(self):
        if self.requires_components is None:
            self.requires_components = []


class AIContextProvider(ABC):
    """
    Base interface for AI context providers.
    
    Context providers extract relevant data from entity components and
    present it to the AI system in a standardized format.
    """
    
    @abstractmethod
    def get_context_key(self) -> str:
        """Return the key under which this context will be stored."""
        pass
    
    @abstractmethod
    def get_metadata(self) -> ContextMetadata:
        """Return metadata about this provider."""
        pass
    
    @abstractmethod
    async def extract_context(
        self, 
        entity: Entity, 
        component_manager: ComponentManager,
        entity_manager: EntityManager
    ) -> Optional[Dict[str, Any]]:
        """
        Extract context data for the given entity.
        
        Args:
            entity: The entity to extract context for
            component_manager: Manager for accessing components
            entity_manager: Manager for accessing other entities
            
        Returns:
            Dictionary of context data, or None if this provider
            doesn't apply to this entity
        """
        pass
    
    def can_provide_context(
        self, 
        entity: Entity, 
        component_manager: ComponentManager
    ) -> bool:
        """
        Check if this provider can provide context for the given entity.
        
        Default implementation checks if required components are present.
        """
        metadata = self.get_metadata()
        for component_type in metadata.requires_components:
            if not component_manager.has_component(entity.id, component_type):
                return False
        return True


class AIContextRegistry:
    """
    Registry for AI context providers.
    
    This singleton registry manages all registered context providers
    and coordinates context extraction for the AI system.
    """
    
    _instance: Optional['AIContextRegistry'] = None
    
    def __init__(self):
        self._providers: List[AIContextProvider] = []
        self._providers_by_key: Dict[str, AIContextProvider] = {}
        self._providers_by_type: Dict[ContextDataType, List[AIContextProvider]] = {}
    
    @classmethod
    def get_instance(cls) -> 'AIContextRegistry':
        """Get the singleton instance of the registry."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance
    
    def register_provider(self, provider: AIContextProvider) -> None:
        """Register a new context provider."""
        key = provider.get_context_key()
        
        if key in self._providers_by_key:
            raise ValueError(f"Provider with key '{key}' already registered")
        
        self._providers.append(provider)
        self._providers_by_key[key] = provider
        
        # Index by data type
        metadata = provider.get_metadata()
        data_type = metadata.data_type
        if data_type not in self._providers_by_type:
            self._providers_by_type[data_type] = []
        self._providers_by_type[data_type].append(provider)
    
    def get_provider(self, key: str) -> Optional[AIContextProvider]:
        """Get a provider by key."""
        return self._providers_by_key.get(key)
    
    def get_providers_by_type(self, data_type: ContextDataType) -> List[AIContextProvider]:
        """Get all providers for a specific data type."""
        return self._providers_by_type.get(data_type, [])
    
    def get_all_providers(self) -> List[AIContextProvider]:
        """Get all registered providers."""
        return self._providers.copy()
    
    def get_applicable_providers(
        self, 
        entity: Entity, 
        component_manager: ComponentManager
    ) -> List[AIContextProvider]:
        """Get all providers that can provide context for the given entity."""
        return [
            provider for provider in self._providers
            if provider.can_provide_context(entity, component_manager)
        ]


class AgentDataProvider:
    """
    Aggregates data from multiple context providers for a single agent.
    
    This class coordinates the extraction of context data from all applicable
    providers and presents a unified view to the AI system.
    """
    
    def __init__(self, registry: AIContextRegistry):
        self.registry = registry
        self._context_cache: Dict[str, Dict[str, Any]] = {}
        self._cache_timestamps: Dict[str, float] = {}
    
    async def build_context(
        self, 
        entity: Entity, 
        component_manager: ComponentManager,
        entity_manager: EntityManager,
        current_time: float
    ) -> Dict[str, Any]:
        """
        Build complete context for an agent from all applicable providers.
        
        Args:
            entity: The entity to build context for
            component_manager: Manager for accessing components
            entity_manager: Manager for accessing other entities
            current_time: Current timestamp for cache management
            
        Returns:
            Dictionary containing all context data
        """
        context = {}
        entity_key = str(entity.id)
        
        # Get all applicable providers
        providers = self.registry.get_applicable_providers(entity, component_manager)
        
        for provider in providers:
            key = provider.get_context_key()
            metadata = provider.get_metadata()
            
            # Check cache
            cache_key = f"{entity_key}:{key}"
            if (cache_key in self._context_cache and 
                cache_key in self._cache_timestamps and
                current_time - self._cache_timestamps[cache_key] < metadata.cache_duration):
                
                context[key] = self._context_cache[cache_key]
                continue
            
            # Extract fresh context
            try:
                provider_context = await provider.extract_context(
                    entity, component_manager, entity_manager
                )
                
                if provider_context is not None:
                    context[key] = provider_context
                    # Update cache
                    self._context_cache[cache_key] = provider_context
                    self._cache_timestamps[cache_key] = current_time
                    
            except Exception as e:
                # Log error but don't fail the entire context build
                # This should use the logger from the calling system
                continue
        
        return context
    
    def clear_cache(self, entity_id: Optional[str] = None) -> None:
        """
        Clear the context cache.
        
        Args:
            entity_id: If provided, only clear cache for this entity.
                      If None, clear all cache.
        """
        if entity_id is None:
            self._context_cache.clear()
            self._cache_timestamps.clear()
        else:
            # Remove entries for specific entity
            keys_to_remove = [
                key for key in self._context_cache.keys()
                if key.startswith(f"{entity_id}:")
            ]
            for key in keys_to_remove:
                self._context_cache.pop(key, None)
                self._cache_timestamps.pop(key, None)


class AISystemAdapter:
    """
    Main adapter that coordinates between the AI system and component providers.
    
    This is the primary interface used by the AI system to access component data
    without creating direct dependencies on specific component types.
    """
    
    def __init__(
        self, 
        entity_manager: EntityManager, 
        component_manager: ComponentManager,
        registry: Optional[AIContextRegistry] = None
    ):
        self.entity_manager = entity_manager
        self.component_manager = component_manager
        self.registry = registry or AIContextRegistry.get_instance()
        self.data_provider = AgentDataProvider(self.registry)
    
    async def build_agent_context(
        self, 
        entity: Entity,
        current_time: float
    ) -> Dict[str, Any]:
        """
        Build complete context for an agent.
        
        This is the main method used by the AI system to get all relevant
        context data for an agent.
        """
        return await self.data_provider.build_context(
            entity, self.component_manager, self.entity_manager, current_time
        )
    
    def get_available_context_types(self, entity: Entity) -> Set[str]:
        """Get the types of context available for a specific entity."""
        providers = self.registry.get_applicable_providers(entity, self.component_manager)
        return {provider.get_context_key() for provider in providers}
    
    def clear_cache(self, entity_id: Optional[str] = None) -> None:
        """Clear the context cache."""
        self.data_provider.clear_cache(entity_id)
