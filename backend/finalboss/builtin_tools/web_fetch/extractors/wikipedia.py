"""Wikipedia-specific content extractor."""

from typing import Dict, Any, Optional
from bs4 import BeautifulSoup, Tag
from .base import BaseExtractor


class WikipediaExtractor(BaseExtractor):
    """
    Specialized extractor for Wikipedia pages.
    
    This extractor knows how to extract the main article content from Wikipedia
    pages while removing navigation, infoboxes, and other non-content elements.
    """
    
    @property
    def name(self) -> str:
        return "wikipedia"
    
    @property
    def description(self) -> str:
        return "Extract main article content from Wikipedia pages"
    
    def can_handle(self, content_type: str, url: str) -> bool:
        """Check if this is a Wikipedia page."""
        return 'wikipedia.org' in url.lower()
    
    async def extract(self, content: str, url: str, content_type: str) -> str:
        """
        Extract content specifically from Wikipedia pages, focusing on the main article content.
        
        Args:
            content: The HTML content from Wikipedia
            url: The Wikipedia URL
            content_type: The content type
            
        Returns:
            Extracted Wikipedia article content
            
        Raises:
            RuntimeError: If extraction fails
        """
        try:
            soup = BeautifulSoup(content, 'html.parser')
            
            # Remove unwanted sections
            for element in soup(["script", "style", "nav", "footer", "aside"]):
                element.decompose()
            
            # Wikipedia-specific removals
            for selector in [
                '.navbox',                # Navigation boxes
                '.infobox',               # Infoboxes
                '.nav',                   # Navigation elements
                '.catlinks',              # Category links
                '.references',            # References section
                '.reflist',               # Reference lists
                '#References',            # References section by ID
                '#External_links',        # External links
                '#See_also',              # See also section
                '.mw-editsection',        # Edit section links
                '.mw-cite-backlink',      # Citation backlinks
                '.thumbinner',            # Image thumbnails (keep the caption text though)
            ]:
                for element in soup.select(selector):
                    element.decompose()
            
            # Get the main content area
            main_content = soup.find('div', {'id': 'mw-content-text'})
            if not main_content:
                main_content = soup.find('div', {'class': 'mw-parser-output'})
            if not main_content:
                # Fallback to body
                main_content = soup.find('body')
            
            if main_content:
                # Get the title
                title_elem = soup.find('h1', {'id': 'firstHeading'}) or soup.find('title')
                title = title_elem.get_text().strip() if title_elem else ""
                
                # Get the first few paragraphs (usually the most important content)
                if isinstance(main_content, Tag):
                    paragraphs = main_content.find_all('p')
                else:
                    paragraphs = soup.find_all('p')
                    
                content_parts = []
                
                if title:
                    content_parts.append(f"# {title}")
                
                # Extract meaningful paragraphs
                for p in paragraphs[:10]:  # Limit to first 10 paragraphs
                    text = p.get_text().strip()
                    if text and len(text) > 20:  # Skip very short paragraphs
                        content_parts.append(text)
                
                # Also include section headers for context
                if isinstance(main_content, Tag):
                    headers = main_content.find_all(['h2', 'h3'], limit=5)
                    for header in headers:
                        header_text = header.get_text().strip()
                        if header_text and '[edit]' not in header_text:
                            content_parts.append(f"## {header_text}")
                
                # Clean up and join
                result = '\n\n'.join(content_parts)
                
                # Clean up whitespace
                return self._clean_text(result)
            else:
                # Fallback to general text extraction
                text = soup.get_text()
                return self._clean_text(text)
                
        except Exception as e:
            # Fallback to general text extraction
            try:
                soup = BeautifulSoup(content, 'html.parser')
                text = soup.get_text()
                return self._clean_text(text)
            except Exception:
                raise RuntimeError(f"Wikipedia extraction failed: {str(e)}")
