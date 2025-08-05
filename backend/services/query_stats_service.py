"""
Service for handling agent query statistics and history.
"""

from typing import List
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc

from models.agent_query import AgentQuery, QueryStatus
from models.inference_backend import InferenceBackend
from schemas.agent_query import AgentQueryStats, AgentQueryHistory


class QueryStatsService:
    """Service for managing query statistics and history."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_agent_query_history(
        self, 
        agent_id: UUID, 
        organization_id: UUID,
        limit: int = 50,
        offset: int = 0
    ) -> List[AgentQueryHistory]:
        """Get query history for an agent."""
        queries = self.db.query(AgentQuery).options(
            joinedload(AgentQuery.inference_backend)
        ).filter(
            AgentQuery.agent_id == agent_id,
            AgentQuery.organization_id == organization_id
        ).order_by(desc(AgentQuery.created_at)).offset(offset).limit(limit).all()
        
        return [
            AgentQueryHistory(
                query_id=query.id,
                message=query.message,
                response=query.response or "",
                inference_backend_id=query.inference_backend_id,
                inference_backend_name=query.inference_backend.name if query.inference_backend else "Unknown",
                processing_time_ms=query.processing_time_ms or 0,
                tokens_used=query.tokens_used,
                cost=query.cost,
                created_at=query.created_at,
                status=query.status.value
            )
            for query in queries
        ]
    
    def get_agent_query_stats(self, agent_id: UUID, organization_id: UUID) -> AgentQueryStats:
        """Get query statistics for an agent."""
        total_queries = self.db.query(AgentQuery).filter(
            AgentQuery.agent_id == agent_id,
            AgentQuery.organization_id == organization_id
        ).count()
        
        successful_queries = self.db.query(AgentQuery).filter(
            AgentQuery.agent_id == agent_id,
            AgentQuery.organization_id == organization_id,
            AgentQuery.status == QueryStatus.SUCCESS
        ).count()
        
        failed_queries = self.db.query(AgentQuery).filter(
            AgentQuery.agent_id == agent_id,
            AgentQuery.organization_id == organization_id,
            AgentQuery.status == QueryStatus.ERROR
        ).count()
        
        # Get average processing time
        avg_time_result = self.db.query(AgentQuery.processing_time_ms).filter(
            AgentQuery.agent_id == agent_id,
            AgentQuery.organization_id == organization_id,
            AgentQuery.status == QueryStatus.SUCCESS,
            AgentQuery.processing_time_ms.isnot(None)
        ).all()
        
        avg_processing_time = 0.0
        if avg_time_result:
            avg_processing_time = sum(row[0] for row in avg_time_result) / len(avg_time_result)
        
        # Get total tokens and cost
        tokens_cost_result = self.db.query(
            AgentQuery.tokens_used, 
            AgentQuery.cost
        ).filter(
            AgentQuery.agent_id == agent_id,
            AgentQuery.organization_id == organization_id,
            AgentQuery.status == QueryStatus.SUCCESS
        ).all()
        
        total_tokens = sum(row[0] for row in tokens_cost_result if row[0])
        total_cost = sum(row[1] for row in tokens_cost_result if row[1])
        
        # Get queries by backend
        backend_queries = self.db.query(
            InferenceBackend.name,
            AgentQuery.id
        ).join(AgentQuery, InferenceBackend.id == AgentQuery.inference_backend_id).filter(
            AgentQuery.agent_id == agent_id,
            AgentQuery.organization_id == organization_id
        ).all()
        
        queries_by_backend = {}
        for backend_name, _ in backend_queries:
            queries_by_backend[backend_name] = queries_by_backend.get(backend_name, 0) + 1
        
        # Get last query time
        last_query = self.db.query(AgentQuery).filter(
            AgentQuery.agent_id == agent_id,
            AgentQuery.organization_id == organization_id
        ).order_by(desc(AgentQuery.created_at)).first()
        
        return AgentQueryStats(
            agent_id=agent_id,
            total_queries=total_queries,
            successful_queries=successful_queries,
            failed_queries=failed_queries,
            average_processing_time_ms=avg_processing_time,
            total_tokens_used=total_tokens,
            total_cost=total_cost,
            queries_by_backend=queries_by_backend,
            last_query_at=last_query.created_at if last_query else None
        )
