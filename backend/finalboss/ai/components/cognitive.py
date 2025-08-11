"""
Core cognitive components for AI agents.

These components handle the fundamental cognitive processes:
- AIComponent: Core AI state and behavior management
- GoalComponent: Goal tracking and prioritization
- MemoryComponent: Memory storage and retrieval
"""

from typing import Dict, List, Any, Optional, Set
from enum import Enum
from pydantic import Field, validator
from ...core.component import Component


class AIState(Enum):
    """Possible states for AI agents with clear state transitions."""
    IDLE = "idle"
    THINKING = "thinking"
    ACTING = "acting"
    COMMUNICATING = "communicating"
    LEARNING = "learning"
    ERROR = "error"


class MemoryType(Enum):
    """Types of memories for better organization."""
    OBSERVATION = "observation"
    ACTION = "action"
    COMMUNICATION = "communication"
    LEARNING = "learning"
    EPISODIC = "episodic"


class AIComponent(Component):
    """
    Core AI component for agent behavior and decision making.
    
    This component manages the AI state and parameters for an agent,
    providing the foundation for AI-driven behavior.
    """

    # Core AI state
    state: AIState = AIState.IDLE
    previous_state: Optional[AIState] = None
    state_duration: float = 0.0
    
    # AI model configuration
    reasoning_model: str = Field(default="gpt-4", description="AI model to use for reasoning")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="Model creativity level")
    max_tokens: int = Field(default=1000, gt=0, description="Maximum tokens for AI response")
    context_window: int = Field(default=8000, gt=0, description="Context window size")
    
    # Backend configuration
    backend_type: Optional[str] = Field(default="dummy", description="Type of AI backend to use")
    backend_config: Dict[str, Any] = Field(default_factory=dict, description="Backend-specific configuration")
    inference_backend_id: Optional[str] = Field(default=None, description="ID of the inference backend")
    
    # Decision making parameters
    decision_frequency: float = Field(default=1.0, gt=0.0, description="Seconds between decisions")
    last_decision_time: float = 0.0
    decision_count: int = 0
    
    # Current context and state
    current_thought: Optional[str] = None
    current_action: Optional[str] = None
    confidence_level: float = Field(default=0.5, ge=0.0, le=1.0)
    
    # Performance tracking
    processing_time_ms: float = 0.0
    error_count: int = 0
    last_error: Optional[str] = None
    
    # Behavioral parameters
    risk_tolerance: float = Field(default=0.5, ge=0.0, le=1.0, description="Agent's risk tolerance")
    exploration_bias: float = Field(default=0.3, ge=0.0, le=1.0, description="Tendency to explore vs exploit")
    
    @validator('state')
    def validate_state_transition(cls, v, values):
        """Validate that state transitions are logical."""
        if 'previous_state' in values and values['previous_state'] is not None:
            # Add logic for valid state transitions if needed
            pass
        return v
    
    def should_make_decision(self, current_time: float) -> bool:
        """Check if it's time for the AI to make a new decision."""
        return (current_time - self.last_decision_time) >= self.decision_frequency
    
    def update_decision_time(self, current_time: float) -> None:
        """Update the last decision timestamp and increment counter."""
        self.last_decision_time = current_time
        self.decision_count += 1
    
    def transition_state(self, new_state: AIState) -> None:
        """Transition to a new state, tracking previous state."""
        self.previous_state = self.state
        self.state = new_state
        self.state_duration = 0.0
    
    def record_error(self, error_message: str) -> None:
        """Record an error for debugging and monitoring."""
        self.error_count += 1
        self.last_error = error_message
        self.transition_state(AIState.ERROR)


class GoalComponent(Component):
    """
    Represents an agent's goals and objectives with advanced tracking.
    
    This component manages goal hierarchies, progress tracking, and
    dynamic goal adjustment based on agent performance.
    """
    
    # Goal structure
    primary_goal: str = Field(default="", description="Main objective for the agent")
    secondary_goals: List[str] = Field(default_factory=list, description="Supporting objectives")
    completed_goals: List[str] = Field(default_factory=list, description="Successfully completed goals")
    failed_goals: List[str] = Field(default_factory=list, description="Goals that failed or were abandoned")
    
    # Goal tracking
    goal_progress: Dict[str, float] = Field(default_factory=dict, description="Progress on each goal (0.0-1.0)")
    goal_priorities: Dict[str, float] = Field(default_factory=dict, description="Priority weights for goals")
    goal_deadlines: Dict[str, Optional[float]] = Field(default_factory=dict, description="Optional deadlines for goals")
    goal_created_time: Dict[str, float] = Field(default_factory=dict, description="When each goal was created")
    
    # Goal performance metrics
    goal_success_rate: float = Field(default=0.0, ge=0.0, le=1.0, description="Historical goal completion rate")
    average_completion_time: float = Field(default=0.0, ge=0.0, description="Average time to complete goals")
    
    @validator('goal_progress')
    def validate_progress_values(cls, v):
        """Ensure all progress values are between 0.0 and 1.0."""
        for goal, progress in v.items():
            if not (0.0 <= progress <= 1.0):
                raise ValueError(f"Progress for goal '{goal}' must be between 0.0 and 1.0")
        return v
    
    def add_goal(self, goal: str, priority: float = 1.0, deadline: Optional[float] = None, 
                 created_time: Optional[float] = None) -> None:
        """Add a new goal with comprehensive tracking."""
        if goal and goal not in self.secondary_goals and goal != self.primary_goal:
            self.secondary_goals.append(goal)
            self.goal_priorities[goal] = max(0.0, min(10.0, priority))
            self.goal_progress[goal] = 0.0
            self.goal_deadlines[goal] = deadline
            self.goal_created_time[goal] = created_time or 0.0
    
    def complete_goal(self, goal: str, completion_time: Optional[float] = None) -> None:
        """Mark a goal as completed and update metrics."""
        if goal in self.secondary_goals:
            self.secondary_goals.remove(goal)
            self.completed_goals.append(goal)
            self._cleanup_goal_data(goal)
            self._update_success_metrics(goal, True, completion_time)
        elif goal == self.primary_goal:
            self.completed_goals.append(goal)
            self.primary_goal = ""
            self._update_success_metrics(goal, True, completion_time)
    
    def fail_goal(self, goal: str, failure_time: Optional[float] = None) -> None:
        """Mark a goal as failed and update metrics."""
        if goal in self.secondary_goals:
            self.secondary_goals.remove(goal)
            self.failed_goals.append(goal)
            self._cleanup_goal_data(goal)
            self._update_success_metrics(goal, False, failure_time)
    
    def update_progress(self, goal: str, progress: float) -> None:
        """Update progress on a specific goal with validation."""
        if goal in self.goal_progress:
            self.goal_progress[goal] = max(0.0, min(1.0, progress))
    
    def get_highest_priority_goal(self) -> Optional[str]:
        """Get the goal with highest priority, considering deadlines."""
        if not self.goal_priorities:
            return self.primary_goal if self.primary_goal else None
        
        # Factor in deadlines for priority calculation
        adjusted_priorities = {}
        current_time = 0.0  # Would be passed from system in real implementation
        
        for goal, priority in self.goal_priorities.items():
            deadline = self.goal_deadlines.get(goal)
            if deadline and deadline > current_time:
                # Increase priority as deadline approaches
                time_factor = 1.0 + (1.0 / max(0.1, deadline - current_time))
                adjusted_priorities[goal] = priority * time_factor
            else:
                adjusted_priorities[goal] = priority
        
        return max(adjusted_priorities.items(), key=lambda x: x[1])[0]
    
    def get_overdue_goals(self, current_time: float) -> List[str]:
        """Get goals that have passed their deadlines."""
        overdue = []
        for goal, deadline in self.goal_deadlines.items():
            if deadline and current_time > deadline and goal in self.secondary_goals:
                overdue.append(goal)
        return overdue
    
    def _cleanup_goal_data(self, goal: str) -> None:
        """Clean up tracking data for a completed/failed goal."""
        self.goal_progress.pop(goal, None)
        self.goal_priorities.pop(goal, None)
        self.goal_deadlines.pop(goal, None)
    
    def _update_success_metrics(self, goal: str, success: bool, completion_time: Optional[float]) -> None:
        """Update goal completion metrics."""
        total_goals = len(self.completed_goals) + len(self.failed_goals)
        if total_goals > 0:
            self.goal_success_rate = len(self.completed_goals) / total_goals


class MemoryComponent(Component):
    """
    Advanced memory and learning system for agents.
    
    This component provides sophisticated memory management with
    different memory types, importance weighting, and retrieval mechanisms.
    """
    
    # Memory storage with enhanced structure
    short_term_memory: List[Dict[str, Any]] = Field(default_factory=list, description="Recent memories")
    long_term_memory: List[Dict[str, Any]] = Field(default_factory=list, description="Persistent memories")
    episodic_memory: List[Dict[str, Any]] = Field(default_factory=list, description="Event-based memories")
    semantic_memory: Dict[str, Any] = Field(default_factory=dict, description="Factual knowledge")
    
    # Memory management parameters
    short_term_capacity: int = Field(default=50, gt=0, description="Max short-term memories")
    long_term_capacity: int = Field(default=1000, gt=0, description="Max long-term memories")
    episodic_capacity: int = Field(default=200, gt=0, description="Max episodic memories")
    
    # Memory processing parameters
    memory_decay_rate: float = Field(default=0.01, ge=0.0, le=1.0, description="Rate of memory decay")
    consolidation_threshold: float = Field(default=0.5, ge=0.0, le=1.0, description="Threshold for long-term storage")
    
    # Learning parameters
    learning_rate: float = Field(default=0.1, ge=0.0, le=1.0, description="Rate of knowledge acquisition")
    forgetting_rate: float = Field(default=0.05, ge=0.0, le=1.0, description="Rate of memory degradation")
    
    # Knowledge and patterns
    knowledge_base: Dict[str, Any] = Field(default_factory=dict, description="Structured knowledge")
    pattern_recognition: Dict[str, float] = Field(default_factory=dict, description="Recognized patterns and confidence")
    
    # Memory statistics
    total_memories_processed: int = 0
    memories_consolidated: int = 0
    memories_forgotten: int = 0
    
    def add_memory(self, content: str, memory_type: MemoryType = MemoryType.OBSERVATION,
                   importance: float = 0.5, context: Optional[Dict[str, Any]] = None,
                   timestamp: Optional[float] = None) -> None:
        """Add a new memory with comprehensive metadata."""
        memory = {
            'content': content,
            'type': memory_type.value,
            'importance': max(0.0, min(1.0, importance)),
            'timestamp': timestamp or 0.0,
            'context': context or {},
            'access_count': 0,
            'last_accessed': 0.0,
            'decay_factor': 1.0
        }
        
        self.short_term_memory.append(memory)
        self.total_memories_processed += 1
        self._manage_memory_capacity()
    
    def recall_memories(self, query: str, limit: int = 10, 
                       memory_types: Optional[Set[MemoryType]] = None,
                       importance_threshold: float = 0.0) -> List[Dict[str, Any]]:
        """Advanced memory recall with filtering and relevance scoring."""
        relevant_memories = []
        query_keywords = set(query.lower().split())
        
        # Search all memory stores
        all_memories = (
            self.short_term_memory + 
            self.long_term_memory + 
            self.episodic_memory
        )
        
        for memory in all_memories:
            # Type filtering
            if memory_types and memory.get('type') not in [mt.value for mt in memory_types]:
                continue
                
            # Importance filtering
            if memory.get('importance', 0) < importance_threshold:
                continue
            
            # Content matching with relevance scoring
            memory_content = memory.get('content', '').lower()
            memory_keywords = set(memory_content.split())
            
            # Calculate relevance score
            keyword_overlap = len(query_keywords.intersection(memory_keywords))
            if keyword_overlap > 0:
                relevance_score = (
                    keyword_overlap / len(query_keywords) * 
                    memory.get('importance', 0.5) * 
                    memory.get('decay_factor', 1.0)
                )
                
                memory_copy = memory.copy()
                memory_copy['relevance_score'] = relevance_score
                relevant_memories.append(memory_copy)
                
                # Update access statistics
                memory['access_count'] = memory.get('access_count', 0) + 1
        
        # Sort by relevance and return top results
        relevant_memories.sort(key=lambda x: x['relevance_score'], reverse=True)
        return relevant_memories[:limit]
    
    def update_knowledge(self, key: str, value: Any, confidence: float = 1.0) -> None:
        """Update knowledge base with confidence tracking."""
        self.knowledge_base[key] = {
            'value': value,
            'confidence': max(0.0, min(1.0, confidence)),
            'last_updated': 0.0,
            'update_count': self.knowledge_base.get(key, {}).get('update_count', 0) + 1
        }
    
    def get_knowledge(self, key: str) -> Any:
        """Retrieve knowledge with access tracking."""
        knowledge_item = self.knowledge_base.get(key)
        if knowledge_item:
            knowledge_item['last_accessed'] = 0.0
            knowledge_item['access_count'] = knowledge_item.get('access_count', 0) + 1
            return knowledge_item['value']
        return None
    
    def _manage_memory_capacity(self) -> None:
        """Manage short-term memory capacity through consolidation or forgetting."""
        if len(self.short_term_memory) > self.short_term_capacity:
            # Remove least important memories
            while len(self.short_term_memory) > self.short_term_capacity:
                least_important_idx = min(
                    range(len(self.short_term_memory)),
                    key=lambda i: self.short_term_memory[i].get('importance', 0.5)
                )
                self.short_term_memory.pop(least_important_idx)
                self.memories_forgotten += 1
    
    def get_memory_statistics(self) -> Dict[str, Any]:
        """Get comprehensive memory usage statistics."""
        return {
            'short_term_count': len(self.short_term_memory),
            'long_term_count': len(self.long_term_memory),
            'episodic_count': len(self.episodic_memory),
            'knowledge_items': len(self.knowledge_base),
            'total_processed': self.total_memories_processed,
            'consolidated': self.memories_consolidated,
            'forgotten': self.memories_forgotten,
            'capacity_utilization': {
                'short_term': len(self.short_term_memory) / self.short_term_capacity,
                'long_term': len(self.long_term_memory) / self.long_term_capacity,
                'episodic': len(self.episodic_memory) / self.episodic_capacity
            }
        }
