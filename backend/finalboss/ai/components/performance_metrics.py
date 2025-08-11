"""
AI performance metrics and optimization components.

This module contains components for tracking and optimizing AI performance:
- PerformanceMetricsComponent: Tracks comprehensive performance metrics and provides optimization suggestions
"""

from typing import Dict, List, Any
from pydantic import Field
from ...core.component import Component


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