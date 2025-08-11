from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
from finalboss.utils.logging_config import get_system_logger

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access

logger = get_system_logger("API.MCPServers")
from schemas.mcp_server import (
    MCPServerCreate, MCPServerUpdate, MCPServerResponse, MCPServerStatus,
    MCPToolResponse
)
from models.mcp_server import MCPServerConfig, MCPTool, MCPServerStatus as MCPServerStatusEnum
from models.organization import Organization
from models.tool import Tool
from models.agent_tool import AgentTool
from models.project_tool import ProjectTool, ProjectAgentTool

router = APIRouter(prefix="/api/mcp-servers", tags=["mcp-servers"])


@router.post("/", response_model=MCPServerResponse, status_code=status.HTTP_201_CREATED)
async def create_mcp_server(
    server_data: MCPServerCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new MCP server configuration"""
    # Check if user has access to the organization
    org = db.query(Organization).filter(Organization.id == server_data.organization_id).first()
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    
    await require_organization_access(str(server_data.organization_id), current_user, db)
    
    # Check if slug is unique within the organization
    existing_server = db.query(MCPServerConfig).filter(
        MCPServerConfig.organization_id == server_data.organization_id,
        MCPServerConfig.slug == server_data.slug
    ).first()
    if existing_server:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="MCP server with this slug already exists in the organization"
        )
    
    # Prepare server data, storing transport_config in server_metadata
    server_dict = server_data.model_dump()
    transport_config = server_dict.pop('transport_config', None)
    
    # Store transport_config in server_metadata for persistence
    if transport_config:
        if server_dict.get('server_metadata'):
            server_dict['server_metadata']['transport_config'] = transport_config
        else:
            server_dict['server_metadata'] = {'transport_config': transport_config}
    
    # Create the MCP server
    server = MCPServerConfig(**server_dict)
    db.add(server)
    db.commit()
    db.refresh(server)
    
    return server


@router.get("/", response_model=List[MCPServerResponse])
async def list_mcp_servers(
    organization_id: Optional[UUID] = Query(None, description="Filter by organization ID"),
    status: Optional[MCPServerStatusEnum] = Query(None, description="Filter by server status"),
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    skip: int = Query(0, ge=0, description="Number of servers to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of servers to return"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List MCP servers with optional filtering"""
    query = db.query(MCPServerConfig)
    
    # Apply organization filter
    if organization_id:
        await require_organization_access(str(organization_id), current_user, db)
        query = query.filter(MCPServerConfig.organization_id == organization_id)
    else:
        # Get all organizations the user has access to
        from models.user_organization import UserOrganization
        user_orgs = db.query(UserOrganization.organization_id).filter(
            UserOrganization.user_id == current_user.db_user.id
        ).subquery()
        query = query.filter(MCPServerConfig.organization_id.in_(user_orgs))
    
    # Apply filters
    if status:
        query = query.filter(MCPServerConfig.status == status)
    if is_enabled is not None:
        query = query.filter(MCPServerConfig.is_enabled == is_enabled)
    
    # Apply pagination
    servers = query.offset(skip).limit(limit).all()
    
    # Convert to Pydantic response models
    response_servers = []
    for server in servers:
        # Create response model from SQLAlchemy model
        response = MCPServerResponse.model_validate(server)
        
        # Convert to dict to add transport_config
        response_dict = response.model_dump()
        
        # Extract transport_config from server_metadata
        if server.server_metadata and 'transport_config' in server.server_metadata:
            response_dict['transport_config'] = server.server_metadata['transport_config']
        else:
            response_dict['transport_config'] = None
            
        response_servers.append(response_dict)
    
    return response_servers


@router.get("/{server_id}", response_model=MCPServerResponse)
async def get_mcp_server(
    server_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get MCP server by ID"""
    server = db.query(MCPServerConfig).filter(MCPServerConfig.id == server_id).first()
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="MCP server not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(server.organization_id), current_user, db)
    
    # Create response model from SQLAlchemy model
    response = MCPServerResponse.model_validate(server)
    
    # Convert to dict to add transport_config
    response_dict = response.model_dump()
    
    # Extract transport_config from server_metadata
    if server.server_metadata and 'transport_config' in server.server_metadata:
        response_dict['transport_config'] = server.server_metadata['transport_config']
    else:
        response_dict['transport_config'] = None
    
    return response_dict


@router.put("/{server_id}", response_model=MCPServerResponse)
async def update_mcp_server(
    server_id: UUID,
    server_data: MCPServerUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update MCP server configuration"""
    server = db.query(MCPServerConfig).filter(MCPServerConfig.id == server_id).first()
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="MCP server not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(server.organization_id), current_user, db)
    
    # Update fields
    update_data = server_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(server, field, value)
    
    db.commit()
    db.refresh(server)
    return server


@router.delete("/{server_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_mcp_server(
    server_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete MCP server configuration"""
    server = db.query(MCPServerConfig).filter(MCPServerConfig.id == server_id).first()
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="MCP server not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(server.organization_id), current_user, db)
    
    # First, delete all associated MCP tools and their corresponding base tools
    mcp_tools = db.query(MCPTool).filter(MCPTool.mcp_server_id == server_id).all()
    
    for mcp_tool in mcp_tools:
        tool_id = mcp_tool.tool_id
        
        # Delete all agent tool assignments for this tool
        db.query(AgentTool).filter(AgentTool.tool_id == tool_id).delete()
        
        # Delete all project tool assignments for this tool
        db.query(ProjectTool).filter(ProjectTool.tool_id == tool_id).delete()
        
        # Delete all project agent tool assignments for this tool
        db.query(ProjectAgentTool).filter(ProjectAgentTool.tool_id == tool_id).delete()
        
        # Delete the MCPTool mapping
        db.delete(mcp_tool)
        
        # Delete the base Tool
        if mcp_tool.tool:
            db.delete(mcp_tool.tool)
    
    # Now delete the MCP server
    db.delete(server)
    db.commit()


@router.post("/{server_id}/test", response_model=dict)
async def test_mcp_server_connection(
    server_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Test connection to MCP server"""
    server = db.query(MCPServerConfig).filter(MCPServerConfig.id == server_id).first()
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="MCP server not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(server.organization_id), current_user, db)
    
    try:
        # Import MCP connection functionality
        from finalboss.mcp.connections import create_mcp_connection
        from finalboss.mcp.components import MCPServerConfig as ComponentConfig
        import time
        from datetime import datetime, timezone
        
        # Extract transport_config from server_metadata
        transport_config = {}
        if server.server_metadata and 'transport_config' in server.server_metadata:
            transport_config = server.server_metadata['transport_config']
        
        # Create MCP server config for connection testing
        config = ComponentConfig(
            name=server.name,
            transport_type=server.transport,
            connection_params={
                "base_url": server.base_url,
                "timeout": server.timeout_seconds,
                "auth_type": server.auth_type.value if server.auth_type else "none",
                "auth_config": server.auth_config or {},
                "transport_config": transport_config
            }
        )
        
        # Test connection
        start_time = time.time()
        connection = create_mcp_connection(server.name, config)
        await connection.connect()
        
        # Test basic functionality
        server_info = await connection.get_server_info()
        response_time_ms = int((time.time() - start_time) * 1000)
        
        # Update server status
        server.last_health_check = datetime.now(timezone.utc)
        server.status = MCPServerStatusEnum.CONNECTED
        server.consecutive_failures = 0
        server.last_connected_at = datetime.now(timezone.utc)
        db.commit()
        
        # Close connection
        await connection.disconnect()
        
        return {
            "success": True,
            "message": "Connection successful",
            "response_time_ms": response_time_ms,
            "server_info": {
                "version": server_info.get("version", server.version),
                "supports_tools": server.supports_tools,
                "supports_resources": server.supports_resources,
                "supports_prompts": server.supports_prompts,
                "transport": server.transport,
                "capabilities": server_info.get("capabilities", {})
            }
        }
    except Exception as e:
        server.status = MCPServerStatusEnum.ERROR
        server.consecutive_failures += 1
        server.last_health_check = datetime.now(timezone.utc)
        db.commit()
        
        return {
            "success": False,
            "message": f"Connection failed: {str(e)}",
            "error_code": "CONNECTION_FAILED",
            "error_details": {
                "transport": server.transport,
                "base_url": server.base_url,
                "consecutive_failures": server.consecutive_failures
            }
        }


@router.post("/{server_id}/discover-tools", response_model=List[MCPToolResponse])
async def discover_mcp_tools(
    server_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Discover tools from MCP server"""
    server = db.query(MCPServerConfig).filter(MCPServerConfig.id == server_id).first()
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="MCP server not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(server.organization_id), current_user, db)
    
    try:
        # Import MCP functionality
        from finalboss.mcp.connections import create_mcp_connection
        from finalboss.mcp.components import MCPServerConfig as ComponentConfig
        from models.tool import Tool, ToolType
        from datetime import datetime, timezone
        import hashlib
        import json
        
        # Extract transport_config from server_metadata
        transport_config = {}
        if server.server_metadata and 'transport_config' in server.server_metadata:
            transport_config = server.server_metadata['transport_config']
        
        # Create MCP server config
        config = ComponentConfig(
            name=server.name,
            transport_type=server.transport,
            connection_params={
                "base_url": server.base_url,
                "timeout": server.timeout_seconds,
                "auth_type": server.auth_type.value if server.auth_type else "none",
                "auth_config": server.auth_config or {},
                "transport_config": transport_config
            }
        )
        
        # Connect and discover tools
        connection = create_mcp_connection(server.name, config)
        await connection.connect()
        
        tools_data = await connection.list_tools()
        discovered_tools = []
        
        # Process each discovered tool
        for tool_name, tool_info in tools_data.items():
            # Check if tool already exists
            existing_mcp_tool = db.query(MCPTool).join(Tool).filter(
                MCPTool.mcp_server_id == server_id,
                MCPTool.mcp_tool_name == tool_name
            ).first()
            
            # Create schema hash for change detection
            schema_str = json.dumps(tool_info.get("inputSchema", {}), sort_keys=True)
            schema_hash = hashlib.sha256(schema_str.encode()).hexdigest()
            
            if existing_mcp_tool:
                # Update existing tool if schema changed
                if existing_mcp_tool.schema_hash != schema_hash:
                    existing_mcp_tool.mcp_description = tool_info.get("description", "")
                    existing_mcp_tool.mcp_input_schema = tool_info.get("inputSchema", {})
                    existing_mcp_tool.mcp_metadata = tool_info
                    existing_mcp_tool.schema_hash = schema_hash
                    existing_mcp_tool.last_schema_update = datetime.now(timezone.utc)
                    existing_mcp_tool.last_verified_at = datetime.now(timezone.utc)
                    existing_mcp_tool.is_available = True
                
                discovered_tools.append(existing_mcp_tool)
            else:
                # Create new tool
                from models.tool import ToolStatus, ToolCategory
                
                logger.info(f"Creating new MCP tool '{tool_name}' for server '{server.name}' (org: {server.organization_id})")
                
                new_tool = Tool(
                    name=f"{server.name}_{tool_name}",
                    slug=f"{server.slug}_{tool_name.replace(' ', '_').lower()}",
                    description=tool_info.get("description", f"Tool from {server.name} MCP server"),
                    tool_type=ToolType.MCP,
                    category=ToolCategory.INTEGRATION,  # Default category for MCP tools
                    status=ToolStatus.ACTIVE,  # Use status instead of is_active
                    input_schema=tool_info.get("inputSchema", {}),
                    output_schema={"type": "object"},  # Default output schema
                    is_enabled=True,  # Use is_enabled instead of is_active
                    organization_id=server.organization_id,  # Set the organization from the MCP server
                    is_public=False  # MCP tools are private to the organization by default
                )
                db.add(new_tool)
                db.flush()  # Get the tool ID
                
                logger.debug(f"Created tool with ID {new_tool.id} and org_id {new_tool.organization_id}")
                
                # Create MCP tool mapping
                mcp_tool = MCPTool(
                    tool_id=new_tool.id,
                    mcp_server_id=server_id,
                    mcp_tool_name=tool_name,
                    mcp_tool_version=tool_info.get("version"),
                    discovered_at=datetime.now(timezone.utc),
                    last_verified_at=datetime.now(timezone.utc),
                    is_available=True,
                    mcp_description=tool_info.get("description", ""),
                    mcp_input_schema=tool_info.get("inputSchema", {}),
                    mcp_metadata=tool_info,
                    schema_hash=schema_hash,
                    last_schema_update=datetime.now(timezone.utc)
                )
                db.add(mcp_tool)
                discovered_tools.append(mcp_tool)
        
        # Update server discovery info
        server.last_tool_discovery = datetime.now(timezone.utc)
        server.discovered_tool_count = len(discovered_tools)
        server.status = MCPServerStatusEnum.CONNECTED
        db.commit()
        
        # Close connection
        await connection.disconnect()
        
        return discovered_tools
        
    except Exception as e:
        import traceback
        logger.error(
            "Failed to discover tools from MCP server",
            server_id=str(server_id),
            server_name=server.name,
            error=str(e),
            traceback=traceback.format_exc()
        )
        server.status = MCPServerStatusEnum.ERROR
        server.consecutive_failures += 1
        db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tool discovery failed: {str(e)}"
        )


@router.get("/{server_id}/tools", response_model=List[MCPToolResponse])
async def list_mcp_server_tools(
    server_id: UUID,
    is_available: Optional[bool] = Query(None, description="Filter by availability"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List tools from a specific MCP server"""
    server = db.query(MCPServerConfig).filter(MCPServerConfig.id == server_id).first()
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="MCP server not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(server.organization_id), current_user, db)
    
    query = db.query(MCPTool).filter(MCPTool.mcp_server_id == server_id)
    
    if is_available is not None:
        query = query.filter(MCPTool.is_available == is_available)
    
    tools = query.all()
    return tools


@router.patch("/{server_id}/status", response_model=MCPServerResponse)
async def update_mcp_server_status(
    server_id: UUID,
    status_data: MCPServerStatus,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update MCP server status"""
    server = db.query(MCPServerConfig).filter(MCPServerConfig.id == server_id).first()
    if not server:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="MCP server not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(server.organization_id), current_user, db)
    
    # Update status
    server.status = status_data.status
    
    from datetime import datetime, timezone
    server.last_health_check = datetime.now(timezone.utc)
    
    if status_data.status == MCPServerStatusEnum.CONNECTED:
        server.consecutive_failures = 0
        server.last_connected_at = datetime.now(timezone.utc)
    elif status_data.status in [MCPServerStatusEnum.ERROR, MCPServerStatusEnum.DISCONNECTED]:
        server.consecutive_failures += 1
    
    db.commit()
    db.refresh(server)
    return server
