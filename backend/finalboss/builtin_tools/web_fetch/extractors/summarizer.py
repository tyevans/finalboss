"""Content summarizer using AI for large content."""

from typing import Dict, Any, Optional
from .base import BaseExtractor


class Summarizer(BaseExtractor):
    """
    AI-powered content summarizer for large content.
    
    This extractor uses AI to summarize content when it's too large
    for direct consumption by LLMs.
    """
    
    @property
    def name(self) -> str:
        return "summary"
    
    @property
    def description(self) -> str:
        return "Summarize content using AI"
    
    def can_handle(self, content_type: str, url: str) -> bool:
        """Check if this extractor can handle the content type."""
        # Requires database session for AI operations
        return self.db_session is not None
    
    async def extract(self, content: str, url: str, content_type: str) -> str:
        """
        Summarize content using the default inference backend.
        
        Args:
            content: The content to summarize
            url: The source URL for context
            content_type: The content type
            
        Returns:
            Summarized content string
            
        Raises:
            RuntimeError: If summarization fails
        """
        if not self.db_session:
            raise RuntimeError("Database session required for summarization")
        
        # Import here to avoid circular imports
        from models.inference_backend import InferenceBackend
        from services.inference_service import InferenceService
        from models.agent import Agent
        from schemas.agent_query import AgentQueryRequest
        
        # Get the default inference backend for summarization
        default_backend = self.db_session.query(InferenceBackend).filter(
            InferenceBackend.is_default == True,
            InferenceBackend.status == "active"
        ).first()
        
        if not default_backend:
            # Fall back to any active backend
            default_backend = self.db_session.query(InferenceBackend).filter(
                InferenceBackend.status == "active"
            ).first()
        
        if not default_backend:
            raise RuntimeError("No active inference backend available for summarization")
        
        # Create a temporary agent for summarization
        temp_agent = Agent(
            name="WebFetch Summarizer",
            description="Temporary agent for summarizing web content",
            config={"system_prompt": "You are an expert at summarizing web content. Provide clear, concise summaries that capture the key information."}
        )
        
        # Prepare the summarization request
        summary_prompt = f"""Please provide a concise summary of the following web content from {url}:

{content[:8000]}  # Limit content to avoid token limits

Focus on:
- Main topic and key points
- Important facts or data
- Actionable information
- Overall conclusion or takeaways

Keep the summary under 500 words and make it informative and well-structured."""

        request = AgentQueryRequest(
            message=summary_prompt,
            temperature=0.3,  # Lower temperature for more focused summaries
            max_tokens=1000
        )
        
        # Use inference service to get summary
        inference_service = InferenceService(self.db_session)
        
        try:
            response_text, tokens_used, cost = await inference_service.process_query(
                temp_agent, default_backend, request
            )
            return response_text.strip()
        except Exception as e:
            raise RuntimeError(f"Summarization failed: {str(e)}")
