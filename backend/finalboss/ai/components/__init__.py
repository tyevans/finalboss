"""
AI Components Module

This module provides all the ECS components needed for AI-powered agents in the
finalboss system. The components are organized into logical groups:

- cognitive: Core AI reasoning, memory, and goal components
- context: Context providers and prompt enhancement components
- decision: Decision-making plugins and enhancement components
- processing: Low-level AI processing and state management components

All components follow ECS principles and are designed for optimal performance
with the finalboss.ai processing system.
"""

# Core cognitive components
from .cognitive import (
    AIComponent,
    AIState,
    GoalComponent,
    MemoryComponent,
    MemoryType
)

# Context and prompt components
from .context import (
    ContextProviderComponent,
    PromptEnhancementComponent,
    ContextCacheComponent
)

# Decision and planning components
from .decision import (
    DecisionPluginComponent,
    PlanningComponent,
    ReasoningComponent
)

# Processing and infrastructure components
from .processing import (
    AIProcessingComponent,
    ModelConfigComponent,
    PerformanceMetricsComponent
)

# Tool chaining component for multi-step execution
from .tool_chaining import (
    ToolChainingComponent,
    ToolChainStep,
    ChainStatus
)

__all__ = [
    # Cognitive
    'AIComponent',
    'AIState', 
    'GoalComponent',
    'MemoryComponent',
    'MemoryType',
    
    # Context
    'ContextProviderComponent',
    'PromptEnhancementComponent', 
    'ContextCacheComponent',
    
    # Decision
    'DecisionPluginComponent',
    'PlanningComponent',
    'ReasoningComponent',
    
    # Processing
    'AIProcessingComponent',
    'ModelConfigComponent',
    'PerformanceMetricsComponent',
    
    # Tool Chaining
    'ToolChainingComponent',
    'ToolChainStep',
    'ChainStatus',
]
