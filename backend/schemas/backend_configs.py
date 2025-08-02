from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Any
from datetime import datetime
from uuid import UUID


# DeepSeek Backend Configuration Schemas
class DeepSeekBackendConfigBase(BaseModel):
    api_key: str = Field(..., max_length=500)
    base_url: str = Field("https://api.deepseek.com", max_length=500)
    model_name: str = Field("deepseek-chat", max_length=255)
    temperature: Optional[str] = Field("0.7", max_length=10)
    max_tokens: Optional[int] = Field(None, ge=1, le=100000)
    top_p: Optional[str] = Field("1.0", max_length=10)
    frequency_penalty: Optional[str] = Field("0.0", max_length=10)
    presence_penalty: Optional[str] = Field("0.0", max_length=10)
    stream: bool = False
    stop_sequences: Optional[List[str]] = None
    requests_per_minute: Optional[int] = Field(60, ge=1, le=1000)
    tokens_per_minute: Optional[int] = Field(30000, ge=1, le=1000000)


class DeepSeekBackendConfigCreate(DeepSeekBackendConfigBase):
    inference_backend_id: UUID


class DeepSeekBackendConfigUpdate(BaseModel):
    api_key: Optional[str] = Field(None, max_length=500)
    base_url: Optional[str] = Field(None, max_length=500)
    model_name: Optional[str] = Field(None, max_length=255)
    temperature: Optional[str] = Field(None, max_length=10)
    max_tokens: Optional[int] = Field(None, ge=1, le=100000)
    top_p: Optional[str] = Field(None, max_length=10)
    frequency_penalty: Optional[str] = Field(None, max_length=10)
    presence_penalty: Optional[str] = Field(None, max_length=10)
    stream: Optional[bool] = None
    stop_sequences: Optional[List[str]] = None
    requests_per_minute: Optional[int] = Field(None, ge=1, le=1000)
    tokens_per_minute: Optional[int] = Field(None, ge=1, le=1000000)


class DeepSeekBackendConfigResponse(DeepSeekBackendConfigBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    inference_backend_id: UUID
    created_at: datetime
    updated_at: datetime
    
    # Exclude sensitive data from response
    api_key: str = Field(..., exclude=True)


# Gemini Backend Configuration Schemas
class GeminiBackendConfigBase(BaseModel):
    api_key: str = Field(..., max_length=500)
    base_url: str = Field("https://generativelanguage.googleapis.com", max_length=500)
    model_name: str = Field("gemini-pro", max_length=255)
    temperature: Optional[str] = Field("0.7", max_length=10)
    max_output_tokens: Optional[int] = Field(None, ge=1, le=100000)
    top_p: Optional[str] = Field("1.0", max_length=10)
    top_k: Optional[int] = Field(1, ge=1, le=100)
    harm_category_harassment: Optional[str] = Field("BLOCK_MEDIUM_AND_ABOVE", max_length=50)
    harm_category_hate_speech: Optional[str] = Field("BLOCK_MEDIUM_AND_ABOVE", max_length=50)
    harm_category_sexually_explicit: Optional[str] = Field("BLOCK_MEDIUM_AND_ABOVE", max_length=50)
    harm_category_dangerous_content: Optional[str] = Field("BLOCK_MEDIUM_AND_ABOVE", max_length=50)
    candidate_count: Optional[int] = Field(1, ge=1, le=8)
    stop_sequences: Optional[List[str]] = None
    requests_per_minute: Optional[int] = Field(60, ge=1, le=1000)


class GeminiBackendConfigCreate(GeminiBackendConfigBase):
    inference_backend_id: UUID


class GeminiBackendConfigUpdate(BaseModel):
    api_key: Optional[str] = Field(None, max_length=500)
    base_url: Optional[str] = Field(None, max_length=500)
    model_name: Optional[str] = Field(None, max_length=255)
    temperature: Optional[str] = Field(None, max_length=10)
    max_output_tokens: Optional[int] = Field(None, ge=1, le=100000)
    top_p: Optional[str] = Field(None, max_length=10)
    top_k: Optional[int] = Field(None, ge=1, le=100)
    harm_category_harassment: Optional[str] = Field(None, max_length=50)
    harm_category_hate_speech: Optional[str] = Field(None, max_length=50)
    harm_category_sexually_explicit: Optional[str] = Field(None, max_length=50)
    harm_category_dangerous_content: Optional[str] = Field(None, max_length=50)
    candidate_count: Optional[int] = Field(None, ge=1, le=8)
    stop_sequences: Optional[List[str]] = None
    requests_per_minute: Optional[int] = Field(None, ge=1, le=1000)


class GeminiBackendConfigResponse(GeminiBackendConfigBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    inference_backend_id: UUID
    created_at: datetime
    updated_at: datetime
    
    # Exclude sensitive data from response
    api_key: str = Field(..., exclude=True)


# Grok Backend Configuration Schemas
class GrokBackendConfigBase(BaseModel):
    api_key: str = Field(..., max_length=500)
    base_url: str = Field("https://api.x.ai", max_length=500)
    model_name: str = Field("grok-1", max_length=255)
    temperature: Optional[str] = Field("0.7", max_length=10)
    max_tokens: Optional[int] = Field(None, ge=1, le=100000)
    top_p: Optional[str] = Field("1.0", max_length=10)
    stream: bool = False
    stop_sequences: Optional[List[str]] = None
    system_prompt: Optional[str] = Field(None, max_length=2000)
    requests_per_minute: Optional[int] = Field(60, ge=1, le=1000)
    tokens_per_minute: Optional[int] = Field(50000, ge=1, le=1000000)


class GrokBackendConfigCreate(GrokBackendConfigBase):
    inference_backend_id: UUID


class GrokBackendConfigUpdate(BaseModel):
    api_key: Optional[str] = Field(None, max_length=500)
    base_url: Optional[str] = Field(None, max_length=500)
    model_name: Optional[str] = Field(None, max_length=255)
    temperature: Optional[str] = Field(None, max_length=10)
    max_tokens: Optional[int] = Field(None, ge=1, le=100000)
    top_p: Optional[str] = Field(None, max_length=10)
    stream: Optional[bool] = None
    stop_sequences: Optional[List[str]] = None
    system_prompt: Optional[str] = Field(None, max_length=2000)
    requests_per_minute: Optional[int] = Field(None, ge=1, le=1000)
    tokens_per_minute: Optional[int] = Field(None, ge=1, le=1000000)


class GrokBackendConfigResponse(GrokBackendConfigBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    inference_backend_id: UUID
    created_at: datetime
    updated_at: datetime
    
    # Exclude sensitive data from response
    api_key: str = Field(..., exclude=True)


# Anthropic Backend Configuration Schemas
class AnthropicBackendConfigBase(BaseModel):
    api_key: str = Field(..., max_length=500)
    base_url: str = Field("https://api.anthropic.com", max_length=500)
    model_name: str = Field("claude-3-sonnet-20240229", max_length=255)
    temperature: Optional[str] = Field("0.7", max_length=10)
    max_tokens: int = Field(1024, ge=1, le=100000)
    top_p: Optional[str] = Field("1.0", max_length=10)
    top_k: Optional[int] = Field(5, ge=1, le=100)
    system_prompt: Optional[str] = Field(None, max_length=10000)
    stop_sequences: Optional[List[str]] = None
    stream: bool = False
    anthropic_version: str = Field("2023-06-01", max_length=50)
    requests_per_minute: Optional[int] = Field(1000, ge=1, le=10000)
    tokens_per_minute: Optional[int] = Field(80000, ge=1, le=1000000)


class AnthropicBackendConfigCreate(AnthropicBackendConfigBase):
    inference_backend_id: UUID


class AnthropicBackendConfigUpdate(BaseModel):
    api_key: Optional[str] = Field(None, max_length=500)
    base_url: Optional[str] = Field(None, max_length=500)
    model_name: Optional[str] = Field(None, max_length=255)
    temperature: Optional[str] = Field(None, max_length=10)
    max_tokens: Optional[int] = Field(None, ge=1, le=100000)
    top_p: Optional[str] = Field(None, max_length=10)
    top_k: Optional[int] = Field(None, ge=1, le=100)
    system_prompt: Optional[str] = Field(None, max_length=10000)
    stop_sequences: Optional[List[str]] = None
    stream: Optional[bool] = None
    anthropic_version: Optional[str] = Field(None, max_length=50)
    requests_per_minute: Optional[int] = Field(None, ge=1, le=10000)
    tokens_per_minute: Optional[int] = Field(None, ge=1, le=1000000)


class AnthropicBackendConfigResponse(AnthropicBackendConfigBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    inference_backend_id: UUID
    created_at: datetime
    updated_at: datetime
    
    # Exclude sensitive data from response
    api_key: str = Field(..., exclude=True)
