# Import all models here to ensure they are registered with SQLAlchemy
from .user import User
from .organization import Organization
from .user_organization import UserOrganization
from .agent import Agent
from .agent_query import AgentQuery
from .agent_task import AgentTask, TaskEvent, TaskTemplate
from .agent_chat_session import AgentChatSession, AgentChatMessage

from .inference_backend import (
    InferenceBackend, 
    DummyBackendConfig, 
    OllamaBackendConfig, 
    OpenAIBackendConfig
)
from .backend_configs import (
    DeepSeekBackendConfig,
    GeminiBackendConfig,
    GrokBackendConfig,
    AnthropicBackendConfig
)
from .project import Project
from .project_resource import ProjectResource
from .project_agent import ProjectAgent

# Tool-related models
from .tool import Tool, BuiltInTool
from .mcp_server import MCPServerConfig, MCPTool
from .agent_tool import AgentTool
from .project_tool import ProjectTool, ProjectAgentTool

# Workspace models
from .workspace import Workspace, WorkspaceFile, WorkspaceAccess

__all__ = [
    "User", 
    "Organization", 
    "UserOrganization", 
    "Agent",
    "AgentQuery",
    "AgentChatSession",
    "AgentChatMessage",
    "InferenceBackend",
    "DummyBackendConfig",
    "OllamaBackendConfig", 
    "OpenAIBackendConfig",
    "DeepSeekBackendConfig",
    "GeminiBackendConfig",
    "GrokBackendConfig",
    "AnthropicBackendConfig",
    "Project",
    "ProjectResource",
    "ProjectAgent",
    # Tool models
    "Tool",
    "BuiltInTool",
    "MCPServerConfig",
    "MCPTool",
    "AgentTool",
    "ProjectTool",
    "ProjectAgentTool",
    "AgentTask",
    "TaskEvent",
    "TaskTemplate",
    # Workspace models
    "Workspace",
    "WorkspaceFile",
    "WorkspaceAccess"
]
