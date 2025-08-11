"""Components for project-world integration."""

from typing import Optional, Dict, List, Any, Set
from datetime import datetime
from uuid import UUID, uuid4
from pydantic import Field

from ..core.component import Component


class ProjectWorldComponent(Component):
    """Component that links a project to its ECS world instance."""
    
    # Project identification
    project_id: UUID
    project_name: str
    project_type: str = "custom"
    
    # World state
    world_id: UUID = Field(default_factory=uuid4)
    world_status: str = "initialized"  # initialized, running, paused, stopped, error
    
    # Workspace integration
    workspace_id: Optional[UUID] = None
    workspace_root: Optional[str] = None
    workspace_entity_id: Optional[UUID] = None  # Entity ID of the workspace in the ECS world
    
    # Agent management
    agent_entities: Set[UUID] = Field(default_factory=set)
    max_agents: int = 10
    
    # Task system
    active_tasks: Set[UUID] = Field(default_factory=set)
    completed_tasks: Set[UUID] = Field(default_factory=set)
    
    # Performance metrics
    simulation_time: float = 0.0
    frame_count: int = 0
    last_update: datetime = Field(default_factory=datetime.utcnow)
    
    # Configuration
    auto_start: bool = False
    target_fps: float = 30.0
    
    def add_agent(self, agent_entity_id: UUID) -> bool:
        """Add an agent to the project world."""
        if len(self.agent_entities) >= self.max_agents:
            return False
        self.agent_entities.add(agent_entity_id)
        return True
    
    def remove_agent(self, agent_entity_id: UUID) -> None:
        """Remove an agent from the project world."""
        self.agent_entities.discard(agent_entity_id)
    
    def add_task(self, task_id: UUID) -> None:
        """Add a task to the project."""
        self.active_tasks.add(task_id)
    
    def complete_task(self, task_id: UUID) -> None:
        """Mark a task as completed."""
        self.active_tasks.discard(task_id)
        self.completed_tasks.add(task_id)
    
    def get_agent_count(self) -> int:
        """Get the current number of agents."""
        return len(self.agent_entities)
    
    def get_task_stats(self) -> Dict[str, int]:
        """Get task statistics."""
        return {
            "active": len(self.active_tasks),
            "completed": len(self.completed_tasks),
            "total": len(self.active_tasks) + len(self.completed_tasks)
        }


class ProjectConfigComponent(Component):
    """Component storing project-specific configuration."""
    
    # Environment configuration
    environment_variables: Dict[str, str] = Field(default_factory=dict)
    
    # Resource limits
    max_memory_mb: int = 2048
    max_cpu_cores: int = 2
    storage_quota_gb: int = 10
    
    # Network configuration
    allowed_domains: List[str] = Field(default_factory=list)
    api_endpoints: Dict[str, str] = Field(default_factory=dict)
    
    # Feature flags
    features: Dict[str, bool] = Field(default_factory=dict)
    
    # Tool configuration
    enabled_tools: Set[str] = Field(default_factory=set)
    tool_configs: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    
    # Deployment settings
    deployment_environment: str = "development"
    deployment_url: Optional[str] = None
    
    # Logging and monitoring
    log_level: str = "info"
    enable_metrics: bool = True
    enable_tracing: bool = False
    
    def set_environment_variable(self, key: str, value: str) -> None:
        """Set an environment variable."""
        self.environment_variables[key] = value
    
    def get_environment_variable(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get an environment variable."""
        return self.environment_variables.get(key, default)
    
    def enable_feature(self, feature: str) -> None:
        """Enable a feature flag."""
        self.features[feature] = True
    
    def disable_feature(self, feature: str) -> None:
        """Disable a feature flag."""
        self.features[feature] = False
    
    def is_feature_enabled(self, feature: str) -> bool:
        """Check if a feature is enabled."""
        return self.features.get(feature, False)
    
    def add_tool(self, tool_name: str, config: Optional[Dict[str, Any]] = None) -> None:
        """Add a tool to the project."""
        self.enabled_tools.add(tool_name)
        if config:
            self.tool_configs[tool_name] = config
    
    def remove_tool(self, tool_name: str) -> None:
        """Remove a tool from the project."""
        self.enabled_tools.discard(tool_name)
        self.tool_configs.pop(tool_name, None)


class ProjectMetricsComponent(Component):
    """Component for tracking project metrics and statistics."""
    
    # Request metrics
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    
    # Performance metrics
    average_response_time_ms: float = 0.0
    peak_memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0
    
    # Agent metrics
    total_agents_created: int = 0
    active_agents: int = 0
    agent_errors: int = 0
    
    # Task metrics
    tasks_created: int = 0
    tasks_completed: int = 0
    tasks_failed: int = 0
    average_task_duration_seconds: float = 0.0
    
    # File system metrics
    files_processed: int = 0
    total_file_size_mb: float = 0.0
    file_operations: int = 0
    
    # Uptime and availability
    uptime_seconds: float = 0.0
    downtime_seconds: float = 0.0
    availability_percent: float = 100.0
    
    # Cost tracking (for cloud deployments)
    compute_cost: float = 0.0
    storage_cost: float = 0.0
    network_cost: float = 0.0
    
    def record_request(self, success: bool, response_time_ms: float) -> None:
        """Record a request and update metrics."""
        self.total_requests += 1
        if success:
            self.successful_requests += 1
        else:
            self.failed_requests += 1
        
        # Update average response time
        if self.total_requests > 0:
            self.average_response_time_ms = (
                (self.average_response_time_ms * (self.total_requests - 1) + response_time_ms) 
                / self.total_requests
            )
    
    def update_resource_usage(self, memory_mb: float, cpu_percent: float) -> None:
        """Update resource usage metrics."""
        self.peak_memory_usage_mb = max(self.peak_memory_usage_mb, memory_mb)
        self.cpu_usage_percent = cpu_percent
    
    def record_task_completion(self, duration_seconds: float) -> None:
        """Record task completion and update metrics."""
        self.tasks_completed += 1
        
        # Update average task duration
        total_completed = self.tasks_completed
        if total_completed > 0:
            self.average_task_duration_seconds = (
                (self.average_task_duration_seconds * (total_completed - 1) + duration_seconds)
                / total_completed
            )
    
    def get_success_rate(self) -> float:
        """Calculate request success rate."""
        if self.total_requests == 0:
            return 0.0
        return (self.successful_requests / self.total_requests) * 100
    
    def get_task_completion_rate(self) -> float:
        """Calculate task completion rate."""
        if self.tasks_created == 0:
            return 0.0
        return (self.tasks_completed / self.tasks_created) * 100