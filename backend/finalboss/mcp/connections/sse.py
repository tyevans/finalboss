"""SSE MCP connection implementation."""
import asyncio
from typing import Dict, Any, Tuple

from mcp.client.sse import sse_client

from ....components.mcp import MCPServerConfig, ConnectionError
from ....utils.logging_config import get_system_logger
from .base import BaseMCPConnection
from .utils import validate_connection_params, initialize_session_with_timeout

logger = get_system_logger("MCP.SSEConnection")


class SSEMCPConnection(BaseMCPConnection):
    """MCP connection using Server-Sent Events transport."""
    
    def __init__(self, server_name: str, config: MCPServerConfig):
        super().__init__(server_name, config)
        logger.debug(
            "SSE MCP connection created",
            server=self.server_name
        )
    
    async def _create_connection(self) -> Tuple[Any, Any]:
        """Create SSE connection and return context manager and session."""
        params = self.config.connection_params
        
        logger.debug(
            "Creating SSE connection",
            server=self.server_name,
            url=params.get("url"),
            headers=list(params.get("headers", {}).keys())
        )
        
        # Validate parameters
        validate_connection_params("sse", params)
        
        url = params["url"]
        headers = params.get("headers", {})
        
        try:
            # Create SSE client context manager
            sse_context = sse_client(url, headers=headers)
            
            logger.debug(
                "SSE context created, establishing connection",
                server=self.server_name
            )
            
            session = await asyncio.wait_for(
                sse_context.__aenter__(),
                timeout=10.0
            )
            
            logger.debug(
                "SSE connection established successfully",
                server=self.server_name
            )
            
            return sse_context, session
            
        except asyncio.TimeoutError:
            logger.error(
                "SSE connection timed out",
                server=self.server_name,
                timeout="10s"
            )
            raise ConnectionError(f"SSE connection timed out for server {self.server_name}")
        
        except Exception as e:
            logger.error(
                "Failed to create SSE connection",
                server=self.server_name,
                error=str(e),
                error_type=type(e).__name__
            )
            raise ConnectionError(f"Failed to create SSE connection for {self.server_name}: {str(e)}")
    
    async def _initialize_session(self) -> None:
        """Initialize the SSE MCP session."""
        # initialize_session_with_timeout now returns the initialized session context
        self.session = await initialize_session_with_timeout(
            self.session, 
            self.server_name, 
            timeout=10.0
        )
