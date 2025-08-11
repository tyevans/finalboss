"""MCP tool discovery system."""
import asyncio
import time
import traceback
from typing import Dict, Any

from finalboss.core.system import System
from finalboss.core.entity import EntityManager
from finalboss.core.component import ComponentManager
from .components import (
    MCPClientComponent, MCPConnection, ToolSchema, MCPServerConfig
)
from finalboss.utils.logging_config import LoggingMixin, get_system_logger
from .connections import create_mcp_connection

logger = get_system_logger("MCP.Discovery")


class MCPDiscoverySystem(System, LoggingMixin):
    """System for discovering and managing MCP tools."""
    
    def __init__(self, priority: int = 40):
        super().__init__(priority)
        self.requires(MCPClientComponent)
        
        # Discovery state
        self._last_discovery: Dict[str, float] = {}
        self._discovery_tasks: Dict[str, asyncio.Task] = {}
        
        # Tool registry
        self._tool_registry: Dict[str, ToolSchema] = {}
        
        logger.info("MCP Discovery System initialized", priority=priority)
    
    async def process(
        self,
        entity_manager: EntityManager,
        component_manager: ComponentManager,
        delta_time: float
    ) -> None:
        """Discover tools from MCP servers."""
        
        entities = self.get_matching_entities(entity_manager)
        
        logger.debug(
            "Starting MCP discovery process",
            entity_count=len(entities),
            delta_time=delta_time
        )
        
        for entity in entities:
            try:
                mcp_client = component_manager.get_component(entity.id, MCPClientComponent)
                
                logger.debug(
                    "Processing entity for MCP discovery",
                    entity_id=str(entity.id),
                    has_mcp_client=mcp_client is not None,
                    auto_discovery=mcp_client.auto_discovery if mcp_client else False
                )
                
                if mcp_client and mcp_client.auto_discovery:
                    await self._perform_discovery(entity, mcp_client)
                    
            except Exception as e:
                logger.error(
                    "Error in MCP discovery for entity",
                    entity_id=str(entity.id),
                    error=str(e),
                    traceback=traceback.format_exc()
                )
    
    async def _perform_discovery(self, entity, mcp_client: MCPClientComponent) -> None:
        """Perform tool discovery for an entity."""
        
        logger.debug(
            "Starting discovery for entity",
            entity_id=str(entity.id),
            server_count=len(mcp_client.server_configs)
        )
        
        for config in mcp_client.server_configs:
            server_name = config.name
            
            logger.debug(
                "Checking if discovery needed for server",
                server=server_name,
                should_discover=self._should_discover(server_name, mcp_client),
                is_connected=server_name in mcp_client.active_connections,
                connection_status=mcp_client.connection_status.get(server_name, "unknown")
            )
            
            if self._should_discover(server_name, mcp_client):
                try:
                    # Connect to server if not already connected
                    if server_name not in mcp_client.active_connections:
                        logger.debug(
                            "Attempting to connect to server",
                            server=server_name,
                            transport=config.transport_type
                        )
                        await self._connect_to_server(server_name, config, mcp_client)
                    else:
                        logger.debug(
                            "Using existing connection",
                            server=server_name
                        )
                    
                    connection = mcp_client.active_connections.get(server_name)
                    if connection and connection.is_connected:
                        logger.debug(
                            "Connection confirmed, discovering tools",
                            server=server_name
                        )
                        # Discover tools
                        tools = await self._discover_tools(connection)
                        self._register_tools(entity, server_name, tools, mcp_client)
                        
                        # Update discovery timestamp
                        self._last_discovery[server_name] = time.time()
                        
                        logger.debug(
                            "Tool discovery completed successfully",
                            server=server_name,
                            tool_count=len(tools)
                        )
                    else:
                        logger.warning(
                            "Connection not available or not connected",
                            server=server_name,
                            connection_exists=connection is not None,
                            is_connected=connection.is_connected if connection else False
                        )
                    
                except Exception as e:
                    logger.warning(
                        "Tool discovery failed for server",
                        server=server_name,
                        error=str(e),
                        error_type=type(e).__name__
                    )
                    mcp_client.connection_status[server_name] = False
    
    async def _connect_to_server(
        self, 
        server_name: str, 
        config: MCPServerConfig, 
        mcp_client: MCPClientComponent
    ) -> None:
        """Connect to an MCP server."""
        logger.debug(
            "Creating connection to server",
            server=server_name,
            transport=config.transport_type,
            connection_params=config.connection_params
        )
        
        try:
            connection = create_mcp_connection(server_name, config)
            logger.debug(
                "Connection object created, attempting to connect",
                server=server_name
            )
            
            await connection.connect()
            
            mcp_client.active_connections[server_name] = connection
            mcp_client.connection_status[server_name] = True
            
            logger.info(
                "Successfully connected to MCP server",
                server=server_name,
                transport=config.transport_type
            )
            
        except Exception as e:
            mcp_client.connection_status[server_name] = False
            logger.error(
                "Failed to connect to MCP server",
                server=server_name,
                error=str(e),
                error_type=type(e).__name__
            )
            raise
    
    async def _discover_tools(self, connection: MCPConnection) -> Dict[str, Any]:
        """Discover tools from an MCP connection."""
        return await connection.list_tools()
    
    def _register_tools(
        self, 
        entity, 
        server_name: str, 
        tools: Dict[str, Any], 
        mcp_client: MCPClientComponent
    ) -> None:
        """Register discovered tools with the client component."""
        
        for tool_name, tool_data in tools.items():
            tool_schema = ToolSchema(
                name=tool_name,
                description=tool_data.get("description", ""),
                server_name=server_name,
                parameters=tool_data.get("parameters", {}),
                category=self._categorize_tool(tool_name, tool_data)
            )
            
            mcp_client.discovered_tools[tool_name] = tool_schema
            self._tool_registry[tool_name] = tool_schema
        
        logger.info(
            "Tools registered",
            server=server_name,
            tool_count=len(tools),
            total_tools=len(mcp_client.discovered_tools)
        )
    
    def _should_discover(self, server_name: str, mcp_client: MCPClientComponent) -> bool:
        """Determine if discovery should be performed for a server."""
        last_discovery = self._last_discovery.get(server_name, 0)
        time_since_discovery = time.time() - last_discovery
        should_discover = last_discovery == 0 or time_since_discovery >= mcp_client.discovery_interval
        
        logger.debug(
            "Discovery decision",
            server=server_name,
            last_discovery=last_discovery,
            time_since_discovery=f"{time_since_discovery:.1f}s",
            discovery_interval=f"{mcp_client.discovery_interval}s",
            should_discover=should_discover
        )
        
        # If this is the first discovery (last_discovery == 0) or enough time has passed
        # Use >= to include the exact interval time as valid for discovery
        return should_discover
    
    def _categorize_tool(self, tool_name: str, tool_data: Dict[str, Any]) -> str:
        """Categorize a tool based on its name and description."""
        name_lower = tool_name.lower()
        description_lower = tool_data.get("description", "").lower()
        
        # File operations
        if any(keyword in name_lower or keyword in description_lower 
               for keyword in ["file", "read", "write", "directory", "path"]):
            return "filesystem"

        # Web/HTTP operations
        if any(keyword in name_lower or keyword in description_lower 
               for keyword in ["http", "web", "api", "request", "url", "duckduckgo", "search"]):
            return "web"

        # Database operations
        if any(keyword in name_lower or keyword in description_lower 
               for keyword in ["database", "query", "sql", "table"]):
            return "database"
        
        
        # Math operations
        if any(keyword in name_lower or keyword in description_lower 
               for keyword in ["math", "calculate", "add", "subtract", "multiply"]):
            return "math"
        
        # Default category
        return "general"
