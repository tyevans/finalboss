from sqlalchemy import Column, String, DateTime, Text, Integer, ForeignKey, JSON, Float, Enum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid
import enum


class QueryStatus(str, enum.Enum):
    """Status of an agent query"""
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCESS = "success"
    ERROR = "error"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"


class AgentQuery(Base):
    """
    Model for storing agent queries and their responses.
    """
    __tablename__ = "agent_queries"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Relationships
    agent_id = Column(UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True)
    inference_backend_id = Column(UUID(as_uuid=True), ForeignKey("inference_backends.id"), nullable=False, index=True)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    
    # Query data
    message = Column(Text, nullable=False)
    response = Column(Text, nullable=True)
    context = Column(JSON, nullable=True)
    
    # Query configuration
    max_tokens = Column(Integer, nullable=True)
    temperature = Column(Float, nullable=True)
    stream = Column(String(10), nullable=True, default="false")
    
    # Processing information
    status = Column(Enum(QueryStatus), nullable=False, default=QueryStatus.PENDING)
    processing_time_ms = Column(Integer, nullable=True)
    tokens_used = Column(Integer, nullable=True)
    cost = Column(Float, nullable=True)
    
    # Metadata and error information
    query_metadata = Column(JSON, nullable=True)
    error_message = Column(Text, nullable=True)
    error_type = Column(String(100), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    agent = relationship("Agent", back_populates="queries")
    inference_backend = relationship("InferenceBackend", back_populates="queries")
    organization = relationship("Organization")
    
    def __repr__(self):
        return f"<AgentQuery(id={self.id}, agent_id={self.agent_id}, status='{self.status}')>"
    
    def to_dict(self):
        """Convert query to dictionary for API responses"""
        return {
            "query_id": str(self.id),
            "agent_id": str(self.agent_id),
            "inference_backend_id": str(self.inference_backend_id),
            "organization_id": str(self.organization_id),
            "message": self.message,
            "response": self.response,
            "context": self.context,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature,
            "stream": self.stream,
            "status": self.status.value,
            "processing_time_ms": self.processing_time_ms,
            "tokens_used": self.tokens_used,
            "cost": self.cost,
            "query_metadata": self.query_metadata,
            "error_message": self.error_message,
            "error_type": self.error_type,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }
    
    @property
    def duration_seconds(self):
        """Calculate the duration of the query in seconds"""
        if self.started_at and self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
