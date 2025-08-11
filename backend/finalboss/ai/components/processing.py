"""
Processing and infrastructure components for AI agents.

This module provides a convenient import point for all AI processing components:
- AIProcessingComponent: Manages AI processing state and queues
- ModelConfigComponent: Handles AI model configuration and switching
- PerformanceMetricsComponent: Tracks AI performance and optimization

For detailed documentation, see the individual component modules:
- ai_processing.py: Processing state and queue management
- model_config.py: Model configuration and fallback strategies
- performance_metrics.py: Performance tracking and optimization
"""

# Import all processing components for backward compatibility
from .ai_processing import AIProcessingComponent, ProcessingState
from .model_config import ModelConfigComponent
from .performance_metrics import PerformanceMetricsComponent
from .enums import ModelProvider, PerformanceMetric

# Re-export all classes and enums for backward compatibility
__all__ = [
    # Main components
    'AIProcessingComponent',
    'ModelConfigComponent', 
    'PerformanceMetricsComponent',
    
    # Enums
    'ProcessingState',
    'ModelProvider',
    'PerformanceMetric'
]