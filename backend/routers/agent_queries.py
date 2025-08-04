from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID

from database import get_db
from services.auth import get_current_user, CurrentUser, require_organization_access
from services.agent_query_service import AgentQueryService
from schemas.agent_query import (
    AgentQueryRequest, AgentQueryResponse, AgentQueryHistory, AgentQueryStats
)

router = APIRouter(prefix="/api/agents", tags=["agent-queries"])


@router.post("/{agent_id}/query", response_model=AgentQueryResponse)
async def query_agent(
    agent_id: UUID,
    request: AgentQueryRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Query an agent with a specific message, optionally using a specific inference backend.
    """
    # Get the agent to check organization access
    from models.agent import Agent
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    # Check organization access
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    # Process the query
    service = AgentQueryService(db)
    try:
        response = await service.query_agent(agent_id, request, agent.organization_id)
        return response
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))


@router.get("/{agent_id}/query-history", response_model=List[AgentQueryHistory])
async def get_agent_query_history(
    agent_id: UUID,
    limit: int = Query(50, le=100),
    offset: int = Query(0, ge=0),
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get query history for an agent.
    """
    try:
        # Get the agent to check organization access
        from models.agent import Agent
        agent = db.query(Agent).filter(Agent.id == agent_id).first()
        if not agent:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
        
        # Check organization access
        await require_organization_access(str(agent.organization_id), current_user, db)
        
        # Get query history
        service = AgentQueryService(db)
        return service.get_agent_query_history(agent_id, agent.organization_id, limit, offset)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to get query history: {str(e)}")


@router.get("/{agent_id}/query-stats", response_model=AgentQueryStats)
async def get_agent_query_stats(
    agent_id: UUID,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get query statistics for an agent.
    """
    try:
        # Get the agent to check organization access
        from models.agent import Agent
        agent = db.query(Agent).filter(Agent.id == agent_id).first()
        if not agent:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
        
        # Check organization access
        await require_organization_access(str(agent.organization_id), current_user, db)
        
        # Get query stats
        service = AgentQueryService(db)
        return service.get_agent_query_stats(agent_id, agent.organization_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Failed to get query stats: {str(e)}")


@router.post("/{agent_id}/query-stream", response_model=AgentQueryResponse)
async def query_agent_stream(
    agent_id: UUID,
    request: AgentQueryRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Query an agent with streaming response.
    """
    # Force streaming mode
    request.stream = True
    
    # Get the agent to check organization access
    from models.agent import Agent
    agent = db.query(Agent).filter(Agent.id == agent_id).first()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    
    # Check organization access
    await require_organization_access(str(agent.organization_id), current_user, db)
    
    # Process the query
    service = AgentQueryService(db)
    try:
        response = await service.query_agent(agent_id, request, agent.organization_id)
        return response
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
