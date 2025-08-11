from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
from uuid import UUID
import logging

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access
from schemas.tool import (
    AgentToolAssignmentCreate, AgentToolAssignmentUpdate, AgentToolAssignmentResponse
)
from models.agent_tool import AgentTool
from models.agent import Agent
from models.tool import Tool

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/agent-tools", tags=["agent-tools"])


@router.post("/", response_model=AgentToolAssignmentResponse, status_code=status.HTTP_201_CREATED)
async def assign_tool_to_agent(
    assignment_data: AgentToolAssignmentCreate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Assign a tool to an agent"""
    logger.debug(f"User {current_user.username} (ID: {current_user.db_user.id}) attempting to assign tool {assignment_data.tool_id} to agent {assignment_data.agent_id}")
    
    # Check if agent exists and user has access
    agent = db.query(Agent).filter(Agent.id == assignment_data.agent_id).first()
    if not agent:
        logger.warning(f"Agent {assignment_data.agent_id} not found for user {current_user.username}")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    logger.debug(f"Agent {agent.id} belongs to organization {agent.organization_id}")
    logger.debug(f"Checking organization access for user {current_user.username} to organization {agent.organization_id}")
    
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    logger.debug(f"User {current_user.username} has access to organization {agent.organization_id}")
    
    # Check if tool exists
    tool = db.query(Tool).filter(Tool.id == assignment_data.tool_id).first()
    if not tool:
        logger.warning(f"Tool {assignment_data.tool_id} not found")
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found")
    
    # Check if tool is accessible (public or same organization)
    logger.debug(f"Tool {tool.id} - is_public: {tool.is_public}, organization_id: {tool.organization_id}")
    if not tool.is_public and tool.organization_id != agent.organization_id:
        logger.warning(f"Tool {tool.id} not accessible to organization {agent.organization_id} (tool org: {tool.organization_id}, is_public: {tool.is_public})")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Tool is not accessible to this agent's organization"
        )
    
    # Check if assignment already exists
    existing_assignment = db.query(AgentTool).filter(
        AgentTool.agent_id == assignment_data.agent_id,
        AgentTool.tool_id == assignment_data.tool_id
    ).first()
    if existing_assignment:
        logger.info(f"Tool {assignment_data.tool_id} already assigned to agent {assignment_data.agent_id}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Tool is already assigned to this agent"
        )
    
    # Create the assignment
    logger.info(f"Creating tool assignment: tool {assignment_data.tool_id} to agent {assignment_data.agent_id} by user {current_user.username}")
    assignment = AgentTool(
        **assignment_data.model_dump(),
        assigned_by_user_id=current_user.db_user.id
    )
    db.add(assignment)
    db.commit()
    db.refresh(assignment)
    logger.info(f"Successfully assigned tool {assignment_data.tool_id} to agent {assignment_data.agent_id}")
    
    # Load the tool relationship for the response
    db.refresh(assignment)
    assignment = db.query(AgentTool).options(joinedload(AgentTool.tool)).filter(AgentTool.id == assignment.id).first()
    
    return assignment


@router.get("/", response_model=List[AgentToolAssignmentResponse])
async def list_agent_tool_assignments(
    agent_id: Optional[UUID] = Query(None, description="Filter by agent ID"),
    tool_id: Optional[UUID] = Query(None, description="Filter by tool ID"),
    organization_id: Optional[UUID] = Query(None, description="Filter by organization ID"),
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    skip: int = Query(0, ge=0, description="Number of assignments to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Number of assignments to return"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List agent tool assignments with optional filtering"""
    query = db.query(AgentTool).options(joinedload(AgentTool.tool)).join(Agent)
    
    # Apply organization filter
    if organization_id:
        await require_organization_access(str(organization_id), current_user, db)
        query = query.filter(Agent.organization_id == organization_id)
    else:
        # Get all organizations the user has access to
        from models.user_organization import UserOrganization
        user_orgs = db.query(UserOrganization.organization_id).filter(
            UserOrganization.user_id == current_user.db_user.id
        ).subquery()
        query = query.filter(Agent.organization_id.in_(user_orgs))
    
    # Apply filters
    if agent_id:
        query = query.filter(AgentTool.agent_id == agent_id)
    if tool_id:
        query = query.filter(AgentTool.tool_id == tool_id)
    if is_enabled is not None:
        query = query.filter(AgentTool.is_enabled == is_enabled)
    
    # Apply pagination
    assignments = query.offset(skip).limit(limit).all()
    return assignments


@router.get("/{assignment_id}", response_model=AgentToolAssignmentResponse)
async def get_agent_tool_assignment(
    assignment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get agent tool assignment by ID"""
    assignment = db.query(AgentTool).options(joinedload(AgentTool.tool)).join(Agent).filter(AgentTool.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(assignment.agent.organization_id), current_user, db)
    
    return assignment


@router.put("/{assignment_id}", response_model=AgentToolAssignmentResponse)
async def update_agent_tool_assignment(
    assignment_id: UUID,
    assignment_data: AgentToolAssignmentUpdate,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update agent tool assignment"""
    assignment = db.query(AgentTool).options(joinedload(AgentTool.tool)).join(Agent).filter(AgentTool.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(assignment.agent.organization_id), current_user, db)
    
    # Update fields
    update_data = assignment_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(assignment, field, value)
    
    db.commit()
    db.refresh(assignment)
    return assignment


@router.delete("/{assignment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_tool_from_agent(
    assignment_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Remove tool assignment from agent"""
    assignment = db.query(AgentTool).join(Agent).filter(AgentTool.id == assignment_id).first()
    if not assignment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    
    # Check if user has access to the organization
    await require_organization_access(str(assignment.agent.organization_id), current_user, db)
    
    db.delete(assignment)
    db.commit()


@router.get("/agents/{agent_id}/tools", response_model=List[AgentToolAssignmentResponse])
async def list_agent_tools(
    agent_id: UUID,
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all tools assigned to a specific agent"""
    # Check if agent exists and user has access
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    query = db.query(AgentTool).options(joinedload(AgentTool.tool)).filter(AgentTool.agent_id == agent_id)
    
    if is_enabled is not None:
        query = query.filter(AgentTool.is_enabled == is_enabled)
    
    assignments = query.all()
    return assignments


@router.get("/tools/{tool_id}/agents", response_model=List[AgentToolAssignmentResponse])
async def list_tool_agents(
    tool_id: UUID,
    organization_id: Optional[UUID] = Query(None, description="Filter by organization ID"),
    is_enabled: Optional[bool] = Query(None, description="Filter by enabled status"),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List all agents that have a specific tool assigned"""
    # Check if tool exists
    tool = db.query(Tool).filter(Tool.id == tool_id).first()
    if not tool:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tool not found")
    
    query = db.query(AgentTool).options(joinedload(AgentTool.tool)).join(Agent).filter(AgentTool.tool_id == tool_id)
    
    # Apply organization filter
    if organization_id:
        await require_organization_access(str(organization_id), current_user, db)
        query = query.filter(Agent.organization_id == organization_id)
    else:
        # Get all organizations the user has access to
        from models.user_organization import UserOrganization
        user_orgs = db.query(UserOrganization.organization_id).filter(
            UserOrganization.user_id == current_user.db_user.id
        ).subquery()
        query = query.filter(Agent.organization_id.in_(user_orgs))
    
    if is_enabled is not None:
        query = query.filter(AgentTool.is_enabled == is_enabled)
    
    assignments = query.all()
    return assignments
