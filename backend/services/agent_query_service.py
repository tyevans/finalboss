"""
Service for handling agent queries with specific inference backends.
"""

import time
import asyncio
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from uuid import UUID
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc

from models.agent import Agent
from models.inference_backend import InferenceBackend
from models.agent_query import AgentQuery, QueryStatus
from schemas.agent_query import AgentQueryRequest, AgentQueryResponse, AgentQueryStats, AgentQueryHistory
from services.inference_service import InferenceService


class AgentQueryService:
    """Service for querying agents with specific inference backends."""
    
    def __init__(self, db: Session):
        self.db = db
        self.inference_service = InferenceService(db)
    
    async def query_agent(
        self, 
        agent_id: UUID, 
        request: AgentQueryRequest, 
        organization_id: UUID
    ) -> AgentQueryResponse:
        """
        Query an agent with a specific message, optionally using a specific inference backend.
        """
        # Get the agent
        agent = self.db.query(Agent).filter(
            Agent.id == agent_id,
            Agent.organization_id == organization_id,
            Agent.is_active == True
        ).first()
        
        if not agent:
            raise ValueError("Agent not found or not active")
        
        # Determine which inference backend to use
        backend_id = request.inference_backend_id or agent.inference_backend_id
        if not backend_id:
            raise ValueError("No inference backend specified for agent")
        
        # Get the inference backend
        backend = self.db.query(InferenceBackend).filter(
            InferenceBackend.id == backend_id,
            InferenceBackend.organization_id == organization_id
        ).first()
        
        if not backend:
            raise ValueError("Inference backend not found")
        
        if backend.status != "active":
            raise ValueError(f"Inference backend is not active (status: {backend.status})")
        
        # Create query record
        query_record = AgentQuery(
            agent_id=agent_id,
            inference_backend_id=backend_id,
            organization_id=organization_id,
            message=request.message,
            context=request.context,
            max_tokens=request.max_tokens,
            temperature=request.temperature,
            stream=str(request.stream).lower(),
            status=QueryStatus.PENDING,
            query_metadata={}
        )
        
        self.db.add(query_record)
        self.db.commit()
        self.db.refresh(query_record)
        
        try:
            # Update status to processing
            query_record.status = QueryStatus.PROCESSING
            query_record.started_at = datetime.now(timezone.utc)
            self.db.commit()
            
            # Process the query (this would integrate with the actual inference backend)
            start_time = time.time()
            response_text, tokens_used, cost = await self.inference_service.process_query(
                agent, backend, request
            )
            end_time = time.time()
            
            # Update query record with success
            processing_time_ms = int((end_time - start_time) * 1000)
            query_record.status = QueryStatus.SUCCESS
            query_record.response = response_text
            query_record.processing_time_ms = processing_time_ms
            query_record.tokens_used = tokens_used
            query_record.cost = cost
            query_record.completed_at = datetime.now(timezone.utc)
            
            # Update agent statistics
            agent.total_requests += 1
            agent.successful_requests += 1
            agent.last_activity_at = datetime.now(timezone.utc)
            
            # Update backend statistics
            backend.total_requests += 1
            backend.successful_requests += 1
            backend.last_used_at = datetime.now(timezone.utc)
            if backend.total_tokens_used is not None and tokens_used:
                backend.total_tokens_used += tokens_used
            
            self.db.commit()
            
            # Return response
            return AgentQueryResponse(
                query_id=query_record.id,
                agent_id=agent_id,
                inference_backend_id=backend_id,
                message=request.message,
                response=response_text,
                context=request.context,
                metadata=query_record.query_metadata,
                processing_time_ms=processing_time_ms,
                tokens_used=tokens_used,
                cost=cost,
                created_at=query_record.created_at,
                completed_at=query_record.completed_at
            )
            
        except Exception as e:
            # Update query record with error
            query_record.status = QueryStatus.ERROR
            query_record.error_message = str(e)
            query_record.error_type = type(e).__name__
            query_record.completed_at = datetime.now(timezone.utc)
            
            # Update agent statistics
            agent.total_requests += 1
            agent.failed_requests += 1
            
            # Update backend statistics
            backend.total_requests += 1
            backend.failed_requests += 1
            
            self.db.commit()
            raise
    
    def get_agent_query_history(
        self, 
        agent_id: UUID, 
        organization_id: UUID,
        limit: int = 50,
        offset: int = 0
    ) -> list[AgentQueryHistory]:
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
    
    async def cleanup(self):
        """Clean up resources."""
        if hasattr(self, 'inference_service'):
            await self.inference_service.cleanup()
