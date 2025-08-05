"""Extractors module for web fetch content processing."""

from .base import BaseExtractor
from .text import TextExtractor
from .smart_text import SmartTextExtractor
from .wikipedia import WikipediaExtractor
from .summarizer import Summarizer

__all__ = [
    'BaseExtractor',
    'TextExtractor', 
    'SmartTextExtractor',
    'WikipediaExtractor',
    'Summarizer'
]

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from bs4 import BeautifulSoup


class BaseExtractor(ABC):
    """
    Abstract base class for content extractors.
    
    All extractors should inherit from this class and implement the extract method.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None, db_session: Optional[Any] = None):
        """
        Initialize the extractor with optional configuration.
        
        Args:
            config: Optional configuration dictionary
            db_session: Optional database session for AI-powered operations
        """
        self.config = config or {}
        self.db_session = db_session
    
    @abstractmethod
    async def extract(self, content: str, url: str, content_type: str) -> str:
        """
        Extract content from the given input.
        
        Args:
            content: The raw content (HTML, text, etc.)
            url: The source URL for context
            content_type: The content type of the input
            
        Returns:
            Extracted content as a string
            
        Raises:
            RuntimeError: If extraction fails
        """
        pass
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the name of this extractor."""
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """Return a description of what this extractor does."""
        pass
    
    def can_handle(self, content_type: str, url: str) -> bool:
        """
        Check if this extractor can handle the given content type and URL.
        
        Args:
            content_type: The content type to check
            url: The URL to check
            
        Returns:
            True if this extractor can handle the content
        """
        return True  # Default implementation accepts everything
    
    def _clean_text(self, text: str) -> str:
        """
        Clean up text by removing extra whitespace and formatting.
        
        Args:
            text: Text to clean
            
        Returns:
            Cleaned text
        """
        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        return ' '.join(chunk for chunk in chunks if chunk)
    
    def _parse_html(self, html_content: str) -> BeautifulSoup:
        """
        Parse HTML content using BeautifulSoup.
        
        Args:
            html_content: HTML content to parse
            
        Returns:
            BeautifulSoup object
        """
        return BeautifulSoup(html_content, 'html.parser')
    
    def _remove_unwanted_elements(self, soup: BeautifulSoup) -> None:
        """
        Remove unwanted elements from the soup in-place.
        
        Args:
            soup: BeautifulSoup object to clean
        """
        # Remove script and style elements
        for script in soup(["script", "style"]):
            script.decompose()
