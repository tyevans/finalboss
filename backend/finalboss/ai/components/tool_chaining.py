"""
Tool chaining component for AI agents.

This component manages tool execution chains across multiple inference steps,
enabling agents to execute tools based on results from previous tool calls.
For example, performing a web search and then fetching specific pages from
the results.
"""

from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
from pydantic import Field
from ...core.component import Component


class ChainStatus(Enum):
    """Status of a tool chain execution."""
    IDLE = "idle"
    EXECUTING = "executing"
    WAITING_FOR_INFERENCE = "waiting_for_inference"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ToolChainStep:
    """Represents a single step in a tool execution chain."""
    
    def __init__(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        depends_on: Optional[str] = None,
        transform_fn: Optional[str] = None
    ):
        """
        Initialize a tool chain step.
        
        Args:
            tool_name: Name of the tool to execute
            parameters: Parameters for the tool
            depends_on: ID of previous step this depends on
            transform_fn: Name of function to transform previous result
        """
        self.id = f"{tool_name}_{id(self)}"
        self.tool_name = tool_name
        self.parameters = parameters
        self.depends_on = depends_on
        self.transform_fn = transform_fn
        self.result = None
        self.error = None
        self.executed = False
        self.execution_time = None


class ToolChainingComponent(Component):
    """
    Manages tool execution chains for AI agents.
    
    This component enables complex tool workflows where the output of one tool
    can be used as input for subsequent tools, with LLM inference determining
    the flow between steps.
    """
    
    # Chain management
    current_chain: List[ToolChainStep] = Field(
        default_factory=list,
        description="Current execution chain"
    )
    chain_status: ChainStatus = ChainStatus.IDLE
    chain_id: Optional[str] = None
    
    # Execution tracking
    current_step_index: int = 0
    completed_steps: List[str] = Field(
        default_factory=list,
        description="IDs of completed steps"
    )
    failed_steps: List[str] = Field(
        default_factory=list,
        description="IDs of failed steps"
    )
    
    # Results storage
    step_results: Dict[str, Any] = Field(
        default_factory=dict,
        description="Results from each step indexed by step ID"
    )
    step_errors: Dict[str, str] = Field(
        default_factory=dict,
        description="Errors from failed steps"
    )
    
    # Chain configuration
    max_chain_length: int = Field(
        default=10,
        gt=0,
        description="Maximum number of steps in a chain"
    )
    allow_parallel_execution: bool = Field(
        default=False,
        description="Whether to allow parallel tool execution"
    )
    require_llm_approval: bool = Field(
        default=True,
        description="Whether each step requires LLM approval"
    )
    
    # Inference integration
    pending_inference: bool = False
    inference_context: Dict[str, Any] = Field(
        default_factory=dict,
        description="Context for next LLM inference"
    )
    completion_criteria: Optional[str] = Field(
        default=None,
        description="Criteria for chain completion"
    )
    
    # Chain history
    chain_history: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="History of completed chains"
    )
    total_chains_executed: int = 0
    successful_chains: int = 0
    failed_chains: int = 0
    
    # Result transformers
    registered_transformers: Dict[str, str] = Field(
        default_factory=dict,
        description="Registered result transformation functions"
    )
    
    def start_chain(self, chain_id: str, initial_steps: List[ToolChainStep]) -> bool:
        """
        Start a new tool execution chain.
        
        Args:
            chain_id: Unique identifier for this chain
            initial_steps: Initial steps in the chain
            
        Returns:
            True if chain started successfully
        """
        if self.chain_status != ChainStatus.IDLE:
            return False
        
        if len(initial_steps) > self.max_chain_length:
            return False
        
        self.chain_id = chain_id
        self.current_chain = initial_steps
        self.chain_status = ChainStatus.EXECUTING
        self.current_step_index = 0
        self.completed_steps = []
        self.failed_steps = []
        self.step_results = {}
        self.step_errors = {}
        self.pending_inference = False
        
        self.total_chains_executed += 1
        
        return True
    
    def add_step(self, step: ToolChainStep) -> bool:
        """
        Add a step to the current chain.
        
        Args:
            step: Tool chain step to add
            
        Returns:
            True if step was added successfully
        """
        if self.chain_status not in [ChainStatus.EXECUTING, ChainStatus.WAITING_FOR_INFERENCE]:
            return False
        
        if len(self.current_chain) >= self.max_chain_length:
            return False
        
        self.current_chain.append(step)
        return True
    
    def get_next_step(self) -> Optional[ToolChainStep]:
        """
        Get the next step to execute in the chain.
        
        Returns:
            Next step to execute or None if no steps available
        """
        if self.chain_status != ChainStatus.EXECUTING:
            return None
        
        # Find next unexecuted step
        for step in self.current_chain:
            if not step.executed:
                # Check dependencies
                if step.depends_on and step.depends_on not in self.completed_steps:
                    continue
                return step
        
        return None
    
    def mark_step_completed(
        self,
        step_id: str,
        result: Any,
        execution_time: float
    ) -> None:
        """
        Mark a step as completed with its result.
        
        Args:
            step_id: ID of the completed step
            result: Result from the tool execution
            execution_time: Time taken to execute
        """
        self.completed_steps.append(step_id)
        self.step_results[step_id] = result
        
        # Update step object
        for step in self.current_chain:
            if step.id == step_id:
                step.executed = True
                step.result = result
                step.execution_time = execution_time
                break
        
        # Check if chain is complete
        if self._is_chain_complete():
            self.complete_chain(success=True)
    
    def mark_step_failed(self, step_id: str, error: str) -> None:
        """
        Mark a step as failed with error information.
        
        Args:
            step_id: ID of the failed step
            error: Error message
        """
        self.failed_steps.append(step_id)
        self.step_errors[step_id] = error
        
        # Update step object
        for step in self.current_chain:
            if step.id == step_id:
                step.executed = True
                step.error = error
                break
        
        # Determine if chain should fail
        if not self._can_continue_after_failure():
            self.complete_chain(success=False)
    
    def request_inference(self, context: Dict[str, Any]) -> None:
        """
        Request LLM inference for next steps.
        
        Args:
            context: Context for the inference request
        """
        self.chain_status = ChainStatus.WAITING_FOR_INFERENCE
        self.pending_inference = True
        self.inference_context = context
    
    def resume_after_inference(self) -> None:
        """Resume chain execution after LLM inference."""
        if self.chain_status == ChainStatus.WAITING_FOR_INFERENCE:
            self.chain_status = ChainStatus.EXECUTING
            self.pending_inference = False
    
    def complete_chain(self, success: bool) -> None:
        """
        Complete the current chain execution.
        
        Args:
            success: Whether the chain completed successfully
        """
        if success:
            self.chain_status = ChainStatus.COMPLETED
            self.successful_chains += 1
        else:
            self.chain_status = ChainStatus.FAILED
            self.failed_chains += 1
        
        # Store chain in history
        chain_record = {
            'chain_id': self.chain_id,
            'status': self.chain_status.value,
            'steps_completed': len(self.completed_steps),
            'steps_failed': len(self.failed_steps),
            'total_steps': len(self.current_chain),
            'results': self.step_results.copy()
        }
        self.chain_history.append(chain_record)
        
        # Keep only last 10 chains in history
        if len(self.chain_history) > 10:
            self.chain_history = self.chain_history[-10:]
    
    def cancel_chain(self) -> None:
        """Cancel the current chain execution."""
        self.chain_status = ChainStatus.CANCELLED
        self.failed_chains += 1
    
    def reset_chain(self) -> None:
        """Reset to idle state for new chain."""
        self.chain_status = ChainStatus.IDLE
        self.current_chain = []
        self.chain_id = None
        self.current_step_index = 0
        self.completed_steps = []
        self.failed_steps = []
        self.step_results = {}
        self.step_errors = {}
        self.pending_inference = False
        self.inference_context = {}
    
    def get_chain_progress(self) -> Dict[str, Any]:
        """
        Get current chain execution progress.
        
        Returns:
            Dictionary with progress information
        """
        total_steps = len(self.current_chain)
        completed = len(self.completed_steps)
        failed = len(self.failed_steps)
        
        return {
            'chain_id': self.chain_id,
            'status': self.chain_status.value,
            'total_steps': total_steps,
            'completed_steps': completed,
            'failed_steps': failed,
            'progress_percentage': (completed / total_steps * 100) if total_steps > 0 else 0,
            'pending_inference': self.pending_inference,
            'current_step': self.get_next_step().tool_name if self.get_next_step() else None
        }
    
    def get_dependencies_for_step(self, step_id: str) -> List[str]:
        """
        Get dependencies for a specific step.
        
        Args:
            step_id: ID of the step
            
        Returns:
            List of step IDs this step depends on
        """
        for step in self.current_chain:
            if step.id == step_id:
                return [step.depends_on] if step.depends_on else []
        return []
    
    def transform_result(self, result: Any, transformer_name: str) -> Any:
        """
        Transform a tool result using a registered transformer.
        
        Args:
            result: Result to transform
            transformer_name: Name of the transformer function
            
        Returns:
            Transformed result
        """
        if transformer_name == "extract_urls":
            # Extract URLs from search results
            if isinstance(result, dict) and 'results' in result:
                return [r.get('url') for r in result['results'] if 'url' in r]
        elif transformer_name == "extract_first_url":
            # Get first URL from results
            urls = self.transform_result(result, "extract_urls")
            return urls[0] if urls else None
        elif transformer_name == "extract_text":
            # Extract text content from fetch results
            if isinstance(result, dict) and 'content' in result:
                return result['content']
        
        return result
    
    def suggest_next_tools(self, current_results: Any) -> List[str]:
        """
        Suggest next tools based on current results.
        
        Args:
            current_results: Results from previous tool execution
            
        Returns:
            List of suggested tool names
        """
        suggestions = []
        
        # If we have search results, suggest fetching pages
        if isinstance(current_results, dict) and 'results' in current_results:
            if any('url' in r for r in current_results.get('results', [])):
                suggestions.append('web_fetch')
        
        # If we have fetched content, suggest analysis tools
        if isinstance(current_results, dict) and 'content' in current_results:
            suggestions.extend(['summarize', 'extract_entities', 'analyze_sentiment'])
        
        return suggestions
    
    def _is_chain_complete(self) -> bool:
        """Check if the chain execution is complete."""
        # All steps executed
        all_executed = all(step.executed for step in self.current_chain)
        
        # Check completion criteria if set
        if self.completion_criteria:
            # This would be evaluated by the LLM
            return all_executed
        
        return all_executed
    
    def _can_continue_after_failure(self) -> bool:
        """Determine if chain can continue after a step failure."""
        # Check if any remaining steps don't depend on failed steps
        for step in self.current_chain:
            if not step.executed:
                if step.depends_on not in self.failed_steps:
                    return True
        return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        Get chain execution statistics.
        
        Returns:
            Dictionary with execution statistics
        """
        success_rate = (
            self.successful_chains / self.total_chains_executed
            if self.total_chains_executed > 0 else 0
        )
        
        return {
            'total_chains': self.total_chains_executed,
            'successful_chains': self.successful_chains,
            'failed_chains': self.failed_chains,
            'success_rate': success_rate,
            'current_status': self.chain_status.value,
            'history_size': len(self.chain_history)
        }