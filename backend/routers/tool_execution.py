from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from uuid import UUID
from pydantic import BaseModel

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access
from models.tool import Tool
from models.agent_tool import AgentTool
from models.project_tool import ProjectTool
from models.agent import Agent
from models.project import Project

router = APIRouter(prefix="/api/tool-execution", tags=["tool-execution"])


class ToolExecutionRequest(BaseModel):
    """Schema for tool execution requests"""
    tool_id: UUID
    agent_id: Optional[UUID] = None
    project_id: Optional[UUID] = None
    parameters: Dict[str, Any]
    timeout_seconds: Optional[int] = None


class ToolExecutionResponse(BaseModel):
    """Schema for tool execution responses"""
    success: bool
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    execution_time_ms: int
    cost_cents: int = 0
    tool_id: UUID
    agent_id: Optional[UUID] = None
    project_id: Optional[UUID] = None


@router.post("/execute", response_model=ToolExecutionResponse)
async def execute_tool(
    execution_request: ToolExecutionRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Execute a tool with the provided parameters"""
    # Get the tool
    tool = db.query(Tool).filter(Tool.id == execution_request.tool_id).first()
    if not tool:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found")
    
    # Check if tool is available
    if not tool.is_available():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Tool is not available for execution"
        )
    
    # Validate agent access if agent_id is provided
    agent = None
    if execution_request.agent_id:
        agent = db.query(Agent).filter(Agent.id == execution_request.agent_id).first()
        if not agent:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
        
        await require_organization_access(str(agent.organization_id), current_user, db)
        
        # Check if agent has access to the tool
        agent_tool = db.query(AgentTool).filter(
            AgentTool.agent_id == execution_request.agent_id,
            AgentTool.tool_id == execution_request.tool_id,
            AgentTool.is_enabled == True
        ).first()
        if not agent_tool:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, 
                detail="Agent does not have access to this tool"
            )
    
    # Validate project access if project_id is provided
    project = None
    if execution_request.project_id:
        project = db.query(Project).filter(Project.id == execution_request.project_id).first()
        if not project:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
        
        await require_organization_access(str(project.organization_id), current_user, db)
        
        # Check if project has access to the tool
        project_tool = db.query(ProjectTool).filter(
            ProjectTool.project_id == execution_request.project_id,
            ProjectTool.tool_id == execution_request.tool_id,
            ProjectTool.is_enabled == True
        ).first()
        if not project_tool:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, 
                detail="Project does not have access to this tool"
            )
    
    # Check tool access permissions for organization if neither agent nor project specified
    if not execution_request.agent_id and not execution_request.project_id:
        if not tool.is_public and tool.organization_id:
            await require_organization_access(str(tool.organization_id), current_user, db)
    
    # TODO: Implement actual tool execution based on tool type
    # This is a placeholder implementation
    from datetime import datetime
    start_time = datetime.now()
    
    try:
        # Simulate tool execution
        if tool.tool_type.value == "built_in":
            result = await execute_builtin_tool(tool, execution_request.parameters, db)
        elif tool.tool_type.value == "mcp":
            result = await execute_mcp_tool(tool, execution_request.parameters)
        else:
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail=f"Tool type {tool.tool_type.value} is not yet supported"
            )
        
        success = True
        error = None
        
    except Exception as e:
        result = None
        success = False
        error = str(e)
    
    # Calculate execution time
    end_time = datetime.now()
    execution_time_ms = int((end_time - start_time).total_seconds() * 1000)
    
    # Update usage statistics
    cost_cents = 0  # TODO: Calculate actual cost based on tool pricing
    
    # Update tool usage stats
    tool.total_uses += 1
    if success:
        tool.successful_uses += 1
    else:
        tool.failed_uses += 1
    
    # Update average execution time
    if tool.average_execution_time_ms is None:
        tool.average_execution_time_ms = execution_time_ms
    else:
        total_time = tool.average_execution_time_ms * (tool.total_uses - 1) + execution_time_ms
        tool.average_execution_time_ms = total_time // tool.total_uses
    
    tool.last_used_at = datetime.now()
    
    # Update agent tool stats if applicable
    if agent and execution_request.agent_id:
        agent_tool = db.query(AgentTool).filter(
            AgentTool.agent_id == execution_request.agent_id,
            AgentTool.tool_id == execution_request.tool_id,
            AgentTool.is_enabled == True
        ).first()
        if agent_tool:
            agent_tool.update_usage_stats(execution_time_ms, success, cost_cents)
    
    # Update project tool stats if applicable
    if project and execution_request.project_id:
        # TODO: Update project tool stats (method needs to be implemented)
        pass
    
    db.commit()
    
    return ToolExecutionResponse(
        success=success,
        result=result,
        error=error,
        execution_time_ms=execution_time_ms,
        cost_cents=cost_cents,
        tool_id=execution_request.tool_id,
        agent_id=execution_request.agent_id,
        project_id=execution_request.project_id
    )


async def execute_builtin_tool(tool: Tool, parameters: Dict[str, Any], db: Session = None) -> Dict[str, Any]:
    """Execute a built-in tool"""
    try:
        # Get the built-in tool details
        from models.tool import BuiltInTool
        
        # In a real implementation, we would get this from the database session
        # For now, we'll import the tool class directly
        if tool.slug == "web-fetch":
            from finalboss.builtin_tools.web_fetch import WebFetchTool
            
            # Create tool instance with configuration and database session
            tool_config = tool.default_config or {}
            web_fetch_tool = WebFetchTool(config=tool_config, db_session=db)
            
            # Execute the tool
            result = await web_fetch_tool.execute(parameters)
            return result
        elif tool.slug == "web-search":
            from finalboss.builtin_tools.web_search import WebSearchTool
            
            # Create tool instance with configuration and database session
            tool_config = tool.default_config or {}
            web_search_tool = WebSearchTool(config=tool_config, db_session=db)
            
            # Execute the tool
            result = await web_search_tool.execute(parameters)
            return result
        else:
            # For other built-in tools, we would dynamically import based on the BuiltInTool configuration
            return {
                "success": False,
                "error": f"Built-in tool '{tool.slug}' implementation not found (slug: {tool.slug})",
                "execution_time_ms": 0
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": f"Error executing built-in tool: {str(e)}",
            "execution_time_ms": 0
        }


async def execute_mcp_tool(tool: Tool, parameters: Dict[str, Any]) -> Dict[str, Any]:
    """Execute an MCP tool"""
    # TODO: Implement MCP tool execution
    # This would communicate with the MCP server to execute the tool
    from datetime import datetime
    return {
        "message": f"MCP tool {tool.name} executed successfully", 
        "parameters": parameters,
        "timestamp": datetime.now().isoformat()
    }


@router.get("/tools/{tool_id}/schema")
async def get_tool_execution_schema(
    tool_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get the input schema for a tool to help with execution parameter validation"""
    tool = db.query(Tool).filter(Tool.id == tool_id).first()
    if not tool:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found")
    
    # Check access permissions
    if not tool.is_public and tool.organization_id:
        await require_organization_access(str(tool.organization_id), current_user, db)
    
    return {
        "tool_id": str(tool.id),
        "tool_name": tool.name,
        "input_schema": tool.input_schema,
        "output_schema": tool.output_schema,
        "config_schema": tool.config_schema,
        "default_config": tool.default_config,
        "requires_auth": tool.requires_auth,
        "timeout_seconds": tool.timeout_seconds,
        "estimated_cost_per_use": tool.estimated_cost_per_use
    }
