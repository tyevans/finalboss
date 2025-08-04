from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access
from schemas.mcp_server import (
    MCPServerCreate, MCPServerUpdate, MCPServerResponse, MCPServerStatus,
    MCPToolResponse
)
from models.mcp_server import MCPServerConfig, MCPTool, MCPServerStatus as MCPServerStatusEnum
from models.organization import Organization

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
    
    # Create the MCP server
    server = MCPServerConfig(**server_data.model_dump())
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
    return servers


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
    
    return server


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
    
    # TODO: Implement actual connection testing
    # This is a placeholder that simulates testing the connection
    try:
        # Simulate connection test
        from datetime import datetime, timezone
        server.last_health_check = datetime.now(timezone.utc)
        server.status = MCPServerStatusEnum.CONNECTED
        server.consecutive_failures = 0
        db.commit()
        
        return {
            "success": True,
            "message": "Connection successful",
            "response_time_ms": 150,
            "server_info": {
                "version": server.version,
                "supports_tools": server.supports_tools,
                "supports_resources": server.supports_resources,
                "supports_prompts": server.supports_prompts
            }
        }
    except Exception as e:
        server.status = MCPServerStatusEnum.ERROR
        server.consecutive_failures += 1
        db.commit()
        
        return {
            "success": False,
            "message": f"Connection failed: {str(e)}",
            "error_code": "CONNECTION_FAILED"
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
    
    # TODO: Implement actual tool discovery
    # This is a placeholder that simulates discovering tools
    discovered_tools = []
    
    # Update server discovery info
    from datetime import datetime, timezone
    server.last_tool_discovery = datetime.now(timezone.utc)
    server.discovered_tool_count = len(discovered_tools)
    db.commit()
    
    return discovered_tools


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
