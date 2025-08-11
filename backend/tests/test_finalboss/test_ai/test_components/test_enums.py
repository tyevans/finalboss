"""
Unit tests for AI component enums.

Tests cover enum values, uniqueness, and string representation.
"""

import pytest
from finalboss.ai.components.enums import ProcessingState, ModelProvider, PerformanceMetric


class TestProcessingState:
    """Test suite for ProcessingState enum."""
    
    def test_processing_state_values(self):
        """Test all processing state values are defined."""
        assert ProcessingState.IDLE.value == "idle"
        assert ProcessingState.QUEUED.value == "queued"
        assert ProcessingState.PROCESSING.value == "processing"
        assert ProcessingState.WAITING_FOR_RESPONSE.value == "waiting_for_response"
        assert ProcessingState.POST_PROCESSING.value == "post_processing"
        assert ProcessingState.ERROR.value == "error"
        assert ProcessingState.THROTTLED.value == "throttled"
    
    def test_processing_state_count(self):
        """Test correct number of processing states."""
        assert len(ProcessingState) == 7
    
    def test_processing_state_unique_values(self):
        """Test all processing state values are unique."""
        values = [state.value for state in ProcessingState]
        assert len(values) == len(set(values))
    
    def test_processing_state_from_value(self):
        """Test creating enum from value."""
        state = ProcessingState("idle")
        assert state == ProcessingState.IDLE
        
        state = ProcessingState("processing")
        assert state == ProcessingState.PROCESSING
    
    def test_processing_state_invalid_value(self):
        """Test invalid value raises error."""
        with pytest.raises(ValueError):
            ProcessingState("invalid_state")
    
    def test_processing_state_comparison(self):
        """Test enum comparison."""
        assert ProcessingState.IDLE == ProcessingState.IDLE
        assert ProcessingState.IDLE != ProcessingState.PROCESSING
    
    def test_processing_state_iteration(self):
        """Test iterating over enum values."""
        states = list(ProcessingState)
        assert ProcessingState.IDLE in states
        assert ProcessingState.PROCESSING in states
        assert len(states) == 7


class TestModelProvider:
    """Test suite for ModelProvider enum."""
    
    def test_model_provider_values(self):
        """Test all model provider values are defined."""
        assert ModelProvider.OPENAI.value == "openai"
        assert ModelProvider.ANTHROPIC.value == "anthropic"
        assert ModelProvider.GOOGLE.value == "google"
        assert ModelProvider.AZURE.value == "azure"
        assert ModelProvider.LOCAL.value == "local"
        assert ModelProvider.CUSTOM.value == "custom"
    
    def test_model_provider_count(self):
        """Test correct number of model providers."""
        assert len(ModelProvider) == 6
    
    def test_model_provider_unique_values(self):
        """Test all model provider values are unique."""
        values = [provider.value for provider in ModelProvider]
        assert len(values) == len(set(values))
    
    def test_model_provider_from_value(self):
        """Test creating enum from value."""
        provider = ModelProvider("openai")
        assert provider == ModelProvider.OPENAI
        
        provider = ModelProvider("anthropic")
        assert provider == ModelProvider.ANTHROPIC
    
    def test_model_provider_invalid_value(self):
        """Test invalid value raises error."""
        with pytest.raises(ValueError):
            ModelProvider("invalid_provider")
    
    def test_model_provider_comparison(self):
        """Test enum comparison."""
        assert ModelProvider.OPENAI == ModelProvider.OPENAI
        assert ModelProvider.OPENAI != ModelProvider.ANTHROPIC
    
    def test_model_provider_string_representation(self):
        """Test string representation of provider."""
        assert str(ModelProvider.OPENAI) == "ModelProvider.OPENAI"
        assert ModelProvider.OPENAI.value == "openai"


class TestPerformanceMetric:
    """Test suite for PerformanceMetric enum."""
    
    def test_performance_metric_values(self):
        """Test all performance metric values are defined."""
        assert PerformanceMetric.RESPONSE_TIME.value == "response_time"
        assert PerformanceMetric.TOKEN_USAGE.value == "token_usage"
        assert PerformanceMetric.SUCCESS_RATE.value == "success_rate"
        assert PerformanceMetric.ERROR_RATE.value == "error_rate"
        assert PerformanceMetric.COST.value == "cost"
        assert PerformanceMetric.THROUGHPUT.value == "throughput"
        assert PerformanceMetric.QUALITY_SCORE.value == "quality_score"
    
    def test_performance_metric_count(self):
        """Test correct number of performance metrics."""
        assert len(PerformanceMetric) == 7
    
    def test_performance_metric_unique_values(self):
        """Test all performance metric values are unique."""
        values = [metric.value for metric in PerformanceMetric]
        assert len(values) == len(set(values))
    
    def test_performance_metric_from_value(self):
        """Test creating enum from value."""
        metric = PerformanceMetric("response_time")
        assert metric == PerformanceMetric.RESPONSE_TIME
        
        metric = PerformanceMetric("token_usage")
        assert metric == PerformanceMetric.TOKEN_USAGE
    
    def test_performance_metric_invalid_value(self):
        """Test invalid value raises error."""
        with pytest.raises(ValueError):
            PerformanceMetric("invalid_metric")
    
    def test_performance_metric_membership(self):
        """Test membership testing."""
        assert PerformanceMetric.COST in PerformanceMetric
        # Note: In Python enums, string values can be used for membership test
        # but it checks if the string is a valid enum value, not a member
    
    def test_performance_metric_iteration(self):
        """Test iterating over metric values."""
        metrics = list(PerformanceMetric)
        assert PerformanceMetric.RESPONSE_TIME in metrics
        assert PerformanceMetric.QUALITY_SCORE in metrics
        assert len(metrics) == 7


class TestEnumInteraction:
    """Test interactions between different enums."""
    
    def test_enum_independence(self):
        """Test enums are independent of each other."""
        # Ensure no cross-contamination between enums
        assert ProcessingState.IDLE != ModelProvider.LOCAL
        assert ModelProvider.OPENAI != PerformanceMetric.COST
        
        # Test they have different types
        assert type(ProcessingState.IDLE) != type(ModelProvider.OPENAI)
        assert type(ModelProvider.OPENAI) != type(PerformanceMetric.COST)
    
    def test_enum_value_types(self):
        """Test all enum values are strings."""
        for state in ProcessingState:
            assert isinstance(state.value, str)
        
        for provider in ModelProvider:
            assert isinstance(provider.value, str)
        
        for metric in PerformanceMetric:
            assert isinstance(metric.value, str)
    
    def test_enum_hashability(self):
        """Test enums can be used as dictionary keys."""
        test_dict = {
            ProcessingState.IDLE: "idle_state",
            ModelProvider.OPENAI: "openai_provider",
            PerformanceMetric.COST: "cost_metric"
        }
        
        assert test_dict[ProcessingState.IDLE] == "idle_state"
        assert test_dict[ModelProvider.OPENAI] == "openai_provider"
        assert test_dict[PerformanceMetric.COST] == "cost_metric"
    
    def test_enum_in_set(self):
        """Test enums can be used in sets."""
        enum_set = {
            ProcessingState.IDLE,
            ProcessingState.PROCESSING,
            ModelProvider.OPENAI
        }
        
        assert ProcessingState.IDLE in enum_set
        assert ProcessingState.ERROR not in enum_set
        assert ModelProvider.OPENAI in enum_set
        assert len(enum_set) == 3