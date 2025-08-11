"""
AI model configuration and management components.

This module contains components for managing AI model configurations:
- ModelConfigComponent: Handles AI model configuration, switching, and fallback strategies
"""

from typing import Dict, List, Any, Optional, Set
from pydantic import Field
from ...core.component import Component
from .enums import ModelProvider


class ModelConfigComponent(Component):
    """
    Handles AI model configuration and switching for agents.
    
    This component manages different AI models, their configurations,
    and automatic fallback strategies.
    """
    
    # Primary model configuration
    primary_model: str = Field(default="gpt-4", description="Primary AI model")
    primary_provider: ModelProvider = ModelProvider.OPENAI
    
    # Fallback models
    fallback_models: List[Dict[str, Any]] = Field(
        default_factory=lambda: [
            {'model': 'gpt-3.5-turbo', 'provider': 'openai'},
            {'model': 'claude-3-sonnet', 'provider': 'anthropic'}
        ],
        description="Fallback models in order of preference"
    )
    
    # Model-specific configurations
    model_configs: Dict[str, Dict[str, Any]] = Field(
        default_factory=lambda: {
            'gpt-4': {
                'max_tokens': 4000,
                'temperature': 0.7,
                'top_p': 1.0,
                'frequency_penalty': 0.0,
                'presence_penalty': 0.0
            },
            'gpt-3.5-turbo': {
                'max_tokens': 2000,
                'temperature': 0.8,
                'top_p': 0.9
            }
        },
        description="Configuration for each model"
    )
    
    # Dynamic model selection
    enable_auto_fallback: bool = Field(default=True, description="Enable automatic fallback to alternative models")
    fallback_trigger_conditions: Set[str] = Field(
        default_factory=lambda: {'timeout', 'rate_limit', 'quota_exceeded', 'model_unavailable'},
        description="Conditions that trigger fallback"
    )
    
    # Model performance tracking
    model_performance: Dict[str, Dict[str, float]] = Field(
        default_factory=dict,
        description="Performance metrics for each model"
    )
    model_usage_count: Dict[str, int] = Field(
        default_factory=dict,
        description="Usage count for each model"
    )
    
    # Cost management
    cost_per_token: Dict[str, Dict[str, float]] = Field(
        default_factory=lambda: {
            'gpt-4': {'input': 0.00003, 'output': 0.00006},
            'gpt-3.5-turbo': {'input': 0.0000015, 'output': 0.000002}
        },
        description="Cost per token for each model"
    )
    daily_cost_limit: float = Field(default=100.0, ge=0.0, description="Daily cost limit in USD")
    current_daily_cost: float = 0.0
    
    # Context window management
    context_window_sizes: Dict[str, int] = Field(
        default_factory=lambda: {
            'gpt-4': 8192,
            'gpt-3.5-turbo': 4096,
            'claude-3-sonnet': 200000
        },
        description="Context window size for each model"
    )
    
    # Model capabilities
    model_capabilities: Dict[str, Set[str]] = Field(
        default_factory=lambda: {
            'gpt-4': {'reasoning', 'coding', 'analysis', 'creative'},
            'gpt-3.5-turbo': {'reasoning', 'general', 'fast'},
            'claude-3-sonnet': {'reasoning', 'analysis', 'large_context'}
        },
        description="Capabilities for each model"
    )
    
    def get_best_model_for_task(self, task_type: str, context_length: int = 0,
                               required_capabilities: Optional[Set[str]] = None) -> str:
        """Select the best model for a specific task."""
        required_capabilities = required_capabilities or set()
        
        # Filter models by capabilities
        suitable_models = []
        
        for model, capabilities in self.model_capabilities.items():
            if required_capabilities.issubset(capabilities):
                context_window = self.context_window_sizes.get(model, 4096)
                if context_length <= context_window:
                    suitable_models.append(model)
        
        if not suitable_models:
            return self.primary_model
        
        # Prefer primary model if suitable
        if self.primary_model in suitable_models:
            return self.primary_model
        
        # Otherwise, select based on performance
        best_model = suitable_models[0]
        best_score = self._calculate_model_score(best_model)
        
        for model in suitable_models[1:]:
            score = self._calculate_model_score(model)
            if score > best_score:
                best_model = model
                best_score = score
        
        return best_model
    
    def get_fallback_model(self, failed_model: str, failure_reason: str) -> Optional[str]:
        """Get fallback model when primary model fails."""
        if not self.enable_auto_fallback or failure_reason not in self.fallback_trigger_conditions:
            return None
        
        for fallback in self.fallback_models:
            model = fallback['model']
            
            # Skip if it's the same model that failed
            if model == failed_model:
                continue
            
            # Check if this model has failed recently
            model_perf = self.model_performance.get(model, {})
            if model_perf.get('recent_failures', 0) > 3:
                continue
            
            return model
        
        return None
    
    def update_model_performance(self, model: str, response_time: float, 
                               token_count: int, success: bool) -> None:
        """Update performance metrics for a model."""
        if model not in self.model_performance:
            self.model_performance[model] = {
                'avg_response_time': 0.0,
                'total_tokens': 0,
                'success_count': 0,
                'failure_count': 0,
                'recent_failures': 0
            }
        
        perf = self.model_performance[model]
        
        # Update metrics
        if success:
            perf['success_count'] += 1
            perf['recent_failures'] = max(0, perf['recent_failures'] - 1)
        else:
            perf['failure_count'] += 1
            perf['recent_failures'] += 1
        
        perf['total_tokens'] += token_count
        
        # Update average response time
        total_requests = perf['success_count'] + perf['failure_count']
        if total_requests > 1:
            perf['avg_response_time'] = (
                perf['avg_response_time'] * (total_requests - 1) + response_time
            ) / total_requests
        else:
            perf['avg_response_time'] = response_time
        
        # Update usage count
        self.model_usage_count[model] = self.model_usage_count.get(model, 0) + 1
        
        # Update cost
        self._update_cost(model, token_count)
    
    def is_within_cost_limit(self, model: str, estimated_tokens: int) -> bool:
        """Check if using a model would exceed cost limits."""
        if model not in self.cost_per_token:
            return True  # No cost data, assume OK
        
        # Estimate cost (assuming equal input/output tokens)
        input_cost = estimated_tokens * 0.5 * self.cost_per_token[model].get('input', 0.0)
        output_cost = estimated_tokens * 0.5 * self.cost_per_token[model].get('output', 0.0)
        estimated_cost = input_cost + output_cost
        
        return (self.current_daily_cost + estimated_cost) <= self.daily_cost_limit
    
    def set_model_config(self, model: str, config: Dict[str, Any]) -> None:
        """Set configuration for a specific model."""
        self.model_configs[model] = config
    
    def get_model_config(self, model: str) -> Dict[str, Any]:
        """Get configuration for a specific model."""
        return self.model_configs.get(model, {})
    
    def reset_daily_cost(self) -> None:
        """Reset daily cost counter (should be called daily)."""
        self.current_daily_cost = 0.0
    
    def _calculate_model_score(self, model: str) -> float:
        """Calculate a performance score for model selection."""
        perf = self.model_performance.get(model, {})
        
        success_rate = 0.5  # Default
        total_requests = perf.get('success_count', 0) + perf.get('failure_count', 0)
        if total_requests > 0:
            success_rate = perf.get('success_count', 0) / total_requests
        
        # Factor in response time (lower is better)
        response_time = perf.get('avg_response_time', 5.0)
        time_score = max(0.1, 1.0 - (response_time / 30.0))  # 30s max reasonable time
        
        # Factor in recent failures
        recent_failures = perf.get('recent_failures', 0)
        failure_penalty = max(0.1, 1.0 - (recent_failures * 0.2))
        
        return success_rate * time_score * failure_penalty
    
    def _update_cost(self, model: str, token_count: int) -> None:
        """Update cost tracking for a model."""
        if model in self.cost_per_token:
            # Assume equal input/output tokens for simplicity
            input_tokens = token_count // 2
            output_tokens = token_count - input_tokens
            
            cost = (
                input_tokens * self.cost_per_token[model].get('input', 0.0) +
                output_tokens * self.cost_per_token[model].get('output', 0.0)
            )
            
            self.current_daily_cost += cost