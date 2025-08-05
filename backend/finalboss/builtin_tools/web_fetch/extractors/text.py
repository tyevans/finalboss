"""Text extractor for basic HTML to text conversion."""

from typing import Dict, Any, Optional
from bs4 import BeautifulSoup, Tag
from .base import BaseExtractor


class TextExtractor(BaseExtractor):
    """
    Basic text extractor that converts HTML to plain text.
    
    This extractor removes HTML tags and extracts plain text content,
    suitable for general HTML-to-text conversion.
    """
    
    @property
    def name(self) -> str:
        return "text"
    
    @property
    def description(self) -> str:
        return "Extract plain text from HTML content"
    
    def can_handle(self, content_type: str, url: str) -> bool:
        """Check if this extractor can handle the content type."""
        return content_type.startswith('text/html') or content_type.startswith('application/xml')
    
    async def extract(self, content: str, url: str, content_type: str) -> str:
        """
        Extract plain text from HTML content using BeautifulSoup.
        
        Args:
            content: The HTML content to extract text from
            url: The source URL (for context)
            content_type: The content type
            
        Returns:
            Plain text content
            
        Raises:
            RuntimeError: If text extraction fails
        """
        try:
            soup = BeautifulSoup(content, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Get text and clean it up
            text = soup.get_text()
            
            # Clean up whitespace
            return self._clean_text(text)
            
        except Exception as e:
            raise RuntimeError(f"Failed to extract text from HTML: {str(e)}")
