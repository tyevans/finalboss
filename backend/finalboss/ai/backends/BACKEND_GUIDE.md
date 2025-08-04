# AI Backend System

The finalboss AI backend system provides a pluggable architecture for powering AI agents with different decision-making engines. This allows you to choose between simple rule-based systems, LLM-powered agents, or custom AI implementations.

## Overview

The AI system now supports pluggable backends that can be configured when creating the AISystem. Backends implement the decision-making logic for AI agents, taking agent context and returning decisions about what the agent should do next.

## Available Backends

### 1. Dummy Backend (`dummy`)
- **Purpose**: Simple rule-based fallback and testing
- **Requirements**: None (always available)
- **Behavior**: Basic state transitions based on goals and context
- **Use case**: Development, testing, fallback when other backends fail

### 2. Ollama Backend (`ollama`)  
- **Purpose**: LLM-powered intelligent decision making
- **Requirements**: Ollama server running and accessible
- **Behavior**: Uses natural language processing to make contextual decisions
- **Use case**: Production intelligent agents, research scenarios

## Usage

### Basic Setup

```python
from finalboss import World
from finalboss.systems import AISystem

# Create AI system with a specific backend
world = World()

# Using dummy backend (simple rules)
ai_system = AISystem(priority=50, backend_name="dummy")
world.add_system(ai_system)

# Using Ollama backend (LLM-powered)
ai_system = AISystem(priority=50, backend_name="ollama")
world.add_system(ai_system)

# Using default behavior (no backend, built-in state processing)
ai_system = AISystem(priority=50)  # backend_name=None
world.add_system(ai_system)
```

### Agent Components

Agents need these components to work with backends:

```python
from finalboss.components import AIComponent, IdentityComponent, GoalComponent

# Core AI component
ai_component = AIComponent(
    reasoning_model="gemma3:12b",  # Model for LLM backends
    temperature=0.7,              # Creativity level
    decision_frequency=1.0        # Seconds between decisions
)

# Identity for context
identity = IdentityComponent(
    name="ExplorerBot",
    description="An autonomous exploration agent",
    agent_type="explorer"
)

# Goals to pursue
goals = GoalComponent(
    primary_goal="explore unknown areas",
    secondary_goals=["map terrain", "report findings"]
)
```

## Backend Architecture

### Base Backend Class

All backends inherit from `AIBackend`:

```python
from finalboss.ai.backends.base import AIBackend

class CustomBackend(AIBackend):
    def __init__(self, name: str = "custom"):
        super().__init__(name)
    
    async def initialize(self) -> None:
        """Initialize the backend (called once)"""
        pass
    
    async def supports_state(self, state: AIState) -> bool:
        """Check if backend handles this state"""
        return True
    
    async def process_agent(self, entity, ai_component, identity, context, component_manager):
        """Make decisions for an agent"""
        return {
            'action': 'do_something',
            'new_state': AIState.ACTING,
            'reasoning': 'Why this decision was made',
            'confidence': 0.8,
            'message': 'Optional message to send',
            'tool_calls': ['tool1', 'tool2']  # Optional tools to use
        }
```

### Registration

Register your backend with the system:

```python
from finalboss.ai.backends.registry import get_registry

# Register your backend
registry = get_registry()
registry.register("custom", CustomBackend)

# Use in AI system
ai_system = AISystem(backend_name="custom")
```

## Decision Format

Backends return decisions as dictionaries with these fields:

- **action** (str, required): Description of what the agent wants to do
- **new_state** (AIState, required): Next state for the agent
- **reasoning** (str, optional): Explanation of the decision
- **confidence** (float, optional): Confidence level (0.0 to 1.0)
- **message** (str, optional): Message to send to other agents
- **tool_calls** (list, optional): Tools the agent wants to use

## Context Information

Backends receive rich context about the agent:

```python
context = {
    'position': {'x': 10, 'y': 5, 'z': 0},
    'inventory': {
        'items': ['map', 'compass'],
        'capacity': 10,
        'used_capacity': 2
    },
    'goals': {
        'current': ['explore area', 'find resources'],
        'completed': 3,
        'priorities': {'explore area': 1.0},
        'progress': {'explore area': 0.3}
    },
    'memory': {
        'recent_events': ['moved north', 'found landmark'],
        'important_facts': ['water source at (5,10)'],
        'knowledge_count': 15
    }
}
```

## Error Handling

The system provides robust error handling:

1. **Backend failure**: Falls back to default state processing
2. **Backend unavailable**: Uses default behavior with logging
3. **Decision errors**: Applies safe fallback decisions

## Performance Considerations

- **Dummy backend**: ~0.1ms per decision
- **Ollama backend**: ~500-2000ms per decision (depends on model)
- **Caching**: Backend instances are cached and reused
- **Async**: All backends use async/await for non-blocking execution

## Configuration

### Environment Variables

```bash
# Ollama configuration
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=gemma3:12b

# Logging
LOG_LEVEL=INFO
```

### Code Configuration

```python
# Configure Ollama backend
backend = OllamaBackend(model="llama3:8b")

# Register with custom name
registry.register("llama", backend)
```

## Examples

See `examples/ai_backend_example.py` for a complete working example demonstrating both dummy and Ollama backends.

## Extending the System

### Custom Backends

Create domain-specific backends:

```python
class TradingBackend(AIBackend):
    """Specialized backend for trading agents"""
    
    async def process_agent(self, entity, ai_component, identity, context, component_manager):
        # Analyze market conditions
        # Make trading decisions
        # Return appropriate actions
        pass
```

### Custom Tools

Backends can request tool usage:

```python
return {
    'action': 'analyze_market',
    'new_state': AIState.ACTING,
    'tool_calls': ['get_market_data', 'calculate_profit']
}
```

## Migration Guide

### From Old AI System

The new backend system is backwards compatible. Existing code will continue to work with the default behavior.

### Adding Backends

1. Keep your existing AISystem initialization
2. Add `backend_name` parameter to enable backends
3. Test with dummy backend first
4. Configure Ollama for LLM-powered agents

```python
# Before
ai_system = AISystem(priority=50)

# After
ai_system = AISystem(priority=50, backend_name="ollama")
```

## Troubleshooting

### Common Issues

1. **"Backend 'ollama' not found"**
   - Solution: Ensure Ollama is installed and running
   - Check: `curl http://localhost:11434/api/tags`

2. **"LLM backend failed, falling back"**
   - Solution: Check Ollama server connection
   - Verify: Model is available (`ollama list`)

3. **Slow performance with Ollama**
   - Solution: Use smaller models (e.g., `gemma2:2b`)
   - Consider: Adjusting `decision_frequency` to reduce calls

### Debug Logging

Enable debug logging to see backend decisions:

```python
from finalboss.utils.logging_config import configure_logging

configure_logging(level="DEBUG", show_colors=True)
```

This will show detailed information about backend selection, decisions, and fallbacks.
