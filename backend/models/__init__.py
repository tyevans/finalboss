# Import all models here to ensure they are registered with SQLAlchemy
from .user import User
from .organization import Organization
from .user_organization import UserOrganization
from .agent import Agent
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
from .project_template import ProjectTemplate
from .project import Project
from .project_resource import ProjectResource
from .project_agent import ProjectAgent

__all__ = [
    "User", 
    "Organization", 
    "UserOrganization", 
    "Agent",
    "InferenceBackend",
    "DummyBackendConfig",
    "OllamaBackendConfig", 
    "OpenAIBackendConfig",
    "DeepSeekBackendConfig",
    "GeminiBackendConfig",
    "GrokBackendConfig",
    "AnthropicBackendConfig",
    "ProjectTemplate",
    "Project",
    "ProjectResource",
    "ProjectAgent"
]
