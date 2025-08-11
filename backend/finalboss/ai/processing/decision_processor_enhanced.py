"""
Enhanced decision processing with tool chaining support.

This module extends the basic decision processor to support complex tool chains
where multiple tools can be executed across inference steps, with results from
one tool informing the next.
"""

from typing import Dict, Any, List, Optional
from ..components import AIComponent, AIState, GoalComponent
from ..components.tool_chaining import ToolChainingComponent, ToolChainStep, ChainStatus
from ...mcp.components import MCPClientComponent
from ...core.component import ComponentManager
from ...utils.logging_config import get_system_logger

logger = get_system_logger("AI.EnhancedDecisionProcessor")


class EnhancedDecisionProcessor:
    """
    Enhanced decision processor with support for tool chaining.
    
    This processor enables agents to execute complex tool workflows where
    the output of one tool can trigger or inform subsequent tool calls,
    with LLM inference determining the flow between steps.
    """
    
    def __init__(self, tool_manager):
        """Initialize enhanced decision processor with tool manager reference."""
        self.tool_manager = tool_manager
        self._active_chains = {}  # Track active chains per entity
    
    async def apply_backend_decision(
        self,
        entity,
        ai_component: AIComponent,
        decision: Dict[str, Any],
        component_manager: ComponentManager,
        agent_logger
    ) -> None:
        """
        Apply a decision from an AI backend with tool chaining support.
        
        This enhanced version supports:
        - Single tool calls (backward compatible)
        - Tool chains with dependencies
        - Multi-step workflows with inference between steps
        """
        
        # Update AI component state
        new_state = decision.get('new_state')
        if new_state and isinstance(new_state, AIState):
            ai_component.state = new_state
        
        # Update thoughts and actions
        if 'reasoning' in decision:
            ai_component.current_thought = decision['reasoning']
        
        if 'action' in decision:
            ai_component.current_action = decision['action']
        
        if 'confidence' in decision:
            ai_component.confidence_level = decision['confidence']
        
        # Get or create tool chaining component
        chain_component = component_manager.get_component(entity.id, ToolChainingComponent)
        if not chain_component:
            chain_component = ToolChainingComponent()
            component_manager.add_component(entity.id, chain_component)
        
        # Handle tool calls with chaining support
        tool_calls = decision.get('tool_calls', [])
        tool_chain = decision.get('tool_chain', None)
        
        if tool_chain:
            # Process as a tool chain
            await self._process_tool_chain(
                entity, tool_chain, chain_component, ai_component,
                component_manager, agent_logger
            )
        elif tool_calls:
            # Process as individual tool calls (backward compatible)
            await self._process_individual_tools(
                entity, tool_calls, chain_component, ai_component,
                component_manager, agent_logger
            )
        
        # Check if chain needs LLM inference
        if chain_component.pending_inference:
            agent_logger.debug(
                "Chain requesting LLM inference",
                context=chain_component.inference_context
            )
            # The AI system will handle the next inference cycle
        
        # Handle completion flag
        if decision.get('chain_complete', False):
            self._mark_chain_complete(entity, chain_component, agent_logger)
        
        # Handle messages
        message = decision.get('message')
        if message:
            agent_logger.debug("Backend wants to send message", message=message)
        
        # Update decision timing
        ai_component.last_decision_time = 0.0
        
        agent_logger.debug(
            "Applied enhanced backend decision",
            action=decision.get('action'),
            new_state=ai_component.state.value,
            confidence=ai_component.confidence_level,
            chain_status=chain_component.chain_status.value
        )
    
    async def _process_tool_chain(
        self,
        entity,
        tool_chain: Dict[str, Any],
        chain_component: ToolChainingComponent,
        ai_component: AIComponent,
        component_manager: ComponentManager,
        agent_logger
    ) -> None:
        """Process a tool chain definition from the backend."""
        
        chain_id = tool_chain.get('id', f"chain_{entity.id}")
        steps_data = tool_chain.get('steps', [])
        
        # Convert to ToolChainStep objects
        steps = []
        for step_data in steps_data:
            step = ToolChainStep(
                tool_name=step_data['tool'],
                parameters=step_data.get('parameters', {}),
                depends_on=step_data.get('depends_on'),
                transform_fn=step_data.get('transform')
            )
            steps.append(step)
        
        # Start or continue chain
        if chain_component.chain_status == ChainStatus.IDLE:
            success = chain_component.start_chain(chain_id, steps)
            if not success:
                agent_logger.warning("Failed to start tool chain", chain_id=chain_id)
                return
        else:
            # Add steps to existing chain
            for step in steps:
                chain_component.add_step(step)
        
        # Execute available steps
        await self._execute_chain_steps(
            entity, chain_component, ai_component,
            component_manager, agent_logger
        )
    
    async def _process_individual_tools(
        self,
        entity,
        tool_calls: List[str],
        chain_component: ToolChainingComponent,
        ai_component: AIComponent,
        component_manager: ComponentManager,
        agent_logger
    ) -> None:
        """Process individual tool calls as a simple chain."""
        
        # Convert to chain steps
        steps = []
        for tool_name in tool_calls:
            parameters = self._infer_tool_parameters(
                tool_name, entity, chain_component, component_manager, agent_logger
            )
            if parameters is not None:
                step = ToolChainStep(tool_name, parameters)
                steps.append(step)
        
        if steps:
            chain_id = f"simple_chain_{entity.id}"
            if chain_component.chain_status == ChainStatus.IDLE:
                chain_component.start_chain(chain_id, steps)
            else:
                for step in steps:
                    chain_component.add_step(step)
            
            await self._execute_chain_steps(
                entity, chain_component, ai_component,
                component_manager, agent_logger
            )
    
    async def _execute_chain_steps(
        self,
        entity,
        chain_component: ToolChainingComponent,
        ai_component: AIComponent,
        component_manager: ComponentManager,
        agent_logger
    ) -> None:
        """Execute available steps in the tool chain."""
        
        # Check if entity has MCP client component
        mcp_client = component_manager.get_component(entity.id, MCPClientComponent)
        if not mcp_client:
            agent_logger.warning("Entity has no MCP client component, cannot execute tools")
            return
        
        # Get tool system
        tool_system = self.tool_manager.get_tool_system()
        if not tool_system:
            try:
                from ...mcp import MCPToolSystem
                tool_system = MCPToolSystem()
                agent_logger.debug("Created temporary tool system for execution")
            except ImportError:
                agent_logger.warning("MCPToolSystem not available, cannot execute tools")
                return
        
        # Execute available steps
        while True:
            next_step = chain_component.get_next_step()
            if not next_step:
                break
            
            agent_logger.debug(
                "Executing chain step",
                tool=next_step.tool_name,
                step_id=next_step.id
            )
            
            try:
                # Apply parameter transformation if needed
                parameters = next_step.parameters.copy()
                if next_step.depends_on and next_step.transform_fn:
                    prev_result = chain_component.step_results.get(next_step.depends_on)
                    if prev_result:
                        transformed = chain_component.transform_result(
                            prev_result, next_step.transform_fn
                        )
                        # Update parameters with transformed result
                        if next_step.transform_fn == "extract_first_url":
                            parameters['url'] = transformed
                        elif next_step.transform_fn == "extract_text":
                            parameters['text'] = transformed
                
                # Execute the tool
                import time
                start_time = time.perf_counter()
                
                result = await tool_system.execute_tool(
                    entity, next_step.tool_name, parameters, component_manager
                )
                
                execution_time = time.perf_counter() - start_time
                
                if result.success:
                    chain_component.mark_step_completed(
                        next_step.id, result.result, execution_time
                    )
                    
                    agent_logger.info(
                        "Chain step executed successfully",
                        tool=next_step.tool_name,
                        step_id=next_step.id,
                        execution_time=f"{execution_time:.3f}s"
                    )
                    
                    # Update agent's thought with result
                    ai_component.current_thought = (
                        f"Executed {next_step.tool_name}: "
                        f"{str(result.result)[:200]}..."
                    )
                    
                    # Check if we should request inference
                    if chain_component.require_llm_approval:
                        # Prepare context for next inference
                        context = {
                            'last_tool': next_step.tool_name,
                            'last_result': result.result,
                            'chain_progress': chain_component.get_chain_progress(),
                            'suggested_tools': chain_component.suggest_next_tools(result.result)
                        }
                        chain_component.request_inference(context)
                        break  # Wait for next inference cycle
                    
                else:
                    chain_component.mark_step_failed(next_step.id, result.error)
                    
                    agent_logger.warning(
                        "Chain step failed",
                        tool=next_step.tool_name,
                        step_id=next_step.id,
                        error=result.error
                    )
                    
            except Exception as e:
                chain_component.mark_step_failed(next_step.id, str(e))
                
                agent_logger.error(
                    "Error executing chain step",
                    tool=next_step.tool_name,
                    step_id=next_step.id,
                    error=str(e)
                )
        
        # Log chain progress
        progress = chain_component.get_chain_progress()
        agent_logger.debug(
            "Chain execution progress",
            chain_id=progress['chain_id'],
            completed=progress['completed_steps'],
            total=progress['total_steps'],
            status=progress['status']
        )
    
    def _mark_chain_complete(
        self,
        entity,
        chain_component: ToolChainingComponent,
        agent_logger
    ) -> None:
        """Mark the current chain as complete based on LLM decision."""
        
        if chain_component.chain_status in [ChainStatus.EXECUTING, ChainStatus.WAITING_FOR_INFERENCE]:
            chain_component.complete_chain(success=True)
            
            stats = chain_component.get_statistics()
            agent_logger.info(
                "Tool chain completed by LLM decision",
                chain_id=chain_component.chain_id,
                steps_completed=len(chain_component.completed_steps),
                success_rate=stats['success_rate']
            )
            
            # Reset for next chain
            chain_component.reset_chain()
    
    def _infer_tool_parameters(
        self,
        tool_name: str,
        entity,
        chain_component: ToolChainingComponent,
        component_manager: ComponentManager,
        agent_logger
    ) -> Optional[Dict[str, Any]]:
        """
        Infer parameters for tool execution based on context and chain state.
        
        Enhanced version that considers previous results in the chain.
        """
        parameters = {}
        
        # Check if we have results from previous steps
        if chain_component.step_results:
            last_result = list(chain_component.step_results.values())[-1]
            
            # Use previous results to inform parameters
            if tool_name == "mcp_fetch_fetch" and "url" in str(last_result):
                # Extract URL from previous search results
                urls = chain_component.transform_result(last_result, "extract_urls")
                if urls:
                    parameters = {"url": urls[0]}
                    return parameters
            
            elif tool_name.startswith("summarize") and "content" in str(last_result):
                # Use fetched content for summarization
                text = chain_component.transform_result(last_result, "extract_text")
                if text:
                    parameters = {"text": text, "max_length": 500}
                    return parameters
        
        # Fall back to original inference logic
        if tool_name == "mcp_duckduckgo_search":
            goal = component_manager.get_component(entity.id, GoalComponent)
            if goal and goal.primary_goal:
                parameters = {"query": goal.primary_goal, "max_results": 5}
            else:
                parameters = {"query": "research topic", "max_results": 5}
        
        elif tool_name == "mcp_fetch_fetch" and not parameters:
            # No URL available from chain
            agent_logger.debug("Skipping fetch tool - no URL available")
            return None
        
        elif tool_name.startswith("mcp_filesystem"):
            agent_logger.debug("Skipping filesystem tool - no path specified")
            return None
        
        elif tool_name.startswith("mcp_memory"):
            agent_logger.debug("Skipping memory tool - no operation specified")
            return None
        
        return parameters if parameters else {}