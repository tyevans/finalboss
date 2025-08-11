"""
Service for handling agent queries with specific inference backends.
"""

import time
from typing import Optional, Dict, Any, Tuple
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy.orm import Session

from models.agent import Agent
from models.inference_backend import InferenceBackend, BackendStatus
from models.agent_query import AgentQuery, QueryStatus
from schemas.agent_query import AgentQueryRequest, AgentQueryResponse, AgentQueryStats, AgentQueryHistory
from services.inference_service import InferenceService
from services.tool_execution_service import ToolExecutionService
from services.query_stats_service import QueryStatsService
from services.conversation_enhancement_service import ConversationEnhancementService


class AgentQueryService:
    """Service for querying agents with specific inference backends."""
    
    def __init__(self, db: Session):
        self.db = db
        self.inference_service = InferenceService(db)
        self.tool_execution_service = ToolExecutionService(db)
        self.query_stats_service = QueryStatsService(db)
        self.conversation_service = ConversationEnhancementService(db)
    
    async def query_agent(
        self, 
        agent_id: UUID, 
        request: AgentQueryRequest, 
        organization_id: UUID
    ) -> AgentQueryResponse:
        """
        Query an agent with a specific message, optionally using a specific inference backend.
        """
        # Get the agent
        agent = self.db.query(Agent).filter(
            Agent.id == agent_id,
            Agent.organization_id == organization_id,
            Agent.is_active == True
        ).first()
        
        if not agent:
            raise ValueError("Agent not found or not active")
        
        # Determine which inference backend to use
        backend_id = request.inference_backend_id or agent.inference_backend_id
        if not backend_id:
            raise ValueError("No inference backend specified for agent")
        
        # Get the inference backend
        backend = self.db.query(InferenceBackend).filter(
            InferenceBackend.id == backend_id,
            InferenceBackend.organization_id == organization_id
        ).first()
        
        if not backend:
            raise ValueError("Inference backend not found")
        
        if backend.status != BackendStatus.ACTIVE:
            raise ValueError(f"Inference backend is not active (status: {backend.status})")
        
        # Create query record
        query_record = AgentQuery(
            agent_id=agent_id,
            inference_backend_id=backend_id,
            organization_id=organization_id,
            message=request.message,
            context=request.context,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            stream=str(request.stream).lower(),
            status=QueryStatus.PENDING,
            query_metadata={}
        )
        
        self.db.add(query_record)
        self.db.commit()
        self.db.refresh(query_record)
        
        try:
            # Update status to processing
            query_record.status = QueryStatus.PROCESSING
            query_record.started_at = datetime.now(timezone.utc)
            self.db.commit()
            
            # Process the query (this would integrate with the actual inference backend)
            start_time = time.time()
            response_text, tokens_used, cost = await self._process_query_with_tools(
                agent, backend, request
            )
            end_time = time.time()
            
            # Update query record with success
            processing_time_ms = int((end_time - start_time) * 1000)
            query_record.status = QueryStatus.SUCCESS
            query_record.response = response_text
            query_record.processing_time_ms = processing_time_ms
            query_record.tokens_used = tokens_used
            query_record.cost = cost
            query_record.completed_at = datetime.now(timezone.utc)
            
            # Update agent statistics
            agent.total_requests += 1
            agent.successful_requests += 1
            agent.last_activity_at = datetime.now(timezone.utc)
            
            # Update backend statistics
            backend.total_requests += 1
            backend.successful_requests += 1
            backend.last_used_at = datetime.now(timezone.utc)
            if backend.total_tokens_used is not None and tokens_used:
                backend.total_tokens_used += tokens_used
            
            self.db.commit()
            
            # Store conversation memory asynchronously (don't block response)
            try:
                if request.context:
                    await self.conversation_service.store_conversation_memory(agent_id, request.context, query_record)
            except Exception as e:
                # Log but don't fail the query
                print(f"Warning: Failed to store conversation memory: {e}")
            
            # Return response
            return AgentQueryResponse(
                query_id=query_record.id,
                agent_id=agent_id,
                inference_backend_id=backend_id,
                message=request.message,
                response=response_text,
                context=request.context,
                metadata=query_record.query_metadata,
                processing_time_ms=processing_time_ms,
                tokens_used=tokens_used,
                cost=cost,
                created_at=query_record.created_at,
                completed_at=query_record.completed_at
            )
            
        except Exception as e:
            # Update query record with error
            query_record.status = QueryStatus.ERROR
            query_record.error_message = str(e)
            query_record.error_type = type(e).__name__
            query_record.completed_at = datetime.now(timezone.utc)
            
            # Update agent statistics
            agent.total_requests += 1
            agent.failed_requests += 1
            
            # Update backend statistics
            backend.total_requests += 1
            backend.failed_requests += 1
            
            self.db.commit()
            raise
    
    async def _process_query_with_tools(
        self, 
        agent: Agent, 
        backend: InferenceBackend, 
        request: AgentQueryRequest,
        max_iterations: int = 5
    ) -> Tuple[str, Optional[int], Optional[float]]:
        """
        Process a query with tool execution support.
        This method handles the conversation loop where the LLM can call tools and get results.
        """
        total_tokens = 0
        total_cost = 0.0
        conversation_messages = []
        response_text = ""
        
        # Enhance request context with conversation memory
        enhanced_context = await self.conversation_service.enhance_context_with_memory(agent.id, request)
        
        # Create enhanced request with memory context
        enhanced_request = AgentQueryRequest(
            message=request.message,
            inference_backend_id=request.inference_backend_id,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            stream=request.stream,
            context=enhanced_context
        )
        
        # Start with the enhanced request
        current_request = enhanced_request
        
        for iteration in range(max_iterations):
            # Get response from LLM
            response_text, tokens_used, cost = await self.inference_service.process_query(
                agent, backend, current_request
            )
            
            # Accumulate tokens and cost
            if tokens_used:
                total_tokens += tokens_used
            if cost:
                total_cost += cost
            
            # Parse response for tool calls
            tool_calls = self.tool_execution_service.parse_tool_calls(response_text)
            
            if not tool_calls:
                # No tool calls found, this is the final response
                return response_text, total_tokens, total_cost
            
            # Execute tools and prepare next iteration
            tool_results = await self.tool_execution_service.execute_tool_calls(agent, tool_calls)
            
            # Add conversation context and prepare next request
            conversation_messages.append({
                "role": "assistant",
                "content": response_text
            })
            
            # Create tool results message as system message to avoid confusing the LLM
            tool_results_text = self.tool_execution_service.format_tool_results(tool_results)
            
            # Check if we should encourage more tool usage based on results
            encouragement = self._assess_information_sufficiency(tool_results, request.message, iteration)
            
            conversation_messages.append({
                "role": "system",
                "content": f"Tool execution results:\n{tool_results_text}\n\n{encouragement}"
            })
            
            # Create new request with conversation context
            # Keep the original user message as the request, not a new instruction
            context = current_request.context or {}
            context["conversation_history"] = conversation_messages
            
            current_request = AgentQueryRequest(
                message=request.message,  # Keep original user request
                context=context,
                inference_backend_id=current_request.inference_backend_id,
                max_tokens=current_request.max_tokens,
                temperature=current_request.temperature,
                stream=current_request.stream
            )
        
        # If we've reached max iterations, return the last response
        return response_text, total_tokens, total_cost
    
    def get_agent_query_history(
        self, 
        agent_id: UUID, 
        organization_id: UUID,
        limit: int = 50,
        offset: int = 0
    ) -> list[AgentQueryHistory]:
        """Get query history for an agent."""
        return self.query_stats_service.get_agent_query_history(agent_id, organization_id, limit, offset)
    
    def get_agent_query_stats(self, agent_id: UUID, organization_id: UUID) -> AgentQueryStats:
        """Get query statistics for an agent."""
        return self.query_stats_service.get_agent_query_stats(agent_id, organization_id)
    
    def _assess_information_sufficiency(self, tool_results: list, user_message: str, iteration: int) -> str:
        """
        Assess if the gathered information is sufficient and provide guidance for next steps.
        
        Args:
            tool_results: Results from the current tool execution round
            user_message: Original user request
            iteration: Current iteration number (0-based)
        
        Returns:
            String with guidance for the model on whether to continue gathering info or respond
        """
        # Check for failed tools
        failed_tools = [r for r in tool_results if not r.get('success', False)]
        successful_tools = [r for r in tool_results if r.get('success', False)]
        
        # On first iteration, always encourage more investigation unless we have very comprehensive results
        if iteration == 0:
            if len(successful_tools) == 0:
                return ("INSUFFICIENT INFORMATION: All tool calls failed. Try different approaches or tools to gather information before responding. "
                       "Consider using alternative search terms or different tools that might work better.")
            elif len(successful_tools) == 1:
                return ("CONTINUE RESEARCH: You've made good progress with initial tool calls. Before providing your final response, "
                       "consider gathering additional supporting information from other sources or perspectives. "
                       "Cross-reference findings or explore related aspects to build confidence in your answer.")
        
        # For later iterations, be more selective but still encourage thoroughness
        if iteration == 1:
            if len(successful_tools) == 0:
                return ("RESEARCH INCOMPLETE: Previous tools didn't provide sufficient information. "
                       "Try different search strategies, alternative tools, or refined parameters before responding.")
            else:
                return ("GOOD PROGRESS: You've gathered some information from multiple rounds. "
                       "Assess if you have enough supporting evidence to confidently answer the user's question. "
                       "If you need more specific details or want to verify information, continue with targeted tool calls. "
                       f"Otherwise, provide your response to: \"{user_message}\"")
        
        # For iterations 2+, encourage wrapping up unless there are clear gaps
        has_clear_gaps = any(
            "insufficient" in str(result.get('result', '')).lower() or 
            "not found" in str(result.get('result', '')).lower() or
            "error" in str(result.get('result', '')).lower() or
            len(str(result.get('result', '')).strip()) < 20  # Very short results might indicate incomplete info
            for result in successful_tools
        )
        
        # Also check if we have very few successful results
        if len(successful_tools) == 0:
            return ("RESEARCH INCOMPLETE: No successful tool calls in this round. "
                   "Try different search strategies or alternative tools before responding.")
        elif has_clear_gaps or len(successful_tools) < 2:
            return ("GAPS IDENTIFIED: Some tool results seem incomplete or you may need more diverse sources. "
                   "Consider one more targeted search or tool call to fill these gaps, then provide your response.")
        else:
            return ("COMPREHENSIVE RESEARCH COMPLETE: You've gathered substantial information through multiple tool calls. "
                   "You should now have sufficient supporting evidence to provide a well-informed response. "
                   f"Provide your final answer to the user's request: \"{user_message}\"")

    async def cleanup(self):
        """Clean up resources."""
        if hasattr(self, 'inference_service'):
            await self.inference_service.cleanup()
    
    async def stream_agent_query(
        self, 
        agent_id: UUID, 
        request: AgentQueryRequest, 
        organization_id: UUID,
        session_id: UUID = None,
        message_id: UUID = None
    ):
        """
        Stream query response from an agent in real-time chunks with tool call support.
        """
        # Get the agent
        agent = self.db.query(Agent).filter(
            Agent.id == agent_id,
            Agent.organization_id == organization_id,
            Agent.is_active == True
        ).first()
        
        if not agent:
            raise ValueError("Agent not found or not active")
        
        # Determine which inference backend to use
        backend_id = request.inference_backend_id or agent.inference_backend_id
        
        if not backend_id:
            raise ValueError("No inference backend specified for agent")
        
        # Get the inference backend
        backend = self.db.query(InferenceBackend).filter(
            InferenceBackend.id == backend_id,
            InferenceBackend.organization_id == organization_id,
            InferenceBackend.status == BackendStatus.ACTIVE
        ).first()
        
        if not backend:
            raise ValueError("Inference backend not found or not active")
        
        # Create a query record for tracking
        query = AgentQuery(
            agent_id=agent_id,
            organization_id=organization_id,
            inference_backend_id=backend_id,
            message=request.message,
            status=QueryStatus.PROCESSING,
            context=request.context or {},
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            stream=True
        )
        
        self.db.add(query)
        self.db.commit()
        self.db.refresh(query)
        
        try:
            # Use the streaming version of _process_query_with_tools
            async for chunk in self._process_streaming_query_with_tools(agent, backend, request, session_id, message_id):
                yield chunk
                
            # Update query status to completed
            query.status = QueryStatus.SUCCESS
            query.completed_at = datetime.now(timezone.utc)
            
        except Exception as e:
            # Update query status to error
            query.status = QueryStatus.ERROR
            query.error_message = str(e)
            query.error_type = type(e).__name__
            query.completed_at = datetime.now(timezone.utc)
            raise
        finally:
            self.db.commit()
    
    async def _process_streaming_query_with_tools(
        self, 
        agent: Agent, 
        backend: InferenceBackend, 
        request: AgentQueryRequest,
        session_id: UUID = None,
        message_id: UUID = None,
        max_iterations: int = 5
    ):
        """
        Process a streaming query with tool execution support.
        This method handles the conversation loop where the LLM can call tools and get results,
        but streams the final response to the client in real-time.
        """
        conversation_messages = []
        
        # Enhance request context with conversation memory
        enhanced_context = await self.conversation_service.enhance_context_with_memory(agent.id, request)
        
        # Create enhanced request with memory context
        enhanced_request = AgentQueryRequest(
            message=request.message,
            inference_backend_id=request.inference_backend_id,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            stream=request.stream,
            context=enhanced_context
        )
        
        # Start with the enhanced request
        current_request = enhanced_request
        
        for iteration in range(max_iterations):
            # Enhanced streaming approach:
            # 1. Buffer content to check for USE_TOOL patterns
            # 2. Stream content including tool calls, then execute tools
            # 3. Continue with next iteration if tools were executed
            
            response_chunks = []
            partial_response = ""
            check_threshold = 200  # Increased to avoid cutting off tags
            streaming_mode = None  # None = checking, True = streaming, False = buffering for tools
            
            async for chunk in self.inference_service.stream_query(agent, backend, current_request):
                response_chunks.append(chunk)
                partial_response += chunk
                
                # Determine mode if not set yet
                if streaming_mode is None:
                    if len(partial_response) >= check_threshold:
                        # Check for actual USE_TOOL pattern or other tool indicators
                        has_tool_patterns = any(pattern in partial_response.upper() for pattern in [
                            'USE_TOOL:', 'TOOL_CALL:', '<FUNCTION', '<TOOL', 'EXECUTE_TOOL'
                        ])
                        
                        if has_tool_patterns:
                            streaming_mode = False  # Buffer everything to parse tools
                        else:
                            streaming_mode = True   # Stream everything
                            # Stream all buffered chunks first
                            for buffered_chunk in response_chunks:
                                if buffered_chunk:
                                    yield buffered_chunk
                
                # If in streaming mode, yield current chunk
                elif streaming_mode is True:
                    if chunk:
                        yield chunk
                
                # If in buffering mode, just continue (chunk already added to response_chunks)
            
            # Get the complete response
            response_text = "".join(response_chunks)
            
            # Parse response for actual tool calls
            tool_calls = self.tool_execution_service.parse_tool_calls(response_text)
            
            if not tool_calls:
                # No actual tool calls found
                if streaming_mode != True:  # We weren't streaming, so stream buffered content
                    for chunk in response_chunks:
                        if chunk:
                            yield chunk
                return
            
            # Tool calls found - first stream the content including tool calls
            if streaming_mode != True:  # We buffered, now stream it
                for chunk in response_chunks:
                    if chunk:
                        yield chunk
            
            # Tool calls found - we need to execute them and continue the conversation
            # Generate execution IDs for each tool call
            import uuid
            tool_execution_ids = [f"exec_{uuid.uuid4().hex[:8]}" for _ in tool_calls]
            
            # Send tool execution events if we have session/message context
            if session_id and message_id:
                from schemas.agent_chat_session import WebSocketToolExecution
                
                # Send events for each tool call
                for tool_call, execution_id in zip(tool_calls, tool_execution_ids):
                    # Send pending event
                    yield {
                        "type": "tool_execution",
                        "data": WebSocketToolExecution(
                            session_id=session_id,
                            message_id=message_id,
                            execution_id=execution_id,
                            tool_name=tool_call["name"],
                            parameters=tool_call["parameters"],
                            status="pending"
                        ).dict()
                    }
                    
                    # Send executing event
                    yield {
                        "type": "tool_execution",
                        "data": WebSocketToolExecution(
                            session_id=session_id,
                            message_id=message_id,
                            execution_id=execution_id,
                            tool_name=tool_call["name"],
                            parameters=tool_call["parameters"],
                            status="executing"
                        ).dict()
                    }
            
            # Execute tools and prepare next iteration
            tool_results = await self.tool_execution_service.execute_tool_calls(agent, tool_calls)
            
            # Send completion events for each tool
            if session_id and message_id:
                for tool_call, result, execution_id in zip(tool_calls, tool_results, tool_execution_ids):
                    yield {
                        "type": "tool_execution",
                        "data": WebSocketToolExecution(
                            session_id=session_id,
                            message_id=message_id,
                            execution_id=execution_id,
                            tool_name=tool_call["name"],
                            parameters=tool_call["parameters"],
                            status="completed" if result.get("success") else "failed",
                            result=result.get("result") if result.get("success") else None,
                            error=result.get("error") if not result.get("success") else None,
                            execution_time=result.get("execution_time", 0.0)
                        ).dict()
                    }
            
            # Add conversation context and prepare next request
            conversation_messages.append({
                "role": "assistant",
                "content": response_text
            })
            
            # Create tool results message as system message to avoid confusing the LLM
            tool_results_text = self.tool_execution_service.format_tool_results(tool_results)
            
            # Check if we should encourage more tool usage based on results
            encouragement = self._assess_information_sufficiency(tool_results, request.message, iteration)
            
            conversation_messages.append({
                "role": "system",
                "content": f"Tool execution results:\n{tool_results_text}\n\n{encouragement}"
            })
            
            # Create new request with conversation context
            # Keep the original user message as the request, not a new instruction
            context = current_request.context or {}
            context["conversation_history"] = conversation_messages
            
            current_request = AgentQueryRequest(
                message=request.message,  # Keep original user request
                context=context,
                inference_backend_id=current_request.inference_backend_id,
                max_tokens=current_request.max_tokens,
                temperature=current_request.temperature,
                stream=current_request.stream
            )
            
            # Add a separator to indicate continuation after tool execution
            yield "\n\n"
        
        # If we've reached max iterations, stream the final response
        async for chunk in self.inference_service.stream_query(agent, backend, current_request):
            if chunk:
                yield chunk
