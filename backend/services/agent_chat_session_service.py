"""
Service for managing agent chat sessions and messages.
"""

import time
import logging
from typing import Optional, Dict, Any, List, Tuple
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc, asc, or_, and_, func

from models.agent import Agent
from models.user import User
from models.agent_chat_session import AgentChatSession, AgentChatMessage, ChatSessionStatus, MessageType, MessageStatus
from models.agent_query import AgentQuery
from models.inference_backend import InferenceBackend, BackendStatus
from schemas.agent_chat_session import (
    AgentChatSessionCreate, AgentChatSessionUpdate, AgentChatSessionResponse,
    AgentChatMessageCreate, AgentChatMessageResponse,
    ChatMessageQuery, ChatMessageQueryResponse,
    AgentChatSessionList, PaginatedChatSessions,
    ChatSessionFilter, ChatSessionStats, UserChatStats
)
from schemas.agent_query import AgentQueryRequest, AgentQueryResponse
from services.agent_query_service import AgentQueryService


class AgentChatSessionService:
    """Service for managing agent chat sessions."""
    
    def __init__(self, db: Session):
        self.db = db
        self.agent_query_service = AgentQueryService(db)
    
    def get_default_inference_backend(self, organization_id: UUID) -> Optional[InferenceBackend]:
        """Get the default inference backend for an organization."""
        return self.db.query(InferenceBackend).filter(
            InferenceBackend.organization_id == organization_id,
            InferenceBackend.is_default == True,
            InferenceBackend.status == BackendStatus.ACTIVE
        ).first()
    
    def create_session(
        self, 
        user_id: UUID, 
        organization_id: UUID,
        session_data: AgentChatSessionCreate
    ) -> AgentChatSessionResponse:
        """Create a new chat session."""
        # Verify agent exists and belongs to organization
        agent = self.db.query(Agent).filter(
            Agent.id == session_data.agent_id,
            Agent.organization_id == organization_id,
            Agent.is_active == True
        ).first()
        
        if not agent:
            raise ValueError("Agent not found or not active")
        
        # Create session
        session = AgentChatSession(
            agent_id=session_data.agent_id,
            user_id=user_id,
            organization_id=organization_id,
            title=session_data.title,
            description=session_data.description,
            default_inference_backend_id=session_data.default_inference_backend_id or agent.inference_backend_id,
            default_temperature=session_data.default_temperature,
            default_max_tokens=session_data.default_max_tokens,
            memory_enabled=session_data.memory_enabled,
            auto_title=session_data.auto_title,
            session_metadata=session_data.session_metadata or {}
        )
        
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        
        return AgentChatSessionResponse.from_orm(session)
    
    def get_session(
        self, 
        session_id: UUID, 
        user_id: UUID, 
        organization_id: UUID
    ) -> Optional[AgentChatSessionResponse]:
        """Get a specific chat session."""
        session = self.db.query(AgentChatSession).filter(
            AgentChatSession.id == session_id,
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status != ChatSessionStatus.DELETED
        ).first()
        
        if not session:
            return None
        
        return AgentChatSessionResponse.from_orm(session)
    
    def update_session(
        self, 
        session_id: UUID, 
        user_id: UUID, 
        organization_id: UUID,
        update_data: AgentChatSessionUpdate
    ) -> Optional[AgentChatSessionResponse]:
        """Update a chat session."""
        session = self.db.query(AgentChatSession).filter(
            AgentChatSession.id == session_id,
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status != ChatSessionStatus.DELETED
        ).first()
        
        if not session:
            return None
        
        # Update fields
        for field, value in update_data.dict(exclude_unset=True).items():
            if hasattr(session, field):
                setattr(session, field, value)
        
        session.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(session)
        
        return AgentChatSessionResponse.from_orm(session)
    
    def archive_session(
        self, 
        session_id: UUID, 
        user_id: UUID, 
        organization_id: UUID
    ) -> bool:
        """Archive a chat session."""
        session = self.db.query(AgentChatSession).filter(
            AgentChatSession.id == session_id,
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status == ChatSessionStatus.ACTIVE
        ).first()
        
        if not session:
            return False
        
        session.status = ChatSessionStatus.ARCHIVED
        session.archived_at = datetime.now(timezone.utc)
        session.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        
        return True
    
    def delete_session(
        self, 
        session_id: UUID, 
        user_id: UUID, 
        organization_id: UUID
    ) -> bool:
        """Soft delete a chat session."""
        session = self.db.query(AgentChatSession).filter(
            AgentChatSession.id == session_id,
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status != ChatSessionStatus.DELETED
        ).first()
        
        if not session:
            return False
        
        session.status = ChatSessionStatus.DELETED
        session.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        
        return True
    
    def list_user_sessions(
        self,
        user_id: UUID,
        organization_id: UUID,
        filters: Optional[ChatSessionFilter] = None,
        page: int = 1,
        per_page: int = 50
    ) -> PaginatedChatSessions:
        """List chat sessions for a user with filtering and pagination."""
        query = self.db.query(AgentChatSession).options(
            joinedload(AgentChatSession.agent)
        ).filter(
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status != ChatSessionStatus.DELETED
        )
        
        # Apply filters
        if filters:
            if filters.agent_id:
                query = query.filter(AgentChatSession.agent_id == filters.agent_id)
            if filters.status:
                query = query.filter(AgentChatSession.status == filters.status)
            if filters.created_after:
                query = query.filter(AgentChatSession.created_at >= filters.created_after)
            if filters.created_before:
                query = query.filter(AgentChatSession.created_at <= filters.created_before)
            if filters.search:
                search_term = f"%{filters.search}%"
                query = query.filter(or_(
                    AgentChatSession.title.ilike(search_term),
                    AgentChatSession.description.ilike(search_term)
                ))
        
        # Get total count
        total = query.count()
        
        # Apply pagination and ordering
        sessions = query.order_by(desc(AgentChatSession.last_message_at), desc(AgentChatSession.updated_at)).offset(
            (page - 1) * per_page
        ).limit(per_page).all()
        
        # Convert to list format with agent info
        session_list = []
        for session in sessions:
            session_dict = session.to_dict()
            session_dict['agent_name'] = session.agent.name if session.agent else None
            session_dict['agent_type'] = session.agent.agent_type.value if session.agent else None
            session_list.append(AgentChatSessionList(**session_dict))
        
        return PaginatedChatSessions(
            sessions=session_list,
            total=total,
            page=page,
            per_page=per_page,
            total_pages=(total + per_page - 1) // per_page
        )
    
    async def send_message(
        self,
        user_id: UUID,
        organization_id: UUID,
        message_data: ChatMessageQuery
    ) -> ChatMessageQueryResponse:
        """Send a message in a chat session and get the agent's response."""
        # Get the session
        session = self.db.query(AgentChatSession).filter(
            AgentChatSession.id == message_data.session_id,
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status == ChatSessionStatus.ACTIVE
        ).first()
        
        if not session:
            raise ValueError("Chat session not found or not active")
        
        # Create user message
        user_message = AgentChatMessage(
            session_id=session.id,
            message_type=MessageType.USER,
            content=message_data.message,
            status=MessageStatus.COMPLETED,
            sequence_number=session.message_count + 1
        )
        
        self.db.add(user_message)
        
        # Update session message count
        session.message_count += 1
        session.last_message_at = datetime.now(timezone.utc)
        session.updated_at = datetime.now(timezone.utc)
        
        # Auto-generate title if needed
        if session.auto_title and session.message_count == 1 and not session.title:
            # Try to generate title using LLM, fallback to simple truncation
            session.title = await self._generate_title_with_llm(
                session, 
                message_data.message,
                message_data.inference_backend_id or session.default_inference_backend_id
            )
        
        self.db.commit()
        self.db.refresh(user_message)
        
        # Create agent message placeholder
        agent_message = AgentChatMessage(
            session_id=session.id,
            message_type=MessageType.AGENT,
            content="",  # Will be filled by the query
            status=MessageStatus.PENDING,
            sequence_number=session.message_count + 1,
            inference_backend_id=message_data.inference_backend_id or session.default_inference_backend_id,
            temperature=message_data.temperature or session.default_temperature,
            max_tokens=message_data.max_tokens or session.default_max_tokens
        )
        
        self.db.add(agent_message)
        session.message_count += 1
        self.db.commit()
        self.db.refresh(agent_message)
        
        try:
            # Build conversation context for the query
            context = await self._build_conversation_context(session, message_data.include_memory)
            
            # Create query request
            query_request = AgentQueryRequest(
                message=message_data.message,
                inference_backend_id=agent_message.inference_backend_id,
                context=context,
                max_tokens=agent_message.max_tokens,
                temperature=agent_message.temperature,
                stream=message_data.stream
            )
            
            # Update agent message status
            agent_message.status = MessageStatus.PROCESSING
            agent_message.started_at = datetime.now(timezone.utc)
            self.db.commit()
            
            # Process the query
            start_time = time.time()
            query_response = await self.agent_query_service.query_agent(
                session.agent_id, query_request, organization_id
            )
            end_time = time.time()
            
            # Update agent message with response
            agent_message.content = query_response.response
            agent_message.status = MessageStatus.COMPLETED
            agent_message.agent_query_id = query_response.query_id
            agent_message.processing_time_ms = int((end_time - start_time) * 1000)
            agent_message.tokens_used = query_response.tokens_used
            agent_message.cost = query_response.cost
            agent_message.completed_at = datetime.now(timezone.utc)
            
            # Update session statistics
            if query_response.tokens_used:
                session.total_tokens_used += query_response.tokens_used
            if query_response.cost:
                session.total_cost += query_response.cost
            
            session.last_message_at = datetime.now(timezone.utc)
            session.updated_at = datetime.now(timezone.utc)
            
            self.db.commit()
            self.db.refresh(agent_message)
            self.db.refresh(session)
            
            return ChatMessageQueryResponse(
                user_message=AgentChatMessageResponse.from_orm(user_message),
                agent_message=AgentChatMessageResponse.from_orm(agent_message),
                session=AgentChatSessionResponse.from_orm(session)
            )
            
        except Exception as e:
            # Update agent message with error
            agent_message.status = MessageStatus.ERROR
            agent_message.error_message = str(e)
            agent_message.error_type = type(e).__name__
            agent_message.completed_at = datetime.now(timezone.utc)
            self.db.commit()
            raise
    
    async def _build_conversation_context(
        self, 
        session: AgentChatSession, 
        include_memory: Optional[bool] = None
    ) -> Dict[str, Any]:
        """Build conversation context including recent messages and memory."""
        context = {}
        
        # Use session memory setting if not overridden
        use_memory = include_memory if include_memory is not None else session.memory_enabled
        
        if use_memory:
            # Get recent messages for context (last 20 messages)
            recent_messages = self.db.query(AgentChatMessage).filter(
                AgentChatMessage.session_id == session.id,
                AgentChatMessage.status == MessageStatus.COMPLETED
            ).order_by(desc(AgentChatMessage.sequence_number)).limit(20).all()
            
            # Format messages for context
            conversation_history = []
            for msg in reversed(recent_messages):  # Reverse to get chronological order
                if msg.message_type == MessageType.USER:
                    conversation_history.append({
                        "role": "user",
                        "content": msg.content
                    })
                elif msg.message_type == MessageType.AGENT:
                    conversation_history.append({
                        "role": "assistant", 
                        "content": msg.content
                    })
            
            context["conversation_history"] = conversation_history
            context["session_context"] = session.conversation_context or {}
        
        return context
    
    def get_session_messages(
        self,
        session_id: UUID,
        user_id: UUID,
        organization_id: UUID,
        page: int = 1,
        per_page: int = 100
    ) -> List[AgentChatMessageResponse]:
        """Get messages for a specific session."""
        # Verify session access
        session = self.db.query(AgentChatSession).filter(
            AgentChatSession.id == session_id,
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status != ChatSessionStatus.DELETED
        ).first()
        
        if not session:
            raise ValueError("Chat session not found")
        
        # Get messages
        messages = self.db.query(AgentChatMessage).filter(
            AgentChatMessage.session_id == session_id
        ).order_by(asc(AgentChatMessage.sequence_number)).offset(
            (page - 1) * per_page
        ).limit(per_page).all()
        
        return [AgentChatMessageResponse.from_orm(msg) for msg in messages]
    
    def get_session_stats(
        self,
        session_id: UUID,
        user_id: UUID,
        organization_id: UUID
    ) -> Optional[ChatSessionStats]:
        """Get statistics for a specific session."""
        session = self.db.query(AgentChatSession).filter(
            AgentChatSession.id == session_id,
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status != ChatSessionStatus.DELETED
        ).first()
        
        if not session:
            return None
        
        # Get message counts by type
        message_stats = self.db.query(
            AgentChatMessage.message_type,
            func.count(AgentChatMessage.id).label('count'),
            func.avg(AgentChatMessage.processing_time_ms).label('avg_response_time')
        ).filter(
            AgentChatMessage.session_id == session_id
        ).group_by(AgentChatMessage.message_type).all()
        
        user_message_count = 0
        agent_message_count = 0
        avg_response_time = None
        
        for stat in message_stats:
            if stat.message_type == MessageType.USER:
                user_message_count = stat.count
            elif stat.message_type == MessageType.AGENT:
                agent_message_count = stat.count
                avg_response_time = stat.avg_response_time
        
        # Get first and last message times
        first_msg = self.db.query(AgentChatMessage).filter(
            AgentChatMessage.session_id == session_id
        ).order_by(asc(AgentChatMessage.created_at)).first()
        
        last_msg = self.db.query(AgentChatMessage).filter(
            AgentChatMessage.session_id == session_id
        ).order_by(desc(AgentChatMessage.created_at)).first()
        
        return ChatSessionStats(
            session_id=session_id,
            message_count=session.message_count,
            user_message_count=user_message_count,
            agent_message_count=agent_message_count,
            total_tokens_used=session.total_tokens_used,
            total_cost=session.total_cost,
            average_response_time_ms=avg_response_time,
            session_duration_seconds=session.duration_seconds,
            first_message_at=first_msg.created_at if first_msg else None,
            last_message_at=last_msg.created_at if last_msg else None
        )
    
    def get_user_chat_stats(
        self,
        user_id: UUID,
        organization_id: UUID
    ) -> UserChatStats:
        """Get chat statistics for a user."""
        # Session counts by status
        session_stats = self.db.query(
            AgentChatSession.status,
            func.count(AgentChatSession.id).label('count')
        ).filter(
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status != ChatSessionStatus.DELETED
        ).group_by(AgentChatSession.status).all()
        
        total_sessions = 0
        active_sessions = 0
        archived_sessions = 0
        
        for stat in session_stats:
            total_sessions += stat.count
            if stat.status == ChatSessionStatus.ACTIVE:
                active_sessions = stat.count
            elif stat.status == ChatSessionStatus.ARCHIVED:
                archived_sessions = stat.count
        
        # Aggregate stats
        agg_stats = self.db.query(
            func.sum(AgentChatSession.message_count).label('total_messages'),
            func.sum(AgentChatSession.total_tokens_used).label('total_tokens'),
            func.sum(AgentChatSession.total_cost).label('total_cost'),
            func.avg(
                func.extract('epoch', AgentChatSession.last_message_at - AgentChatSession.created_at)
            ).label('avg_duration')
        ).filter(
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status != ChatSessionStatus.DELETED
        ).first()
        
        # Most used agent
        most_used_agent = self.db.query(
            AgentChatSession.agent_id,
            Agent.name,
            func.count(AgentChatSession.id).label('session_count')
        ).join(Agent).filter(
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status != ChatSessionStatus.DELETED
        ).group_by(AgentChatSession.agent_id, Agent.name).order_by(
            desc('session_count')
        ).first()
        
        return UserChatStats(
            user_id=user_id,
            total_sessions=total_sessions,
            active_sessions=active_sessions,
            archived_sessions=archived_sessions,
            total_messages=agg_stats.total_messages or 0,
            total_tokens_used=agg_stats.total_tokens or 0,
            total_cost=float(agg_stats.total_cost or 0),
            average_session_duration_seconds=float(agg_stats.avg_duration or 0),
            most_used_agent_id=most_used_agent.agent_id if most_used_agent else None,
            most_used_agent_name=most_used_agent.name if most_used_agent else None
        )
    
    async def cleanup(self):
        """Clean up resources."""
        await self.agent_query_service.cleanup()
    
    async def send_streaming_message(
        self,
        user_id: UUID,
        organization_id: UUID,
        message_data: Any  # WebSocketChatMessage type
    ):
        """Send a streaming message in a chat session and yield the agent's response chunks."""
        from schemas.agent_chat_session import WebSocketMessageChunk, WebSocketMessageComplete, WebSocketError, WebSocketEventType, WebSocketEvent
        
        # Get the session
        session = self.db.query(AgentChatSession).filter(
            AgentChatSession.id == message_data.session_id,
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status == ChatSessionStatus.ACTIVE
        ).first()
        
        if not session:
            yield WebSocketError(
                error_type="SessionNotFound",
                error_message="Chat session not found or not active",
                session_id=message_data.session_id
            ).dict()
            return
        
        # Create user message
        user_message = AgentChatMessage(
            session_id=session.id,
            message_type=MessageType.USER,
            content=message_data.message,
            status=MessageStatus.COMPLETED,
            sequence_number=session.message_count + 1
        )
        
        self.db.add(user_message)
        
        # Update session message count
        session.message_count += 1
        session.last_message_at = datetime.now(timezone.utc)
        session.updated_at = datetime.now(timezone.utc)
        
        # Auto-generate title if needed
        if session.auto_title and session.message_count == 1 and not session.title:
            # Try to generate title using LLM, fallback to simple truncation
            session.title = await self._generate_title_with_llm(
                session, 
                message_data.message,
                message_data.inference_backend_id or session.default_inference_backend_id
            )
        
        self.db.commit()
        self.db.refresh(user_message)
        
        # Create agent message placeholder
        agent_message = AgentChatMessage(
            session_id=session.id,
            message_type=MessageType.AGENT,
            content="",  # Will be filled by streaming
            status=MessageStatus.PENDING,
            sequence_number=session.message_count + 1,
            inference_backend_id=message_data.inference_backend_id or session.default_inference_backend_id,
            temperature=message_data.temperature or session.default_temperature,
            max_tokens=message_data.max_tokens or session.default_max_tokens
        )
        
        self.db.add(agent_message)
        session.message_count += 1
        self.db.commit()
        self.db.refresh(agent_message)
        
        try:
            # Build conversation context for the query
            context = await self._build_conversation_context(session, message_data.include_memory)
            
            # Create query request with streaming enabled
            query_request = AgentQueryRequest(
                message=message_data.message,
                inference_backend_id=agent_message.inference_backend_id,
                context=context,
                max_tokens=agent_message.max_tokens,
                temperature=agent_message.temperature,
                stream=True  # Force streaming for WebSocket
            )
            
            # Update agent message status
            agent_message.status = MessageStatus.PROCESSING
            agent_message.started_at = datetime.now(timezone.utc)
            self.db.commit()
            
            # Send message start event
            from schemas.agent_chat_session import WebSocketEvent
            yield WebSocketEvent(
                event_type=WebSocketEventType.MESSAGE_START,
                session_id=session.id,
                message_id=agent_message.id,
                data={"agent_name": session.agent.name}
            ).dict()
            
            # Process the streaming query
            start_time = time.time()
            full_content = ""
            sequence = 0
            
            # Get the streaming response
            async for chunk in self.agent_query_service.stream_agent_query(
                session.agent_id, query_request, organization_id, 
                session_id=session.id, message_id=agent_message.id
            ):
                # Check if this is a tool execution event
                if isinstance(chunk, dict) and chunk.get("type") == "tool_execution":
                    # Forward the tool execution event directly
                    yield chunk["data"]
                elif chunk:
                    # Regular text chunk
                    full_content += chunk
                    sequence += 1
                    
                    # Yield the chunk to the WebSocket client
                    yield WebSocketMessageChunk(
                        session_id=session.id,
                        message_id=agent_message.id,
                        chunk=chunk,
                        sequence=sequence,
                        is_final=False
                    ).dict()
            
            end_time = time.time()
            
            # Update agent message with final response
            agent_message.content = full_content
            agent_message.status = MessageStatus.COMPLETED
            agent_message.processing_time_ms = int((end_time - start_time) * 1000)
            agent_message.completed_at = datetime.now(timezone.utc)
            
            # Calculate rough token usage and cost (would be more precise with actual API)
            input_tokens = len(message_data.message.split())
            output_tokens = len(full_content.split())
            total_tokens = input_tokens + output_tokens
            cost = total_tokens * 0.0001  # Example cost
            
            agent_message.tokens_used = total_tokens
            agent_message.cost = cost
            
            # Update session statistics
            session.total_tokens_used += total_tokens
            session.total_cost += cost
            session.last_message_at = datetime.now(timezone.utc)
            session.updated_at = datetime.now(timezone.utc)
            
            self.db.commit()
            
            # Send final completion event
            yield WebSocketMessageComplete(
                session_id=session.id,
                message_id=agent_message.id,
                full_content=full_content,
                tokens_used=total_tokens,
                cost=cost,
                processing_time_ms=agent_message.processing_time_ms
            ).dict()
            
        except Exception as e:
            # Update agent message with error
            agent_message.status = MessageStatus.ERROR
            agent_message.error_message = str(e)
            agent_message.error_type = type(e).__name__
            agent_message.completed_at = datetime.now(timezone.utc)
            self.db.commit()
            
            # Send error event
            yield WebSocketError(
                session_id=session.id,
                message_id=agent_message.id,
                error_type=type(e).__name__,
                error_message=str(e)
            ).dict()
    
    def validate_websocket_session(
        self, 
        session_id: UUID, 
        user_id: UUID, 
        organization_id: UUID
    ) -> bool:
        """Validate that a user can access a session via WebSocket."""
        session = self.db.query(AgentChatSession).filter(
            AgentChatSession.id == session_id,
            AgentChatSession.user_id == user_id,
            AgentChatSession.organization_id == organization_id,
            AgentChatSession.status == ChatSessionStatus.ACTIVE
        ).first()
        
        return session is not None
    
    async def _generate_title_with_llm(
        self, 
        session: AgentChatSession, 
        first_message: str,
        inference_backend_id: Optional[UUID] = None
    ) -> str:
        """Generate a title for the chat session using LLM"""
        try:
            # Determine which backend to use
            backend_id = inference_backend_id
            
            # If no backend specified, try agent's default
            if not backend_id:
                backend_id = session.agent.inference_backend_id
            
            # If still no backend, try organization's default
            if not backend_id:
                default_backend = self.get_default_inference_backend(session.organization_id)
                if default_backend:
                    backend_id = default_backend.id
            
            # If no backend available, fallback to simple generation
            if not backend_id:
                return session.auto_generate_title(first_message)
            
            # Create a simple query to generate title
            title_prompt = f"""Generate a short, descriptive title for this conversation based on the user's first message.

User's message: {first_message}

Requirements:
- Maximum 50 characters
- Capture the main topic or intent
- Be specific and descriptive
- Use title case
- No quotes, no explanation

Example outputs:
- "Setting Up Docker Development Environment"
- "Python Data Analysis Help"
- "Debugging React Component State"
- "AWS Lambda Function Configuration"

Respond with ONLY the title text."""
            
            # Create the query request
            query_request = AgentQueryRequest(
                message=title_prompt,
                inference_backend_id=backend_id,
                max_tokens=50,
                temperature=0.7,
                stream=False
            )
            
            # Query the agent for title generation
            response = await self.agent_query_service.query_agent(
                session.agent_id,
                query_request,
                session.organization_id
            )
            
            if response and response.response:
                # Clean up the title
                title = response.response.strip().strip('"').strip("'")
                # Truncate if too long
                if len(title) > 50:
                    title = title[:47] + "..."
                return title or session.auto_generate_title(first_message)
            
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Failed to generate title with LLM: {str(e)}")
        
        # Fallback to simple title generation
        return session.auto_generate_title(first_message)
    
    async def cleanup(self):
        """Cleanup any resources used by the service"""
        pass
