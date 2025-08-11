"""
Comprehensive unit tests for tool chaining component.

Tests cover:
- Chain initialization and management
- Step execution and dependencies
- Result transformation
- Inference integration
- Error handling and recovery
- Statistics and progress tracking
"""

import pytest
from unittest.mock import MagicMock, patch
from finalboss.ai.components.tool_chaining import (
    ToolChainingComponent,
    ToolChainStep,
    ChainStatus
)


class TestToolChainStep:
    """Test suite for ToolChainStep class."""
    
    def test_step_initialization(self):
        """Test tool chain step initialization."""
        step = ToolChainStep(
            tool_name="web_search",
            parameters={"query": "test"},
            depends_on="previous_step",
            transform_fn="extract_urls"
        )
        
        assert step.tool_name == "web_search"
        assert step.parameters == {"query": "test"}
        assert step.depends_on == "previous_step"
        assert step.transform_fn == "extract_urls"
        assert step.result is None
        assert step.error is None
        assert step.executed is False
        assert step.execution_time is None
        assert step.id.startswith("web_search_")
    
    def test_step_unique_ids(self):
        """Test that each step gets a unique ID."""
        step1 = ToolChainStep("tool1", {})
        step2 = ToolChainStep("tool1", {})
        
        assert step1.id != step2.id


class TestToolChainingComponent:
    """Test suite for ToolChainingComponent."""
    
    @pytest.fixture
    def component(self):
        """Create a fresh tool chaining component for each test."""
        return ToolChainingComponent()
    
    @pytest.fixture
    def sample_steps(self):
        """Create sample tool chain steps."""
        return [
            ToolChainStep("web_search", {"query": "AI tools"}),
            ToolChainStep("web_fetch", {"url": "https://example.com"}, depends_on="step1"),
            ToolChainStep("summarize", {"text": "content"}, depends_on="step2")
        ]
    
    # Initialization Tests
    
    def test_component_initialization(self, component):
        """Test component initializes with correct defaults."""
        assert component.chain_status == ChainStatus.IDLE
        assert component.current_chain == []
        assert component.chain_id is None
        assert component.current_step_index == 0
        assert component.completed_steps == []
        assert component.failed_steps == []
        assert component.max_chain_length == 10
        assert component.require_llm_approval is True
        assert component.total_chains_executed == 0
    
    # Chain Management Tests
    
    def test_start_chain_success(self, component, sample_steps):
        """Test starting a new chain."""
        result = component.start_chain("test_chain", sample_steps[:2])
        
        assert result is True
        assert component.chain_id == "test_chain"
        assert component.chain_status == ChainStatus.EXECUTING
        assert len(component.current_chain) == 2
        assert component.total_chains_executed == 1
    
    def test_start_chain_when_busy(self, component, sample_steps):
        """Test starting chain fails when already executing."""
        component.start_chain("chain1", sample_steps[:1])
        result = component.start_chain("chain2", sample_steps[:1])
        
        assert result is False
        assert component.chain_id == "chain1"
    
    def test_start_chain_exceeds_max_length(self, component):
        """Test starting chain fails when exceeding max length."""
        component.max_chain_length = 2
        steps = [ToolChainStep(f"tool{i}", {}) for i in range(3)]
        
        result = component.start_chain("test_chain", steps)
        
        assert result is False
        assert component.chain_status == ChainStatus.IDLE
    
    def test_add_step_to_chain(self, component, sample_steps):
        """Test adding steps to an executing chain."""
        component.start_chain("test_chain", sample_steps[:1])
        
        result = component.add_step(sample_steps[1])
        
        assert result is True
        assert len(component.current_chain) == 2
    
    def test_add_step_when_idle(self, component, sample_steps):
        """Test adding step fails when chain is idle."""
        result = component.add_step(sample_steps[0])
        
        assert result is False
        assert len(component.current_chain) == 0
    
    def test_add_step_at_max_capacity(self, component, sample_steps):
        """Test adding step fails when at max capacity."""
        component.max_chain_length = 1
        component.start_chain("test_chain", sample_steps[:1])
        
        result = component.add_step(sample_steps[1])
        
        assert result is False
    
    # Step Execution Tests
    
    def test_get_next_step_simple(self, component):
        """Test getting next step without dependencies."""
        step1 = ToolChainStep("tool1", {})
        step2 = ToolChainStep("tool2", {})
        component.start_chain("test_chain", [step1, step2])
        
        next_step = component.get_next_step()
        
        assert next_step == step1
    
    def test_get_next_step_with_dependencies(self, component):
        """Test getting next step respects dependencies."""
        step1 = ToolChainStep("tool1", {})
        step2 = ToolChainStep("tool2", {}, depends_on=step1.id)
        component.start_chain("test_chain", [step1, step2])
        
        # First step should be returned
        next_step = component.get_next_step()
        assert next_step == step1
        
        # After completing step1, step2 should be available
        component.mark_step_completed(step1.id, {"result": "data"}, 1.0)
        next_step = component.get_next_step()
        assert next_step == step2
    
    def test_get_next_step_skip_failed_dependencies(self, component):
        """Test next step skips items with failed dependencies."""
        step1 = ToolChainStep("tool1", {})
        step2 = ToolChainStep("tool2", {}, depends_on=step1.id)
        step3 = ToolChainStep("tool3", {})  # Independent step
        component.start_chain("test_chain", [step1, step2, step3])
        
        # Mark step1 as failed
        component.mark_step_failed(step1.id, "Error occurred")
        
        # Should return step3, not step2
        next_step = component.get_next_step()
        assert next_step == step3
    
    def test_mark_step_completed(self, component):
        """Test marking a step as completed."""
        step = ToolChainStep("tool1", {})
        component.start_chain("test_chain", [step])
        
        component.mark_step_completed(step.id, {"data": "result"}, 1.5)
        
        assert step.id in component.completed_steps
        assert component.step_results[step.id] == {"data": "result"}
        assert step.executed is True
        assert step.result == {"data": "result"}
        assert step.execution_time == 1.5
    
    def test_mark_step_failed(self, component):
        """Test marking a step as failed."""
        step = ToolChainStep("tool1", {})
        component.start_chain("test_chain", [step])
        
        component.mark_step_failed(step.id, "Connection timeout")
        
        assert step.id in component.failed_steps
        assert component.step_errors[step.id] == "Connection timeout"
        assert step.executed is True
        assert step.error == "Connection timeout"
    
    # Chain Completion Tests
    
    def test_chain_completes_when_all_steps_done(self, component):
        """Test chain completes when all steps are executed."""
        step = ToolChainStep("tool1", {})
        component.start_chain("test_chain", [step])
        
        component.mark_step_completed(step.id, {"result": "data"}, 1.0)
        
        assert component.chain_status == ChainStatus.COMPLETED
        assert component.successful_chains == 1
    
    def test_chain_fails_on_critical_step_failure(self, component):
        """Test chain fails when critical step fails."""
        step1 = ToolChainStep("tool1", {})
        step2 = ToolChainStep("tool2", {}, depends_on=step1.id)
        component.start_chain("test_chain", [step1, step2])
        
        component.mark_step_failed(step1.id, "Critical error")
        
        assert component.chain_status == ChainStatus.FAILED
        assert component.failed_chains == 1
    
    def test_cancel_chain(self, component):
        """Test cancelling a chain."""
        step = ToolChainStep("tool1", {})
        component.start_chain("test_chain", [step])
        
        component.cancel_chain()
        
        assert component.chain_status == ChainStatus.CANCELLED
        assert component.failed_chains == 1
    
    def test_reset_chain(self, component):
        """Test resetting chain to idle state."""
        step = ToolChainStep("tool1", {})
        component.start_chain("test_chain", [step])
        component.mark_step_completed(step.id, {"result": "data"}, 1.0)
        
        component.reset_chain()
        
        assert component.chain_status == ChainStatus.IDLE
        assert component.current_chain == []
        assert component.chain_id is None
        assert component.completed_steps == []
        assert component.step_results == {}
    
    # Inference Integration Tests
    
    def test_request_inference(self, component):
        """Test requesting LLM inference."""
        step = ToolChainStep("tool1", {})
        component.start_chain("test_chain", [step])
        
        context = {"previous_result": "data", "next_tools": ["tool2", "tool3"]}
        component.request_inference(context)
        
        assert component.chain_status == ChainStatus.WAITING_FOR_INFERENCE
        assert component.pending_inference is True
        assert component.inference_context == context
    
    def test_resume_after_inference(self, component):
        """Test resuming chain after inference."""
        step = ToolChainStep("tool1", {})
        component.start_chain("test_chain", [step])
        component.request_inference({})
        
        component.resume_after_inference()
        
        assert component.chain_status == ChainStatus.EXECUTING
        assert component.pending_inference is False
    
    # Progress Tracking Tests
    
    def test_get_chain_progress(self, component):
        """Test getting chain execution progress."""
        step1 = ToolChainStep("tool1", {})
        step2 = ToolChainStep("tool2", {})
        component.start_chain("test_chain", [step1, step2])
        component.mark_step_completed(step1.id, {"result": "data"}, 1.0)
        
        progress = component.get_chain_progress()
        
        assert progress['chain_id'] == "test_chain"
        assert progress['status'] == ChainStatus.EXECUTING.value
        assert progress['total_steps'] == 2
        assert progress['completed_steps'] == 1
        assert progress['progress_percentage'] == 50.0
        assert progress['current_step'] == "tool2"
    
    def test_get_dependencies_for_step(self, component):
        """Test getting dependencies for a step."""
        step1 = ToolChainStep("tool1", {})
        step2 = ToolChainStep("tool2", {}, depends_on=step1.id)
        component.start_chain("test_chain", [step1, step2])
        
        deps = component.get_dependencies_for_step(step2.id)
        
        assert deps == [step1.id]
    
    # Result Transformation Tests
    
    def test_transform_result_extract_urls(self, component):
        """Test extracting URLs from search results."""
        result = {
            "results": [
                {"title": "Page 1", "url": "https://example1.com"},
                {"title": "Page 2", "url": "https://example2.com"},
                {"title": "Page 3"}  # No URL
            ]
        }
        
        urls = component.transform_result(result, "extract_urls")
        
        assert urls == ["https://example1.com", "https://example2.com"]
    
    def test_transform_result_extract_first_url(self, component):
        """Test extracting first URL."""
        result = {
            "results": [
                {"title": "Page 1", "url": "https://example1.com"},
                {"title": "Page 2", "url": "https://example2.com"}
            ]
        }
        
        url = component.transform_result(result, "extract_first_url")
        
        assert url == "https://example1.com"
    
    def test_transform_result_extract_text(self, component):
        """Test extracting text content."""
        result = {
            "content": "This is the page content",
            "metadata": {"author": "Test"}
        }
        
        text = component.transform_result(result, "extract_text")
        
        assert text == "This is the page content"
    
    def test_suggest_next_tools_from_search(self, component):
        """Test suggesting tools based on search results."""
        search_results = {
            "results": [
                {"title": "Page", "url": "https://example.com"}
            ]
        }
        
        suggestions = component.suggest_next_tools(search_results)
        
        assert "web_fetch" in suggestions
    
    def test_suggest_next_tools_from_content(self, component):
        """Test suggesting tools based on fetched content."""
        fetch_result = {
            "content": "Long article text..."
        }
        
        suggestions = component.suggest_next_tools(fetch_result)
        
        assert "summarize" in suggestions
        assert "extract_entities" in suggestions
    
    # Statistics Tests
    
    def test_get_statistics(self, component):
        """Test getting execution statistics."""
        # Execute some chains
        step = ToolChainStep("tool1", {})
        
        # Successful chain
        component.start_chain("chain1", [step])
        component.mark_step_completed(step.id, {"result": "data"}, 1.0)
        
        # Failed chain
        component.reset_chain()
        component.start_chain("chain2", [step])
        component.mark_step_failed(step.id, "Error")
        
        stats = component.get_statistics()
        
        assert stats['total_chains'] == 2
        assert stats['successful_chains'] == 1
        assert stats['failed_chains'] == 1
        assert stats['success_rate'] == 0.5
    
    # Chain History Tests
    
    def test_chain_history_recording(self, component):
        """Test chain execution is recorded in history."""
        step = ToolChainStep("tool1", {})
        component.start_chain("test_chain", [step])
        component.mark_step_completed(step.id, {"result": "data"}, 1.0)
        
        assert len(component.chain_history) == 1
        record = component.chain_history[0]
        assert record['chain_id'] == "test_chain"
        assert record['status'] == ChainStatus.COMPLETED.value
        assert record['steps_completed'] == 1
    
    def test_chain_history_limit(self, component):
        """Test chain history is limited to 10 entries."""
        for i in range(15):
            step = ToolChainStep(f"tool{i}", {})
            component.start_chain(f"chain{i}", [step])
            component.mark_step_completed(step.id, {"result": f"data{i}"}, 1.0)
            component.reset_chain()
        
        assert len(component.chain_history) == 10
        # Should have kept the most recent chains
        assert component.chain_history[-1]['chain_id'] == "chain14"
    
    # Edge Cases Tests
    
    def test_empty_chain_progress(self, component):
        """Test progress calculation with empty chain."""
        component.start_chain("empty_chain", [])
        progress = component.get_chain_progress()
        
        assert progress['progress_percentage'] == 0
        assert progress['current_step'] is None
    
    def test_parallel_execution_flag(self, component):
        """Test parallel execution configuration."""
        assert component.allow_parallel_execution is False
        
        component.allow_parallel_execution = True
        assert component.allow_parallel_execution is True
    
    def test_completion_criteria(self, component):
        """Test completion criteria field."""
        component.completion_criteria = "All search results analyzed"
        assert component.completion_criteria == "All search results analyzed"
    
    def test_step_without_dependencies(self, component):
        """Test step without dependencies executes immediately."""
        step1 = ToolChainStep("tool1", {})
        step2 = ToolChainStep("tool2", {})  # No dependency
        component.start_chain("test_chain", [step1, step2])
        
        # Both steps should be available for execution
        next_step = component.get_next_step()
        assert next_step in [step1, step2]