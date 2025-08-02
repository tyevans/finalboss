from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any, Union
from datetime import datetime
from uuid import UUID
from enum import Enum


class BackendType(str, Enum):
    DUMMY = "dummy"
    OLLAMA = "ollama"
    OPENAI = "openai"
    DEEPSEEK = "deepseek"
    GEMINI = "gemini"
    GROK = "grok"
    ANTHROPIC = "anthropic"


class BackendStatus(str, Enum):
    INACTIVE = "inactive"
    ACTIVE = "active"
    ERROR = "error"
    MAINTENANCE = "maintenance"


class InferenceBackendBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    backend_type: BackendType
    is_default: bool = False
    max_requests_per_minute: Optional[int] = Field(None, ge=1, le=10000)
    max_tokens_per_request: Optional[int] = Field(None, ge=1, le=1000000)
    timeout_seconds: int = Field(30, ge=1, le=300)
    health_check_interval_seconds: int = Field(300, ge=60, le=3600)


class InferenceBackendCreate(InferenceBackendBase):
    organization_id: UUID


class InferenceBackendUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    is_default: Optional[bool] = None
    max_requests_per_minute: Optional[int] = Field(None, ge=1, le=10000)
    max_tokens_per_request: Optional[int] = Field(None, ge=1, le=1000000)
    timeout_seconds: Optional[int] = Field(None, ge=1, le=300)
    health_check_interval_seconds: Optional[int] = Field(None, ge=60, le=3600)
    status: Optional[BackendStatus] = None


class InferenceBackendResponse(InferenceBackendBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    organization_id: UUID
    status: BackendStatus
    last_health_check: Optional[datetime] = None
    consecutive_failures: int
    total_requests: int
    successful_requests: int
    failed_requests: int
    total_tokens_used: int
    created_at: datetime
    updated_at: datetime
    last_used_at: Optional[datetime] = None
    
    @property
    def success_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return (self.successful_requests / self.total_requests) * 100
    
    @property
    def error_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return (self.failed_requests / self.total_requests) * 100


# Backend Configuration Schemas

class DummyBackendConfigBase(BaseModel):
    response_delay_ms: int = Field(1000, ge=0, le=10000)
    failure_rate: int = Field(0, ge=0, le=100)
    default_response: str = Field("This is a dummy response for testing.", max_length=1000)
    simulated_model: str = Field("dummy-model-v1", max_length=100)
    max_context_length: int = Field(4096, ge=1, le=1000000)


class DummyBackendConfigCreate(DummyBackendConfigBase):
    inference_backend_id: UUID


class DummyBackendConfigUpdate(BaseModel):
    response_delay_ms: Optional[int] = Field(None, ge=0, le=10000)
    failure_rate: Optional[int] = Field(None, ge=0, le=100)
    default_response: Optional[str] = Field(None, max_length=1000)
    simulated_model: Optional[str] = Field(None, max_length=100)
    max_context_length: Optional[int] = Field(None, ge=1, le=1000000)


class DummyBackendConfigResponse(DummyBackendConfigBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    inference_backend_id: UUID
    created_at: datetime
    updated_at: datetime


class OllamaBackendConfigBase(BaseModel):
    base_url: str = Field(..., max_length=500)
    model_name: str = Field(..., max_length=255)
    temperature: Optional[str] = Field("0.7", max_length=10)
    top_p: Optional[str] = Field("0.9", max_length=10)
    top_k: Optional[int] = Field(40, ge=1, le=100)
    repeat_penalty: Optional[str] = Field("1.1", max_length=10)
    num_ctx: Optional[int] = Field(2048, ge=1, le=100000)
    num_predict: Optional[int] = Field(-1, ge=-1, le=100000)
    connect_timeout_seconds: int = Field(10, ge=1, le=60)
    read_timeout_seconds: int = Field(120, ge=10, le=600)


class OllamaBackendConfigCreate(OllamaBackendConfigBase):
    inference_backend_id: UUID


class OllamaBackendConfigUpdate(BaseModel):
    base_url: Optional[str] = Field(None, max_length=500)
    model_name: Optional[str] = Field(None, max_length=255)
    temperature: Optional[str] = Field(None, max_length=10)
    top_p: Optional[str] = Field(None, max_length=10)
    top_k: Optional[int] = Field(None, ge=1, le=100)
    repeat_penalty: Optional[str] = Field(None, max_length=10)
    num_ctx: Optional[int] = Field(None, ge=1, le=100000)
    num_predict: Optional[int] = Field(None, ge=-1, le=100000)
    connect_timeout_seconds: Optional[int] = Field(None, ge=1, le=60)
    read_timeout_seconds: Optional[int] = Field(None, ge=10, le=600)


class OllamaBackendConfigResponse(OllamaBackendConfigBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    inference_backend_id: UUID
    created_at: datetime
    updated_at: datetime


class OpenAIBackendConfigBase(BaseModel):
    api_key: str = Field(..., max_length=500)
    organization_id: Optional[str] = Field(None, max_length=255)
    model_name: str = Field("gpt-3.5-turbo", max_length=255)
    temperature: Optional[str] = Field("0.7", max_length=10)
    max_tokens: Optional[int] = Field(None, ge=1, le=100000)
    top_p: Optional[str] = Field("1.0", max_length=10)
    frequency_penalty: Optional[str] = Field("0.0", max_length=10)
    presence_penalty: Optional[str] = Field("0.0", max_length=10)
    use_functions: bool = False
    use_tools: bool = False
    response_format: str = Field("text", max_length=50)
    requests_per_minute: Optional[int] = Field(3500, ge=1, le=10000)
    tokens_per_minute: Optional[int] = Field(90000, ge=1, le=1000000)


class OpenAIBackendConfigCreate(OpenAIBackendConfigBase):
    inference_backend_id: UUID


class OpenAIBackendConfigUpdate(BaseModel):
    api_key: Optional[str] = Field(None, max_length=500)
    organization_id: Optional[str] = Field(None, max_length=255)
    model_name: Optional[str] = Field(None, max_length=255)
    temperature: Optional[str] = Field(None, max_length=10)
    max_tokens: Optional[int] = Field(None, ge=1, le=100000)
    top_p: Optional[str] = Field(None, max_length=10)
    frequency_penalty: Optional[str] = Field(None, max_length=10)
    presence_penalty: Optional[str] = Field(None, max_length=10)
    use_functions: Optional[bool] = None
    use_tools: Optional[bool] = None
    response_format: Optional[str] = Field(None, max_length=50)
    requests_per_minute: Optional[int] = Field(None, ge=1, le=10000)
    tokens_per_minute: Optional[int] = Field(None, ge=1, le=1000000)


class OpenAIBackendConfigResponse(OpenAIBackendConfigBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    inference_backend_id: UUID
    created_at: datetime
    updated_at: datetime
    
    # Exclude sensitive data from response
    api_key: str = Field(..., exclude=True)


# Backend Health and Metrics
class BackendHealthStatus(BaseModel):
    backend_id: UUID
    status: BackendStatus
    is_healthy: bool
    last_health_check: Optional[datetime] = None
    consecutive_failures: int
    response_time_ms: Optional[int] = None
    error_message: Optional[str] = None


class BackendMetrics(BaseModel):
    backend_id: UUID
    total_requests: int
    successful_requests: int
    failed_requests: int
    success_rate: float
    error_rate: float
    total_tokens_used: int
    average_response_time_ms: Optional[int] = None
    last_used_at: Optional[datetime] = None
