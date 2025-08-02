from sqlalchemy import Column, String, DateTime, Boolean, Text, Integer, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
import uuid

# DeepSeek Backend Configuration
class DeepSeekBackendConfig(Base):
    """Configuration for DeepSeek inference backend"""
    __tablename__ = "deepseek_backend_configs"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Link to inference backend
    inference_backend_id = Column(UUID(as_uuid=True), ForeignKey("inference_backends.id"), unique=True, nullable=False)
    
    # DeepSeek API settings
    api_key = Column(String(500), nullable=False)  # Encrypted in practice
    base_url = Column(String(500), default="https://api.deepseek.com", nullable=False)
    model_name = Column(String(255), default="deepseek-chat", nullable=False)
    
    # Model parameters
    temperature = Column(String(10), default="0.7", nullable=True)
    max_tokens = Column(Integer, nullable=True)
    top_p = Column(String(10), default="1.0", nullable=True)
    frequency_penalty = Column(String(10), default="0.0", nullable=True)
    presence_penalty = Column(String(10), default="0.0", nullable=True)
    
    # Advanced settings
    stream = Column(Boolean, default=False, nullable=False)
    stop_sequences = Column(JSON, nullable=True)  # Array of stop sequences
    
    # Rate limiting
    requests_per_minute = Column(Integer, default=60, nullable=True)
    tokens_per_minute = Column(Integer, default=30000, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    inference_backend = relationship("InferenceBackend")


# Gemini Backend Configuration
class GeminiBackendConfig(Base):
    """Configuration for Google Gemini inference backend"""
    __tablename__ = "gemini_backend_configs"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Link to inference backend
    inference_backend_id = Column(UUID(as_uuid=True), ForeignKey("inference_backends.id"), unique=True, nullable=False)
    
    # Gemini API settings
    api_key = Column(String(500), nullable=False)  # Encrypted in practice
    base_url = Column(String(500), default="https://generativelanguage.googleapis.com", nullable=False)
    model_name = Column(String(255), default="gemini-pro", nullable=False)
    
    # Model parameters
    temperature = Column(String(10), default="0.7", nullable=True)
    max_output_tokens = Column(Integer, nullable=True)
    top_p = Column(String(10), default="1.0", nullable=True)
    top_k = Column(Integer, default=1, nullable=True)
    
    # Safety settings
    harm_category_harassment = Column(String(50), default="BLOCK_MEDIUM_AND_ABOVE", nullable=True)
    harm_category_hate_speech = Column(String(50), default="BLOCK_MEDIUM_AND_ABOVE", nullable=True)
    harm_category_sexually_explicit = Column(String(50), default="BLOCK_MEDIUM_AND_ABOVE", nullable=True)
    harm_category_dangerous_content = Column(String(50), default="BLOCK_MEDIUM_AND_ABOVE", nullable=True)
    
    # Advanced settings
    candidate_count = Column(Integer, default=1, nullable=True)
    stop_sequences = Column(JSON, nullable=True)  # Array of stop sequences
    
    # Rate limiting
    requests_per_minute = Column(Integer, default=60, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    inference_backend = relationship("InferenceBackend")


# Grok Backend Configuration
class GrokBackendConfig(Base):
    """Configuration for xAI Grok inference backend"""
    __tablename__ = "grok_backend_configs"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Link to inference backend
    inference_backend_id = Column(UUID(as_uuid=True), ForeignKey("inference_backends.id"), unique=True, nullable=False)
    
    # Grok API settings
    api_key = Column(String(500), nullable=False)  # Encrypted in practice
    base_url = Column(String(500), default="https://api.x.ai", nullable=False)
    model_name = Column(String(255), default="grok-1", nullable=False)
    
    # Model parameters
    temperature = Column(String(10), default="0.7", nullable=True)
    max_tokens = Column(Integer, nullable=True)
    top_p = Column(String(10), default="1.0", nullable=True)
    
    # Advanced settings
    stream = Column(Boolean, default=False, nullable=False)
    stop_sequences = Column(JSON, nullable=True)  # Array of stop sequences
    system_prompt = Column(Text, nullable=True)  # System-level instructions
    
    # Rate limiting
    requests_per_minute = Column(Integer, default=60, nullable=True)
    tokens_per_minute = Column(Integer, default=50000, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    inference_backend = relationship("InferenceBackend")


# Anthropic Backend Configuration
class AnthropicBackendConfig(Base):
    """Configuration for Anthropic Claude inference backend"""
    __tablename__ = "anthropic_backend_configs"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Link to inference backend
    inference_backend_id = Column(UUID(as_uuid=True), ForeignKey("inference_backends.id"), unique=True, nullable=False)
    
    # Anthropic API settings
    api_key = Column(String(500), nullable=False)  # Encrypted in practice
    base_url = Column(String(500), default="https://api.anthropic.com", nullable=False)
    model_name = Column(String(255), default="claude-3-sonnet-20240229", nullable=False)
    
    # Model parameters
    temperature = Column(String(10), default="0.7", nullable=True)
    max_tokens = Column(Integer, default=1024, nullable=False)
    top_p = Column(String(10), default="1.0", nullable=True)
    top_k = Column(Integer, default=5, nullable=True)
    
    # Advanced settings
    system_prompt = Column(Text, nullable=True)  # System message
    stop_sequences = Column(JSON, nullable=True)  # Array of stop sequences
    stream = Column(Boolean, default=False, nullable=False)
    
    # Claude-specific settings
    anthropic_version = Column(String(50), default="2023-06-01", nullable=False)
    
    # Rate limiting
    requests_per_minute = Column(Integer, default=1000, nullable=True)
    tokens_per_minute = Column(Integer, default=80000, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    inference_backend = relationship("InferenceBackend")
