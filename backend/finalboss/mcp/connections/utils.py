"""Utility functions for MCP connections."""
import asyncio
from typing import Dict, Any, Optional

from mcp import StdioServerParameters
from ....components.mcp import ToolResult
from ....utils.logging_config import get_system_logger

logger = get_system_logger("MCP.ConnectionUtils")


def validate_connection_params(transport_type: str, params: Dict[str, Any]) -> None:
    """Validate connection parameters based on transport type.
    
    Args:
        transport_type: The transport type ('stdio' or 'sse')
        params: Connection parameters to validate
        
    Raises:
        ValueError: If required parameters are missing or invalid
    """
    if transport_type == "stdio":
        command = params.get("command")
        if command is None:
            raise ValueError("No command specified for stdio connection")
        
        if not isinstance(command, list):
            raise ValueError("Command must be a list")
        
        if not command:
            raise ValueError("Command must be a non-empty list")
    
    elif transport_type == "sse":
        if not params.get("url"):
            raise ValueError("No URL specified for SSE connection")
        
        url = params["url"]
        if not isinstance(url, str) or not url.strip():
            raise ValueError("URL must be a non-empty string")
    
    else:
        raise ValueError(f"Unsupported transport type: {transport_type}")


def create_server_parameters(params: Dict[str, Any]) -> StdioServerParameters:
    """Create StdioServerParameters from connection parameters.
    
    Args:
        params: Connection parameters containing command, args, and env
        
    Returns:
        StdioServerParameters configured for the connection
    """
    command = params.get("command", [])
    args = params.get("args", [])
    env = params.get("env")
    
    # Extract the main command and combine with additional args
    main_command = command[0] if command else "python"
    all_args = command[1:] + (args or [])
    
    logger.debug(
        "Creating server parameters",
        command=main_command,
        args=all_args,
        env_vars=list(env.keys()) if env else None
    )
    
    return StdioServerParameters(
        command=main_command,
        args=all_args,
        env=env
    )


def process_tool_response(
    response: Any, 
    execution_time: float,
    tool_name: str,
    server_name: str
) -> ToolResult:
    """Process an MCP tool response into a ToolResult.
    
    Args:
        response: The raw response from the MCP session
        execution_time: Time taken to execute the tool
        tool_name: Name of the executed tool
        server_name: Name of the server that executed the tool
        
    Returns:
        ToolResult with processed response data
    """
    return ToolResult(
        success=not response.isError,
        result=response.content if not response.isError else None,
        error=str(response.content) if response.isError else None,
        execution_time=execution_time,
        tool_name=tool_name,
        server_name=server_name
    )


async def handle_connection_cleanup(context_manager: Optional[Any], session: Optional[Any]) -> None:
    """Handle cleanup of MCP connection resources.
    
    Args:
        context_manager: The context manager to exit (if any)
        session: The session context to clean up (if any)
    """
    # First clean up the session context
    if session and hasattr(session, '__aexit__'):
        try:
            logger.debug("Exiting session context")
            await session.__aexit__(None, None, None)
        except Exception as e:
            logger.warning(f"Error exiting session context: {e}")
    
    # Then clean up the connection context manager
    if context_manager and hasattr(context_manager, '__aexit__'):
        try:
            logger.debug("Exiting connection context manager")
            await context_manager.__aexit__(None, None, None)
        except Exception as e:
            logger.warning(f"Error exiting connection context manager: {e}")
    
    # Legacy cleanup for sessions that have a close method
    if session and hasattr(session, 'close') and not hasattr(session, '__aexit__'):
        try:
            logger.debug("Closing session (legacy)")
            await session.close()
        except Exception as e:
            logger.warning(f"Error closing session: {e}")


async def initialize_session_with_timeout(session: Any, server_name: str, timeout: float = 10.0) -> Any:
    """Initialize an MCP session with timeout handling and context management.
    
    Args:
        session: The MCP ClientSession to initialize (must be a context manager)
        server_name: Name of the server for logging
        timeout: Timeout in seconds
        
    Returns:
        The initialized session context manager
        
    Raises:
        ConnectionError: If initialization fails or times out
    """
    logger.debug(
        "Initializing MCP session with context management",
        server=server_name,
        timeout=f"{timeout}s"
    )
    
    try:
        # Enter the session context manager first
        session_context = await asyncio.wait_for(
            session.__aenter__(),
            timeout=timeout
        )
        
        logger.debug(
            "Session context entered, now initializing",
            server=server_name
        )
        
        # Now initialize the session
        initialization_result = await asyncio.wait_for(
            session_context.initialize(),
            timeout=timeout
        )
        
        logger.debug(
            "MCP session initialized successfully",
            server=server_name,
            result_preview=str(initialization_result)[:200] if initialization_result else "None"
        )
        
        return session_context
        
    except asyncio.TimeoutError:
        logger.error(
            "Session initialization timed out",
            server=server_name,
            timeout=f"{timeout}s"
        )
        # Try to clean up the session context if it was entered
        try:
            if 'session_context' in locals():
                await session.__aexit__(None, None, None)
        except Exception as cleanup_error:
            logger.warning(
                "Error cleaning up session context after timeout",
                server=server_name,
                error=str(cleanup_error)
            )
        raise ConnectionError(f"Session initialization timed out for server {server_name}")
    
    except Exception as e:
        logger.error(
            "Session initialization failed",
            server=server_name,
            error=str(e),
            error_type=type(e).__name__
        )
        # Try to clean up the session context if it was entered
        try:
            if 'session_context' in locals():
                await session.__aexit__(None, None, None)
        except Exception as cleanup_error:
            logger.warning(
                "Error cleaning up session context after failure",
                server=server_name,
                error=str(cleanup_error)
            )
        raise ConnectionError(f"Session initialization failed for server {server_name}: {str(e)}")
