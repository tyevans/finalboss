from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, ForeignKey, JSON, Float, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid
import enum


class ChatSessionStatus(str, enum.Enum):
    """Status of a chat session"""
    ACTIVE = "active"
    ARCHIVED = "archived"
    DELETED = "deleted"


class MessageType(str, enum.Enum):
    """Type of message in chat session"""
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    ERROR = "error"


class MessageStatus(str, enum.Enum):
    """Status of a chat message"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"
    CANCELLED = "cancelled"


class AgentChatSession(Base):
    """
    Model for chat sessions with agents.
    Each session represents a conversation thread that can span multiple queries.
    """
    __tablename__ = "agent_chat_sessions"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Relationships
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    
    # Session metadata
    title = Column(String(255), nullable=True)  # User-defined or auto-generated session title
    description = Column(Text, nullable=True)  # Optional session description
    
    # Session configuration
    default_inference_backend_id = Column(UUID(as_uuid=True), ForeignKey("inference_backends.id"), nullable=True, index=True)
    default_temperature = Column(Float, nullable=True, default=0.7)
    default_max_tokens = Column(Integer, nullable=True, default=1000)
    
    # Session settings
    memory_enabled = Column(Boolean, default=True, nullable=False)  # Whether to use conversation memory
    auto_title = Column(Boolean, default=True, nullable=False)  # Auto-generate title from first message
    
    # Session status and statistics
    status = Column(Enum(ChatSessionStatus), nullable=False, default=ChatSessionStatus.ACTIVE)
    message_count = Column(Integer, default=0, nullable=False)
    total_tokens_used = Column(Integer, default=0, nullable=False)
    total_cost = Column(Float, default=0.0, nullable=False)
    
    # Session metadata and context
    session_metadata = Column(JSON, nullable=True)  # Custom metadata for the session
    conversation_context = Column(JSON, nullable=True)  # Persistent conversation context
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_message_at = Column(DateTime(timezone=True), nullable=True)
    archived_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    agent = relationship("Agent", back_populates="chat_sessions")
    user = relationship("User", back_populates="chat_sessions")
    organization = relationship("Organization")
    default_inference_backend = relationship("InferenceBackend")
    messages = relationship("AgentChatMessage", back_populates="session", cascade="all, delete-orphan", order_by="AgentChatMessage.created_at")
    
    def __repr__(self):
        return f"<AgentChatSession(id={self.id}, agent_id={self.agent_id}, user_id={self.user_id}, status='{self.status}')>"
    
    def to_dict(self):
        """Convert session to dictionary for API responses"""
        return {
            "id": str(self.id),
            "agent_id": str(self.agent_id),
            "user_id": str(self.user_id),
            "organization_id": str(self.organization_id),
            "title": self.title,
            "description": self.description,
            "default_inference_backend_id": str(self.default_inference_backend_id) if self.default_inference_backend_id else None,
            "default_temperature": self.default_temperature,
            "default_max_tokens": self.default_max_tokens,
            "memory_enabled": self.memory_enabled,
            "auto_title": self.auto_title,
            "status": self.status.value,
            "message_count": self.message_count,
            "total_tokens_used": self.total_tokens_used,
            "total_cost": self.total_cost,
            "session_metadata": self.session_metadata,
            "conversation_context": self.conversation_context,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_message_at": self.last_message_at.isoformat() if self.last_message_at else None,
            "archived_at": self.archived_at.isoformat() if self.archived_at else None,
        }
    
    def auto_generate_title(self, first_message: str, max_length: int = 50) -> str:
        """Auto-generate a title from the first message"""
        if not first_message:
            return "New Chat Session"
        
        # For now, just clean and truncate the message
        # The actual LLM-based title generation will be handled by the service
        title = first_message.strip()
        if len(title) > max_length:
            title = title[:max_length].rsplit(' ', 1)[0] + "..."
        
        return title or "New Chat Session"
    
    @property
    def duration_seconds(self):
        """Calculate the duration of the session in seconds"""
        if self.last_message_at:
            return (self.last_message_at - self.created_at).total_seconds()
        return 0
    
    @property
    def average_cost_per_message(self):
        """Calculate average cost per message"""
        if self.message_count == 0:
            return 0.0
        return self.total_cost / self.message_count


class AgentChatMessage(Base):
    """
    Model for individual messages within chat sessions.
    """
    __tablename__ = "agent_chat_messages"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Relationships
    session_id = Column(UUID(as_uuid=True), ForeignKey("agent_chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    agent_query_id = Column(UUID(as_uuid=True), ForeignKey("agent_queries.id", ondelete="SET NULL"), nullable=True, index=True)
    
    # Message data
    message_type = Column(Enum(MessageType), nullable=False)
    content = Column(Text, nullable=False)
    
    # Message configuration (for agent messages)
    inference_backend_id = Column(UUID(as_uuid=True), ForeignKey("inference_backends.id"), nullable=True, index=True)
    temperature = Column(Float, nullable=True)
    max_tokens = Column(Integer, nullable=True)
    
    # Processing information
    status = Column(Enum(MessageStatus), nullable=False, default=MessageStatus.COMPLETED)
    processing_time_ms = Column(Integer, nullable=True)
    tokens_used = Column(Integer, nullable=True)
    cost = Column(Float, nullable=True)
    
    # Message metadata
    message_metadata = Column(JSON, nullable=True)  # Tool calls, attachments, etc.
    error_message = Column(Text, nullable=True)
    error_type = Column(String(100), nullable=True)
    
    # Message ordering and threading
    sequence_number = Column(Integer, nullable=False)  # Order within the session
    parent_message_id = Column(UUID(as_uuid=True), ForeignKey("agent_chat_messages.id"), nullable=True, index=True)  # For threading
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    session = relationship("AgentChatSession", back_populates="messages")
    agent_query = relationship("AgentQuery")
    inference_backend = relationship("InferenceBackend")
    parent_message = relationship("AgentChatMessage", remote_side=[id])
    child_messages = relationship("AgentChatMessage", back_populates="parent_message")
    
    def __repr__(self):
        return f"<AgentChatMessage(id={self.id}, session_id={self.session_id}, type='{self.message_type}', status='{self.status}')>"
    
    def to_dict(self):
        """Convert message to dictionary for API responses"""
        return {
            "id": str(self.id),
            "session_id": str(self.session_id),
            "agent_query_id": str(self.agent_query_id) if self.agent_query_id else None,
            "message_type": self.message_type.value,
            "content": self.content,
            "inference_backend_id": str(self.inference_backend_id) if self.inference_backend_id else None,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "status": self.status.value,
            "processing_time_ms": self.processing_time_ms,
            "tokens_used": self.tokens_used,
            "cost": self.cost,
            "message_metadata": self.message_metadata,
            "error_message": self.error_message,
            "error_type": self.error_type,
            "sequence_number": self.sequence_number,
            "parent_message_id": str(self.parent_message_id) if self.parent_message_id else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
    
    @property
    def duration_seconds(self):
        """Calculate the duration of the message processing in seconds"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
    
    def is_from_user(self):
        """Check if message is from user"""
        return self.message_type == MessageType.USER
    
    def is_from_agent(self):
        """Check if message is from agent"""
        return self.message_type == MessageType.AGENT
    
    def is_tool_related(self):
        """Check if message is tool-related"""
        return self.message_type in [MessageType.TOOL_CALL, MessageType.TOOL_RESULT]
