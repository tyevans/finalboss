"""
Decision-making and planning components for AI agents.

These components handle high-level decision processes:
- DecisionPluginComponent: Manages decision-making plugins and strategies
- PlanningComponent: Handles multi-step planning and execution
- ReasoningComponent: Manages reasoning chains and logical processes
"""

from typing import Dict, List, Any, Optional, Set, Callable, Union
from enum import Enum
from pydantic import Field, validator
from ...core.component import Component


class DecisionStrategy(Enum):
    """Different decision-making strategies."""
    GREEDY = "greedy"
    RANDOM = "random"
    WEIGHTED_RANDOM = "weighted_random"
    MINIMAX = "minimax"
    MONTE_CARLO = "monte_carlo"
    UTILITY_BASED = "utility_based"
    RULE_BASED = "rule_based"
    LEARNED = "learned"


class PlanningAlgorithm(Enum):
    """Planning algorithms for multi-step decision making."""
    FORWARD_SEARCH = "forward_search"
    BACKWARD_SEARCH = "backward_search"
    HIERARCHICAL = "hierarchical"
    A_STAR = "a_star"
    DYNAMIC_PROGRAMMING = "dynamic_programming"
    REINFORCEMENT_LEARNING = "reinforcement_learning"


class ReasoningType(Enum):
    """Types of reasoning processes."""
    DEDUCTIVE = "deductive"
    INDUCTIVE = "inductive"
    ABDUCTIVE = "abductive"
    ANALOGICAL = "analogical"
    CASE_BASED = "case_based"
    CAUSAL = "causal"
    PROBABILISTIC = "probabilistic"


class DecisionPluginComponent(Component):
    """
    Manages decision-making plugins and strategies for AI agents.
    
    This component allows agents to use different decision-making
    approaches and plugins based on the situation.
    """
    
    # Active decision strategy
    primary_strategy: DecisionStrategy = DecisionStrategy.UTILITY_BASED
    fallback_strategies: List[DecisionStrategy] = Field(
        default_factory=lambda: [DecisionStrategy.GREEDY, DecisionStrategy.RANDOM],
        description="Fallback strategies if primary fails"
    )
    
    # Strategy configurations
    strategy_configs: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Configuration for each strategy"
    )
    
    # Decision plugins (callable functions/classes)
    registered_plugins: Dict[str, str] = Field(
        default_factory=dict,
        description="Registry of available decision plugins"
    )
    active_plugins: Set[str] = Field(
        default_factory=set,
        description="Currently active decision plugins"
    )
    
    # Decision criteria and weights
    decision_criteria: Dict[str, float] = Field(
        default_factory=lambda: {
            'goal_alignment': 0.3,
            'risk_assessment': 0.2,
            'resource_efficiency': 0.2,
            'time_urgency': 0.15,
            'past_success': 0.15
        },
        description="Weights for different decision criteria"
    )
    
    # Option evaluation
    max_options_considered: int = Field(default=10, gt=0, description="Maximum options to evaluate")
    option_generation_timeout: float = Field(default=5.0, gt=0.0, description="Timeout for option generation")
    
    # Decision history and learning
    decision_history: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="History of decisions made"
    )
    success_rates: Dict[str, float] = Field(
        default_factory=dict,
        description="Success rates for different decision types"
    )
    
    # Performance settings
    enable_parallel_evaluation: bool = Field(default=True, description="Enable parallel option evaluation")
    cache_decision_trees: bool = Field(default=True, description="Cache decision trees for reuse")
    learning_enabled: bool = Field(default=True, description="Enable learning from decision outcomes")
    
    @validator('decision_criteria')
    def validate_criteria_weights(cls, v):
        """Ensure decision criteria weights sum to approximately 1.0."""
        total_weight = sum(v.values())
        if abs(total_weight - 1.0) > 0.01:
            # Normalize weights
            return {k: weight / total_weight for k, weight in v.items()}
        return v
    
    def register_plugin(self, plugin_name: str, plugin_class: str) -> None:
        """Register a decision plugin."""
        self.registered_plugins[plugin_name] = plugin_class
    
    def activate_plugin(self, plugin_name: str) -> None:
        """Activate a registered decision plugin."""
        if plugin_name in self.registered_plugins:
            self.active_plugins.add(plugin_name)
    
    def deactivate_plugin(self, plugin_name: str) -> None:
        """Deactivate a decision plugin."""
        self.active_plugins.discard(plugin_name)
    
    def set_strategy_config(self, strategy: DecisionStrategy, config: Dict[str, Any]) -> None:
        """Set configuration for a decision strategy."""
        self.strategy_configs[strategy.value] = config
    
    def update_decision_criteria(self, criteria_updates: Dict[str, float]) -> None:
        """Update decision criteria weights."""
        self.decision_criteria.update(criteria_updates)
        # Re-normalize weights
        total_weight = sum(self.decision_criteria.values())
        if total_weight > 0:
            self.decision_criteria = {
                k: v / total_weight for k, v in self.decision_criteria.items()
            }
    
    def record_decision(self, decision_data: Dict[str, Any]) -> None:
        """Record a decision for learning and analysis."""
        self.decision_history.append(decision_data)
        
        # Limit history size
        if len(self.decision_history) > 1000:
            self.decision_history = self.decision_history[-500:]
    
    def update_success_rate(self, decision_type: str, success: bool) -> None:
        """Update success rate for a decision type."""
        if decision_type not in self.success_rates:
            self.success_rates[decision_type] = 0.5  # Start with neutral
        
        # Update with exponential moving average
        alpha = 0.1  # Learning rate
        current_rate = self.success_rates[decision_type]
        new_value = 1.0 if success else 0.0
        self.success_rates[decision_type] = current_rate * (1 - alpha) + new_value * alpha
    
    def get_strategy_performance(self) -> Dict[str, float]:
        """Get performance metrics for each strategy."""
        strategy_performance = {}
        
        for decision in self.decision_history:
            strategy = decision.get('strategy')
            success = decision.get('success', False)
            
            if strategy:
                if strategy not in strategy_performance:
                    strategy_performance[strategy] = []
                strategy_performance[strategy].append(success)
        
        # Calculate average success rates
        return {
            strategy: sum(successes) / len(successes) if successes else 0.0
            for strategy, successes in strategy_performance.items()
        }


class PlanningComponent(Component):
    """
    Handles multi-step planning and execution for AI agents.
    
    This component manages planning algorithms, plan execution,
    and adaptation when plans need to change.
    """
    
    # Current plan
    active_plan: Optional[Dict[str, Any]] = Field(default=None, description="Currently active plan")
    plan_steps: List[Dict[str, Any]] = Field(default_factory=list, description="Steps in current plan")
    current_step_index: int = Field(default=0, ge=0, description="Current step being executed")
    
    # Planning configuration
    planning_algorithm: PlanningAlgorithm = PlanningAlgorithm.FORWARD_SEARCH
    max_planning_depth: int = Field(default=10, gt=0, description="Maximum planning depth")
    planning_timeout: float = Field(default=30.0, gt=0.0, description="Planning timeout in seconds")
    
    # Plan quality metrics
    plan_success_probability: float = Field(default=0.0, ge=0.0, le=1.0, description="Estimated plan success probability")
    plan_estimated_cost: float = Field(default=0.0, ge=0.0, description="Estimated cost of plan execution")
    plan_estimated_duration: float = Field(default=0.0, ge=0.0, description="Estimated plan duration")
    
    # Replanning triggers
    replan_threshold: float = Field(default=0.3, ge=0.0, le=1.0, description="Threshold for triggering replanning")
    max_replanning_attempts: int = Field(default=3, ge=0, description="Maximum replanning attempts")
    current_replanning_attempts: int = 0
    
    # Plan monitoring
    step_success_history: List[bool] = Field(default_factory=list, description="Success history of plan steps")
    plan_deviation_score: float = Field(default=0.0, ge=0.0, description="How much execution deviates from plan")
    
    # Contingency planning
    contingency_plans: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Contingency plans for different failure scenarios"
    )
    enable_contingency_planning: bool = Field(default=True, description="Enable contingency plan generation")
    
    # Learning and adaptation
    plan_templates: Dict[str, List[Dict[str, Any]]] = Field(
        default_factory=dict,
        description="Learned plan templates for common scenarios"
    )
    adaptation_learning_rate: float = Field(default=0.1, ge=0.0, le=1.0, description="Rate of plan adaptation learning")
    
    def create_plan(self, goal: str, constraints: Optional[Dict[str, Any]] = None,
                   preferences: Optional[Dict[str, Any]] = None) -> bool:
        """Create a new plan for achieving a goal."""
        plan_data = {
            'goal': goal,
            'created_at': 0.0,  # Would be current timestamp
            'constraints': constraints or {},
            'preferences': preferences or {},
            'algorithm': self.planning_algorithm.value
        }
        
        # Generate plan steps (simplified - would use actual planning algorithm)
        steps = self._generate_plan_steps(goal, constraints, preferences)
        
        if steps:
            self.active_plan = plan_data
            self.plan_steps = steps
            self.current_step_index = 0
            self.current_replanning_attempts = 0
            self._estimate_plan_metrics()
            return True
        
        return False
    
    def get_current_step(self) -> Optional[Dict[str, Any]]:
        """Get the current step in the plan."""
        if (self.plan_steps and 
            0 <= self.current_step_index < len(self.plan_steps)):
            return self.plan_steps[self.current_step_index]
        return None
    
    def advance_step(self, step_success: bool) -> bool:
        """Advance to the next step in the plan."""
        self.step_success_history.append(step_success)
        
        if step_success:
            self.current_step_index += 1
            self._update_plan_deviation_score(0.0)  # No deviation if successful
            return self.current_step_index < len(self.plan_steps)
        else:
            # Handle step failure
            self._update_plan_deviation_score(1.0)  # Maximum deviation for failure
            return self._handle_step_failure()
    
    def should_replan(self) -> bool:
        """Check if the plan should be replanned."""
        if not self.active_plan:
            return False
        
        # Check deviation score
        if self.plan_deviation_score > self.replan_threshold:
            return True
        
        # Check recent failure rate
        if len(self.step_success_history) >= 3:
            recent_failures = sum(1 for success in self.step_success_history[-3:] if not success)
            if recent_failures >= 2:
                return True
        
        return False
    
    def replan(self, new_constraints: Optional[Dict[str, Any]] = None) -> bool:
        """Replan the current goal with updated constraints."""
        if not self.active_plan or self.current_replanning_attempts >= self.max_replanning_attempts:
            return False
        
        self.current_replanning_attempts += 1
        
        # Merge new constraints with existing ones
        updated_constraints = self.active_plan.get('constraints', {}).copy()
        if new_constraints:
            updated_constraints.update(new_constraints)
        
        # Create new plan
        return self.create_plan(
            self.active_plan['goal'],
            updated_constraints,
            self.active_plan.get('preferences')
        )
    
    def add_contingency_plan(self, failure_scenario: str, contingency_steps: List[Dict[str, Any]]) -> None:
        """Add a contingency plan for a specific failure scenario."""
        self.contingency_plans[failure_scenario] = {
            'steps': contingency_steps,
            'created_at': 0.0,
            'usage_count': 0
        }
    
    def execute_contingency_plan(self, scenario: str) -> bool:
        """Execute a contingency plan for a failure scenario."""
        if scenario in self.contingency_plans:
            contingency = self.contingency_plans[scenario]
            contingency['usage_count'] += 1
            
            # Replace current plan steps with contingency steps
            self.plan_steps = contingency['steps']
            self.current_step_index = 0
            return True
        
        return False
    
    def save_plan_template(self, template_name: str) -> None:
        """Save the current successful plan as a template."""
        if self.active_plan and self.plan_steps:
            # Only save if plan was mostly successful
            success_rate = sum(self.step_success_history) / len(self.step_success_history) if self.step_success_history else 0.0
            
            if success_rate >= 0.7:  # 70% success threshold
                self.plan_templates[template_name] = [step.copy() for step in self.plan_steps]
    
    def load_plan_template(self, template_name: str, goal: str) -> bool:
        """Load a plan template and adapt it for a new goal."""
        if template_name in self.plan_templates:
            template_steps = self.plan_templates[template_name]
            
            # Adapt template steps for new goal (simplified)
            adapted_steps = [step.copy() for step in template_steps]
            
            self.active_plan = {
                'goal': goal,
                'created_at': 0.0,
                'template_used': template_name,
                'algorithm': 'template_based'
            }
            self.plan_steps = adapted_steps
            self.current_step_index = 0
            return True
        
        return False
    
    def _generate_plan_steps(self, goal: str, constraints: Optional[Dict[str, Any]], 
                           preferences: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate plan steps using the configured algorithm."""
        # Simplified plan generation - in reality would use sophisticated algorithms
        steps = [
            {'action': 'analyze_goal', 'parameters': {'goal': goal}},
            {'action': 'gather_resources', 'parameters': {}},
            {'action': 'execute_towards_goal', 'parameters': {'goal': goal}},
            {'action': 'verify_completion', 'parameters': {}}
        ]
        return steps
    
    def _estimate_plan_metrics(self) -> None:
        """Estimate plan success probability, cost, and duration."""
        if not self.plan_steps:
            return
        
        # Simplified estimation - would use more sophisticated models
        base_probability = 0.8
        step_count_penalty = len(self.plan_steps) * 0.05
        
        self.plan_success_probability = max(0.1, base_probability - step_count_penalty)
        self.plan_estimated_cost = len(self.plan_steps) * 10.0  # Arbitrary cost per step
        self.plan_estimated_duration = len(self.plan_steps) * 60.0  # 1 minute per step
    
    def _handle_step_failure(self) -> bool:
        """Handle failure of a plan step."""
        # Try contingency plans first
        current_step = self.get_current_step()
        if current_step and self.enable_contingency_planning:
            step_type = current_step.get('action', 'unknown')
            if self.execute_contingency_plan(f"{step_type}_failure"):
                return True
        
        # Check if we should replan
        if self.should_replan():
            return self.replan()
        
        # Skip failed step and continue (last resort)
        self.current_step_index += 1
        return self.current_step_index < len(self.plan_steps)
    
    def _update_plan_deviation_score(self, step_deviation: float) -> None:
        """Update the overall plan deviation score."""
        # Exponential moving average
        alpha = 0.2
        self.plan_deviation_score = (
            self.plan_deviation_score * (1 - alpha) + 
            step_deviation * alpha
        )


class ReasoningComponent(Component):
    """
    Manages reasoning chains and logical processes for AI agents.
    
    This component handles different types of reasoning and
    maintains reasoning state for complex decision processes.
    """
    
    # Current reasoning process
    active_reasoning_type: ReasoningType = ReasoningType.DEDUCTIVE
    reasoning_chain: List[Dict[str, Any]] = Field(default_factory=list, description="Current reasoning chain")
    reasoning_confidence: float = Field(default=0.5, ge=0.0, le=1.0, description="Confidence in reasoning")
    
    # Reasoning configuration
    max_reasoning_depth: int = Field(default=10, gt=0, description="Maximum reasoning chain depth")
    reasoning_timeout: float = Field(default=15.0, gt=0.0, description="Reasoning timeout in seconds")
    confidence_threshold: float = Field(default=0.7, ge=0.0, le=1.0, description="Minimum confidence for conclusions")
    
    # Knowledge and facts
    known_facts: Set[str] = Field(default_factory=set, description="Known facts for reasoning")
    assumptions: Set[str] = Field(default_factory=set, description="Current assumptions")
    hypotheses: List[Dict[str, Any]] = Field(default_factory=list, description="Active hypotheses")
    
    # Reasoning rules
    inference_rules: Dict[str, Dict[str, Any]] = Field(
        default_factory=dict,
        description="Logical inference rules"
    )
    heuristic_rules: Dict[str, float] = Field(
        default_factory=dict,
        description="Heuristic rules with confidence scores"
    )
    
    # Case-based reasoning
    case_library: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Library of past reasoning cases"
    )
    similarity_threshold: float = Field(default=0.6, ge=0.0, le=1.0, description="Threshold for case similarity")
    
    # Reasoning history and learning
    reasoning_history: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="History of reasoning processes"
    )
    successful_patterns: Dict[str, int] = Field(
        default_factory=dict,
        description="Count of successful reasoning patterns"
    )
    
    def start_reasoning(self, reasoning_type: ReasoningType, initial_premise: str) -> None:
        """Start a new reasoning process."""
        self.active_reasoning_type = reasoning_type
        self.reasoning_chain = [{
            'step': 0,
            'type': 'premise',
            'content': initial_premise,
            'confidence': 1.0
        }]
        self.reasoning_confidence = 1.0
    
    def add_reasoning_step(self, step_type: str, content: str, confidence: float = 0.8,
                          justification: Optional[str] = None) -> None:
        """Add a step to the current reasoning chain."""
        if len(self.reasoning_chain) >= self.max_reasoning_depth:
            return
        
        step = {
            'step': len(self.reasoning_chain),
            'type': step_type,
            'content': content,
            'confidence': max(0.0, min(1.0, confidence)),
            'justification': justification
        }
        
        self.reasoning_chain.append(step)
        self._update_reasoning_confidence()
    
    def add_fact(self, fact: str) -> None:
        """Add a known fact for reasoning."""
        self.known_facts.add(fact)
    
    def add_assumption(self, assumption: str) -> None:
        """Add an assumption for reasoning."""
        self.assumptions.add(assumption)
    
    def add_hypothesis(self, hypothesis: str, evidence: List[str], confidence: float = 0.5) -> None:
        """Add a hypothesis with supporting evidence."""
        hypothesis_data = {
            'hypothesis': hypothesis,
            'evidence': evidence,
            'confidence': confidence,
            'created_at': 0.0
        }
        self.hypotheses.append(hypothesis_data)
    
    def evaluate_hypothesis(self, hypothesis_index: int, new_evidence: List[str]) -> float:
        """Evaluate a hypothesis with new evidence."""
        if 0 <= hypothesis_index < len(self.hypotheses):
            hypothesis = self.hypotheses[hypothesis_index]
            
            # Add new evidence
            hypothesis['evidence'].extend(new_evidence)
            
            # Recalculate confidence (simplified)
            evidence_count = len(hypothesis['evidence'])
            confidence_boost = min(0.2, evidence_count * 0.05)
            hypothesis['confidence'] = min(1.0, hypothesis['confidence'] + confidence_boost)
            
            return hypothesis['confidence']
        
        return 0.0
    
    def apply_inference_rule(self, rule_name: str, premises: List[str]) -> Optional[str]:
        """Apply an inference rule to derive a conclusion."""
        if rule_name in self.inference_rules:
            rule = self.inference_rules[rule_name]
            
            # Check if premises match rule conditions (simplified)
            if len(premises) >= rule.get('required_premises', 1):
                conclusion = rule.get('conclusion_template', '').format(*premises)
                confidence = rule.get('confidence', 0.8)
                
                self.add_reasoning_step(
                    'inference',
                    conclusion,
                    confidence,
                    f"Applied rule: {rule_name}"
                )
                
                return conclusion
        
        return None
    
    def find_similar_cases(self, current_situation: str) -> List[Dict[str, Any]]:
        """Find similar cases from the case library."""
        similar_cases = []
        
        for case in self.case_library:
            # Calculate similarity (simplified - would use semantic similarity)
            situation_words = set(current_situation.lower().split())
            case_words = set(case.get('situation', '').lower().split())
            
            if situation_words and case_words:
                similarity = len(situation_words.intersection(case_words)) / len(situation_words.union(case_words))
                
                if similarity >= self.similarity_threshold:
                    case_copy = case.copy()
                    case_copy['similarity'] = similarity
                    similar_cases.append(case_copy)
        
        # Sort by similarity
        similar_cases.sort(key=lambda x: x['similarity'], reverse=True)
        return similar_cases
    
    def conclude_reasoning(self) -> Optional[str]:
        """Draw a final conclusion from the reasoning chain."""
        if not self.reasoning_chain:
            return None
        
        # Check if confidence meets threshold
        if self.reasoning_confidence < self.confidence_threshold:
            return None
        
        # Generate conclusion based on reasoning type
        last_step = self.reasoning_chain[-1]
        conclusion = last_step['content']
        
        # Record successful reasoning pattern
        pattern = f"{self.active_reasoning_type.value}_{len(self.reasoning_chain)}"
        self.successful_patterns[pattern] = self.successful_patterns.get(pattern, 0) + 1
        
        # Save to history
        self.reasoning_history.append({
            'type': self.active_reasoning_type.value,
            'chain': self.reasoning_chain.copy(),
            'conclusion': conclusion,
            'confidence': self.reasoning_confidence,
            'timestamp': 0.0
        })
        
        return conclusion
    
    def _update_reasoning_confidence(self) -> None:
        """Update overall reasoning confidence based on chain."""
        if not self.reasoning_chain:
            self.reasoning_confidence = 0.0
            return
        
        # Calculate confidence as product of step confidences
        confidence_product = 1.0
        for step in self.reasoning_chain:
            confidence_product *= step.get('confidence', 0.5)
        
        # Apply decay for longer chains
        chain_length_penalty = 0.95 ** len(self.reasoning_chain)
        self.reasoning_confidence = confidence_product * chain_length_penalty
