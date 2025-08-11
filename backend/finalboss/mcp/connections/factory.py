"""Factory function for creating MCP connections."""
from typing import Dict, Type

from ..components import MCPConnection, MCPServerConfig
from finalboss.utils.logging_config import get_system_logger
from .stdio import StdioMCPConnection
from .sse import SSEMCPConnection
from .docker import DockerMCPConnection

logger = get_system_logger("MCP.ConnectionFactory")

# Registry of available connection types
CONNECTION_TYPES: Dict[str, Type[MCPConnection]] = {
    "stdio": StdioMCPConnection,
    "sse": SSEMCPConnection,
    "docker": DockerMCPConnection,
}


def create_mcp_connection(server_name: str, config: MCPServerConfig) -> MCPConnection:
    """Factory function to create MCP connections based on transport type.
    
    Args:
        server_name: Name of the MCP server
        config: Server configuration including transport type and parameters
        
    Returns:
        MCPConnection instance for the specified transport type
        
    Raises:
        ValueError: If the transport type is not supported
    """
    transport_type = config.transport_type
    
    logger.debug(
        "Creating MCP connection",
        server=server_name,
        transport=transport_type,
        available_types=list(CONNECTION_TYPES.keys())
    )
    
    if transport_type not in CONNECTION_TYPES:
        available_types = ", ".join(CONNECTION_TYPES.keys())
        raise ValueError(
            f"Unsupported transport type: {transport_type}. "
            f"Available types: {available_types}"
        )
    
    connection_class = CONNECTION_TYPES[transport_type]
    connection = connection_class(server_name, config)
    
    logger.debug(
        "MCP connection created successfully",
        server=server_name,
        transport=transport_type,
        connection_class=connection_class.__name__
    )
    
    return connection


def get_supported_transports() -> list[str]:
    """Get list of supported transport types.
    
    Returns:
        List of supported transport type names
    """
    return list(CONNECTION_TYPES.keys())


def register_connection_type(transport_type: str, connection_class: Type[MCPConnection]) -> None:
    """Register a new connection type.
    
    Args:
        transport_type: Name of the transport type
        connection_class: Connection class to register
        
    Raises:
        ValueError: If transport_type is already registered
    """
    if transport_type in CONNECTION_TYPES:
        raise ValueError(f"Transport type '{transport_type}' is already registered")
    
    CONNECTION_TYPES[transport_type] = connection_class
    
    logger.info(
        "New connection type registered",
        transport=transport_type,
        connection_class=connection_class.__name__
    )
