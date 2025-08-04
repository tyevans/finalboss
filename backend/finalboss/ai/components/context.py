"""
Context and prompt enhancement components for AI agents.

These components handle the low-level context management and prompt enhancement:
- ContextProviderComponent: Manages context providers for agents
- PromptEnhancementComponent: Handles prompt modifications and enhancements
- ContextCacheComponent: Caches context data for performance
"""

from typing import Dict, List, Any, Optional, Set, Callable
from enum import Enum
from pydantic import Field, validator
from ...core.component import Component


class ContextProviderType(Enum):
    """Types of context providers."""
    MEMORY = "memory"
    GOAL = "goal"
    IDENTITY = "identity"
    POSITION = "position"
    INVENTORY = "inventory"
    ENVIRONMENT = "environment"
    SOCIAL = "social"
    TEMPORAL = "temporal"
    CUSTOM = "custom"


class PromptEnhancementType(Enum):
    """Types of prompt enhancements."""
    REASONING_CHAIN = "reasoning_chain"
    EXAMPLE_INJECTION = "example_injection"
    CONSTRAINT_ADDITION = "constraint_addition"
    CONTEXT_SUMMARIZATION = "context_summarization"
    PERSONA_INJECTION = "persona_injection"
    TOOL_FORMATTING = "tool_formatting"
    OUTPUT_FORMATTING = "output_formatting"


class ContextProviderComponent(Component):
    """
    Manages context providers for an AI agent.
    
    This component controls which context providers are active for an agent
    and manages their configuration and priority.
    """
    
    # Active context providers
    active_providers: Set[ContextProviderType] = Field(
        default_factory=lambda: {
            ContextProviderType.MEMORY,
            ContextProviderType.GOAL,
            ContextProviderType.IDENTITY
        },
        description="Set of active context provider types"
    )
    
    # Provider configuration
    provider_configs: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Configuration for each provider"
    )
    
    # Provider priorities (higher = more important)
    provider_priorities: Dict[ContextProviderType, float] = Field(
        default_factory=lambda: {
            ContextProviderType.IDENTITY: 10.0,
            ContextProviderType.GOAL: 9.0,
            ContextProviderType.MEMORY: 8.0,
            ContextProviderType.POSITION: 7.0,
            ContextProviderType.INVENTORY: 6.0,
            ContextProviderType.ENVIRONMENT: 5.0,
            ContextProviderType.SOCIAL: 4.0,
            ContextProviderType.TEMPORAL: 3.0,
            ContextProviderType.CUSTOM: 1.0
        },
        description="Priority values for context providers"
    )
    
    # Context limits
    max_context_length: int = Field(default=4000, gt=0, description="Maximum context length in tokens")
    context_truncation_strategy: str = Field(default="priority", description="How to truncate context")
    
    # Performance settings
    enable_context_caching: bool = Field(default=True, description="Enable context caching")
    cache_ttl_seconds: float = Field(default=30.0, gt=0.0, description="Context cache TTL")
    
    # Custom context injection
    custom_context_data: Dict[str, Any] = Field(default_factory=dict, description="Custom context data")
    context_filters: List[str] = Field(default_factory=list, description="Context filtering rules")
    
    def enable_provider(self, provider_type: ContextProviderType, config: Optional[Dict[str, Any]] = None) -> None:
        """Enable a context provider with optional configuration."""
        self.active_providers.add(provider_type)
        if config:
            self.provider_configs[provider_type.value] = config
    
    def disable_provider(self, provider_type: ContextProviderType) -> None:
        """Disable a context provider."""
        self.active_providers.discard(provider_type)
        self.provider_configs.pop(provider_type.value, None)
    
    def set_provider_priority(self, provider_type: ContextProviderType, priority: float) -> None:
        """Set priority for a context provider."""
        self.provider_priorities[provider_type] = max(0.0, priority)
    
    def get_sorted_providers(self) -> List[ContextProviderType]:
        """Get active providers sorted by priority (highest first)."""
        return sorted(
            self.active_providers,
            key=lambda p: self.provider_priorities.get(p, 0.0),
            reverse=True
        )
    
    def add_custom_context(self, key: str, value: Any) -> None:
        """Add custom context data."""
        self.custom_context_data[key] = value
    
    def remove_custom_context(self, key: str) -> None:
        """Remove custom context data."""
        self.custom_context_data.pop(key, None)


class PromptEnhancementComponent(Component):
    """
    Handles prompt modifications and enhancements for AI agents.
    
    This component manages various prompt enhancement techniques
    to improve AI reasoning and output quality.
    """
    
    # Active enhancements
    active_enhancements: Set[PromptEnhancementType] = Field(
        default_factory=lambda: {
            PromptEnhancementType.REASONING_CHAIN,
            PromptEnhancementType.TOOL_FORMATTING
        },
        description="Set of active prompt enhancement types"
    )
    
    # Enhancement configurations
    enhancement_configs: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Configuration for each enhancement"
    )
    
    # Reasoning chain configuration
    reasoning_chain_steps: List[str] = Field(
        default_factory=lambda: [
            "Analyze the current situation",
            "Consider available options",
            "Evaluate potential outcomes",
            "Choose the best action"
        ],
        description="Steps for reasoning chain enhancement"
    )
    
    # Example injection
    example_library: Dict[str, List[Dict[str, str]]] = Field(
        default_factory=dict,
        description="Library of examples for different scenarios"
    )
    
    # Constraint management
    hard_constraints: List[str] = Field(
        default_factory=list,
        description="Hard constraints that must be followed"
    )
    soft_constraints: List[str] = Field(
        default_factory=list,
        description="Soft constraints that should be considered"
    )
    
    # Persona configuration
    persona_traits: List[str] = Field(
        default_factory=list,
        description="Personality traits to inject into prompts"
    )
    persona_style: str = Field(default="", description="Communication style for the agent")
    
    # Output formatting
    output_format: str = Field(default="json", description="Preferred output format")
    output_schema: Optional[Dict[str, Any]] = Field(default=None, description="JSON schema for output validation")
    
    # Performance settings
    enhancement_priority_order: List[PromptEnhancementType] = Field(
        default_factory=lambda: [
            PromptEnhancementType.CONSTRAINT_ADDITION,
            PromptEnhancementType.PERSONA_INJECTION,
            PromptEnhancementType.REASONING_CHAIN,
            PromptEnhancementType.EXAMPLE_INJECTION,
            PromptEnhancementType.CONTEXT_SUMMARIZATION,
            PromptEnhancementType.TOOL_FORMATTING,
            PromptEnhancementType.OUTPUT_FORMATTING
        ],
        description="Order in which enhancements are applied"
    )
    
    def enable_enhancement(self, enhancement_type: PromptEnhancementType, 
                          config: Optional[Dict[str, Any]] = None) -> None:
        """Enable a prompt enhancement with optional configuration."""
        self.active_enhancements.add(enhancement_type)
        if config:
            self.enhancement_configs[enhancement_type.value] = config
    
    def disable_enhancement(self, enhancement_type: PromptEnhancementType) -> None:
        """Disable a prompt enhancement."""
        self.active_enhancements.discard(enhancement_type)
        self.enhancement_configs.pop(enhancement_type.value, None)
    
    def add_constraint(self, constraint: str, is_hard: bool = True) -> None:
        """Add a constraint to the prompt enhancement."""
        if is_hard:
            if constraint not in self.hard_constraints:
                self.hard_constraints.append(constraint)
        else:
            if constraint not in self.soft_constraints:
                self.soft_constraints.append(constraint)
    
    def remove_constraint(self, constraint: str) -> None:
        """Remove a constraint from both hard and soft lists."""
        if constraint in self.hard_constraints:
            self.hard_constraints.remove(constraint)
        if constraint in self.soft_constraints:
            self.soft_constraints.remove(constraint)
    
    def add_example(self, scenario: str, example: Dict[str, str]) -> None:
        """Add an example to the example library."""
        if scenario not in self.example_library:
            self.example_library[scenario] = []
        self.example_library[scenario].append(example)
    
    def get_examples_for_scenario(self, scenario: str, limit: int = 3) -> List[Dict[str, str]]:
        """Get examples for a specific scenario."""
        return self.example_library.get(scenario, [])[:limit]
    
    def set_persona(self, traits: List[str], style: str = "") -> None:
        """Set the persona traits and style for the agent."""
        self.persona_traits = traits
        self.persona_style = style
    
    def set_output_format(self, format_type: str, schema: Optional[Dict[str, Any]] = None) -> None:
        """Set the output format and optional schema."""
        self.output_format = format_type
        self.output_schema = schema


class ContextCacheComponent(Component):
    """
    Caches context data for performance optimization.
    
    This component manages caching of expensive context computations
    to improve AI processing performance.
    """
    
    # Cache storage
    context_cache: Dict[str, Any] = Field(default_factory=dict, description="Cached context data")
    cache_timestamps: Dict[str, float] = Field(default_factory=dict, description="Cache entry timestamps")
    cache_hit_counts: Dict[str, int] = Field(default_factory=dict, description="Cache hit counters")
    
    # Cache configuration
    max_cache_size: int = Field(default=100, gt=0, description="Maximum number of cache entries")
    default_ttl: float = Field(default=300.0, gt=0.0, description="Default cache TTL in seconds")
    cache_enabled: bool = Field(default=True, description="Whether caching is enabled")
    
    # Performance metrics
    cache_hits: int = 0
    cache_misses: int = 0
    cache_evictions: int = 0
    
    # Cache policies
    eviction_policy: str = Field(default="lru", description="Cache eviction policy (lru, lfu, ttl)")
    preload_contexts: Set[str] = Field(default_factory=set, description="Context keys to preload")
    
    def get_cache_key(self, entity_id: str, provider_type: str, context_hash: str) -> str:
        """Generate a cache key for context data."""
        return f"{entity_id}:{provider_type}:{context_hash}"
    
    def get_cached_context(self, cache_key: str, current_time: float) -> Optional[Any]:
        """Retrieve cached context data if valid."""
        if not self.cache_enabled or cache_key not in self.context_cache:
            self.cache_misses += 1
            return None
        
        # Check TTL
        timestamp = self.cache_timestamps.get(cache_key, 0.0)
        if current_time - timestamp > self.default_ttl:
            self._evict_cache_entry(cache_key)
            self.cache_misses += 1
            return None
        
        # Update hit count and return data
        self.cache_hit_counts[cache_key] = self.cache_hit_counts.get(cache_key, 0) + 1
        self.cache_hits += 1
        return self.context_cache[cache_key]
    
    def cache_context(self, cache_key: str, context_data: Any, current_time: float, 
                     ttl: Optional[float] = None) -> None:
        """Cache context data with TTL."""
        if not self.cache_enabled:
            return
        
        # Ensure cache size limit
        if len(self.context_cache) >= self.max_cache_size:
            self._evict_oldest_entry()
        
        # Store the data
        self.context_cache[cache_key] = context_data
        self.cache_timestamps[cache_key] = current_time
        self.cache_hit_counts[cache_key] = 0
    
    def invalidate_cache(self, pattern: Optional[str] = None) -> None:
        """Invalidate cache entries matching a pattern."""
        if pattern is None:
            # Clear all cache
            self.context_cache.clear()
            self.cache_timestamps.clear()
            self.cache_hit_counts.clear()
        else:
            # Clear entries matching pattern
            keys_to_remove = [key for key in self.context_cache.keys() if pattern in key]
            for key in keys_to_remove:
                self._evict_cache_entry(key)
    
    def get_cache_statistics(self) -> Dict[str, Any]:
        """Get cache performance statistics."""
        total_requests = self.cache_hits + self.cache_misses
        hit_rate = self.cache_hits / total_requests if total_requests > 0 else 0.0
        
        return {
            'cache_size': len(self.context_cache),
            'max_size': self.max_cache_size,
            'hit_rate': hit_rate,
            'hits': self.cache_hits,
            'misses': self.cache_misses,
            'evictions': self.cache_evictions,
            'utilization': len(self.context_cache) / self.max_cache_size
        }
    
    def _evict_cache_entry(self, cache_key: str) -> None:
        """Remove a specific cache entry."""
        self.context_cache.pop(cache_key, None)
        self.cache_timestamps.pop(cache_key, None)
        self.cache_hit_counts.pop(cache_key, None)
        self.cache_evictions += 1
    
    def _evict_oldest_entry(self) -> None:
        """Evict the oldest cache entry based on eviction policy."""
        if not self.context_cache:
            return
        
        if self.eviction_policy == "lru":
            # Remove least recently used (lowest timestamp)
            oldest_key = min(self.cache_timestamps.items(), key=lambda x: x[1])[0]
        elif self.eviction_policy == "lfu":
            # Remove least frequently used (lowest hit count)
            oldest_key = min(self.cache_hit_counts.items(), key=lambda x: x[1])[0]
        else:  # ttl or default
            # Remove oldest by timestamp
            oldest_key = min(self.cache_timestamps.items(), key=lambda x: x[1])[0]
        
        self._evict_cache_entry(oldest_key)
