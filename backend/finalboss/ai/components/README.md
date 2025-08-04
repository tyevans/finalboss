# AI Components Architecture

This document describes the modular AI components architecture in the finalboss.ai system.

## Overview

The AI components have been restructured into a modular system that better aligns with ECS principles and provides clear separation of concerns. The components are organized into four main categories:

### 1. Cognitive Components (`cognitive.py`)

Core cognitive processes for AI agents:

- **`AIComponent`**: Core AI state and behavior management
  - Manages AI state transitions (IDLE, THINKING, ACTING, etc.)
  - Tracks decision frequency and timing
  - Handles error states and performance metrics
  - Configures AI model parameters

- **`GoalComponent`**: Advanced goal tracking and prioritization
  - Manages hierarchical goals (primary, secondary, completed, failed)
  - Tracks goal progress with deadlines and priorities
  - Provides goal completion metrics and success rates
  - Handles goal lifecycle management

- **`MemoryComponent`**: Sophisticated memory and learning system
  - Multi-type memory storage (short-term, long-term, episodic, semantic)
  - Advanced memory recall with relevance scoring
  - Memory consolidation and decay mechanisms
  - Knowledge base with confidence tracking

### 2. Context Components (`context.py`)

Low-level context management and prompt enhancement:

- **`ContextProviderComponent`**: Manages context providers for agents
  - Controls active context providers (memory, goal, identity, etc.)
  - Manages provider priorities and configurations
  - Handles context truncation and filtering
  - Supports custom context injection

- **`PromptEnhancementComponent`**: Advanced prompt modification system
  - Multiple enhancement types (reasoning chains, examples, constraints)
  - Persona injection and style management
  - Output formatting and schema validation
  - Configurable enhancement pipeline

- **`ContextCacheComponent`**: Performance-optimized context caching
  - Intelligent cache management with TTL and LRU/LFU policies
  - Cache performance metrics and statistics
  - Selective cache invalidation
  - Preload support for frequently accessed contexts

### 3. Decision Components (`decision.py`)

High-level decision making and planning:

- **`DecisionPluginComponent`**: Pluggable decision strategies
  - Multiple decision strategies (greedy, utility-based, Monte Carlo, etc.)
  - Decision criteria weighting and configuration
  - Plugin system for custom decision algorithms
  - Learning from decision outcomes

- **`PlanningComponent`**: Multi-step planning and execution
  - Various planning algorithms (A*, hierarchical, RL)
  - Plan monitoring and replanning triggers
  - Contingency planning for failure scenarios
  - Plan templates and learning

- **`ReasoningComponent`**: Logical reasoning and inference
  - Multiple reasoning types (deductive, inductive, abductive, etc.)
  - Reasoning chain management with confidence tracking
  - Case-based reasoning with similarity matching
  - Inference rule application and hypothesis evaluation

### 4. Processing Components (`processing.py`)

Low-level AI processing infrastructure:

- **`AIProcessingComponent`**: Processing state and queue management
  - Request queuing with priority handling
  - Rate limiting and throttling
  - Error handling and retry logic
  - Performance monitoring and statistics

- **`ModelConfigComponent`**: AI model configuration and switching
  - Multi-provider model support (OpenAI, Anthropic, Google, etc.)
  - Automatic fallback strategies
  - Cost management and tracking
  - Model capability matching for tasks

- **`PerformanceMetricsComponent`**: Comprehensive performance monitoring
  - Response time and token usage tracking
  - Quality metrics and user satisfaction
  - Error analysis and reliability metrics
  - Optimization suggestions and trend analysis

## Integration with finalboss.ai

### Context System Integration

The components integrate seamlessly with the existing context system:

```python
# Context providers automatically detect and use these components
from finalboss.ai.components import (
    AIComponent, 
    MemoryComponent, 
    ContextProviderComponent
)

# The context system can access component data through the registry
context_data = await context_provider.extract_context(entity, component_manager, entity_manager)
```

### Processing System Integration

The processing modules can leverage these components for enhanced functionality:

```python
# Decision processor can use decision plugins
decision_plugin = component_manager.get_component(entity.id, DecisionPluginComponent)
if decision_plugin:
    strategy = decision_plugin.primary_strategy
    # Apply strategy-specific processing
```

### AI System Integration

The AI systems can utilize the full component suite:

```python
# AI system coordinates multiple components
ai_comp = component_manager.get_component(entity.id, AIComponent)
memory_comp = component_manager.get_component(entity.id, MemoryComponent)
goal_comp = component_manager.get_component(entity.id, GoalComponent)

# Process AI decision using all available components
decision = await ai_system.process_decision(entity, [ai_comp, memory_comp, goal_comp])
```

## Usage Examples

### Basic AI Agent Setup

```python
from finalboss.ai.components import *

# Create an entity with AI capabilities
entity = entity_manager.create_entity()

# Add core AI components
ai_component = AIComponent(
    reasoning_model="gpt-4",
    temperature=0.7,
    decision_frequency=2.0
)
component_manager.add_component(entity.id, ai_component)

# Add memory for learning
memory_component = MemoryComponent(
    short_term_capacity=50,
    long_term_capacity=1000
)
component_manager.add_component(entity.id, memory_component)

# Add goal tracking
goal_component = GoalComponent(primary_goal="Complete research task")
component_manager.add_component(entity.id, goal_component)
```

### Advanced Context Configuration

```python
# Setup context provider with custom priorities
context_provider = ContextProviderComponent()
context_provider.set_provider_priority(ContextProviderType.MEMORY, 9.0)
context_provider.enable_provider(ContextProviderType.ENVIRONMENT, {
    'range': 10,
    'detail_level': 'high'
})

# Configure prompt enhancements
prompt_enhancer = PromptEnhancementComponent()
prompt_enhancer.enable_enhancement(PromptEnhancementType.REASONING_CHAIN)
prompt_enhancer.add_constraint("Always provide reasoning for decisions", is_hard=True)
prompt_enhancer.set_persona(['analytical', 'methodical', 'thorough'], 'professional')
```

### Decision and Planning Setup

```python
# Configure decision making
decision_plugin = DecisionPluginComponent(
    primary_strategy=DecisionStrategy.UTILITY_BASED,
    decision_criteria={
        'goal_alignment': 0.4,
        'risk_assessment': 0.3,
        'resource_efficiency': 0.3
    }
)

# Setup planning
planning_comp = PlanningComponent(
    planning_algorithm=PlanningAlgorithm.HIERARCHICAL,
    max_planning_depth=8
)

# Add contingency planning
planning_comp.add_contingency_plan('resource_shortage', [
    {'action': 'request_additional_resources'},
    {'action': 'adjust_goal_scope'},
    {'action': 'seek_alternative_approach'}
])
```

## Benefits of the Modular Architecture

1. **Separation of Concerns**: Each component handles a specific aspect of AI functionality
2. **Composability**: Components can be mixed and matched based on agent requirements
3. **Performance**: Components can be optimized independently and cached efficiently
4. **Extensibility**: New components can be added without affecting existing ones
5. **Testing**: Each component can be tested in isolation
6. **Maintainability**: Clear boundaries make the codebase easier to understand and maintain

## Migration from Previous Architecture

The previous monolithic `components.py` file has been split into focused modules. Existing code should continue to work through the main module imports:

```python
# Old import (still works)
from finalboss.ai.components import AIComponent, GoalComponent, MemoryComponent

# New detailed imports (recommended for new code)
from finalboss.ai.components.cognitive import AIComponent, AIState
from finalboss.ai.components.context import ContextProviderComponent
from finalboss.ai.components.decision import DecisionPluginComponent
from finalboss.ai.components.processing import AIProcessingComponent
```

This modular architecture provides a solid foundation for building sophisticated AI agents while maintaining clean ECS principles and high performance.
