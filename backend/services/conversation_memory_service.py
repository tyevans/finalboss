from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from uuid import UUID
import json
from datetime import datetime, timedelta

from models.agent_query import AgentQuery, QueryStatus
from models.agent import Agent
from services.auth import CurrentUser


class ConversationMemoryService:
    """
    Service for managing agent conversation memory and context.
    
    This service provides enhanced memory capabilities for agent conversations,
    including conversation summaries, context tracking, and memory persistence.
    """
    
    def __init__(self, db: Session):
        self.db = db
    
    def create_conversation_summary(
        self, 
        agent_id: UUID, 
        conversation_id: str,
        messages: List[Dict[str, Any]],
        user_preferences: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create a conversation summary for memory storage.
        
        Args:
            agent_id: The ID of the agent
            conversation_id: Unique identifier for the conversation
            messages: List of conversation messages
            user_preferences: Optional user preferences extracted from conversation
            
        Returns:
            Dictionary containing the conversation summary
        """
        # Extract key information from messages
        user_messages = [msg for msg in messages if msg.get('type') == 'user']
        agent_messages = [msg for msg in messages if msg.get('type') == 'agent']
        
        # Generate summary
        summary = self._generate_conversation_summary(user_messages, agent_messages)
        
        # Extract key topics and entities
        topics = self._extract_key_topics(user_messages)
        entities = self._extract_entities(user_messages)
        
        # Create conversation summary object
        conversation_summary = {
            'conversation_id': conversation_id,
            'agent_id': str(agent_id),
            'timestamp': datetime.utcnow().isoformat(),
            'message_count': len(messages),
            'user_message_count': len(user_messages),
            'agent_message_count': len(agent_messages),
            'summary': summary,
            'key_topics': topics,
            'entities': entities,
            'user_preferences': user_preferences or {},
            'conversation_metadata': {
                'duration_minutes': self._calculate_conversation_duration(messages),
                'complexity_score': self._calculate_complexity_score(messages),
                'satisfaction_indicators': self._extract_satisfaction_indicators(messages)
            }
        }
        
        return conversation_summary
    
    def get_conversation_context(
        self, 
        agent_id: UUID, 
        limit: int = 10
    ) -> Dict[str, Any]:
        """
        Get conversation context for an agent.
        
        Args:
            agent_id: The ID of the agent
            limit: Maximum number of recent conversations to include
            
        Returns:
            Dictionary containing conversation context
        """
        # Get recent agent queries for context
        recent_queries = (
            self.db.query(AgentQuery)
            .filter(AgentQuery.agent_id == agent_id)
            .filter(AgentQuery.status == QueryStatus.SUCCESS)
            .order_by(AgentQuery.created_at.desc())
            .limit(limit * 2)  # Get more to account for paired requests/responses
            .all()
        )
        
        # Group queries into conversations
        conversations = self._group_queries_into_conversations(recent_queries)
        
        # Generate conversation summaries
        conversation_summaries = []
        for conversation in conversations[:limit]:
            summary = self._create_conversation_summary_from_queries(conversation)
            conversation_summaries.append(summary)
        
        # Extract patterns and preferences
        user_patterns = self._extract_user_patterns(recent_queries)
        topic_frequency = self._analyze_topic_frequency(recent_queries)
        
        context = {
            'agent_id': str(agent_id),
            'recent_conversations': conversation_summaries,
            'user_patterns': user_patterns,
            'topic_frequency': topic_frequency,
            'total_interactions': len(recent_queries),
            'context_generated_at': datetime.utcnow().isoformat()
        }
        
        return context
    
    def enhance_agent_context(
        self, 
        agent_id: UUID, 
        current_message: str,
        conversation_history: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Enhance agent context with memory and conversation history.
        
        Args:
            agent_id: The ID of the agent
            current_message: The current user message
            conversation_history: Recent conversation history
            
        Returns:
            Enhanced context dictionary
        """
        # Get base conversation context
        base_context = self.get_conversation_context(agent_id, limit=5)
        
        # Analyze current message for intent and topics
        message_analysis = self._analyze_message(current_message)
        
        # Find relevant past conversations
        relevant_conversations = self._find_relevant_conversations(
            agent_id, 
            message_analysis['topics'],
            limit=3
        )
        
        # Generate conversation flow analysis
        flow_analysis = self._analyze_conversation_flow(conversation_history)
        
        enhanced_context = {
            **base_context,
            'current_message_analysis': message_analysis,
            'relevant_past_conversations': relevant_conversations,
            'conversation_flow': flow_analysis,
            'memory_context': {
                'should_remember': self._should_remember_conversation(conversation_history),
                'importance_score': self._calculate_importance_score(conversation_history),
                'continuation_context': self._extract_continuation_context(conversation_history)
            }
        }
        
        return enhanced_context
    
    def store_conversation_memory(
        self, 
        agent_id: UUID, 
        conversation_summary: Dict[str, Any]
    ) -> bool:
        """
        Store conversation memory for future reference.
        
        Args:
            agent_id: The ID of the agent
            conversation_summary: Summary of the conversation to store
            
        Returns:
            True if stored successfully, False otherwise
        """
        try:
            # For now, we'll store this as metadata in agent queries
            # In a full implementation, you might want a dedicated conversation_memory table
            
            # Update the most recent query with conversation summary
            recent_query = (
                self.db.query(AgentQuery)
                .filter(AgentQuery.agent_id == agent_id)
                .order_by(AgentQuery.created_at.desc())
                .first()
            )
            
            if recent_query:
                if not recent_query.query_metadata:
                    recent_query.query_metadata = {}
                
                recent_query.query_metadata['conversation_summary'] = conversation_summary
                self.db.commit()
                return True
            
            return False
            
        except Exception as e:
            self.db.rollback()
            return False
    
    def _generate_conversation_summary(
        self, 
        user_messages: List[Dict[str, Any]], 
        agent_messages: List[Dict[str, Any]]
    ) -> str:
        """Generate a brief summary of the conversation."""
        if not user_messages:
            return "No user messages in conversation"
        
        # Extract key topics from user messages
        all_text = " ".join([msg.get('content', '') for msg in user_messages])
        words = all_text.lower().split()
        
        # Simple keyword extraction (in production, use more sophisticated NLP)
        common_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by', 'is', 'are', 'was', 'were', 'been', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may', 'might', 'can', 'this', 'that', 'these', 'those'}
        keywords = [word for word in words if len(word) > 3 and word not in common_words]
        
        # Get most frequent keywords
        keyword_freq = {}
        for keyword in keywords:
            keyword_freq[keyword] = keyword_freq.get(keyword, 0) + 1
        
        top_keywords = sorted(keyword_freq.items(), key=lambda x: x[1], reverse=True)[:5]
        
        if top_keywords:
            topics = [kw[0] for kw in top_keywords]
            return f"Discussion about: {', '.join(topics)}"
        else:
            return "General conversation"
    
    def _extract_key_topics(self, messages: List[Dict[str, Any]]) -> List[str]:
        """Extract key topics from messages."""
        # Simplified topic extraction
        return ["general", "assistance", "information"]
    
    def _extract_entities(self, messages: List[Dict[str, Any]]) -> List[str]:
        """Extract named entities from messages."""
        # Simplified entity extraction
        return []
    
    def _calculate_conversation_duration(self, messages: List[Dict[str, Any]]) -> int:
        """Calculate conversation duration in minutes."""
        if len(messages) < 2:
            return 0
        
        try:
            first_msg = min(messages, key=lambda x: x.get('timestamp', datetime.min))
            last_msg = max(messages, key=lambda x: x.get('timestamp', datetime.min))
            
            if isinstance(first_msg['timestamp'], str):
                first_time = datetime.fromisoformat(first_msg['timestamp'].replace('Z', '+00:00'))
                last_time = datetime.fromisoformat(last_msg['timestamp'].replace('Z', '+00:00'))
            else:
                first_time = first_msg['timestamp']
                last_time = last_msg['timestamp']
            
            duration = (last_time - first_time).total_seconds() / 60
            return max(1, int(duration))
        except:
            return 0
    
    def _calculate_complexity_score(self, messages: List[Dict[str, Any]]) -> float:
        """Calculate conversation complexity score."""
        if not messages:
            return 0.0
        
        # Simple complexity based on message length and count
        total_length = sum(len(msg.get('content', '')) for msg in messages)
        avg_length = total_length / len(messages)
        
        # Normalize to 0-1 scale
        complexity = min(1.0, (avg_length / 100) + (len(messages) / 20))
        return round(complexity, 2)
    
    def _extract_satisfaction_indicators(self, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract satisfaction indicators from messages."""
        # Simplified satisfaction analysis
        return {
            'positive_indicators': 0,
            'negative_indicators': 0,
            'neutral_indicators': len(messages)
        }
    
    def _group_queries_into_conversations(self, queries: List[AgentQuery]) -> List[List[AgentQuery]]:
        """Group queries into conversation sessions."""
        conversations = []
        current_conversation = []
        
        for query in sorted(queries, key=lambda x: x.created_at):
            if (current_conversation and 
                query.created_at - current_conversation[-1].created_at > timedelta(hours=1)):
                # Start new conversation if gap > 1 hour
                if current_conversation:
                    conversations.append(current_conversation)
                current_conversation = [query]
            else:
                current_conversation.append(query)
        
        if current_conversation:
            conversations.append(current_conversation)
        
        return conversations
    
    def _create_conversation_summary_from_queries(self, queries: List[AgentQuery]) -> Dict[str, Any]:
        """Create conversation summary from query list."""
        if not queries:
            return {}
        
        first_query = min(queries, key=lambda x: x.created_at)
        last_query = max(queries, key=lambda x: x.created_at)
        
        # Extract topics from messages
        all_messages = " ".join([q.message for q in queries if q.message])
        summary = self._generate_conversation_summary(
            [{'content': q.message} for q in queries],
            [{'content': q.response} for q in queries if q.response]
        )
        
        return {
            'conversation_start': first_query.created_at.isoformat(),
            'conversation_end': last_query.created_at.isoformat(),
            'message_count': len(queries),
            'summary': summary,
            'total_tokens': sum(q.tokens_used or 0 for q in queries),
            'total_cost': sum(q.cost or 0 for q in queries)
        }
    
    def _extract_user_patterns(self, queries: List[AgentQuery]) -> Dict[str, Any]:
        """Extract user interaction patterns."""
        if not queries:
            return {}
        
        # Analyze timing patterns
        hours = [q.created_at.hour for q in queries]
        most_active_hour = max(set(hours), key=hours.count) if hours else 0
        
        # Analyze message length patterns
        message_lengths = [len(q.message) for q in queries if q.message]
        avg_message_length = sum(message_lengths) / len(message_lengths) if message_lengths else 0
        
        return {
            'most_active_hour': most_active_hour,
            'average_message_length': round(avg_message_length, 1),
            'total_interactions': len(queries),
            'average_response_time': sum(q.processing_time_ms or 0 for q in queries) / len(queries) if queries else 0
        }
    
    def _analyze_topic_frequency(self, queries: List[AgentQuery]) -> Dict[str, int]:
        """Analyze frequency of topics discussed."""
        # Simplified topic frequency analysis
        return {
            'general_questions': len(queries),
            'technical_support': 0,
            'information_requests': 0
        }
    
    def _analyze_message(self, message: str) -> Dict[str, Any]:
        """Analyze a message for intent and topics."""
        # Simplified message analysis
        return {
            'intent': 'information_request',
            'topics': ['general'],
            'sentiment': 'neutral',
            'complexity': 'medium',
            'requires_context': len(message.split()) > 10
        }
    
    def _find_relevant_conversations(
        self, 
        agent_id: UUID, 
        topics: List[str], 
        limit: int = 3
    ) -> List[Dict[str, Any]]:
        """Find relevant past conversations based on topics."""
        # Simplified relevance matching
        return []
    
    def _analyze_conversation_flow(self, conversation_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze the flow and progression of the conversation."""
        if not conversation_history:
            return {}
        
        return {
            'message_count': len(conversation_history),
            'user_messages': len([msg for msg in conversation_history if msg.get('type') == 'user']),
            'agent_messages': len([msg for msg in conversation_history if msg.get('type') == 'agent']),
            'conversation_stage': 'ongoing',
            'complexity_trend': 'stable'
        }
    
    def _should_remember_conversation(self, conversation_history: List[Dict[str, Any]]) -> bool:
        """Determine if this conversation should be remembered long-term."""
        # Remember conversations with more than 3 exchanges or complex topics
        return len(conversation_history) > 6
    
    def _calculate_importance_score(self, conversation_history: List[Dict[str, Any]]) -> float:
        """Calculate importance score for the conversation."""
        if not conversation_history:
            return 0.0
        
        # Simple scoring based on length and complexity
        base_score = min(1.0, len(conversation_history) / 10)
        return round(base_score, 2)
    
    def _extract_continuation_context(self, conversation_history: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Extract context for conversation continuation."""
        if not conversation_history:
            return {}
        
        recent_messages = conversation_history[-5:]  # Last 5 messages
        
        return {
            'recent_topics': self._extract_key_topics(recent_messages),
            'unresolved_questions': [],
            'user_preferences': {},
            'conversation_state': 'active'
        }
