"""
Comprehensive unit tests for AI processing components.

Tests cover all three main components before refactoring:
- AIProcessingComponent
- ModelConfigComponent  
- PerformanceMetricsComponent
"""

import pytest
from unittest.mock import Mock, patch
from typing import Dict, Any, List, Set

from finalboss.ai.components.processing import (
    AIProcessingComponent,
    ModelConfigComponent,
    PerformanceMetricsComponent,
    ProcessingState,
    ModelProvider,
    PerformanceMetric
)


class TestAIProcessingComponent:
    """Test suite for AIProcessingComponent."""
    
    def test_initial_state(self):
        """Test component initializes with correct default state."""
        component = AIProcessingComponent()
        
        assert component.current_state == ProcessingState.IDLE
        assert component.processing_queue == []
        assert component.active_request_id is None
        assert component.total_requests == 0
        assert component.successful_requests == 0
        assert component.failed_requests == 0
        assert component.consecutive_failures == 0
    
    def test_can_process_request_idle_state(self):
        """Test can_process_request returns True when idle."""
        component = AIProcessingComponent()
        current_time = 1000.0
        
        assert component.can_process_request(current_time) is True
    
    def test_can_process_request_throttled(self):
        """Test can_process_request returns False when throttled."""
        component = AIProcessingComponent()
        current_time = 1000.0
        
        component.set_throttle(60.0, current_time)
        
        assert component.can_process_request(current_time + 30.0) is False
        assert component.can_process_request(current_time + 70.0) is True
    
    def test_can_process_request_queue_full(self):
        """Test can_process_request returns False when queue is full."""
        component = AIProcessingComponent()
        component.max_queue_size = 2
        current_time = 1000.0
        
        # Fill the queue
        component.queue_request({'type': 'test1'})
        component.queue_request({'type': 'test2'})
        
        assert component.can_process_request(current_time) is False
    
    def test_queue_request_success(self):
        """Test successful request queuing."""
        component = AIProcessingComponent()
        
        request_data = {'type': 'test', 'content': 'test content'}
        result = component.queue_request(request_data, priority=3)
        
        assert result is True
        assert len(component.processing_queue) == 1
        assert component.processing_queue[0]['priority'] == 3
        assert component.processing_queue[0]['type'] == 'test'
        assert component.total_requests == 1
        assert component.current_state == ProcessingState.QUEUED
    
    def test_queue_request_priority_ordering(self):
        """Test requests are queued in priority order."""
        component = AIProcessingComponent()
        
        # Queue requests with different priorities (lower number = higher priority)
        component.queue_request({'type': 'low'}, priority=8)
        component.queue_request({'type': 'high'}, priority=2)
        component.queue_request({'type': 'medium'}, priority=5)
        
        assert len(component.processing_queue) == 3
        assert component.processing_queue[0]['type'] == 'high'  # Priority 2
        assert component.processing_queue[1]['type'] == 'medium'  # Priority 5
        assert component.processing_queue[2]['type'] == 'low'  # Priority 8
    
    def test_queue_request_queue_full(self):
        """Test queue_request returns False when queue is full."""
        component = AIProcessingComponent()
        component.max_queue_size = 1
        
        # Fill the queue
        assert component.queue_request({'type': 'first'}) is True
        
        # Try to add another when full
        assert component.queue_request({'type': 'second'}) is False
        assert len(component.processing_queue) == 1
    
    def test_start_processing_next_success(self):
        """Test starting processing of next request."""
        component = AIProcessingComponent()
        current_time = 1000.0
        
        # Queue a request
        component.queue_request({'type': 'test', 'id': 'req123'})
        
        request = component.start_processing_next(current_time)
        
        assert request is not None
        assert request['id'] == 'req123'
        assert component.active_request_id == 'req123'
        assert component.current_state == ProcessingState.PROCESSING
        assert component.current_request_start_time == current_time
        assert len(component.processing_queue) == 0
        assert len(component.request_timestamps) == 1
    
    def test_start_processing_next_empty_queue(self):
        """Test start_processing_next returns None when queue is empty."""
        component = AIProcessingComponent()
        current_time = 1000.0
        
        request = component.start_processing_next(current_time)
        
        assert request is None
        assert component.active_request_id is None
        assert component.current_state == ProcessingState.IDLE
    
    def test_complete_request_success(self):
        """Test completing a request successfully."""
        component = AIProcessingComponent()
        
        # Set up an active request
        component.active_request_id = 'req123'
        component.current_request_type = 'test'
        
        component.complete_request(success=True)
        
        assert component.successful_requests == 1
        assert component.consecutive_failures == 0
        assert component.active_request_id is None
        assert component.current_request_type is None
        assert component.current_state == ProcessingState.IDLE
    
    def test_complete_request_failure(self):
        """Test completing a request with failure."""
        component = AIProcessingComponent()
        
        # Set up an active request
        component.active_request_id = 'req123'
        
        component.complete_request(success=False, error_message="Test error")
        
        assert component.failed_requests == 1
        assert component.consecutive_failures == 1
        assert component.last_error == "Test error"
        assert 'unknown' in component.error_count_by_type
        assert component.error_count_by_type['unknown'] == 1
    
    def test_complete_request_with_queue(self):
        """Test completing request when queue has more items."""
        component = AIProcessingComponent()
        
        # Queue another request
        component.queue_request({'type': 'next'})
        component.active_request_id = 'req123'
        
        component.complete_request(success=True)
        
        assert component.current_state == ProcessingState.QUEUED
    
    def test_retry_failed_request_within_limit(self):
        """Test retrying a failed request within retry limit."""
        component = AIProcessingComponent()
        component.retry_attempts = 3
        
        request_data = {'type': 'test', 'retry_count': 1, 'priority': 5}
        result = component.retry_failed_request(request_data)
        
        assert result is True
        assert len(component.processing_queue) == 1
        assert component.processing_queue[0]['retry_count'] == 2
        assert component.retried_requests == 1
    
    def test_retry_failed_request_exceeded_limit(self):
        """Test retrying a failed request that exceeds retry limit."""
        component = AIProcessingComponent()
        component.retry_attempts = 2
        
        request_data = {'type': 'test', 'retry_count': 2}
        result = component.retry_failed_request(request_data)
        
        assert result is False
        assert len(component.processing_queue) == 0
        assert component.retried_requests == 0
    
    def test_set_and_clear_throttle(self):
        """Test throttling functionality."""
        component = AIProcessingComponent()
        current_time = 1000.0
        
        # Set throttle
        component.set_throttle(60.0, current_time)
        
        assert component.throttle_until == current_time + 60.0
        assert component.current_state == ProcessingState.THROTTLED
        
        # Clear throttle
        component.clear_throttle()
        
        assert component.throttle_until is None
        assert component.current_state == ProcessingState.IDLE
    
    def test_rate_limiting(self):
        """Test rate limiting functionality."""
        component = AIProcessingComponent()
        component.requests_per_minute = 2
        current_time = 1000.0
        
        # Add requests to hit rate limit
        component.request_timestamps = [current_time - 30, current_time - 15]
        
        assert component._is_rate_limited(current_time) is True
        
        # Test cleanup of old timestamps
        component.request_timestamps = [current_time - 70, current_time - 15]
        assert component._is_rate_limited(current_time) is False
    
    def test_error_classification(self):
        """Test error message classification."""
        component = AIProcessingComponent()
        
        assert component._classify_error("Connection timeout occurred") == "timeout"
        assert component._classify_error("Rate limit exceeded") == "rate_limit"
        assert component._classify_error("Authentication failed") == "authentication"
        assert component._classify_error("Network connection error") == "network"
        assert component._classify_error("Invalid request format") == "validation"
        assert component._classify_error("Something went wrong") == "unknown"
    
    def test_get_processing_statistics(self):
        """Test getting processing statistics."""
        component = AIProcessingComponent()
        
        # Set up some test data
        component.total_requests = 10
        component.successful_requests = 8
        component.failed_requests = 2
        component.retried_requests = 1
        component.consecutive_failures = 0
        component.processing_queue = [{'id': 'test'}]
        component.current_state = ProcessingState.QUEUED
        component.error_count_by_type = {'timeout': 1, 'network': 1}
        
        stats = component.get_processing_statistics()
        
        assert stats['total_requests'] == 10
        assert stats['successful_requests'] == 8
        assert stats['failed_requests'] == 2
        assert stats['success_rate'] == 0.8
        assert stats['error_rate'] == 0.2
        assert stats['retry_rate'] == 0.1
        assert stats['queue_size'] == 1
        assert stats['current_state'] == 'queued'
        assert stats['is_throttled'] is False
        assert stats['error_breakdown'] == {'timeout': 1, 'network': 1}


class TestModelConfigComponent:
    """Test suite for ModelConfigComponent."""
    
    def test_initial_state(self):
        """Test component initializes with correct defaults."""
        component = ModelConfigComponent()
        
        assert component.primary_model == "gpt-4"
        assert component.primary_provider == ModelProvider.OPENAI
        assert len(component.fallback_models) == 2
        assert component.enable_auto_fallback is True
        assert component.daily_cost_limit == 100.0
        assert component.current_daily_cost == 0.0
    
    def test_set_and_get_model_config(self):
        """Test setting and getting model configuration."""
        component = ModelConfigComponent()
        
        config = {'temperature': 0.5, 'max_tokens': 1000}
        component.set_model_config('test-model', config)
        
        retrieved_config = component.get_model_config('test-model')
        assert retrieved_config == config
        
        # Test getting non-existent model config
        assert component.get_model_config('non-existent') == {}
    
    def test_get_best_model_for_task_no_requirements(self):
        """Test model selection with no specific requirements."""
        component = ModelConfigComponent()
        
        best_model = component.get_best_model_for_task('general')
        assert best_model == component.primary_model
    
    def test_get_best_model_for_task_with_capabilities(self):
        """Test model selection based on required capabilities."""
        component = ModelConfigComponent()
        
        # Test with capabilities that primary model has
        best_model = component.get_best_model_for_task(
            'coding', 
            required_capabilities={'reasoning', 'coding'}
        )
        assert best_model == 'gpt-4'  # Primary model has these capabilities
        
        # Test with capabilities that require specific model
        best_model = component.get_best_model_for_task(
            'analysis',
            required_capabilities={'large_context'}
        )
        assert best_model == 'claude-3-sonnet'  # Only this model has large_context
    
    def test_get_best_model_for_task_context_length(self):
        """Test model selection based on context length requirements."""
        component = ModelConfigComponent()
        
        # Test with context length that exceeds some models
        best_model = component.get_best_model_for_task(
            'large_context', 
            context_length=50000,
            required_capabilities=set()
        )
        assert best_model == 'claude-3-sonnet'  # Has 200k context window
    
    def test_get_fallback_model_success(self):
        """Test getting fallback model when primary fails."""
        component = ModelConfigComponent()
        
        fallback = component.get_fallback_model('gpt-4', 'timeout')
        assert fallback == 'gpt-3.5-turbo'  # First fallback that's not the failed model
    
    def test_get_fallback_model_disabled(self):
        """Test fallback when auto-fallback is disabled."""
        component = ModelConfigComponent()
        component.enable_auto_fallback = False
        
        fallback = component.get_fallback_model('gpt-4', 'timeout')
        assert fallback is None
    
    def test_get_fallback_model_invalid_reason(self):
        """Test fallback with failure reason not in trigger conditions."""
        component = ModelConfigComponent()
        
        fallback = component.get_fallback_model('gpt-4', 'invalid_reason')
        assert fallback is None
    
    def test_get_fallback_model_skip_failed(self):
        """Test fallback skips models that have failed recently."""
        component = ModelConfigComponent()
        
        # Set up performance data indicating recent failures
        component.model_performance['gpt-3.5-turbo'] = {'recent_failures': 5}
        
        fallback = component.get_fallback_model('gpt-4', 'timeout')
        assert fallback == 'claude-3-sonnet'  # Should skip gpt-3.5-turbo
    
    def test_update_model_performance_success(self):
        """Test updating model performance with successful request."""
        component = ModelConfigComponent()
        
        component.update_model_performance('gpt-4', 2.5, 1000, True)
        
        perf = component.model_performance['gpt-4']
        assert perf['success_count'] == 1
        assert perf['failure_count'] == 0
        assert perf['total_tokens'] == 1000
        assert perf['avg_response_time'] == 2.5
        assert perf['recent_failures'] == 0
        assert component.model_usage_count['gpt-4'] == 1
    
    def test_update_model_performance_failure(self):
        """Test updating model performance with failed request."""
        component = ModelConfigComponent()
        
        component.update_model_performance('gpt-4', 5.0, 500, False)
        
        perf = component.model_performance['gpt-4']
        assert perf['success_count'] == 0
        assert perf['failure_count'] == 1
        assert perf['total_tokens'] == 500
        assert perf['avg_response_time'] == 5.0
        assert perf['recent_failures'] == 1
    
    def test_update_model_performance_average_calculation(self):
        """Test that average response time is calculated correctly."""
        component = ModelConfigComponent()
        
        # First request
        component.update_model_performance('gpt-4', 2.0, 1000, True)
        # Second request
        component.update_model_performance('gpt-4', 4.0, 1000, True)
        
        perf = component.model_performance['gpt-4']
        assert perf['avg_response_time'] == 3.0  # (2.0 + 4.0) / 2
        assert perf['success_count'] == 2
    
    def test_is_within_cost_limit_no_data(self):
        """Test cost limit check when no cost data available."""
        component = ModelConfigComponent()
        
        # Remove cost data for a model
        if 'unknown-model' in component.cost_per_token:
            del component.cost_per_token['unknown-model']
        
        assert component.is_within_cost_limit('unknown-model', 1000) is True
    
    def test_is_within_cost_limit_within_budget(self):
        """Test cost limit check when within budget."""
        component = ModelConfigComponent()
        component.current_daily_cost = 50.0
        component.daily_cost_limit = 100.0
        
        # Small request that should be within limit
        assert component.is_within_cost_limit('gpt-4', 100) is True  # Very small token count
    
    def test_is_within_cost_limit_exceeds_budget(self):
        """Test cost limit check when would exceed budget."""
        component = ModelConfigComponent()
        component.current_daily_cost = 95.0
        component.daily_cost_limit = 100.0
        
        # Large request that would exceed limit
        assert component.is_within_cost_limit('gpt-4', 100000) is False
    
    def test_reset_daily_cost(self):
        """Test resetting daily cost counter."""
        component = ModelConfigComponent()
        component.current_daily_cost = 50.0
        
        component.reset_daily_cost()
        
        assert component.current_daily_cost == 0.0
    
    def test_calculate_model_score(self):
        """Test model score calculation."""
        component = ModelConfigComponent()
        
        # Set up performance data
        component.model_performance['test-model'] = {
            'success_count': 8,
            'failure_count': 2,
            'avg_response_time': 3.0,
            'recent_failures': 1
        }
        
        score = component._calculate_model_score('test-model')
        
        # Score should be between 0 and 1
        assert 0.0 <= score <= 1.0
        
        # Success rate component: 8/10 = 0.8
        # Time score component: 1.0 - (3.0/30.0) = 0.9
        # Failure penalty: 1.0 - (1 * 0.2) = 0.8
        # Expected: 0.8 * 0.9 * 0.8 = 0.576
        assert abs(score - 0.576) < 0.001
    
    def test_update_cost_tracking(self):
        """Test cost tracking functionality."""
        component = ModelConfigComponent()
        component.current_daily_cost = 0.0
        
        # Update cost for gpt-4 (has cost data)
        component._update_cost('gpt-4', 1000)
        
        # Cost should be calculated: (500 * 0.00003) + (500 * 0.00006) = 0.045
        expected_cost = (500 * 0.00003) + (500 * 0.00006)
        assert abs(component.current_daily_cost - expected_cost) < 0.001


class TestPerformanceMetricsComponent:
    """Test suite for PerformanceMetricsComponent."""
    
    def test_initial_state(self):
        """Test component initializes with correct defaults."""
        component = PerformanceMetricsComponent()
        
        assert component.total_processing_time == 0.0
        assert component.total_requests_processed == 0
        assert component.average_response_time == 0.0
        assert component.total_tokens_used == 0
        assert component.cache_hit_rate == 0.0
        assert component.uptime_percentage == 100.0
        assert len(component.response_time_buckets) == 5
    
    def test_record_request_performance(self):
        """Test recording performance metrics for a request."""
        component = PerformanceMetricsComponent()
        
        component.record_request_performance(
            response_time=2.5,
            token_count=1000,
            input_tokens=600,
            output_tokens=400,
            quality_score=0.8,
            cost=0.05
        )
        
        assert component.total_processing_time == 2.5
        assert component.total_requests_processed == 1
        assert component.average_response_time == 2.5
        assert component.total_tokens_used == 1000
        assert component.total_input_tokens == 600
        assert component.total_output_tokens == 400
        assert component.average_tokens_per_request == 1000.0
        assert len(component.response_quality_scores) == 1
        assert component.response_quality_scores[0] == 0.8
        assert component.cost_per_request == 0.05
    
    def test_record_multiple_requests_averages(self):
        """Test that averages are calculated correctly over multiple requests."""
        component = PerformanceMetricsComponent()
        
        # First request
        component.record_request_performance(2.0, 800, 400, 400, 0.7, 0.04)
        # Second request  
        component.record_request_performance(4.0, 1200, 600, 600, 0.9, 0.06)
        
        assert component.total_requests_processed == 2
        assert component.average_response_time == 3.0  # (2.0 + 4.0) / 2
        assert component.average_tokens_per_request == 1000.0  # (800 + 1200) / 2
        assert component.cost_per_request == 0.05  # (0.04 + 0.06) / 2
    
    def test_response_time_bucket_distribution(self):
        """Test response time bucket distribution."""
        component = PerformanceMetricsComponent()
        
        # Test different response times
        component.record_request_performance(0.5, 100, 50, 50, 0.8)  # 0-1s bucket
        component.record_request_performance(3.0, 100, 50, 50, 0.8)  # 1-5s bucket
        component.record_request_performance(10.0, 100, 50, 50, 0.8)  # 5-15s bucket
        component.record_request_performance(20.0, 100, 50, 50, 0.8)  # 15-30s bucket
        component.record_request_performance(45.0, 100, 50, 50, 0.8)  # 30s+ bucket
        
        buckets = component.response_time_buckets
        assert buckets['0-1s'] == 1
        assert buckets['1-5s'] == 1
        assert buckets['5-15s'] == 1
        assert buckets['15-30s'] == 1
        assert buckets['30s+'] == 1
    
    def test_record_error(self):
        """Test recording error occurrences."""
        component = PerformanceMetricsComponent()
        
        component.record_error('timeout', 5.0)
        component.record_error('network', 3.0)
        component.record_error('timeout', 7.0)
        
        assert component.error_types_count['timeout'] == 2
        assert component.error_types_count['network'] == 1
        assert component.mean_time_to_recovery == 5.0  # (5.0 + 3.0 + 7.0) / 3
    
    def test_record_user_satisfaction(self):
        """Test recording user satisfaction ratings."""
        component = PerformanceMetricsComponent()
        
        component.record_user_satisfaction(4)
        component.record_user_satisfaction(5)
        component.record_user_satisfaction(3)
        
        assert len(component.user_satisfaction_ratings) == 3
        assert 4 in component.user_satisfaction_ratings
        assert 5 in component.user_satisfaction_ratings
        assert 3 in component.user_satisfaction_ratings
    
    def test_record_user_satisfaction_invalid_rating(self):
        """Test that invalid satisfaction ratings are ignored."""
        component = PerformanceMetricsComponent()
        
        component.record_user_satisfaction(0)  # Too low
        component.record_user_satisfaction(6)  # Too high
        component.record_user_satisfaction(4)  # Valid
        
        assert len(component.user_satisfaction_ratings) == 1
        assert component.user_satisfaction_ratings[0] == 4
    
    def test_update_throughput(self):
        """Test updating throughput metrics."""
        component = PerformanceMetricsComponent()
        
        component.update_throughput(30.0)
        assert component.requests_per_minute == 30.0
        assert component.peak_requests_per_minute == 30.0
        
        component.update_throughput(45.0)
        assert component.requests_per_minute == 45.0
        assert component.peak_requests_per_minute == 45.0
        
        component.update_throughput(25.0)
        assert component.requests_per_minute == 25.0
        assert component.peak_requests_per_minute == 45.0  # Peak should remain
    
    def test_update_cache_metrics(self):
        """Test updating cache metrics."""
        component = PerformanceMetricsComponent()
        
        component.update_cache_metrics(0.75)
        assert component.cache_hit_rate == 0.75
        
        # Test boundary conditions
        component.update_cache_metrics(-0.1)  # Should clamp to 0
        assert component.cache_hit_rate == 0.0
        
        component.update_cache_metrics(1.5)  # Should clamp to 1
        assert component.cache_hit_rate == 1.0
    
    def test_update_optimization_metrics(self):
        """Test updating optimization metrics."""
        component = PerformanceMetricsComponent()
        
        component.update_optimization_metrics(0.8, 1.2)
        assert component.context_efficiency == 0.8
        assert component.prompt_compression_ratio == 1.2
        
        # Test boundary clamping for context efficiency
        component.update_optimization_metrics(-0.1, 0.5)
        assert component.context_efficiency == 0.0
        
        component.update_optimization_metrics(1.5, 0.5)
        assert component.context_efficiency == 1.0
    
    def test_get_performance_summary(self):
        """Test getting comprehensive performance summary."""
        component = PerformanceMetricsComponent()
        
        # Set up some test data
        component.total_processing_time = 10.0
        component.total_requests_processed = 5
        component.average_response_time = 2.0
        component.total_tokens_used = 5000
        component.total_input_tokens = 3000
        component.total_output_tokens = 2000
        component.average_tokens_per_request = 1000.0
        component.response_quality_scores = [0.8, 0.9, 0.7]
        component.user_satisfaction_ratings = [4, 5, 3, 4]
        component.uptime_percentage = 99.5
        component.error_types_count = {'timeout': 1, 'network': 2}
        component.cache_hit_rate = 0.6
        component.context_efficiency = 0.7
        component.cost_per_request = 0.05
        component.requests_per_minute = 30.0
        component.peak_requests_per_minute = 45.0
        
        summary = component.get_performance_summary()
        
        # Check response time section
        assert summary['response_time']['average'] == 2.0
        assert 'distribution' in summary['response_time']
        
        # Check token usage section
        assert summary['token_usage']['total'] == 5000
        assert summary['token_usage']['average_per_request'] == 1000.0
        assert summary['token_usage']['input_output_ratio'] == 1.5  # 3000/2000
        
        # Check quality section
        assert abs(summary['quality']['average_score'] - 0.8) < 0.001  # (0.8+0.9+0.7)/3
        assert summary['quality']['average_satisfaction'] == 4.0  # (4+5+3+4)/4
        
        # Check reliability section
        assert summary['reliability']['uptime_percentage'] == 99.5
        assert summary['reliability']['error_rate'] == 0.6  # 3 errors / 5 requests
        
        # Check efficiency section
        assert summary['efficiency']['cache_hit_rate'] == 0.6
        assert summary['efficiency']['context_efficiency'] == 0.7
        assert summary['efficiency']['cost_per_request'] == 0.05
        
        # Check throughput section
        assert summary['throughput']['current_rpm'] == 30.0
        assert summary['throughput']['peak_rpm'] == 45.0
        assert abs(summary['throughput']['capacity_utilization'] - (30.0/45.0)) < 0.001
    
    def test_get_optimization_suggestions(self):
        """Test getting optimization suggestions."""
        component = PerformanceMetricsComponent()
        
        # Set up conditions that should trigger suggestions
        component.average_response_time = 15.0  # High response time
        component.cache_hit_rate = 0.2  # Low cache hit rate
        component.context_efficiency = 0.4  # Low context efficiency
        component.total_requests_processed = 100
        component.error_types_count = {'timeout': 6}  # High error rate (6%)
        component.average_tokens_per_request = 3500  # High token usage
        component.cost_per_request = 0.15  # High cost
        component.response_quality_scores = [0.6, 0.5, 0.7]  # Low quality
        
        suggestions = component.get_optimization_suggestions()
        
        assert len(suggestions) > 0
        
        # Check that suggestions contain expected keywords
        suggestion_text = ' '.join(suggestions).lower()
        assert 'response time' in suggestion_text
        assert 'cache' in suggestion_text
        assert 'context' in suggestion_text
        assert 'error' in suggestion_text
        assert 'token' in suggestion_text
        assert 'cost' in suggestion_text
        assert 'quality' in suggestion_text
    
    def test_get_optimization_suggestions_good_performance(self):
        """Test optimization suggestions when performance is good."""
        component = PerformanceMetricsComponent()
        
        # Set up good performance metrics
        component.average_response_time = 2.0
        component.cache_hit_rate = 0.8
        component.context_efficiency = 0.9
        component.total_requests_processed = 100
        component.error_types_count = {'timeout': 1}  # Low error rate (1%)
        component.average_tokens_per_request = 1000
        component.cost_per_request = 0.02
        component.response_quality_scores = [0.9, 0.8, 0.85]
        
        suggestions = component.get_optimization_suggestions()
        
        # Should have few or no suggestions when performance is good
        assert len(suggestions) <= 2
    
    def test_create_performance_snapshot(self):
        """Test creating performance snapshots."""
        component = PerformanceMetricsComponent()
        component.trend_window_size = 3
        
        # Set up some basic metrics
        component.total_requests_processed = 10
        component.average_response_time = 2.0
        
        snapshot = component.create_performance_snapshot()
        
        assert 'timestamp' in snapshot
        assert 'metrics' in snapshot
        assert 'optimization_score' in snapshot
        assert len(component.performance_history) == 1
        
        # Add more snapshots to test window size limiting
        component.create_performance_snapshot()
        component.create_performance_snapshot()
        component.create_performance_snapshot()  # This should push out the first one
        
        assert len(component.performance_history) == 3
    
    def test_calculate_optimization_score(self):
        """Test calculation of optimization score."""
        component = PerformanceMetricsComponent()
        
        # Set up good performance metrics
        component.average_response_time = 3.0
        component.cache_hit_rate = 0.8
        component.context_efficiency = 0.9
        component.total_requests_processed = 100
        component.error_types_count = {'timeout': 2}  # 2% error rate
        component.response_quality_scores = [0.85, 0.9, 0.8]
        
        score = component._calculate_optimization_score()
        
        # Score should be between 0 and 1
        assert 0.0 <= score <= 1.0
        
        # With good metrics, score should be relatively high
        assert score > 0.7
    
    def test_quality_score_window_management(self):
        """Test that quality scores respect the trend window size."""
        component = PerformanceMetricsComponent()
        component.trend_window_size = 3
        
        # Add more quality scores than the window size
        for i in range(5):
            component.record_request_performance(1.0, 100, 50, 50, 0.8 + i * 0.02)
        
        # Should only keep the last 3 scores
        assert len(component.response_quality_scores) == 3
        # Should have the most recent scores (0.86, 0.88, 0.90 - the last 3)
        assert min(component.response_quality_scores) >= 0.86
    
    def test_user_satisfaction_window_management(self):
        """Test that user satisfaction ratings respect the trend window size."""
        component = PerformanceMetricsComponent()
        component.trend_window_size = 2
        
        # Add more satisfaction ratings than the window size
        component.record_user_satisfaction(3)
        component.record_user_satisfaction(4)
        component.record_user_satisfaction(5)
        
        # Should only keep the last 2 ratings
        assert len(component.user_satisfaction_ratings) == 2
        assert component.user_satisfaction_ratings == [4, 5]


if __name__ == '__main__':
    pytest.main([__file__, '-v'])