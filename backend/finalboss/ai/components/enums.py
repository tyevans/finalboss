"""
Enums for AI processing components.

Common enumerations used across AI processing components for consistent
state management and configuration.
"""

from enum import Enum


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