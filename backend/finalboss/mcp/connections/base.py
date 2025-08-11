"""Base MCP connection implementation."""
import asyncio
import time
import traceback
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

from ..components import (
    MCPConnection, ToolResult, MCPServerConfig,
    MCPError, ConnectionError
)
from finalboss.utils.logging_config import get_system_logger
from .utils import process_tool_response, handle_connection_cleanup

logger = get_system_logger("MCP.BaseConnection")


class BaseMCPConnection(MCPConnection, ABC):
    """Abstract base class for MCP connections implementing common functionality."""
    
    def __init__(self, server_name: str, config: MCPServerConfig):
        super().__init__(server_name, config)
        self.session: Optional[Any] = None
        self._context_manager: Optional[Any] = None
        
        logger.debug(
            "Base MCP connection initialized",
            server=self.server_name,
            transport=config.transport_type
        )
    
    @abstractmethod
    async def _create_connection(self) -> tuple[Any, Any]:
        """Create transport-specific connection. Returns (context_manager, session)."""
        pass
    
    @abstractmethod
    async def _initialize_session(self) -> None:
        """Initialize the MCP session after connection is established."""
        pass
    
    async def connect(self) -> None:
        """Connect to the MCP server using template method pattern."""
        try:
            logger.debug(
                "Starting connection process",
                server=self.server_name,
                transport=self.config.transport_type
            )
            
            # Create transport-specific connection
            self._context_manager, self.session = await self._create_connection()
            
            # Initialize the session
            await self._initialize_session()
            
            # Test the connection
            await self._test_connection()
            
            self.is_connected = True
            logger.info(
                "Successfully connected to MCP server",
                server=self.server_name,
                transport=self.config.transport_type
            )
            
        except Exception as e:
            self.is_connected = False
            logger.error(
                "Failed to connect to server",
                server=self.server_name,
                error=str(e),
                error_type=type(e).__name__,
                traceback=traceback.format_exc()
            )
            raise ConnectionError(f"Failed to connect to {self.server_name}: {str(e)}")
    
    async def disconnect(self) -> None:
        """Disconnect from the MCP server."""
        logger.debug(
            "Starting disconnection process",
            server=self.server_name,
            has_context=self._context_manager is not None,
            has_session=self.session is not None
        )
        
        try:
            await handle_connection_cleanup(self._context_manager, self.session)
        except Exception as e:
            logger.warning(
                "Error during connection cleanup",
                server=self.server_name,
                error=str(e)
            )
        finally:
            self.session = None
            self._context_manager = None
            self.is_connected = False
            
            logger.debug(
                "Disconnection completed",
                server=self.server_name
            )
    
    async def list_tools(self) -> Dict[str, Any]:
        """List available tools from the server."""
        self._ensure_connected()
        
        try:
            logger.debug(
                "Listing tools from server",
                server=self.server_name
            )
            
            response = await self.session.list_tools()
            tools = {}
            
            for tool in response.tools:
                tools[tool.name] = {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.inputSchema
                }
            
            logger.debug(
                "Tools retrieved successfully",
                server=self.server_name,
                tool_count=len(tools)
            )
            
            return tools
            
        except Exception as e:
            logger.error(
                "Failed to list tools",
                server=self.server_name,
                error=str(e),
                error_type=type(e).__name__
            )
            raise MCPError(f"Failed to list tools from {self.server_name}: {str(e)}")
    
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> ToolResult:
        """Execute a tool with the given parameters."""
        self._ensure_connected()
        
        start_time = time.time()
        
        logger.debug(
            "Executing tool",
            server=self.server_name,
            tool_name=tool_name,
            parameters=parameters
        )
        
        try:
            response = await self.session.call_tool(tool_name, parameters)
            execution_time = time.time() - start_time
            
            result = process_tool_response(
                response, execution_time, tool_name, self.server_name
            )
            
            logger.debug(
                "Tool execution completed",
                server=self.server_name,
                tool_name=tool_name,
                success=result.success,
                execution_time=f"{execution_time:.3f}s"
            )
            
            return result
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            logger.error(
                "Tool execution failed",
                server=self.server_name,
                tool_name=tool_name,
                error=str(e),
                execution_time=f"{execution_time:.3f}s"
            )
            
            return ToolResult(
                success=False,
                result=None,
                error=str(e),
                execution_time=execution_time,
                tool_name=tool_name,
                server_name=self.server_name
            )
    
    async def health_check(self) -> bool:
        """Check if the connection is healthy."""
        logger.debug(
            "Performing health check",
            server=self.server_name,
            session_exists=self.session is not None,
            is_connected=self.is_connected
        )
        
        if not self.session or not self.is_connected:
            logger.debug(
                "Health check failed - no session or not connected",
                server=self.server_name
            )
            return False
        
        try:
            # Try to list tools as a health check
            await self.session.list_tools()
            logger.debug(
                "Health check passed",
                server=self.server_name
            )
            return True
        except Exception as e:
            logger.debug(
                "Health check failed - exception during tool listing",
                server=self.server_name,
                error=str(e)
            )
            return False
    
    def _ensure_connected(self) -> None:
        """Ensure the connection is active, raise if not."""
        if not self.session or not self.is_connected:
            raise ConnectionError(f"Not connected to server {self.server_name}")
    
    async def _test_connection(self) -> None:
        """Test the connection by attempting to list tools."""
        try:
            logger.debug(
                "Testing connection",
                server=self.server_name
            )
            
            await asyncio.wait_for(
                self.session.list_tools(),
                timeout=10.0
            )
            
            logger.debug(
                "Connection test passed",
                server=self.server_name
            )
            
        except asyncio.TimeoutError:
            logger.error(
                "Connection test timed out",
                server=self.server_name,
                timeout="10s"
            )
            raise ConnectionError(f"Connection test timed out for server {self.server_name}")
        
        except Exception as e:
            logger.error(
                "Connection test failed",
                server=self.server_name,
                error=str(e)
            )
            raise ConnectionError(f"Connection test failed for server {self.server_name}: {str(e)}")
