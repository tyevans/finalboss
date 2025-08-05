"""Smart text extractor using AI-guided content extraction."""

from typing import Dict, Any, Optional
from bs4 import BeautifulSoup, Tag
from .base import BaseExtractor


class SmartTextExtractor(BaseExtractor):
    """
    AI-powered text extractor that analyzes HTML structure to extract targeted content.
    
    This extractor uses AI to analyze the HTML structure and determine the best
    strategy for extracting the main content while avoiding navigation, ads, etc.
    """
    
    @property
    def name(self) -> str:
        return "smart_text"
    
    @property
    def description(self) -> str:
        return "Use AI to analyze structure and extract targeted text content"
    
    def can_handle(self, content_type: str, url: str) -> bool:
        """Check if this extractor can handle the content type."""
        # Requires database session for AI operations
        return (
            self.db_session is not None and 
            content_type.startswith('text/html')
        )
    
    async def extract(self, content: str, url: str, content_type: str) -> str:
        """
        Extract targeted text content using AI analysis of HTML structure.
        
        Args:
            content: The HTML content to analyze and extract from
            url: The source URL for context
            content_type: The content type
            
        Returns:
            Extracted targeted text content
            
        Raises:
            RuntimeError: If smart extraction fails
        """
        if not self.db_session:
            raise RuntimeError("Database session required for smart text extraction")
        
        try:
            soup = BeautifulSoup(content, 'html.parser')
            
            # Analyze the HTML structure
            structure_analysis = await self._analyze_html_structure(soup, url)
            
            # Get AI guidance on what to extract
            target_guidance = await self._get_extraction_guidance(structure_analysis, url)
            
            # Extract text based on AI guidance
            extracted_text = await self._extract_guided_text(soup, target_guidance)
            
            return self._clean_text(extracted_text)
            
        except Exception as e:
            raise RuntimeError(f"Smart text extraction failed: {str(e)}")
    
    async def _analyze_html_structure(self, soup: BeautifulSoup, url: str) -> str:
        """
        Analyze HTML structure to provide context for AI-guided extraction.
        
        Args:
            soup: BeautifulSoup object of the HTML
            url: Source URL for context
            
        Returns:
            Structure analysis as a string
        """
        structure_parts = []
        
        # Get title
        title = soup.find('title')
        if title:
            structure_parts.append(f"Title: {title.get_text().strip()}")
        
        # Analyze main content containers
        main_containers = []
        for tag in ['main', 'article', 'section']:
            elements = soup.find_all(tag)
            if elements:
                main_containers.append(f"{len(elements)} {tag} tag(s)")
        
        if main_containers:
            structure_parts.append(f"Main containers: {', '.join(main_containers)}")
        
        # Analyze divs with content-related classes/ids
        content_divs = []
        content_indicators = ['content', 'main', 'article', 'post', 'body', 'text', 'story']
        for div in soup.find_all('div'):
            div_class = ' '.join(div.get('class', []))
            div_id = div.get('id', '')
            for indicator in content_indicators:
                if indicator in div_class.lower() or indicator in div_id.lower():
                    content_divs.append(f"div.{div_class}" if div_class else f"div#{div_id}")
                    break
        
        if content_divs:
            structure_parts.append(f"Content divs: {', '.join(content_divs[:5])}")  # Limit to 5
        
        # Analyze navigation and sidebar elements (to potentially exclude)
        nav_elements = []
        nav_indicators = ['nav', 'navigation', 'menu', 'sidebar', 'aside', 'footer', 'header']
        for element in soup.find_all(['nav', 'aside', 'header', 'footer']):
            nav_elements.append(element.name)
        
        for div in soup.find_all('div'):
            div_class = ' '.join(div.get('class', []))
            div_id = div.get('id', '')
            for indicator in nav_indicators:
                if indicator in div_class.lower() or indicator in div_id.lower():
                    nav_elements.append(f"div.{div_class}" if div_class else f"div#{div_id}")
                    break
        
        if nav_elements:
            structure_parts.append(f"Navigation elements: {', '.join(set(nav_elements[:5]))}")
        
        # Count paragraphs and headers
        p_count = len(soup.find_all('p'))
        h_count = len(soup.find_all(['h1', 'h2', 'h3', 'h4', 'h5', 'h6']))
        structure_parts.append(f"Content stats: {p_count} paragraphs, {h_count} headers")
        
        return '\n'.join(structure_parts)
    
    async def _get_extraction_guidance(self, structure_analysis: str, url: str) -> str:
        """
        Get AI guidance on what elements to target for text extraction.
        
        Args:
            structure_analysis: HTML structure analysis
            url: Source URL for context
            
        Returns:
            Extraction guidance from AI
            
        Raises:
            RuntimeError: If AI guidance fails
        """
        if not self.db_session:
            raise RuntimeError("Database session required for AI guidance")
            
        # Import here to avoid circular imports
        from models.inference_backend import InferenceBackend
        from services.inference_service import InferenceService
        from models.agent import Agent
        from schemas.agent_query import AgentQueryRequest
        
        # Get the default inference backend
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
            raise RuntimeError("No active inference backend available for analysis")
        
        # Create a temporary agent for analysis
        temp_agent = Agent(
            name="HTML Structure Analyzer",
            description="Temporary agent for analyzing HTML structure for content extraction",
            config={"system_prompt": "You are an expert at analyzing HTML structure to identify the main content areas of web pages."}
        )
        
        # Prepare the analysis request
        guidance_prompt = f"""Analyze this HTML structure from {url} and provide specific guidance on what elements to target for extracting the main text content:

{structure_analysis}

Please respond with specific CSS selectors or element descriptions that would capture the main article/content text while avoiding navigation, ads, footers, etc. 

Format your response as a list of targeting strategies, like:
- "Target: article tag"
- "Target: div with class 'content' or 'main'"
- "Exclude: nav, footer, aside elements"
- "Target: main tag if present"

Be specific and prioritize the most likely containers for the actual article/content text."""

        request = AgentQueryRequest(
            message=guidance_prompt,
            temperature=0.2,  # Lower temperature for more focused analysis
            max_tokens=500
        )
        
        # Use inference service to get guidance
        inference_service = InferenceService(self.db_session)
        
        try:
            response_text, tokens_used, cost = await inference_service.process_query(
                temp_agent, default_backend, request
            )
            return response_text.strip()
        except Exception as e:
            raise RuntimeError(f"Failed to get AI guidance: {str(e)}")
    
    async def _extract_guided_text(self, soup: BeautifulSoup, guidance: str) -> str:
        """
        Extract text based on AI guidance.
        
        Args:
            soup: BeautifulSoup object of the HTML
            guidance: AI guidance on what to target
            
        Returns:
            Extracted text content
        """
        guidance_lower = guidance.lower()
        extracted_parts = []
        
        # Try to extract based on guidance
        try:
            # Look for specific element targeting in the guidance
            if 'article tag' in guidance_lower:
                articles = soup.find_all('article')
                for article in articles:
                    text = article.get_text()
                    if text.strip():
                        extracted_parts.append(text)
            
            if 'main tag' in guidance_lower:
                mains = soup.find_all('main')
                for main in mains:
                    text = main.get_text()
                    if text.strip():
                        extracted_parts.append(text)
            
            # Look for class/id targeting
            if 'content' in guidance_lower:
                # Find divs with content-related classes
                for div in soup.find_all('div'):
                    div_class = div.get('class', [])
                    div_id = div.get('id', '')
                    if isinstance(div_class, list):
                        class_str = ' '.join(div_class).lower()
                    else:
                        class_str = str(div_class).lower()
                    
                    if 'content' in class_str or 'content' in div_id.lower():
                        text = div.get_text()
                        if text.strip():
                            extracted_parts.append(text)
            
            # If no specific guidance worked, fall back to paragraph extraction
            if not extracted_parts:
                paragraphs = soup.find_all('p')
                for p in paragraphs:
                    text = p.get_text().strip()
                    if text and len(text) > 20:  # Skip very short paragraphs
                        extracted_parts.append(text)
            
            return '\n\n'.join(extracted_parts) if extracted_parts else soup.get_text()
            
        except Exception as e:
            # Fallback to basic text extraction
            return soup.get_text()
