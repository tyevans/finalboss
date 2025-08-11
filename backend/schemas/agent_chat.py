"""Pydantic schemas for agent chat sessions."""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any, List
from uuid import UUID
from datetime import datetime


class ChatSessionCreate(BaseModel):
    """Request to create a chat session."""
    title: Optional[str] = Field(None, description="Session title")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class ChatSessionResponse(BaseModel):
    """Response for a chat session."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    agent_id: UUID
    user_id: UUID
    title: str
    started_at: datetime
    ended_at: Optional[datetime]
    status: str
    metadata: Optional[Dict[str, Any]]


class ChatMessageRequest(BaseModel):
    """Request to send a chat message."""
    content: str = Field(..., description="Message content")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class ChatMessageResponse(BaseModel):
    """Response for a chat message."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    session_id: UUID
    role: str
    content: str
    metadata: Optional[Dict[str, Any]]
    created_at: datetime


class AgentStatusResponse(BaseModel):
    """Response for agent ECS status."""
    status: str
    entity_id: Optional[str]
    ai_state: Optional[str]
    pending_messages: int
    pending_tasks: int
    active_task: Optional[str]
    memory_count: int