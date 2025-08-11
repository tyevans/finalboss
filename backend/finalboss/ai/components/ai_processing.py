"""
AI processing component for agent request management.

This component handles low-level AI processing infrastructure including
queuing, throttling, rate limiting, and error handling.
"""

from typing import Dict, List, Any, Optional
from pydantic import Field
from ...core.component import Component
from .enums import ProcessingState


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