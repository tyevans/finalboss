"""
Processing and infrastructure components for AI agents.

These components handle low-level AI processing infrastructure:
- AIProcessingComponent: Manages AI processing state and queues
- ModelConfigComponent: Handles AI model configuration and switching
- PerformanceMetricsComponent: Tracks AI performance and optimization
"""

from typing import Dict, List, Any, Optional, Set, Union
from enum import Enum
from pydantic import Field, validator
from ...core.component import Component


class ProcessingState(Enum):
    """States for AI processing."""
    IDLE = "idle"
    QUEUED = "queued"
    PROCESSING = "processing"
    WAITING_FOR_RESPONSE = "waiting_for_response"
    POST_PROCESSING = "post_processing"
    ERROR = "error"
    THROTTLED = "throttled"


class ModelProvider(Enum):
    """AI model providers."""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    AZURE = "azure"
    LOCAL = "local"
    CUSTOM = "custom"


class PerformanceMetric(Enum):
    """Types of performance metrics."""
    RESPONSE_TIME = "response_time"
    TOKEN_USAGE = "token_usage"
    SUCCESS_RATE = "success_rate"
    ERROR_RATE = "error_rate"
    COST = "cost"
    THROUGHPUT = "throughput"
    QUALITY_SCORE = "quality_score"


class AIProcessingComponent(Component):
    """
    Manages AI processing state and queues for agents.
    
    This component handles the low-level processing infrastructure
    for AI requests, including queuing, throttling, and error handling.
    """
    
    # Processing state
    current_state: ProcessingState = ProcessingState.IDLE
    processing_queue: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Queue of pending AI processing requests"
    )
    active_request_id: Optional[str] = None
    
    # Processing configuration
    max_queue_size: int = Field(default=10, gt=0, description="Maximum queue size")
    processing_timeout: float = Field(default=60.0, gt=0.0, description="Processing timeout in seconds")
    retry_attempts: int = Field(default=3, ge=0, description="Number of retry attempts for failed requests")
    
    # Throttling and rate limiting
    requests_per_minute: int = Field(default=60, gt=0, description="Maximum requests per minute")
    request_timestamps: List[float] = Field(
        default_factory=list,
        description="Timestamps of recent requests for rate limiting"
    )
    throttle_until: Optional[float] = Field(default=None, description="Throttle until this timestamp")
    
    # Request tracking
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    retried_requests: int = 0
    
    # Current request details
    current_request_start_time: Optional[float] = None
    current_request_type: Optional[str] = None
    current_request_priority: int = Field(default=5, ge=1, le=10, description="Current request priority (1=highest)")
    
    # Error handling
    last_error: Optional[str] = None
    error_count_by_type: Dict[str, int] = Field(default_factory=dict, description="Count of errors by type")
    consecutive_failures: int = 0
    
    # Processing optimization
    enable_request_batching: bool = Field(default=True, description="Enable batching of similar requests")
    batch_window_ms: int = Field(default=100, gt=0, description="Window for request batching in milliseconds")
    enable_response_caching: bool = Field(default=True, description="Enable caching of AI responses")
    
    def can_process_request(self, current_time: float) -> bool:
        """Check if a new request can be processed."""
        # Check if throttled
        if self.throttle_until and current_time < self.throttle_until:
            return False
        
        # Check queue capacity
        if len(self.processing_queue) >= self.max_queue_size:
            return False
        
        # Check rate limiting
        if self._is_rate_limited(current_time):
            return False
        
        # Check current state
        return self.current_state in [ProcessingState.IDLE, ProcessingState.QUEUED]
    
    def queue_request(self, request_data: Dict[str, Any], priority: int = 5) -> bool:
        """Queue a new AI processing request."""
        if len(self.processing_queue) >= self.max_queue_size:
            return False
        
        request = {
            'id': request_data.get('id', f"req_{self.total_requests}"),
            'type': request_data.get('type', 'unknown'),
            'data': request_data,
            'priority': max(1, min(10, priority)),
            'queued_at': 0.0,  # Would be current timestamp
            'retry_count': 0
        }
        
        # Insert based on priority
        inserted = False
        for i, queued_request in enumerate(self.processing_queue):
            if priority < queued_request['priority']:  # Lower number = higher priority
                self.processing_queue.insert(i, request)
                inserted = True
                break
        
        if not inserted:
            self.processing_queue.append(request)
        
        self.total_requests += 1
        
        if self.current_state == ProcessingState.IDLE:
            self.current_state = ProcessingState.QUEUED
        
        return True
    
    def start_processing_next(self, current_time: float) -> Optional[Dict[str, Any]]:
        """Start processing the next request in queue."""
        if not self.processing_queue or not self.can_process_request(current_time):
            return None
        
        request = self.processing_queue.pop(0)
        self.active_request_id = request['id']
        self.current_request_start_time = current_time
        self.current_request_type = request['type']
        self.current_request_priority = request['priority']
        self.current_state = ProcessingState.PROCESSING
        
        # Update rate limiting
        self.request_timestamps.append(current_time)
        self._cleanup_old_timestamps(current_time)
        
        return request
    
    def complete_request(self, success: bool, error_message: Optional[str] = None) -> None:
        """Complete the current request."""
        if success:
            self.successful_requests += 1
            self.consecutive_failures = 0
        else:
            self.failed_requests += 1
            self.consecutive_failures += 1
            
            if error_message:
                self.last_error = error_message
                error_type = self._classify_error(error_message)
                self.error_count_by_type[error_type] = self.error_count_by_type.get(error_type, 0) + 1
        
        # Reset current request tracking
        self.active_request_id = None
        self.current_request_start_time = None
        self.current_request_type = None
        self.current_request_priority = 5
        
        # Update state
        if self.processing_queue:
            self.current_state = ProcessingState.QUEUED
        else:
            self.current_state = ProcessingState.IDLE
    
    def retry_failed_request(self, request_data: Dict[str, Any]) -> bool:
        """Retry a failed request if retry attempts remain."""
        retry_count = request_data.get('retry_count', 0)
        
        if retry_count < self.retry_attempts:
            request_data['retry_count'] = retry_count + 1
            self.retried_requests += 1
            return self.queue_request(request_data, request_data.get('priority', 5))
        
        return False
    
    def set_throttle(self, duration_seconds: float, current_time: float) -> None:
        """Set throttling for a specified duration."""
        self.throttle_until = current_time + duration_seconds
        self.current_state = ProcessingState.THROTTLED
    
    def clear_throttle(self) -> None:
        """Clear any active throttling."""
        self.throttle_until = None
        if self.current_state == ProcessingState.THROTTLED:
            self.current_state = ProcessingState.IDLE if not self.processing_queue else ProcessingState.QUEUED
    
    def get_processing_statistics(self) -> Dict[str, Any]:
        """Get comprehensive processing statistics."""
        total_requests = max(1, self.total_requests)  # Avoid division by zero
        
        return {
            'total_requests': self.total_requests,
            'successful_requests': self.successful_requests,
            'failed_requests': self.failed_requests,
            'retried_requests': self.retried_requests,
            'success_rate': self.successful_requests / total_requests,
            'error_rate': self.failed_requests / total_requests,
            'retry_rate': self.retried_requests / total_requests,
            'consecutive_failures': self.consecutive_failures,
            'queue_size': len(self.processing_queue),
            'current_state': self.current_state.value,
            'is_throttled': self.throttle_until is not None,
            'error_breakdown': self.error_count_by_type.copy()
        }
    
    def _is_rate_limited(self, current_time: float) -> bool:
        """Check if currently rate limited."""
        self._cleanup_old_timestamps(current_time)
        return len(self.request_timestamps) >= self.requests_per_minute
    
    def _cleanup_old_timestamps(self, current_time: float) -> None:
        """Remove timestamps older than 1 minute."""
        cutoff_time = current_time - 60.0  # 1 minute ago
        self.request_timestamps = [ts for ts in self.request_timestamps if ts > cutoff_time]
    
    def _classify_error(self, error_message: str) -> str:
        """Classify error type from error message."""
        error_lower = error_message.lower()
        
        if 'timeout' in error_lower:
            return 'timeout'
        elif 'rate limit' in error_lower or 'quota' in error_lower:
            return 'rate_limit'
        elif 'auth' in error_lower or 'permission' in error_lower:
            return 'authentication'
        elif 'network' in error_lower or 'connection' in error_lower:
            return 'network'
        elif 'invalid' in error_lower or 'malformed' in error_lower:
            return 'validation'
        else:
            return 'unknown'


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


class PerformanceMetricsComponent(Component):
    """
    Tracks AI performance and optimization metrics for agents.
    
    This component provides comprehensive performance monitoring
    and optimization suggestions for AI processing.
    """
    
    # Core performance metrics
    total_processing_time: float = 0.0
    total_requests_processed: int = 0
    average_response_time: float = 0.0
    
    # Response time distribution
    response_time_buckets: Dict[str, int] = Field(
        default_factory=lambda: {
            '0-1s': 0,
            '1-5s': 0,
            '5-15s': 0,
            '15-30s': 0,
            '30s+': 0
        },
        description="Distribution of response times"
    )
    
    # Token usage metrics
    total_tokens_used: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    average_tokens_per_request: float = 0.0
    
    # Quality metrics
    response_quality_scores: List[float] = Field(
        default_factory=list,
        description="Quality scores for responses"
    )
    user_satisfaction_ratings: List[int] = Field(
        default_factory=list,
        description="User satisfaction ratings (1-5)"
    )
    
    # Error and reliability metrics
    error_types_count: Dict[str, int] = Field(default_factory=dict, description="Count of different error types")
    uptime_percentage: float = Field(default=100.0, ge=0.0, le=100.0, description="System uptime percentage")
    mean_time_to_recovery: float = Field(default=0.0, ge=0.0, description="Average recovery time from errors")
    
    # Optimization metrics
    cache_hit_rate: float = Field(default=0.0, ge=0.0, le=1.0, description="Cache hit rate")
    context_efficiency: float = Field(default=0.0, ge=0.0, le=1.0, description="Context usage efficiency")
    prompt_compression_ratio: float = Field(default=1.0, ge=0.0, description="Prompt compression effectiveness")
    
    # Throughput metrics
    requests_per_minute: float = 0.0
    peak_requests_per_minute: float = 0.0
    concurrent_processing_capacity: int = Field(default=1, gt=0, description="Max concurrent requests")
    
    # Cost efficiency metrics
    cost_per_request: float = 0.0
    cost_per_token: float = 0.0
    cost_efficiency_trend: List[float] = Field(
        default_factory=list,
        description="Historical cost efficiency values"
    )
    
    # Performance trends
    performance_history: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Historical performance snapshots"
    )
    trend_window_size: int = Field(default=100, gt=0, description="Number of data points for trend analysis")
    
    def record_request_performance(self, response_time: float, token_count: int,
                                 input_tokens: int, output_tokens: int,
                                 quality_score: float, cost: float = 0.0) -> None:
        """Record performance metrics for a single request."""
        # Update basic metrics
        self.total_processing_time += response_time
        self.total_requests_processed += 1
        self.total_tokens_used += token_count
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        
        # Update averages
        self.average_response_time = self.total_processing_time / self.total_requests_processed
        self.average_tokens_per_request = self.total_tokens_used / self.total_requests_processed
        
        # Update response time distribution
        self._update_response_time_bucket(response_time)
        
        # Update quality metrics
        if 0.0 <= quality_score <= 1.0:
            self.response_quality_scores.append(quality_score)
            if len(self.response_quality_scores) > self.trend_window_size:
                self.response_quality_scores.pop(0)
        
        # Update cost metrics
        if cost > 0:
            self.cost_per_request = (
                self.cost_per_request * (self.total_requests_processed - 1) + cost
            ) / self.total_requests_processed
            
            if token_count > 0:
                self.cost_per_token = cost / token_count
    
    def record_error(self, error_type: str, recovery_time: float = 0.0) -> None:
        """Record an error occurrence."""
        self.error_types_count[error_type] = self.error_types_count.get(error_type, 0) + 1
        
        if recovery_time > 0:
            # Update mean time to recovery
            total_errors = sum(self.error_types_count.values())
            if total_errors > 1:
                self.mean_time_to_recovery = (
                    self.mean_time_to_recovery * (total_errors - 1) + recovery_time
                ) / total_errors
            else:
                self.mean_time_to_recovery = recovery_time
    
    def record_user_satisfaction(self, rating: int) -> None:
        """Record user satisfaction rating (1-5)."""
        if 1 <= rating <= 5:
            self.user_satisfaction_ratings.append(rating)
            if len(self.user_satisfaction_ratings) > self.trend_window_size:
                self.user_satisfaction_ratings.pop(0)
    
    def update_throughput(self, current_requests_per_minute: float) -> None:
        """Update throughput metrics."""
        self.requests_per_minute = current_requests_per_minute
        if current_requests_per_minute > self.peak_requests_per_minute:
            self.peak_requests_per_minute = current_requests_per_minute
    
    def update_cache_metrics(self, cache_hit_rate: float) -> None:
        """Update cache performance metrics."""
        self.cache_hit_rate = max(0.0, min(1.0, cache_hit_rate))
    
    def update_optimization_metrics(self, context_efficiency: float, 
                                  compression_ratio: float) -> None:
        """Update optimization-related metrics."""
        self.context_efficiency = max(0.0, min(1.0, context_efficiency))
        self.prompt_compression_ratio = max(0.0, compression_ratio)
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get comprehensive performance summary."""
        return {
            'response_time': {
                'average': self.average_response_time,
                'distribution': self.response_time_buckets.copy()
            },
            'token_usage': {
                'total': self.total_tokens_used,
                'average_per_request': self.average_tokens_per_request,
                'input_output_ratio': self.total_input_tokens / max(1, self.total_output_tokens)
            },
            'quality': {
                'average_score': sum(self.response_quality_scores) / len(self.response_quality_scores) 
                                if self.response_quality_scores else 0.0,
                'average_satisfaction': sum(self.user_satisfaction_ratings) / len(self.user_satisfaction_ratings)
                                     if self.user_satisfaction_ratings else 0.0
            },
            'reliability': {
                'uptime_percentage': self.uptime_percentage,
                'error_rate': sum(self.error_types_count.values()) / max(1, self.total_requests_processed),
                'mean_recovery_time': self.mean_time_to_recovery
            },
            'efficiency': {
                'cache_hit_rate': self.cache_hit_rate,
                'context_efficiency': self.context_efficiency,
                'cost_per_request': self.cost_per_request
            },
            'throughput': {
                'current_rpm': self.requests_per_minute,
                'peak_rpm': self.peak_requests_per_minute,
                'capacity_utilization': self.requests_per_minute / max(1, self.peak_requests_per_minute)
            }
        }
    
    def get_optimization_suggestions(self) -> List[str]:
        """Get optimization suggestions based on current metrics."""
        suggestions = []
        
        # Response time suggestions
        if self.average_response_time > 10.0:
            suggestions.append("Consider using a faster model or optimizing prompts to reduce response time")
        
        # Cache suggestions
        if self.cache_hit_rate < 0.3:
            suggestions.append("Low cache hit rate - consider improving cache strategies")
        
        # Context efficiency suggestions
        if self.context_efficiency < 0.5:
            suggestions.append("Context usage is inefficient - consider prompt optimization")
        
        # Error rate suggestions
        error_rate = sum(self.error_types_count.values()) / max(1, self.total_requests_processed)
        if error_rate > 0.05:  # 5% error rate
            suggestions.append("High error rate detected - review error handling and model selection")
        
        # Token usage suggestions
        if self.average_tokens_per_request > 3000:
            suggestions.append("High token usage - consider prompt compression or context optimization")
        
        # Cost suggestions
        if self.cost_per_request > 0.10:  # $0.10 per request
            suggestions.append("High cost per request - consider using more cost-effective models")
        
        # Quality suggestions
        if self.response_quality_scores:
            avg_quality = sum(self.response_quality_scores) / len(self.response_quality_scores)
            if avg_quality < 0.7:
                suggestions.append("Response quality below target - consider model tuning or prompt improvement")
        
        return suggestions
    
    def create_performance_snapshot(self) -> Dict[str, Any]:
        """Create a snapshot of current performance for trend analysis."""
        snapshot = {
            'timestamp': 0.0,  # Would be current timestamp
            'metrics': self.get_performance_summary(),
            'optimization_score': self._calculate_optimization_score()
        }
        
        self.performance_history.append(snapshot)
        if len(self.performance_history) > self.trend_window_size:
            self.performance_history.pop(0)
        
        return snapshot
    
    def _update_response_time_bucket(self, response_time: float) -> None:
        """Update response time distribution bucket."""
        if response_time < 1.0:
            self.response_time_buckets['0-1s'] += 1
        elif response_time < 5.0:
            self.response_time_buckets['1-5s'] += 1
        elif response_time < 15.0:
            self.response_time_buckets['5-15s'] += 1
        elif response_time < 30.0:
            self.response_time_buckets['15-30s'] += 1
        else:
            self.response_time_buckets['30s+'] += 1
    
    def _calculate_optimization_score(self) -> float:
        """Calculate an overall optimization score (0-1)."""
        scores = []
        
        # Response time score (lower is better)
        if self.average_response_time > 0:
            time_score = max(0.0, 1.0 - (self.average_response_time / 30.0))
            scores.append(time_score)
        
        # Cache efficiency score
        scores.append(self.cache_hit_rate)
        
        # Context efficiency score
        scores.append(self.context_efficiency)
        
        # Error rate score (lower is better)
        error_rate = sum(self.error_types_count.values()) / max(1, self.total_requests_processed)
        error_score = max(0.0, 1.0 - (error_rate * 10))  # Scale error rate
        scores.append(error_score)
        
        # Quality score
        if self.response_quality_scores:
            avg_quality = sum(self.response_quality_scores) / len(self.response_quality_scores)
            scores.append(avg_quality)
        
        return sum(scores) / len(scores) if scores else 0.0
