"""
Comprehensive unit tests for AIProcessingComponent.

Tests cover all public methods, edge cases, error conditions, and state transitions
to ensure 90%+ coverage as required for refactoring.
"""

import pytest
import time
import sys
import os
from unittest.mock import patch, MagicMock

from finalboss.ai.components.ai_processing import AIProcessingComponent
from finalboss.ai.components.enums import ProcessingState


class TestAIProcessingComponent:
    """Test suite for AIProcessingComponent."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.component = AIProcessingComponent()
        self.current_time = time.time()
    
    def test_initial_state(self):
        """Test component initialization and default values."""
        assert self.component.current_state == ProcessingState.IDLE
        assert self.component.processing_queue == []
        assert self.component.active_request_id is None
        assert self.component.max_queue_size == 10
        assert self.component.processing_timeout == 60.0
        assert self.component.retry_attempts == 3
        assert self.component.requests_per_minute == 60
        assert self.component.total_requests == 0
        assert self.component.successful_requests == 0
        assert self.component.failed_requests == 0
        assert self.component.consecutive_failures == 0
    
    def test_can_process_request_idle_state(self):
        """Test can_process_request returns True for idle state."""
        assert self.component.can_process_request(self.current_time) is True
    
    def test_can_process_request_throttled(self):
        """Test can_process_request returns False when throttled."""
        self.component.throttle_until = self.current_time + 10.0
        assert self.component.can_process_request(self.current_time) is False
    
    def test_can_process_request_queue_full(self):
        """Test can_process_request returns False when queue is full."""
        # Fill queue to capacity
        for i in range(self.component.max_queue_size):
            self.component.processing_queue.append({'id': f'req_{i}'})
        
        assert self.component.can_process_request(self.current_time) is False
    
    def test_can_process_request_rate_limited(self):
        """Test can_process_request returns False when rate limited."""
        # Fill timestamp list to trigger rate limiting
        for i in range(self.component.requests_per_minute):
            self.component.request_timestamps.append(self.current_time)
        
        assert self.component.can_process_request(self.current_time) is False
    
    def test_can_process_request_processing_state(self):
        """Test can_process_request returns False when already processing."""
        self.component.current_state = ProcessingState.PROCESSING
        assert self.component.can_process_request(self.current_time) is False
    
    def test_queue_request_success(self):
        """Test successful request queuing."""
        request_data = {'id': 'test_req', 'type': 'chat', 'data': 'test'}
        
        result = self.component.queue_request(request_data, priority=3)
        
        assert result is True
        assert len(self.component.processing_queue) == 1
        assert self.component.processing_queue[0]['id'] == 'test_req'
        assert self.component.processing_queue[0]['priority'] == 3
        assert self.component.total_requests == 1
        assert self.component.current_state == ProcessingState.QUEUED
    
    def test_queue_request_priority_ordering(self):
        """Test requests are queued in priority order."""
        self.component.queue_request({'id': 'low'}, priority=8)
        self.component.queue_request({'id': 'high'}, priority=2)
        self.component.queue_request({'id': 'medium'}, priority=5)
        
        # Should be ordered by priority (lower number = higher priority)
        assert self.component.processing_queue[0]['id'] == 'high'
        assert self.component.processing_queue[1]['id'] == 'medium'
        assert self.component.processing_queue[2]['id'] == 'low'
    
    def test_queue_request_full_queue(self):
        """Test queuing fails when queue is full."""
        # Fill queue to capacity
        for i in range(self.component.max_queue_size):
            self.component.processing_queue.append({'id': f'req_{i}'})
        
        request_data = {'id': 'overflow_req', 'type': 'chat'}
        result = self.component.queue_request(request_data)
        
        assert result is False
        assert len(self.component.processing_queue) == self.component.max_queue_size
    
    def test_queue_request_default_values(self):
        """Test queue_request handles missing values correctly."""
        request_data = {}
        
        result = self.component.queue_request(request_data)
        
        assert result is True
        queued_request = self.component.processing_queue[0]
        assert queued_request['id'] == 'req_0'
        assert queued_request['type'] == 'unknown'
        assert queued_request['priority'] == 5
        assert queued_request['retry_count'] == 0
    
    def test_start_processing_next_success(self):
        """Test starting processing of next request."""
        request_data = {'id': 'test_req', 'type': 'chat'}
        self.component.queue_request(request_data)
        
        result = self.component.start_processing_next(self.current_time)
        
        assert result is not None
        assert result['id'] == 'test_req'
        assert self.component.active_request_id == 'test_req'
        assert self.component.current_state == ProcessingState.PROCESSING
        assert self.component.current_request_start_time == self.current_time
        assert len(self.component.processing_queue) == 0
        assert len(self.component.request_timestamps) == 1
    
    def test_start_processing_next_empty_queue(self):
        """Test start_processing_next returns None for empty queue."""
        result = self.component.start_processing_next(self.current_time)
        assert result is None
    
    def test_start_processing_next_cannot_process(self):
        """Test start_processing_next returns None when cannot process."""
        request_data = {'id': 'test_req'}
        self.component.queue_request(request_data)
        self.component.throttle_until = self.current_time + 10.0
        
        result = self.component.start_processing_next(self.current_time)
        assert result is None
    
    def test_complete_request_success(self):
        """Test successful request completion."""
        self.component.active_request_id = 'test_req'
        self.component.current_request_start_time = self.current_time
        self.component.current_request_type = 'chat'
        self.component.current_request_priority = 3
        
        self.component.complete_request(success=True)
        
        assert self.component.successful_requests == 1
        assert self.component.consecutive_failures == 0
        assert self.component.active_request_id is None
        assert self.component.current_request_start_time is None
        assert self.component.current_request_type is None
        assert self.component.current_request_priority == 5
        assert self.component.current_state == ProcessingState.IDLE
    
    def test_complete_request_failure(self):
        """Test failed request completion."""
        self.component.active_request_id = 'test_req'
        error_message = "Network timeout error"
        
        self.component.complete_request(success=False, error_message=error_message)
        
        assert self.component.failed_requests == 1
        assert self.component.consecutive_failures == 1
        assert self.component.last_error == error_message
        assert self.component.error_count_by_type['timeout'] == 1
    
    def test_complete_request_with_queue(self):
        """Test completion transitions to QUEUED when queue has items."""
        self.component.processing_queue.append({'id': 'queued_req'})
        self.component.active_request_id = 'test_req'
        
        self.component.complete_request(success=True)
        
        assert self.component.current_state == ProcessingState.QUEUED
    
    def test_retry_failed_request_success(self):
        """Test successful retry of failed request."""
        request_data = {'id': 'retry_req', 'type': 'chat', 'retry_count': 1}
        
        result = self.component.retry_failed_request(request_data)
        
        assert result is True
        assert self.component.retried_requests == 1
        assert len(self.component.processing_queue) == 1
        assert self.component.processing_queue[0]['retry_count'] == 2
    
    def test_retry_failed_request_max_attempts(self):
        """Test retry fails when max attempts reached."""
        request_data = {'id': 'retry_req', 'retry_count': 3}
        
        result = self.component.retry_failed_request(request_data)
        
        assert result is False
        assert len(self.component.processing_queue) == 0
    
    def test_set_throttle(self):
        """Test setting throttle duration."""
        duration = 30.0
        
        self.component.set_throttle(duration, self.current_time)
        
        assert self.component.throttle_until == self.current_time + duration
        assert self.component.current_state == ProcessingState.THROTTLED
    
    def test_clear_throttle_idle(self):
        """Test clearing throttle transitions to IDLE."""
        self.component.throttle_until = self.current_time + 10.0
        self.component.current_state = ProcessingState.THROTTLED
        
        self.component.clear_throttle()
        
        assert self.component.throttle_until is None
        assert self.component.current_state == ProcessingState.IDLE
    
    def test_clear_throttle_queued(self):
        """Test clearing throttle transitions to QUEUED when queue has items."""
        self.component.processing_queue.append({'id': 'queued_req'})
        self.component.throttle_until = self.current_time + 10.0
        self.component.current_state = ProcessingState.THROTTLED
        
        self.component.clear_throttle()
        
        assert self.component.throttle_until is None
        assert self.component.current_state == ProcessingState.QUEUED
    
    def test_get_processing_statistics(self):
        """Test comprehensive processing statistics."""
        # Set up some test data
        self.component.total_requests = 10
        self.component.successful_requests = 8
        self.component.failed_requests = 2
        self.component.retried_requests = 1
        self.component.consecutive_failures = 1
        self.component.processing_queue.append({'id': 'queued'})
        self.component.error_count_by_type = {'timeout': 1, 'network': 1}
        
        stats = self.component.get_processing_statistics()
        
        assert stats['total_requests'] == 10
        assert stats['successful_requests'] == 8
        assert stats['failed_requests'] == 2
        assert stats['success_rate'] == 0.8
        assert stats['error_rate'] == 0.2
        assert stats['retry_rate'] == 0.1
        assert stats['consecutive_failures'] == 1
        assert stats['queue_size'] == 1
        assert stats['current_state'] == ProcessingState.IDLE.value
        assert stats['is_throttled'] is False
        assert stats['error_breakdown'] == {'timeout': 1, 'network': 1}
    
    def test_get_processing_statistics_zero_division(self):
        """Test statistics handles zero total requests."""
        stats = self.component.get_processing_statistics()
        
        assert stats['success_rate'] == 0.0
        assert stats['error_rate'] == 0.0
        assert stats['retry_rate'] == 0.0
    
    def test_is_rate_limited_true(self):
        """Test rate limiting detection."""
        # Fill request timestamps to trigger rate limiting
        for i in range(self.component.requests_per_minute):
            self.component.request_timestamps.append(self.current_time)
        
        assert self.component._is_rate_limited(self.current_time) is True
    
    def test_is_rate_limited_false(self):
        """Test rate limiting when under limit."""
        # Add fewer timestamps than limit
        for i in range(self.component.requests_per_minute - 1):
            self.component.request_timestamps.append(self.current_time)
        
        assert self.component._is_rate_limited(self.current_time) is False
    
    def test_cleanup_old_timestamps(self):
        """Test old timestamp cleanup."""
        old_time = self.current_time - 120.0  # 2 minutes ago
        recent_time = self.current_time - 30.0  # 30 seconds ago
        
        self.component.request_timestamps = [old_time, recent_time, self.current_time]
        
        self.component._cleanup_old_timestamps(self.current_time)
        
        assert len(self.component.request_timestamps) == 2
        assert old_time not in self.component.request_timestamps
        assert recent_time in self.component.request_timestamps
        assert self.current_time in self.component.request_timestamps
    
    def test_classify_error_timeout(self):
        """Test error classification for timeouts."""
        error_msg = "Request timeout after 30 seconds"
        result = self.component._classify_error(error_msg)
        assert result == 'timeout'
    
    def test_classify_error_rate_limit(self):
        """Test error classification for rate limits."""
        error_msg = "Rate limit exceeded for this API"
        result = self.component._classify_error(error_msg)
        assert result == 'rate_limit'
    
    def test_classify_error_authentication(self):
        """Test error classification for auth errors."""
        error_msg = "Authentication failed: invalid API key"
        result = self.component._classify_error(error_msg)
        assert result == 'authentication'
    
    def test_classify_error_network(self):
        """Test error classification for network errors."""
        error_msg = "Network connection failed"
        result = self.component._classify_error(error_msg)
        assert result == 'network'
    
    def test_classify_error_validation(self):
        """Test error classification for validation errors."""
        error_msg = "Invalid request format"
        result = self.component._classify_error(error_msg)
        assert result == 'validation'
    
    def test_classify_error_unknown(self):
        """Test error classification for unknown errors."""
        error_msg = "Something went wrong"
        result = self.component._classify_error(error_msg)
        assert result == 'unknown'
    
    def test_priority_bounds_checking(self):
        """Test priority is clamped to valid range."""
        request_data = {'id': 'test'}
        
        # Test priority too low
        self.component.queue_request(request_data, priority=-5)
        assert self.component.processing_queue[-1]['priority'] == 1
        
        # Test priority too high
        self.component.queue_request(request_data, priority=15)
        assert self.component.processing_queue[-1]['priority'] == 10
    
    def test_consecutive_failures_reset_on_success(self):
        """Test consecutive failures counter resets on success."""
        self.component.consecutive_failures = 5
        
        self.component.complete_request(success=True)
        
        assert self.component.consecutive_failures == 0
    
    def test_error_count_accumulation(self):
        """Test error count accumulation by type."""
        self.component.complete_request(success=False, error_message="timeout error")
        self.component.complete_request(success=False, error_message="timeout occurred")
        self.component.complete_request(success=False, error_message="network failure")
        
        assert self.component.error_count_by_type['timeout'] == 2
        assert self.component.error_count_by_type['network'] == 1
    
    def test_integration_full_request_lifecycle(self):
        """Test complete request lifecycle integration."""
        # Queue request
        request_data = {'id': 'lifecycle_test', 'type': 'chat'}
        assert self.component.queue_request(request_data) is True
        assert self.component.current_state == ProcessingState.QUEUED
        
        # Start processing
        request = self.component.start_processing_next(self.current_time)
        assert request is not None
        assert self.component.current_state == ProcessingState.PROCESSING
        
        # Complete successfully
        self.component.complete_request(success=True)
        assert self.component.current_state == ProcessingState.IDLE
        assert self.component.successful_requests == 1
