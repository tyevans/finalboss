from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, JSON, Enum, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid
import enum


class BackendType(str, enum.Enum):
    """Types of inference backends supported"""
    DUMMY = "dummy"           # Testing/development backend
    OLLAMA = "ollama"         # Local Ollama backend
    OPENAI = "openai"         # OpenAI API
    DEEPSEEK = "deepseek"     # DeepSeek API
    GEMINI = "gemini"         # Google Gemini API
    GROK = "grok"             # xAI Grok API
    ANTHROPIC = "anthropic"   # Anthropic Claude API


class BackendStatus(str, enum.Enum):
    """Status of inference backends"""
    INACTIVE = "inactive"     # Backend is configured but not active
    ACTIVE = "active"         # Backend is active and available
    ERROR = "error"           # Backend has configuration or connection errors
    MAINTENANCE = "maintenance"  # Backend is under maintenance


class InferenceBackend(Base):
    """
    Base model for inference backends.
    Each backend type has its own configuration table linked via foreign key.
    """
    __tablename__ = "inference_backends"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Organization relationship
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    
    # Backend identification
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    backend_type = Column(Enum(BackendType), nullable=False, index=True)
    
    # Backend status and health
    status = Column(Enum(BackendStatus), nullable=False, default=BackendStatus.INACTIVE)
    is_default = Column(Boolean, default=False, nullable=False)  # Default backend for the organization
    
    # Performance and limits
    max_requests_per_minute = Column(Integer, nullable=True)
    max_tokens_per_request = Column(Integer, nullable=True)
    timeout_seconds = Column(Integer, default=30, nullable=False)
    
    # Health monitoring
    last_health_check = Column(DateTime(timezone=True), nullable=True)
    health_check_interval_seconds = Column(Integer, default=300, nullable=False)  # 5 minutes
    consecutive_failures = Column(Integer, default=0, nullable=False)
    
    # Usage statistics
    total_requests = Column(Integer, default=0, nullable=False)
    successful_requests = Column(Integer, default=0, nullable=False)
    failed_requests = Column(Integer, default=0, nullable=False)
    total_tokens_used = Column(Integer, default=0, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_used_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    organization = relationship("Organization", back_populates="inference_backends")
    agents = relationship("Agent", back_populates="inference_backend")
    queries = relationship("AgentQuery", back_populates="inference_backend")
    
    def __repr__(self):
        return f"<InferenceBackend(id={self.id}, name='{self.name}', type='{self.backend_type}', status='{self.status}')>"
    
    def to_dict(self):
        """Convert inference backend to dictionary for API responses"""
        return {
            "id": str(self.id),
            "organization_id": str(self.organization_id),
            "name": self.name,
            "description": self.description,
            "backend_type": self.backend_type.value,
            "status": self.status.value,
            "is_default": self.is_default,
            "max_requests_per_minute": self.max_requests_per_minute,
            "max_tokens_per_request": self.max_tokens_per_request,
            "timeout_seconds": self.timeout_seconds,
            "last_health_check": self.last_health_check.isoformat() if self.last_health_check else None,
            "health_check_interval_seconds": self.health_check_interval_seconds,
            "consecutive_failures": self.consecutive_failures,
            "total_requests": self.total_requests,
            "successful_requests": self.successful_requests,
            "failed_requests": self.failed_requests,
            "total_tokens_used": self.total_tokens_used,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
        }
    
    @property
    def success_rate(self):
        """Calculate the success rate of the backend"""
        if self.total_requests == 0:
            return 0.0
        return (self.successful_requests / self.total_requests) * 100
    
    @property
    def error_rate(self):
        """Calculate the error rate of the backend"""
        if self.total_requests == 0:
            return 0.0
        return (self.failed_requests / self.total_requests) * 100
    
    def is_healthy(self):
        """Check if the backend is considered healthy"""
        if self.status == BackendStatus.ERROR:
            return False
        # Consider unhealthy if more than 3 consecutive failures
        return self.consecutive_failures < 3


# Dummy Backend Configuration
class DummyBackendConfig(Base):
    """Configuration for dummy/testing inference backend"""
    __tablename__ = "dummy_backend_configs"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Link to inference backend
    inference_backend_id = Column(UUID(as_uuid=True), ForeignKey("inference_backends.id"), unique=True, nullable=False)
    
    # Dummy-specific settings
    response_delay_ms = Column(Integer, default=1000, nullable=False)  # Simulate API delay
    failure_rate = Column(Integer, default=0, nullable=False)  # Percentage of requests that should fail
    default_response = Column(Text, default="This is a dummy response for testing.", nullable=False)
    
    # Model simulation
    simulated_model = Column(String(100), default="dummy-model-v1", nullable=False)
    max_context_length = Column(Integer, default=4096, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    inference_backend = relationship("InferenceBackend")


# Ollama Backend Configuration
class OllamaBackendConfig(Base):
    """Configuration for Ollama inference backend"""
    __tablename__ = "ollama_backend_configs"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Link to inference backend
    inference_backend_id = Column(UUID(as_uuid=True), ForeignKey("inference_backends.id"), unique=True, nullable=False)
    
    # Ollama connection settings
    base_url = Column(String(500), nullable=False)  # e.g., http://localhost:11434
    model_name = Column(String(255), nullable=False)  # e.g., llama2, codellama, etc.
    
    # Model parameters
    temperature = Column(String(10), default="0.7", nullable=True)
    top_p = Column(String(10), default="0.9", nullable=True)
    top_k = Column(Integer, default=40, nullable=True)
    repeat_penalty = Column(String(10), default="1.1", nullable=True)
    
    # Advanced settings
    num_ctx = Column(Integer, default=2048, nullable=True)  # Context window size
    num_predict = Column(Integer, default=-1, nullable=True)  # Max tokens to predict
    
    # Connection settings
    connect_timeout_seconds = Column(Integer, default=10, nullable=False)
    read_timeout_seconds = Column(Integer, default=120, nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    inference_backend = relationship("InferenceBackend")


# OpenAI Backend Configuration
class OpenAIBackendConfig(Base):
    """Configuration for OpenAI inference backend"""
    __tablename__ = "openai_backend_configs"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Link to inference backend
    inference_backend_id = Column(UUID(as_uuid=True), ForeignKey("inference_backends.id"), unique=True, nullable=False)
    
    # OpenAI API settings
    api_key = Column(String(500), nullable=False)  # Encrypted in practice
    organization_id = Column(String(255), nullable=True)  # OpenAI org ID
    model_name = Column(String(255), default="gpt-3.5-turbo", nullable=False)
    
    # Model parameters
    temperature = Column(String(10), default="0.7", nullable=True)
    max_tokens = Column(Integer, nullable=True)
    top_p = Column(String(10), default="1.0", nullable=True)
    frequency_penalty = Column(String(10), default="0.0", nullable=True)
    presence_penalty = Column(String(10), default="0.0", nullable=True)
    
    # Advanced settings
    use_functions = Column(Boolean, default=False, nullable=False)
    use_tools = Column(Boolean, default=False, nullable=False)
    response_format = Column(String(50), default="text", nullable=False)  # text, json_object
    
    # Rate limiting
    requests_per_minute = Column(Integer, default=3500, nullable=True)
    tokens_per_minute = Column(Integer, default=90000, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    inference_backend = relationship("InferenceBackend")
