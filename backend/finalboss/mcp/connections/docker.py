"""Docker-based MCP connection implementation."""
import asyncio
import json
import subprocess
import tempfile
from typing import Dict, Any, Optional
from pathlib import Path

from ..components import MCPConnection, MCPServerConfig
from finalboss.utils.logging_config import get_system_logger

logger = get_system_logger("MCP.DockerConnection")


class DockerMCPConnection(MCPConnection):
    """MCP connection that runs servers in Docker containers."""
    
    def __init__(self, server_name: str, config: MCPServerConfig):
        super().__init__(server_name, config)
        self.container_id: Optional[str] = None
        self.process: Optional[asyncio.subprocess.Process] = None
        self._temp_dir: Optional[tempfile.TemporaryDirectory] = None
        
    async def connect(self) -> None:
        """Connect to MCP server by starting a Docker container."""
        logger.info(
            "Starting Docker container for MCP server",
            server=self.server_name,
            image=self._get_docker_image()
        )
        
        try:
            # Create temporary directory for communication
            self._temp_dir = tempfile.TemporaryDirectory()
            
            # Build Docker command with security flags
            docker_cmd = self._build_docker_command()
            
            logger.debug(
                "Executing Docker command",
                server=self.server_name,
                command=docker_cmd
            )
            
            # Start the Docker container
            self.process = await asyncio.create_subprocess_exec(
                *docker_cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            # Get container ID (if needed for management)
            if self.process.returncode is None:  # Process is running
                self.is_connected = True
                logger.info(
                    "Docker container started successfully",
                    server=self.server_name,
                    pid=self.process.pid
                )
            else:
                raise RuntimeError("Docker container failed to start")
                
        except Exception as e:
            logger.error(
                "Failed to start Docker container",
                server=self.server_name,
                error=str(e),
                error_type=type(e).__name__
            )
            await self._cleanup()
            raise

    async def disconnect(self) -> None:
        """Disconnect from MCP server by stopping the Docker container."""
        if not self.is_connected:
            return
            
        logger.info(
            "Stopping Docker container",
            server=self.server_name
        )
        
        try:
            if self.process and self.process.returncode is None:
                # Gracefully terminate the process
                self.process.terminate()
                
                try:
                    # Wait for graceful shutdown with timeout
                    await asyncio.wait_for(self.process.wait(), timeout=10.0)
                except asyncio.TimeoutError:
                    # Force kill if graceful shutdown fails
                    logger.warning(
                        "Docker container did not stop gracefully, force killing",
                        server=self.server_name
                    )
                    self.process.kill()
                    await self.process.wait()
                    
            await self._cleanup()
            self.is_connected = False
            
            logger.info(
                "Docker container stopped successfully",
                server=self.server_name
            )
            
        except Exception as e:
            logger.error(
                "Error stopping Docker container",
                server=self.server_name,
                error=str(e)
            )

    async def send_request(self, method: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Send a request to the MCP server running in the Docker container."""
        if not self.is_connected or not self.process:
            raise RuntimeError("Not connected to MCP server")
            
        try:
            # Build JSON-RPC request
            request = {
                "jsonrpc": "2.0",
                "id": self._generate_request_id(),
                "method": method,
                "params": params
            }
            
            logger.debug(
                "Sending request to Docker MCP server",
                server=self.server_name,
                method=method,
                request_id=request["id"]
            )
            
            # Send request via stdin
            request_json = json.dumps(request) + '\n'
            self.process.stdin.write(request_json.encode())
            await self.process.stdin.drain()
            
            # Read response from stdout
            response_line = await self.process.stdout.readline()
            if not response_line:
                raise RuntimeError("Connection closed by server")
                
            response = json.loads(response_line.decode().strip())
            
            logger.debug(
                "Received response from Docker MCP server",
                server=self.server_name,
                request_id=request["id"],
                has_error="error" in response
            )
            
            return response
            
        except Exception as e:
            logger.error(
                "Error sending request to Docker MCP server",
                server=self.server_name,
                method=method,
                error=str(e)
            )
            raise

    def _build_docker_command(self) -> list[str]:
        """Build the Docker command with proper security flags."""
        image = self._get_docker_image()
        command = self._get_docker_command()
        
        # Base Docker command with security flags
        docker_cmd = [
            "docker", "run",
            "--rm",           # Remove container after exit
            "-i",             # Interactive mode
            "--read-only",    # Read-only filesystem for security
            "--tmpfs", "/tmp:noexec,nosuid,size=100m",  # Secure temp directory
            "--security-opt", "no-new-privileges",       # Prevent privilege escalation
            "--cap-drop", "ALL",                         # Drop all capabilities
            "--network", "none",  # No network access by default (can be overridden)
        ]
        
        # Add resource limits
        docker_cmd.extend([
            "--memory", "256m",      # Memory limit
            "--cpus", "0.5",         # CPU limit
            "--pids-limit", "50",    # Process limit
        ])
        
        # Add environment variables if specified
        env_vars = self._get_environment_variables()
        for key, value in env_vars.items():
            docker_cmd.extend(["-e", f"{key}={value}"])
        
        # Add the image
        docker_cmd.append(image)
        
        # Add command if specified
        if command:
            docker_cmd.extend(command.split())
        
        return docker_cmd

    def _get_docker_image(self) -> str:
        """Get the Docker image from configuration."""
        transport_config = self.config.connection_params.get("transport_config", {})
        image = transport_config.get("image", "")
        
        if not image:
            raise ValueError("Docker image not specified in configuration")
            
        return image

    def _get_docker_command(self) -> Optional[str]:
        """Get the Docker command override from configuration."""
        transport_config = self.config.connection_params.get("transport_config", {})
        return transport_config.get("command")

    def _get_environment_variables(self) -> Dict[str, str]:
        """Get environment variables from configuration."""
        transport_config = self.config.connection_params.get("transport_config", {})
        return transport_config.get("environment_vars", {})

    async def _cleanup(self) -> None:
        """Clean up temporary resources."""
        if self._temp_dir:
            self._temp_dir.cleanup()
            self._temp_dir = None

    def _generate_request_id(self) -> str:
        """Generate a unique request ID."""
        import uuid
        return str(uuid.uuid4())

    async def get_server_info(self) -> Dict[str, Any]:
        """Get server information from the Docker container."""
        try:
            # Try the MCP standard initialize method
            response = await self.send_request("initialize", {
                "protocolVersion": "0.1.0",
                "capabilities": {
                    "tools": {"listChanged": True},
                    "resources": {"listChanged": False},
                    "prompts": {"listChanged": False}
                },
                "clientInfo": {
                    "name": "finalboss",
                    "version": "1.0.0"
                }
            })
            
            if "error" in response:
                # If initialize fails, try a simpler approach
                logger.warning(
                    "Initialize method failed, trying tools/list as fallback",
                    server=self.server_name,
                    error=response['error']
                )
                # Return minimal server info
                return {
                    "protocolVersion": "0.1.0",
                    "capabilities": {
                        "tools": True,
                        "resources": False,
                        "prompts": False
                    }
                }
                
            result = response.get("result", {})
            
            # Convert MCP initialize response to our expected format
            return {
                "version": result.get("protocolVersion", "unknown"),
                "capabilities": {
                    "tools": bool(result.get("capabilities", {}).get("tools")),
                    "resources": bool(result.get("capabilities", {}).get("resources")),
                    "prompts": bool(result.get("capabilities", {}).get("prompts"))
                },
                "serverInfo": result.get("serverInfo", {})
            }
            
        except Exception as e:
            logger.warning(
                "Failed to get server info from Docker container",
                server=self.server_name,
                error=str(e)
            )
            # Return minimal info if server doesn't support info endpoint
            return {
                "version": "unknown",
                "capabilities": {
                    "tools": True,
                    "resources": False,
                    "prompts": False
                }
            }

    async def list_tools(self) -> Dict[str, Any]:
        """List available tools from the Docker MCP server."""
        try:
            response = await self.send_request("tools/list", {})
            
            if "error" in response:
                raise RuntimeError(f"Server error: {response['error']}")
                
            # Transform the response to match expected format
            tools_list = response.get("result", {}).get("tools", [])
            tools_dict = {}
            
            for tool in tools_list:
                tool_name = tool.get("name", "unknown")
                tools_dict[tool_name] = {
                    "name": tool_name,
                    "description": tool.get("description", ""),
                    "inputSchema": tool.get("inputSchema", {}),
                    "version": tool.get("version", "1.0.0")
                }
            
            return tools_dict
            
        except Exception as e:
            logger.error(
                "Failed to list tools from Docker MCP server",
                server=self.server_name,
                error=str(e)
            )
            raise

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Call a tool on the Docker MCP server."""
        try:
            response = await self.send_request("tools/call", {
                "name": tool_name,
                "arguments": arguments
            })
            
            if "error" in response:
                raise RuntimeError(f"Tool execution error: {response['error']}")
                
            return response.get("result", {})
            
        except Exception as e:
            logger.error(
                "Failed to call tool on Docker MCP server",
                server=self.server_name,
                tool=tool_name,
                error=str(e)
            )
            raise

    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any]) -> "ToolResult":
        """Execute a tool on the Docker MCP server."""
        from ..components import ToolResult
        import time
        
        start_time = time.time()
        
        try:
            response = await self.send_request("tools/call", {
                "name": tool_name,
                "arguments": parameters
            })
            
            execution_time = time.time() - start_time
            
            if "error" in response:
                return ToolResult(
                    success=False,
                    result=None,
                    error=str(response["error"]),
                    execution_time=execution_time,
                    tool_name=tool_name,
                    server_name=self.server_name
                )
                
            return ToolResult(
                success=True,
                result=response.get("result", {}),
                error=None,
                execution_time=execution_time,
                tool_name=tool_name,
                server_name=self.server_name
            )
            
        except Exception as e:
            execution_time = time.time() - start_time
            logger.error(
                "Failed to execute tool on Docker MCP server",
                server=self.server_name,
                tool=tool_name,
                error=str(e)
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
        """Check if the Docker container is healthy."""
        if not self.is_connected or not self.process:
            return False
            
        try:
            # Check if the process is still running
            if self.process.returncode is not None:
                logger.warning(
                    "Docker container process has exited",
                    server=self.server_name,
                    return_code=self.process.returncode
                )
                return False
            
            # Try a simple ping or tools/list as a health check
            response = await asyncio.wait_for(
                self.send_request("tools/list", {}),
                timeout=10.0
            )
            
            if "error" in response:
                logger.warning(
                    "Docker MCP server returned error during health check",
                    server=self.server_name,
                    error=response["error"]
                )
                return False
                
            return True
            
        except asyncio.TimeoutError:
            logger.warning(
                "Docker MCP server health check timed out",
                server=self.server_name
            )
            return False
        except Exception as e:
            logger.warning(
                "Docker MCP server health check failed",
                server=self.server_name,
                error=str(e)
            )
            return False