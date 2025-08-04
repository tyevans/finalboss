"""MCP (Model Context Protocol) systems package.

This package provides systems for MCP tool discovery and execution,
split into logical modules for better maintainability.
"""

# Import connection classes and factory
from .connections import (
    StdioMCPConnection,
    SSEMCPConnection,
    create_mcp_connection
)

# Import system classes
from .discovery import MCPDiscoverySystem
from .execution import MCPToolSystem

# Import and re-export exception classes from components.mcp for convenience
from ...components.mcp import (
    MCPError,
    ConnectionError, 
    ToolNotFoundError,
    ToolExecutionError,
    ValidationError
)

# Export all public classes to maintain backward compatibility
__all__ = [
    'StdioMCPConnection',
    'SSEMCPConnection', 
    'create_mcp_connection',
    'MCPDiscoverySystem',
    'MCPToolSystem',
    'MCPError',
    'ConnectionError',
    'ToolNotFoundError', 
    'ToolExecutionError',
    'ValidationError'
]
