from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any
from datetime import datetime
from uuid import UUID
from enum import Enum


class AgentStatus(str, Enum):
    INACTIVE = "inactive"
    STARTING = "starting"
    ACTIVE = "active"
    BUSY = "busy"
    PAUSED = "paused"
    ERROR = "error"
    STOPPING = "stopping"
    STOPPED = "stopped"


class AgentType(str, Enum):
    CONVERSATIONAL = "conversational"
    TASK_EXECUTOR = "task_executor"
    MONITOR = "monitor"
    ORCHESTRATOR = "orchestrator"
    ANALYTICS = "analytics"
    INTEGRATION = "integration"
    CUSTOM = "custom"


class AgentBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100, pattern="^[a-z0-9-]+$")
    description: Optional[str] = None
    agent_type: AgentType = AgentType.CONVERSATIONAL
    version: str = Field("1.0.0", max_length=50)
    config: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, str]] = None
    inference_backend_id: Optional[UUID] = None
    max_memory_mb: Optional[int] = Field(1024, ge=128, le=32768)
    max_cpu_cores: Optional[int] = Field(1, ge=1, le=32)
    max_concurrent_tasks: Optional[int] = Field(10, ge=1, le=1000)
    health_check_url: Optional[str] = Field(None, max_length=500)
    deployment_environment: str = Field("development", max_length=100)
    auto_restart: bool = True


class AgentCreate(AgentBase):
    organization_id: UUID


class AgentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    agent_type: Optional[AgentType] = None
    version: Optional[str] = Field(None, max_length=50)
    config: Optional[Dict[str, Any]] = None
    environment_variables: Optional[Dict[str, str]] = None
    inference_backend_id: Optional[UUID] = None
    max_memory_mb: Optional[int] = Field(None, ge=128, le=32768)
    max_cpu_cores: Optional[int] = Field(None, ge=1, le=32)
    max_concurrent_tasks: Optional[int] = Field(None, ge=1, le=1000)
    health_check_url: Optional[str] = Field(None, max_length=500)
    deployment_environment: Optional[str] = Field(None, max_length=100)
    auto_restart: Optional[bool] = None
    status: Optional[AgentStatus] = None


class AgentResponse(AgentBase):
    model_config = ConfigDict(from_attributes=True)
    
    id: UUID
    organization_id: UUID
    status: AgentStatus
    deployment_url: Optional[str] = None
    last_health_check: Optional[datetime] = None
    total_requests: int
    successful_requests: int
    failed_requests: int
    average_response_time_ms: Optional[int] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    last_deployed_at: Optional[datetime] = None
    last_activity_at: Optional[datetime] = None
    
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


class AgentHealthStatus(BaseModel):
    agent_id: UUID
    status: AgentStatus
    is_healthy: bool
    last_health_check: Optional[datetime] = None
    response_time_ms: Optional[int] = None
    error_message: Optional[str] = None


class AgentMetrics(BaseModel):
    agent_id: UUID
    total_requests: int
    successful_requests: int
    failed_requests: int
    success_rate: float
    error_rate: float
    average_response_time_ms: Optional[int] = None
    uptime_percentage: Optional[float] = None
    last_activity_at: Optional[datetime] = None


class AgentDeployment(BaseModel):
    agent_id: UUID
    deployment_url: str = Field(..., max_length=500)
    deployment_environment: str = Field(..., max_length=100)
    health_check_url: Optional[str] = Field(None, max_length=500)


class AgentStatusUpdate(BaseModel):
    status: AgentStatus
    deployment_url: Optional[str] = Field(None, max_length=500)
    health_check_url: Optional[str] = Field(None, max_length=500)
