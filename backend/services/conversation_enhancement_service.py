"""
Service for enhancing conversations with memory and formatting context.
"""

import time
from typing import Dict, Any, List
from uuid import UUID
from sqlalchemy.orm import Session

from models.agent_query import AgentQuery
from schemas.agent_query import AgentQueryRequest
from services.conversation_memory_service import ConversationMemoryService


class ConversationEnhancementService:
    """Service for enhancing conversations with memory and context formatting."""
    
    def __init__(self, db: Session):
        self.db = db
        self.memory_service = ConversationMemoryService(db)
    
    async def enhance_context_with_memory(
        self, 
        agent_id: UUID, 
        request: AgentQueryRequest
    ) -> Dict[str, Any]:
        """
        Enhance the request context with conversation memory and history.
        
        Args:
            agent_id: The ID of the agent
            request: The original query request
            
        Returns:
            Enhanced context dictionary with memory information
        """
        # Start with original context
        base_context = request.context or {}
        
        # Get conversation history from the request context
        conversation_history = base_context.get('conversation_history', [])
        
        # Enhance context with memory service
        memory_context = self.memory_service.enhance_agent_context(
            agent_id=agent_id,
            current_message=request.message,
            conversation_history=conversation_history
        )
        
        # Merge contexts
        enhanced_context = {
            **base_context,
            'memory_context': memory_context,
            'enhanced_by_memory': True,
            'memory_version': '1.0'
        }
        
        # Add conversation summary if we have enough history
        if len(conversation_history) > 5:
            conversation_id = base_context.get('conversation_id', f'conv_{agent_id}_{int(time.time())}')
            conversation_summary = self.memory_service.create_conversation_summary(
                agent_id=agent_id,
                conversation_id=conversation_id,
                messages=conversation_history
            )
            enhanced_context['conversation_summary'] = conversation_summary
        
        return enhanced_context
    
    async def store_conversation_memory(
        self, 
        agent_id: UUID, 
        context: Dict[str, Any],
        query_record: AgentQuery
    ) -> None:
        """
        Store conversation memory after a successful query.
        
        Args:
            agent_id: The ID of the agent
            context: The context from the query
            query_record: The completed query record
        """
        try:
            # Extract conversation information
            conversation_history = context.get('conversation_history', [])
            conversation_id = context.get('conversation_id')
            
            if conversation_id and len(conversation_history) > 0:
                # Add the current exchange to history
                current_exchange = [
                    {
                        'type': 'user',
                        'content': query_record.message,
                        'timestamp': query_record.created_at
                    },
                    {
                        'type': 'agent',
                        'content': query_record.response,
                        'timestamp': query_record.completed_at,
                        'metadata': {
                            'tokens': query_record.tokens_used,
                            'cost': query_record.cost,
                            'processing_time': query_record.processing_time_ms
                        }
                    }
                ]
                
                full_conversation = conversation_history + current_exchange
                
                # Create conversation summary
                conversation_summary = self.memory_service.create_conversation_summary(
                    agent_id=agent_id,
                    conversation_id=conversation_id,
                    messages=full_conversation
                )
                
                # Store the memory
                self.memory_service.store_conversation_memory(agent_id, conversation_summary)
                
        except Exception as e:
            # Don't fail the query if memory storage fails
            print(f"Failed to store conversation memory: {e}")
    
    def format_memory_context_for_llm(self, memory_context: Dict[str, Any]) -> str:
        """
        Format memory context for inclusion in LLM prompts.
        
        Args:
            memory_context: The memory context dictionary
            
        Returns:
            Formatted string for LLM consumption
        """
        if not memory_context:
            return ""
        
        formatted_parts = []
        
        # Add recent conversations summary
        recent_convs = memory_context.get('recent_conversations', [])
        if recent_convs:
            formatted_parts.append("## Recent Conversations")
            for conv in recent_convs[:3]:  # Limit to 3 most recent
                summary = conv.get('summary', 'No summary available')
                formatted_parts.append(f"- {summary}")
        
        # Add user patterns
        user_patterns = memory_context.get('user_patterns', {})
        if user_patterns:
            formatted_parts.append("## User Interaction Patterns")
            if 'most_active_hour' in user_patterns:
                formatted_parts.append(f"- Most active hour: {user_patterns['most_active_hour']}:00")
            if 'average_message_length' in user_patterns:
                formatted_parts.append(f"- Average message length: {user_patterns['average_message_length']} characters")
        
        # Add conversation flow analysis
        flow = memory_context.get('conversation_flow', {})
        if flow:
            formatted_parts.append("## Current Conversation Context")
            msg_count = flow.get('message_count', 0)
            if msg_count > 0:
                formatted_parts.append(f"- Messages exchanged: {msg_count}")
                stage = flow.get('conversation_stage', 'ongoing')
                formatted_parts.append(f"- Conversation stage: {stage}")
        
        # Add memory context instructions
        if formatted_parts:
            formatted_parts.insert(0, "## Memory & Context Information")
            formatted_parts.append("\nUse this context to provide more personalized and contextually aware responses.")
        
        return "\n".join(formatted_parts)
