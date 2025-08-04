"""
Tool management service for handling business logic related to tools.
"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from models.tool import Tool, ToolType, ToolStatus, BuiltInTool
from models.agent_tool import AgentTool
from models.project_tool import ProjectTool
from models.mcp_server import MCPServerConfig, MCPTool
from models.agent import Agent
from models.project import Project


class ToolService:
    """Service class for tool management operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_available_tools_for_agent(self, agent_id: UUID) -> List[Tool]:
        """Get all tools available to a specific agent"""
        # Get tools directly assigned to the agent
        agent_tools = self.db.query(Tool).join(AgentTool).filter(
            AgentTool.agent_id == agent_id,
            AgentTool.is_enabled == True,
            Tool.is_enabled == True,
            Tool.status == ToolStatus.ACTIVE
        ).all()
        
        # Get agent's organization for public tools
        agent = self.db.query(Agent).filter(Agent.id == agent_id).first()
        if not agent:
            return agent_tools
        
        # Get public tools
        public_tools = self.db.query(Tool).filter(
            Tool.is_public == True,
            Tool.is_enabled == True,
            Tool.status == ToolStatus.ACTIVE
        ).all()
        
        # Combine and deduplicate
        all_tools = {tool.id: tool for tool in agent_tools + public_tools}
        return list(all_tools.values())
    
    def get_available_tools_for_project(self, project_id: UUID) -> List[Tool]:
        """Get all tools available to a specific project"""
        # Get tools directly assigned to the project
        project_tools = self.db.query(Tool).join(ProjectTool).filter(
            ProjectTool.project_id == project_id,
            ProjectTool.is_enabled == True,
            Tool.is_enabled == True,
            Tool.status == ToolStatus.ACTIVE
        ).all()
        
        # Get project's organization for public tools
        project = self.db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return project_tools
        
        # Get public tools
        public_tools = self.db.query(Tool).filter(
            Tool.is_public == True,
            Tool.is_enabled == True,
            Tool.status == ToolStatus.ACTIVE
        ).all()
        
        # Combine and deduplicate
        all_tools = {tool.id: tool for tool in project_tools + public_tools}
        return list(all_tools.values())
    
    def assign_tool_to_agent(
        self, 
        agent_id: UUID, 
        tool_id: UUID, 
        assigned_by_user_id: UUID,
        config_overrides: Optional[Dict[str, Any]] = None,
        assignment_reason: Optional[str] = None
    ) -> AgentTool:
        """Assign a tool to an agent"""
        # Check if assignment already exists
        existing = self.db.query(AgentTool).filter(
            AgentTool.agent_id == agent_id,
            AgentTool.tool_id == tool_id
        ).first()
        
        if existing:
            raise ValueError("Tool is already assigned to this agent")
        
        # Create new assignment
        assignment = AgentTool(
            agent_id=agent_id,
            tool_id=tool_id,
            assigned_by_user_id=assigned_by_user_id,
            config_overrides=config_overrides,
            assignment_reason=assignment_reason
        )
        
        self.db.add(assignment)
        self.db.commit()
        self.db.refresh(assignment)
        
        return assignment
    
    def assign_tool_to_project(
        self,
        project_id: UUID,
        tool_id: UUID,
        assigned_by_user_id: UUID,
        config_overrides: Optional[Dict[str, Any]] = None,
        assignment_reason: Optional[str] = None,
        auto_assign_to_agents: bool = True
    ) -> ProjectTool:
        """Assign a tool to a project"""
        # Check if assignment already exists
        existing = self.db.query(ProjectTool).filter(
            ProjectTool.project_id == project_id,
            ProjectTool.tool_id == tool_id
        ).first()
        
        if existing:
            raise ValueError("Tool is already assigned to this project")
        
        # Create new assignment
        assignment = ProjectTool(
            project_id=project_id,
            tool_id=tool_id,
            assigned_by_user_id=assigned_by_user_id,
            config_overrides=config_overrides,
            assignment_reason=assignment_reason,
            auto_assign_to_agents=auto_assign_to_agents
        )
        
        self.db.add(assignment)
        self.db.commit()
        
        # If auto_assign_to_agents is True, assign to all project agents
        if auto_assign_to_agents:
            self._auto_assign_tool_to_project_agents(project_id, tool_id, assigned_by_user_id)
        
        self.db.refresh(assignment)
        return assignment
    
    def _auto_assign_tool_to_project_agents(
        self, 
        project_id: UUID, 
        tool_id: UUID, 
        assigned_by_user_id: UUID
    ):
        """Automatically assign a tool to all agents in a project"""
        # Get all agents in the project
        from models.project_agent import ProjectAgent
        project_agents = self.db.query(ProjectAgent).filter(
            ProjectAgent.project_id == project_id,
            ProjectAgent.is_active == True
        ).all()
        
        for project_agent in project_agents:
            # Check if agent already has this tool
            existing = self.db.query(AgentTool).filter(
                AgentTool.agent_id == project_agent.agent_id,
                AgentTool.tool_id == tool_id
            ).first()
            
            if not existing:
                # Create agent tool assignment
                agent_assignment = AgentTool(
                    agent_id=project_agent.agent_id,
                    tool_id=tool_id,
                    assigned_by_user_id=assigned_by_user_id,
                    assignment_reason=f"Auto-assigned from project {project_id}"
                )
                self.db.add(agent_assignment)
        
        self.db.commit()
    
    def create_builtin_tool(
        self,
        name: str,
        slug: str,
        implementation_class: str,
        module_path: str,
        description: Optional[str] = None,
        organization_id: Optional[UUID] = None,
        **kwargs
    ) -> Tool:
        """Create a new built-in tool with its implementation details"""
        # Create the base tool
        tool = Tool(
            name=name,
            slug=slug,
            description=description,
            tool_type=ToolType.BUILT_IN,
            organization_id=organization_id,
            **kwargs
        )
        
        self.db.add(tool)
        self.db.flush()  # Get the tool ID
        
        # Create the built-in tool details
        builtin_tool = BuiltInTool(
            tool_id=tool.id,
            implementation_class=implementation_class,
            module_path=module_path
        )
        
        self.db.add(builtin_tool)
        self.db.commit()
        self.db.refresh(tool)
        
        return tool
    
    def discover_mcp_tools(self, server_id: UUID) -> List[MCPTool]:
        """Discover tools from an MCP server and create Tool entries for them"""
        server = self.db.query(MCPServerConfig).filter(MCPServerConfig.id == server_id).first()
        if not server:
            raise ValueError("MCP server not found")
        
        # TODO: Implement actual MCP server communication
        # This is a placeholder that would connect to the MCP server
        # and discover available tools
        
        discovered_tools = []
        
        # Update server discovery info
        server.last_tool_discovery = datetime.now(timezone.utc)
        server.discovered_tool_count = len(discovered_tools)
        self.db.commit()
        
        return discovered_tools
    
    def validate_tool_parameters(self, tool_id: UUID, parameters: Dict[str, Any]) -> bool:
        """Validate parameters against a tool's input schema"""
        tool = self.db.query(Tool).filter(Tool.id == tool_id).first()
        if not tool:
            raise ValueError("Tool not found")
        
        if not tool.input_schema:
            return True  # No schema to validate against
        
        # TODO: Implement JSON schema validation
        # This would validate the parameters against the tool's input schema
        return True
    
    def get_tool_usage_stats(self, tool_id: UUID) -> Dict[str, Any]:
        """Get comprehensive usage statistics for a tool"""
        tool = self.db.query(Tool).filter(Tool.id == tool_id).first()
        if not tool:
            raise ValueError("Tool not found")
        
        # Get agent assignments count
        agent_assignments = self.db.query(AgentTool).filter(
            AgentTool.tool_id == tool_id
        ).count()
        
        # Get project assignments count
        project_assignments = self.db.query(ProjectTool).filter(
            ProjectTool.tool_id == tool_id
        ).count()
        
        # Get unique users count (through agent/project assignments)
        unique_agents = self.db.query(AgentTool.agent_id).filter(
            AgentTool.tool_id == tool_id
        ).distinct().count()
        
        return {
            "tool_id": str(tool_id),
            "tool_name": tool.name,
            "total_uses": tool.total_uses,
            "successful_uses": tool.successful_uses,
            "failed_uses": tool.failed_uses,
            "success_rate": tool.success_rate,
            "failure_rate": tool.failure_rate,
            "average_execution_time_ms": tool.average_execution_time_ms,
            "agent_assignments": agent_assignments,
            "project_assignments": project_assignments,
            "unique_agents_using": unique_agents,
            "last_used_at": tool.last_used_at.isoformat() if tool.last_used_at else None,
            "created_at": tool.created_at.isoformat() if tool.created_at else None
        }
    
    def update_tool_usage(
        self, 
        tool_id: UUID, 
        execution_time_ms: int, 
        success: bool, 
        cost_cents: int = 0
    ):
        """Update tool usage statistics"""
        tool = self.db.query(Tool).filter(Tool.id == tool_id).first()
        if not tool:
            raise ValueError("Tool not found")
        
        tool.total_uses += 1
        if success:
            tool.successful_uses += 1
        else:
            tool.failed_uses += 1
        
        # Update average execution time
        if tool.average_execution_time_ms is None:
            tool.average_execution_time_ms = execution_time_ms
        else:
            # Calculate running average
            total_time = tool.average_execution_time_ms * (tool.total_uses - 1) + execution_time_ms
            tool.average_execution_time_ms = total_time // tool.total_uses
        
        tool.last_used_at = datetime.now(timezone.utc)
        
        self.db.commit()


def get_tool_service(db: Session) -> ToolService:
    """Dependency injection function for ToolService"""
    return ToolService(db)
