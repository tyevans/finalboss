"""Auto mode processor for intelligent content extraction strategy selection."""

from typing import Dict, Any, Optional
from ..extractors import TextExtractor, SmartTextExtractor, WikipediaExtractor, Summarizer


class AutoModeProcessor:
    """
    Processor that automatically chooses the best extraction strategy based on content.
    
    This processor analyzes the content type, URL, and length to determine
    the optimal extraction strategy.
    """
    
    # Content length thresholds
    CONTEXT_LENGTH_WARNING_THRESHOLD = 50000  # 50k characters
    CONTEXT_LENGTH_HARD_LIMIT = 100000  # 100k characters
    
    def __init__(self, config: Optional[Dict[str, Any]] = None, db_session: Optional[Any] = None):
        """
        Initialize the auto mode processor.
        
        Args:
            config: Optional configuration dictionary
            db_session: Optional database session for AI-powered operations
        """
        self.config = config or {}
        self.db_session = db_session
        
        # Initialize extractors
        self.text_extractor = TextExtractor(config, db_session)
        self.smart_extractor = SmartTextExtractor(config, db_session)
        self.wikipedia_extractor = WikipediaExtractor(config, db_session)
        self.summarizer = Summarizer(config, db_session)
    
    async def process(self, content: str, url: str, content_type: str) -> str:
        """
        Automatically choose the best processing method based on content characteristics.
        
        Args:
            content: The content to process
            url: The source URL for context
            content_type: The content type
            
        Returns:
            Processed content optimized for LLM consumption
            
        Raises:
            RuntimeError: If processing fails
        """
        # Check if this is a Wikipedia page for special handling
        is_wikipedia = self.wikipedia_extractor.can_handle(content_type, url)
        
        # First, try to extract basic text to check length
        try:
            if is_wikipedia:
                text_content = await self.wikipedia_extractor.extract(content, url, content_type)
            else:
                text_content = await self.text_extractor.extract(content, url, content_type)
        except Exception:
            # If text extraction fails, truncate raw content
            if len(content) > self.CONTEXT_LENGTH_HARD_LIMIT:
                return content[:self.CONTEXT_LENGTH_HARD_LIMIT] + "... [Content truncated]"
            return content
        
        # Determine strategy based on content length
        content_length = len(text_content)
        
        if content_length <= self.CONTEXT_LENGTH_WARNING_THRESHOLD:
            # Content is small enough - use smart extraction if available, otherwise text
            if self.db_session and not is_wikipedia:
                try:
                    return await self.smart_extractor.extract(content, url, content_type)
                except Exception:
                    # Fallback to basic text extraction
                    return text_content
            else:
                return text_content
        
        elif content_length <= self.CONTEXT_LENGTH_HARD_LIMIT:
            # Content is moderate length - try smart extraction but with fallback
            if self.db_session and not is_wikipedia:
                try:
                    smart_content = await self.smart_extractor.extract(content, url, content_type)
                    # If smart extraction didn't significantly reduce size, use it
                    if len(smart_content) <= self.CONTEXT_LENGTH_WARNING_THRESHOLD:
                        return smart_content
                    # Otherwise fall back to text extraction
                    return text_content
                except Exception:
                    return text_content
            else:
                return text_content
        
        else:
            # Content is very long - must summarize or truncate
            if self.db_session:
                try:
                    return await self.summarizer.extract(text_content, url, content_type)
                except Exception:
                    # Fallback to truncation
                    return text_content[:self.CONTEXT_LENGTH_HARD_LIMIT] + "... [Content truncated]"
            else:
                # No AI available, truncate
                return text_content[:self.CONTEXT_LENGTH_HARD_LIMIT] + "... [Content truncated]"
