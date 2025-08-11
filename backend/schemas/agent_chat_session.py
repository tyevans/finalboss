from pydantic import BaseModel, Field, validator
from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
from uuid import UUID
from enum import Enum


class ChatSessionStatus(str, Enum):
    """Status of a chat session"""
    ACTIVE = "active"
    ARCHIVED = "archived" 
    DELETED = "deleted"


class MessageType(str, Enum):
    """Type of message in chat session"""
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    ERROR = "error"


class MessageStatus(str, Enum):
    """Status of a chat message"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"
    CANCELLED = "cancelled"


# Chat Session Schemas
class AgentChatSessionCreate(BaseModel):
    """Request schema for creating a new chat session."""
    agent_id: UUID = Field(..., description="The agent to chat with")
    title: Optional[str] = Field(None, max_length=255, description="Optional custom title for the session")
    description: Optional[str] = Field(None, description="Optional description for the session")
    default_inference_backend_id: Optional[UUID] = Field(None, description="Default inference backend for this session")
    default_temperature: Optional[float] = Field(0.7, ge=0.0, le=2.0, description="Default temperature for messages")
    default_max_tokens: Optional[int] = Field(1000, ge=1, le=8192, description="Default max tokens for messages")
    memory_enabled: bool = Field(True, description="Whether to enable conversation memory")
    auto_title: bool = Field(True, description="Auto-generate title from first message")
    session_metadata: Optional[Dict[str, Any]] = Field(None, description="Custom metadata for the session")


class AgentChatSessionUpdate(BaseModel):
    """Request schema for updating a chat session."""
    title: Optional[str] = Field(None, max_length=255, description="Update session title")
    description: Optional[str] = Field(None, description="Update session description")
    default_inference_backend_id: Optional[UUID] = Field(None, description="Update default inference backend")
    default_temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Update default temperature")
    default_max_tokens: Optional[int] = Field(None, ge=1, le=8192, description="Update default max tokens")
    memory_enabled: Optional[bool] = Field(None, description="Update memory setting")
    status: Optional[ChatSessionStatus] = Field(None, description="Update session status")
    session_metadata: Optional[Dict[str, Any]] = Field(None, description="Update session metadata")


class AgentChatSessionResponse(BaseModel):
    """Response schema for chat sessions."""
    id: UUID = Field(..., description="Unique session identifier")
    agent_id: UUID = Field(..., description="The agent for this session")
    user_id: UUID = Field(..., description="The user who owns this session")
    organization_id: UUID = Field(..., description="The organization this session belongs to")
    title: Optional[str] = Field(None, description="Session title")
    description: Optional[str] = Field(None, description="Session description")
    default_inference_backend_id: Optional[UUID] = Field(None, description="Default inference backend")
    default_temperature: Optional[float] = Field(None, description="Default temperature")
    default_max_tokens: Optional[int] = Field(None, description="Default max tokens")
    memory_enabled: bool = Field(..., description="Whether memory is enabled")
    auto_title: bool = Field(..., description="Whether auto-title is enabled")
    status: ChatSessionStatus = Field(..., description="Session status")
    message_count: int = Field(..., description="Number of messages in session")
    total_tokens_used: int = Field(..., description="Total tokens used in session")
    total_cost: float = Field(..., description="Total cost of session")
    session_metadata: Optional[Dict[str, Any]] = Field(None, description="Session metadata")
    conversation_context: Optional[Dict[str, Any]] = Field(None, description="Conversation context")
    created_at: datetime = Field(..., description="When the session was created")
    updated_at: datetime = Field(..., description="When the session was last updated")
    last_message_at: Optional[datetime] = Field(None, description="When the last message was sent")
    archived_at: Optional[datetime] = Field(None, description="When the session was archived")

    class Config:
        from_attributes = True


class AgentChatSessionList(BaseModel):
    """Response schema for listing chat sessions."""
    id: UUID
    agent_id: UUID
    title: Optional[str]
    description: Optional[str]
    status: ChatSessionStatus
    message_count: int
    total_tokens_used: int
    total_cost: float
    created_at: datetime
    updated_at: datetime
    last_message_at: Optional[datetime]
    
    # Agent info for display
    agent_name: Optional[str] = None
    agent_type: Optional[str] = None

    class Config:
        from_attributes = True


# Chat Message Schemas
class AgentChatMessageCreate(BaseModel):
    """Request schema for creating a new chat message."""
    session_id: UUID = Field(..., description="The session to add the message to")
    content: str = Field(..., min_length=1, max_length=10000, description="The message content")
    message_type: MessageType = Field(MessageType.USER, description="Type of message")
    inference_backend_id: Optional[UUID] = Field(None, description="Override session's default inference backend")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Override session's default temperature")
    max_tokens: Optional[int] = Field(None, ge=1, le=8192, description="Override session's default max tokens")
    parent_message_id: Optional[UUID] = Field(None, description="Parent message for threading")
    message_metadata: Optional[Dict[str, Any]] = Field(None, description="Message metadata")


class AgentChatMessageResponse(BaseModel):
    """Response schema for chat messages."""
    id: UUID = Field(..., description="Unique message identifier")
    session_id: UUID = Field(..., description="Session this message belongs to")
    agent_query_id: Optional[UUID] = Field(None, description="Associated agent query if applicable")
    message_type: MessageType = Field(..., description="Type of message")
    content: str = Field(..., description="Message content")
    inference_backend_id: Optional[UUID] = Field(None, description="Inference backend used")
    temperature: Optional[float] = Field(None, description="Temperature used")
    max_tokens: Optional[int] = Field(None, description="Max tokens used")
    status: MessageStatus = Field(..., description="Message status")
    processing_time_ms: Optional[int] = Field(None, description="Processing time in milliseconds")
    tokens_used: Optional[int] = Field(None, description="Tokens used for this message")
    cost: Optional[float] = Field(None, description="Cost of this message")
    message_metadata: Optional[Dict[str, Any]] = Field(None, description="Message metadata")
    error_message: Optional[str] = Field(None, description="Error message if any")
    error_type: Optional[str] = Field(None, description="Error type if any")
    sequence_number: int = Field(..., description="Order within the session")
    parent_message_id: Optional[UUID] = Field(None, description="Parent message for threading")
    created_at: datetime = Field(..., description="When the message was created")
    started_at: Optional[datetime] = Field(None, description="When processing started")
    completed_at: Optional[datetime] = Field(None, description="When processing completed")

    class Config:
        from_attributes = True


class AgentChatMessageList(BaseModel):
    """Response schema for listing chat messages."""
    id: UUID
    message_type: MessageType
    content: str
    status: MessageStatus
    sequence_number: int
    tokens_used: Optional[int]
    cost: Optional[float]
    created_at: datetime
    processing_time_ms: Optional[int]

    class Config:
        from_attributes = True


# Query and Chat Integration
class ChatMessageQuery(BaseModel):
    """Request schema for sending a message in a chat session (combines message + query)."""
    session_id: UUID = Field(..., description="The session to send the message in")
    message: str = Field(..., min_length=1, max_length=10000, description="The message to send")
    inference_backend_id: Optional[UUID] = Field(None, description="Override session's default inference backend")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Override session's default temperature")
    max_tokens: Optional[int] = Field(None, ge=1, le=8192, description="Override session's default max tokens")
    stream: Optional[bool] = Field(False, description="Whether to stream the response")
    include_memory: Optional[bool] = Field(None, description="Override session's memory setting for this message")


class ChatMessageQueryResponse(BaseModel):
    """Response schema for chat message queries."""
    user_message: AgentChatMessageResponse = Field(..., description="The user's message")
    agent_message: AgentChatMessageResponse = Field(..., description="The agent's response message")
    session: AgentChatSessionResponse = Field(..., description="Updated session information")


# Statistics and Analytics
class ChatSessionStats(BaseModel):
    """Statistics for a chat session."""
    session_id: UUID
    message_count: int
    user_message_count: int
    agent_message_count: int
    total_tokens_used: int
    total_cost: float
    average_response_time_ms: Optional[float]
    session_duration_seconds: float
    first_message_at: Optional[datetime]
    last_message_at: Optional[datetime]


class UserChatStats(BaseModel):
    """Chat statistics for a user."""
    user_id: UUID
    total_sessions: int
    active_sessions: int
    archived_sessions: int
    total_messages: int
    total_tokens_used: int
    total_cost: float
    average_session_duration_seconds: float
    most_used_agent_id: Optional[UUID]
    most_used_agent_name: Optional[str]


# Pagination and Filtering
class ChatSessionFilter(BaseModel):
    """Filter options for listing chat sessions."""
    agent_id: Optional[UUID] = Field(None, description="Filter by agent")
    status: Optional[ChatSessionStatus] = Field(None, description="Filter by status")
    created_after: Optional[datetime] = Field(None, description="Filter by creation date")
    created_before: Optional[datetime] = Field(None, description="Filter by creation date")
    search: Optional[str] = Field(None, description="Search in title or description")


class ChatMessageFilter(BaseModel):
    """Filter options for listing chat messages."""
    message_type: Optional[MessageType] = Field(None, description="Filter by message type")
    status: Optional[MessageStatus] = Field(None, description="Filter by status")
    created_after: Optional[datetime] = Field(None, description="Filter by creation date")
    created_before: Optional[datetime] = Field(None, description="Filter by creation date")
    search: Optional[str] = Field(None, description="Search in message content")


class PaginatedChatSessions(BaseModel):
    """Paginated response for chat sessions."""
    sessions: List[AgentChatSessionList]
    total: int
    page: int
    per_page: int
    total_pages: int


class PaginatedChatMessages(BaseModel):
    """Paginated response for chat messages."""
    messages: List[AgentChatMessageList]
    total: int
    page: int
    per_page: int
    total_pages: int


# WebSocket Streaming Schemas
class WebSocketEventType(str, Enum):
    """Types of WebSocket events for streaming chat."""
    MESSAGE_START = "message_start"
    MESSAGE_CHUNK = "message_chunk"
    MESSAGE_COMPLETE = "message_complete"
    MESSAGE_ERROR = "message_error"
    SESSION_UPDATE = "session_update"
    TYPING_START = "typing_start"
    TYPING_STOP = "typing_stop"
    CONNECTION_STATUS = "connection_status"
    HEARTBEAT = "heartbeat"
    TOOL_EXECUTION = "tool_execution"


class WebSocketChatMessage(BaseModel):
    """WebSocket message for streaming chat."""
    session_id: UUID = Field(..., description="Chat session ID")
    message: str = Field(..., description="Message content")
    inference_backend_id: Optional[UUID] = Field(None, description="Override inference backend")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Override temperature")
    max_tokens: Optional[int] = Field(None, ge=1, le=8192, description="Override max tokens")
    include_memory: Optional[bool] = Field(True, description="Include conversation memory")
    stream: bool = Field(True, description="Enable streaming response")


class WebSocketEvent(BaseModel):
    """Base WebSocket event structure."""
    event_type: WebSocketEventType = Field(..., description="Type of event")
    session_id: Optional[UUID] = Field(None, description="Associated session ID")
    message_id: Optional[UUID] = Field(None, description="Associated message ID")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data: Optional[Dict[str, Any]] = Field(None, description="Event-specific data")


class WebSocketMessageChunk(BaseModel):
    """WebSocket event for streaming message chunks."""
    event_type: WebSocketEventType = Field(WebSocketEventType.MESSAGE_CHUNK)
    session_id: UUID
    message_id: UUID
    chunk: str = Field(..., description="Content chunk")
    sequence: int = Field(..., description="Chunk sequence number")
    is_final: bool = Field(False, description="Whether this is the final chunk")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WebSocketMessageComplete(BaseModel):
    """WebSocket event for completed streaming message."""
    event_type: WebSocketEventType = Field(WebSocketEventType.MESSAGE_COMPLETE)
    session_id: UUID
    message_id: UUID
    full_content: str = Field(..., description="Complete message content")
    tokens_used: Optional[int] = Field(None, description="Total tokens used")
    cost: Optional[float] = Field(None, description="Cost of the message")
    processing_time_ms: Optional[int] = Field(None, description="Processing time in milliseconds")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WebSocketError(BaseModel):
    """WebSocket event for errors."""
    event_type: WebSocketEventType = Field(WebSocketEventType.MESSAGE_ERROR)
    session_id: Optional[UUID] = Field(None)
    message_id: Optional[UUID] = Field(None)
    error_type: str = Field(..., description="Type of error")
    error_message: str = Field(..., description="Error description")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class WebSocketToolExecution(BaseModel):
    """WebSocket event for tool executions."""
    event_type: WebSocketEventType = Field(WebSocketEventType.TOOL_EXECUTION)
    session_id: UUID
    message_id: UUID
    execution_id: str = Field(..., description="Unique tool execution ID")
    tool_name: str = Field(..., description="Name of the tool being executed")
    parameters: Dict[str, Any] = Field(..., description="Tool parameters")
    status: str = Field(..., description="Execution status: pending, executing, completed, failed")
    result: Optional[Any] = Field(None, description="Tool execution result")
    error: Optional[str] = Field(None, description="Error message if failed")
    execution_time: Optional[float] = Field(None, description="Execution time in seconds")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
