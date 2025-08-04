"""Stdio MCP connection implementation."""
import asyncio
from typing import Dict, Any, Tuple
import time

from mcp.client.session import ClientSession
from mcp.client.stdio import stdio_client

from ....components.mcp import MCPServerConfig, ConnectionError, ToolResult
from ....utils.logging_config import get_system_logger
from .base import BaseMCPConnection
from .utils import (
    validate_connection_params, 
    create_server_parameters,
    initialize_session_with_timeout
)

logger = get_system_logger("MCP.StdioConnection")


class StdioMCPConnection(BaseMCPConnection):
    """MCP connection using stdio transport."""
    
    def __init__(self, server_name: str, config: MCPServerConfig):
        super().__init__(server_name, config)
        self._read_stream = None
        self._write_stream = None
        logger.debug(
            "Stdio MCP connection created",
            server=self.server_name
        )
    
    async def _create_connection(self) -> Tuple[Any, Any]:
        """Create stdio connection and return context manager and session."""
        params = self.config.connection_params
        
        logger.debug(
            "Creating stdio connection",
            server=self.server_name,
            params=params
        )
        
        # Validate parameters
        validate_connection_params("stdio", params)
        
        # Create server parameters
        server_params = create_server_parameters(params)
        
        logger.debug(
            "Server parameters created",
            server=self.server_name,
            command=server_params.command,
            args=server_params.args
        )
        
        # Create stdio client context manager
        try:
            stdio_context = stdio_client(server_params)
            
            logger.debug(
                "Stdio context created, establishing streams",
                server=self.server_name
            )
            
            read, write = await asyncio.wait_for(
                stdio_context.__aenter__(),
                timeout=10.0
            )
            
            # Store references to streams for health checking
            self._read_stream = read
            self._write_stream = write
            
            logger.debug(
                "Stdio streams established successfully",
                server=self.server_name,
                read_stream_type=type(read).__name__,
                write_stream_type=type(write).__name__
            )
            
            # Create client session from read/write streams
            session = ClientSession(read, write)
            
            return stdio_context, session
            
        except asyncio.TimeoutError:
            logger.error(
                "Stdio context creation timed out",
                server=self.server_name,
                timeout="10s"
            )
            raise ConnectionError(f"Stdio context creation timed out for server {self.server_name}")
        
        except Exception as e:
            logger.error(
                "Failed to create stdio streams",
                server=self.server_name,
                error=str(e),
                error_type=type(e).__name__
            )
            raise ConnectionError(f"Failed to create stdio connection for {self.server_name}: {str(e)}")
    
    async def _initialize_session(self) -> None:
        """Initialize the stdio MCP session."""
        # initialize_session_with_timeout now returns the initialized session context
        self.session = await initialize_session_with_timeout(
            self.session, 
            self.server_name, 
            timeout=10.0
        )
    
    def _check_stream_health(self) -> bool:
        """Check if stdio streams are still healthy."""
        if not self._read_stream or not self._write_stream:
            logger.debug(
                "Stream health check failed - streams not available",
                server=self.server_name,
                read_stream=self._read_stream is not None,
                write_stream=self._write_stream is not None
            )
            return False
        
        # Check if streams are closed
        try:
            read_closed = getattr(self._read_stream, 'is_closing', lambda: False)()
            write_closed = getattr(self._write_stream, 'is_closing', lambda: False)()
            
            if read_closed or write_closed:
                logger.warning(
                    "Stream health check failed - streams are closing/closed",
                    server=self.server_name,
                    read_closed=read_closed,
                    write_closed=write_closed
                )
                return False
                
        except Exception as e:
            logger.warning(
                "Error checking stream state",
                server=self.server_name,
                error=str(e)
            )
            return False
        
        return True
    
    async def health_check(self) -> bool:
        """Check if the stdio connection is healthy."""
        logger.debug(
            "Performing stdio health check",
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
        
        # Check stream health first
        if not self._check_stream_health():
            logger.warning(
                "Health check failed - streams are unhealthy",
                server=self.server_name
            )
            return False
        
        try:
            # Try to list tools as a health check with shorter timeout
            await asyncio.wait_for(
                self.session.list_tools(),
                timeout=5.0
            )
            logger.debug(
                "Stdio health check passed",
                server=self.server_name
            )
            return True
        except asyncio.TimeoutError:
            logger.warning(
                "Health check failed - timeout during tool listing",
                server=self.server_name,
                timeout="5s"
            )
            return False
        except Exception as e:
            logger.warning(
                "Health check failed - exception during tool listing",
                server=self.server_name,
                error=str(e),
                error_type=type(e).__name__
            )
            return False
    
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> ToolResult:
        """Execute a tool with enhanced stdio error handling."""        
        self._ensure_connected()
        
        # Pre-execution health check
        if not self._check_stream_health():
            logger.error(
                "Cannot execute tool - streams are unhealthy",
                server=self.server_name,
                tool_name=tool_name
            )
            return ToolResult(
                success=False,
                result=None,
                error="Stdio streams are unhealthy",
                execution_time=0.0,
                tool_name=tool_name,
                server_name=self.server_name
            )
        
        start_time = time.time()
        
        logger.debug(
            "Executing tool via stdio",
            server=self.server_name,
            tool_name=tool_name,
            parameters=parameters
        )
        
        try:
            # Execute with timeout and enhanced error handling
            response = await asyncio.wait_for(
                self.session.call_tool(tool_name, parameters),
                timeout=30.0  # Reasonable timeout for stdio operations
            )
            
            execution_time = time.time() - start_time
            
            # Process response using utility function
            from .utils import process_tool_response
            result = process_tool_response(
                response, execution_time, tool_name, self.server_name
            )
            
            logger.debug(
                "Stdio tool execution completed",
                server=self.server_name,
                tool_name=tool_name,
                success=result.success,
                execution_time=f"{execution_time:.3f}s"
            )
            
            # Post-execution health check
            if not self._check_stream_health():
                logger.warning(
                    "Streams became unhealthy after tool execution",
                    server=self.server_name,
                    tool_name=tool_name
                )
            
            return result
            
        except asyncio.TimeoutError:
            execution_time = time.time() - start_time
            logger.error(
                "Stdio tool execution timed out",
                server=self.server_name,
                tool_name=tool_name,
                execution_time=f"{execution_time:.3f}s"
            )
            
            return ToolResult(
                success=False,
                result=None,
                error=f"Tool execution timed out after 30s",
                execution_time=execution_time,
                tool_name=tool_name,
                server_name=self.server_name
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            
            logger.error(
                "Stdio tool execution failed with exception",
                server=self.server_name,
                tool_name=tool_name,
                error=str(e),
                error_type=type(e).__name__,
                execution_time=f"{execution_time:.3f}s"
            )
            
            # Check if this might be a broken pipe issue
            error_msg = str(e).lower()
            if any(indicator in error_msg for indicator in ['broken pipe', 'connection', 'closed', 'eof']):
                logger.error(
                    "Detected potential pipe/connection issue",
                    server=self.server_name,
                    tool_name=tool_name,
                    error_indicators=['broken pipe', 'connection', 'closed', 'eof']
                )
                # Mark connection as unhealthy
                self.is_connected = False
            
            return ToolResult(
                success=False,
                result=None,
                error=str(e),
                execution_time=execution_time,
                tool_name=tool_name,
                server_name=self.server_name
            )
