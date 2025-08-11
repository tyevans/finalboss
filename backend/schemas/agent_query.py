from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID


class AgentQueryRequest(BaseModel):
    """Request schema for querying an agent with a specific message."""
    message: str = Field(..., min_length=1, max_length=10000, description="The message/query to send to the agent")
    inference_backend_id: Optional[UUID] = Field(None, description="Override the agent's default inference backend")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context for the query")
    max_tokens: Optional[int] = Field(None, ge=1, le=8192, description="Maximum tokens for the response")
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Temperature for the inference")
    stream: Optional[bool] = Field(False, description="Whether to stream the response")


class AgentQueryResponse(BaseModel):
    """Response schema for agent queries."""
    query_id: UUID = Field(..., description="Unique identifier for this query")
    agent_id: UUID = Field(..., description="The agent that processed the query")
    inference_backend_id: UUID = Field(..., description="The inference backend used")
    message: str = Field(..., description="The original query message")
    response: str = Field(..., description="The agent's response")
    context: Optional[Dict[str, Any]] = Field(None, description="Query context used")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata about the query")
    processing_time_ms: int = Field(..., description="Time taken to process the query in milliseconds")
    tokens_used: Optional[int] = Field(None, description="Number of tokens used in the inference")
    cost: Optional[float] = Field(None, description="Cost of the query if available")
    created_at: datetime = Field(..., description="When the query was created")
    completed_at: datetime = Field(..., description="When the query was completed")


class AgentQueryHistory(BaseModel):
    """Schema for agent query history."""
    query_id: UUID
    message: str
    response: str
    inference_backend_id: UUID
    inference_backend_name: str
    processing_time_ms: int
    tokens_used: Optional[int] = None
    cost: Optional[float] = None
    created_at: datetime
    status: str = Field(description="Query status: success, error, timeout")


class AgentQueryStats(BaseModel):
    """Statistics for agent queries."""
    agent_id: UUID
    total_queries: int = 0
    successful_queries: int = 0
    failed_queries: int = 0
    average_processing_time_ms: float = 0.0
    total_tokens_used: int = 0
    total_cost: float = 0.0
    queries_by_backend: Dict[str, int] = Field(default_factory=dict)
    last_query_at: Optional[datetime] = None


# Aliases for ECS compatibility
class QueryRequest(BaseModel):
    """Request schema for ECS agent queries."""
    query: str = Field(..., min_length=1, max_length=10000, description="The query to send to the agent")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context for the query")
    enable_tasks: bool = Field(False, description="Enable task delegation for this query")


class QueryResponse(BaseModel):
    """Response schema for ECS agent queries."""
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID = Field(..., description="Query ID")
    query: str = Field(..., description="The original query")
    response: str = Field(..., description="The agent's response")
    metadata: Optional[Dict[str, Any]] = Field(None, description="Response metadata")
    created_at: datetime = Field(..., description="When the query was created")
