"""MCP connections package.

This package provides modular MCP connection implementations following clean code principles.
Each connection type is implemented in its own module for better maintainability and testability.
"""

from .base import BaseMCPConnection
from .stdio import StdioMCPConnection  
from .sse import SSEMCPConnection
from .factory import create_mcp_connection, get_supported_transports, register_connection_type
from .utils import (
    validate_connection_params,
    create_server_parameters, 
    process_tool_response,
    handle_connection_cleanup,
    initialize_session_with_timeout
)

__all__ = [
    # Connection classes
    "BaseMCPConnection",
    "StdioMCPConnection", 
    "SSEMCPConnection",
    
    # Factory functions
    "create_mcp_connection",
    "get_supported_transports", 
    "register_connection_type",
    
    # Utility functions
    "validate_connection_params",
    "create_server_parameters",
    "process_tool_response", 
    "handle_connection_cleanup",
    "initialize_session_with_timeout",
]
