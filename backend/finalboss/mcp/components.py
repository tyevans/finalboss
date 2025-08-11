"""MCP (Model Context Protocol) components for dynamic tool discovery and access."""

import asyncio
import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional
from abc import ABC, abstractmethod
from pydantic import Field

from ..core.component import Component


def load_mcp_config(config_path: Optional[str] = None) -> List["MCPServerConfig"]:
    """Load MCP server configurations from a JSON file.
    
    Args:
        config_path: Path to the MCP configuration file. If None, looks for:
                    - ./mcp.json
                    - ~/.config/Code/User/mcp.json (VS Code default)
                    - ~/.mcp.json
    
    Returns:
        List of MCPServerConfig objects
    
    Raises:
        FileNotFoundError: If no configuration file is found
        ValueError: If the configuration format is invalid
    """
    # Define default search paths
    default_paths = [
        Path.cwd() / "mcp.json",
        Path.home() / ".config" / "Code" / "User" / "mcp.json",
        Path.home() / ".mcp.json"
    ]
    
    # Use provided path or search defaults  
    if config_path:
        config_file = Path(config_path)
        if not config_file.exists():
            raise FileNotFoundError(f"MCP config file not found: {config_path}")
    else:
        config_file = None
        for path in default_paths:
            if path.exists():
                config_file = path
                break
        
        if not config_file:
            raise FileNotFoundError(f"No MCP config file found in: {[str(p) for p in default_paths]}")
    
    # Load and parse the configuration
    try:
        with open(config_file, 'r') as f:
            config_data = json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON in MCP config file {config_file}: {e}")
    
    # Validate structure
    if not isinstance(config_data, dict) or "servers" not in config_data:
        raise ValueError(f"MCP config must have a 'servers' object at root level")
    
    servers = config_data["servers"]
    if not isinstance(servers, dict):
        raise ValueError(f"MCP 'servers' must be an object/dictionary")
    
    # Convert to MCPServerConfig objects
    configs = []
    for server_name, server_config in servers.items():
        if not isinstance(server_config, dict):
            raise ValueError(f"Server config for '{server_name}' must be an object")
        
        # Extract command and args
        command = server_config.get("command")
        args = server_config.get("args", [])
        env = server_config.get("env")
        
        # Check if this is a URL-based config (SSE/WebSocket)
        if "url" in server_config:
            transport_type = server_config.get("transport", "sse")
            connection_params = {
                "url": server_config["url"],
                "headers": server_config.get("headers", {})
            }
        elif command:
            # Default to stdio transport for command-based configs
            transport_type = server_config.get("transport", "stdio")
            
            # Build connection parameters
            connection_params = {
                "command": [command] if isinstance(command, str) else command,
                "args": args if isinstance(args, list) else [args] if args else [],
            }
            
            if env:
                connection_params["env"] = env
        else:
            raise ValueError(f"Server '{server_name}' must specify either a 'command' or 'url'")
        
        # Create config object
        config = MCPServerConfig(
            name=server_name,
            transport_type=transport_type,
            connection_params=connection_params,
            supports_tools=server_config.get("supports_tools", True),
            supports_resources=server_config.get("supports_resources", True),
            supports_prompts=server_config.get("supports_prompts", True),
            timeout=server_config.get("timeout", 30.0),
            retry_attempts=server_config.get("retry_attempts", 3),
            retry_delay=server_config.get("retry_delay", 1.0)
        )
        
        configs.append(config)
    
    return configs


class MCPServerConfig(Component):
    """Configuration for an MCP server connection."""
    
    name: str
    transport_type: str  # "stdio", "sse", "websocket"
    connection_params: Dict[str, Any]
    
    # Server capabilities
    supports_tools: bool = True
    supports_resources: bool = True
    supports_prompts: bool = True
    
    # Connection settings
    timeout: float = 30.0
    retry_attempts: int = 3
    retry_delay: float = 1.0


class ToolSchema(Component):
    """Schema definition for a discovered tool."""
    
    name: str
    description: str
    server_name: str
    
    # Parameter schema (JSON Schema)
    parameters: Dict[str, Any]
    
    # Return type information
    return_type: Optional[str] = None
    return_schema: Optional[Dict[str, Any]] = None
    
    # Tool metadata
    tags: List[str] = Field(default_factory=list)
    category: str = "general"
    
    # Usage constraints
    max_retries: int = 2
    timeout: float = 10.0


class ToolResult(Component):
    """Result from executing an MCP tool."""
    
    success: bool
    result: Any
    error: Optional[str] = None
    execution_time: float = 0.0
    tool_name: str = ""
    server_name: str = ""


class MCPConnection(ABC):
    """Abstract base class for MCP connections."""
    
    def __init__(self, server_name: str, config: MCPServerConfig):
        self.server_name = server_name
        self.config = config
        self.is_connected = False
    
    @abstractmethod
    async def connect(self) -> None:
        """Connect to the MCP server."""
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from the MCP server."""
        pass
    
    @abstractmethod
    async def list_tools(self) -> Dict[str, Any]:
        """List available tools from the server."""
        pass
    
    @abstractmethod
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> ToolResult:
        """Execute a tool with the given parameters."""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the connection is healthy."""
        pass


class MCPClientComponent(Component):
    """Component that enables MCP client functionality for entities."""
    
    # Server connection information  
    server_configs: List[MCPServerConfig] = Field(default_factory=list)
    
    # Active connections
    active_connections: Dict[str, MCPConnection] = Field(default_factory=dict)
    
    # Discovered tools cache
    discovered_tools: Dict[str, ToolSchema] = Field(default_factory=dict)
    
    # Tool usage statistics
    tool_usage_stats: Dict[str, int] = Field(default_factory=dict)
    
    # Connection health
    connection_status: Dict[str, bool] = Field(default_factory=dict)
    
    # Discovery settings
    auto_discovery: bool = True
    discovery_interval: float = 30.0  # seconds
    max_connections: int = 5
    
    # Tool access control
    allowed_tool_categories: List[str] = Field(default_factory=list)  # If empty, all categories allowed
    allowed_tool_names: List[str] = Field(default_factory=list)      # If empty, all tools allowed
    blocked_tool_categories: List[str] = Field(default_factory=list) # Categories to explicitly block
    blocked_tool_names: List[str] = Field(default_factory=list)      # Tools to explicitly block
    
    @classmethod
    def from_config_file(cls, config_path: Optional[str] = None, **kwargs) -> "MCPClientComponent":
        """Create an MCPClientComponent from a configuration file.
        
        Args:
            config_path: Path to the MCP configuration file. If None, searches default locations.
            **kwargs: Additional parameters to pass to the component constructor.
        
        Returns:
            MCPClientComponent instance with loaded server configurations.
            
        Raises:
            FileNotFoundError: If no configuration file is found
            ValueError: If the configuration format is invalid
        """
        server_configs = load_mcp_config(config_path)
        return cls(server_configs=server_configs, **kwargs)
    
    @classmethod
    def from_config_dict(cls, config_dict: Dict[str, Any], **kwargs) -> "MCPClientComponent":
        """Create an MCPClientComponent from a configuration dictionary.
        
        Args:
            config_dict: Dictionary containing MCP server configurations.
            **kwargs: Additional parameters to pass to the component constructor.
        
        Returns:
            MCPClientComponent instance with loaded server configurations.
        """
        # Validate structure
        if not isinstance(config_dict, dict) or "servers" not in config_dict:
            raise ValueError("Config dict must have a 'servers' object at root level")
        
        # Use the same logic as load_mcp_config but with dict input
        servers = config_dict["servers"]
        if not isinstance(servers, dict):
            raise ValueError("MCP 'servers' must be an object/dictionary")
        
        configs = []
        for server_name, server_config in servers.items():
            if not isinstance(server_config, dict):
                raise ValueError(f"Server config for '{server_name}' must be an object")
            
            # Extract command and args
            command = server_config.get("command")
            args = server_config.get("args", [])
            env = server_config.get("env")
            
            # Check if this is a URL-based config (SSE/WebSocket)
            if "url" in server_config:
                transport_type = server_config.get("transport", "sse")
                connection_params = {
                    "url": server_config["url"],
                    "headers": server_config.get("headers", {})
                }
            elif command:
                # Default to stdio transport for command-based configs
                transport_type = server_config.get("transport", "stdio")
                
                # Build connection parameters
                connection_params = {
                    "command": [command] if isinstance(command, str) else command,
                    "args": args if isinstance(args, list) else [args] if args else [],
                }
                
                if env:
                    connection_params["env"] = env
            else:
                raise ValueError(f"Server '{server_name}' must specify either a 'command' or 'url'")
            
            # Create config object
            config = MCPServerConfig(
                name=server_name,
                transport_type=transport_type,
                connection_params=connection_params,
                supports_tools=server_config.get("supports_tools", True),
                supports_resources=server_config.get("supports_resources", True),
                supports_prompts=server_config.get("supports_prompts", True),
                timeout=server_config.get("timeout", 30.0),
                retry_attempts=server_config.get("retry_attempts", 3),
                retry_delay=server_config.get("retry_delay", 1.0)
            )
            
            configs.append(config)
        
        return cls(server_configs=configs, **kwargs)
    
    def is_tool_allowed(self, tool_name: str, tool_category: str) -> bool:
        """Check if a tool is allowed for this agent based on access control settings."""
        
        # Check explicit blocks first
        if tool_name in self.blocked_tool_names:
            return False
        if tool_category in self.blocked_tool_categories:
            return False
        
        # If allow lists are specified, tool must be explicitly allowed
        has_category_restrictions = len(self.allowed_tool_categories) > 0
        has_name_restrictions = len(self.allowed_tool_names) > 0
        
        if has_name_restrictions:
            # If specific tools are allowed, tool must be in the list
            if tool_name not in self.allowed_tool_names:
                return False
        
        if has_category_restrictions:
            # If specific categories are allowed, tool category must be in the list
            if tool_category not in self.allowed_tool_categories:
                return False
        
        # If no restrictions or tool passes all checks, it's allowed
        return True
    
    def get_filtered_tools(self, all_tools: Dict[str, ToolSchema]) -> Dict[str, ToolSchema]:
        """Get tools filtered by this agent's access control settings."""
        filtered_tools = {}
        
        for tool_name, tool_schema in all_tools.items():
            if self.is_tool_allowed(tool_name, tool_schema.category):
                filtered_tools[tool_name] = tool_schema
        
        return filtered_tools
    
    def get_allowed_categories(self) -> List[str]:
        """Get list of tool categories this agent is allowed to use."""
        if self.allowed_tool_categories:
            return [cat for cat in self.allowed_tool_categories if cat not in self.blocked_tool_categories]
        
        # If no specific categories allowed, return all categories from discovered tools minus blocked
        all_categories = set(tool.category for tool in self.discovered_tools.values())
        return [cat for cat in all_categories if cat not in self.blocked_tool_categories]

    def get_tool_by_name(self, tool_name: str) -> Optional[ToolSchema]:
        """Get a tool schema by name."""
        return self.discovered_tools.get(tool_name)
    
    def get_tools_by_category(self, category: str) -> List[ToolSchema]:
        """Get all tools in a specific category."""
        return [
            tool for tool in self.discovered_tools.values()
            if tool.category == category
        ]
    
    def get_tools_by_server(self, server_name: str) -> List[ToolSchema]:
        """Get all tools from a specific server."""
        return [
            tool for tool in self.discovered_tools.values()
            if tool.server_name == server_name
        ]
    
    def is_server_connected(self, server_name: str) -> bool:
        """Check if a server is connected."""
        return self.connection_status.get(server_name, False)
    
    def get_tool_usage_count(self, tool_name: str) -> int:
        """Get usage count for a tool."""
        return self.tool_usage_stats.get(tool_name, 0)
    
    def increment_tool_usage(self, tool_name: str) -> None:
        """Increment usage count for a tool."""
        self.tool_usage_stats[tool_name] = self.tool_usage_stats.get(tool_name, 0) + 1
    
    def register_builtin_tool(self, tool_schema: ToolSchema) -> None:
        """Register a built-in tool with this component.
        
        Args:
            tool_schema: The tool schema to register
        """
        self.discovered_tools[tool_schema.name] = tool_schema
    
    def register_builtin_tools(self, tool_schemas: Dict[str, ToolSchema]) -> None:
        """Register multiple built-in tools with this component.
        
        Args:
            tool_schemas: Dictionary of tool name to ToolSchema
        """
        self.discovered_tools.update(tool_schemas)


# Exception classes for MCP operations
class MCPError(Exception):
    """Base exception for MCP-related errors."""
    pass


class ConnectionError(MCPError):
    """Raised when connection to MCP server fails."""
    pass


class ToolNotFoundError(MCPError):
    """Raised when a requested tool is not found."""
    pass


class ToolExecutionError(MCPError):
    """Raised when tool execution fails."""
    pass


class ValidationError(MCPError):
    """Raised when parameter validation fails."""
    pass
