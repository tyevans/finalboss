"""Refactored web fetch tool with modular architecture."""

import time
import base64
from typing import Dict, Any, Optional
from urllib.parse import urlparse
import httpx

from .extractors import TextExtractor, SmartTextExtractor, WikipediaExtractor, Summarizer
from .processors import AutoModeProcessor
from .schemas import WebFetchSchemas
from .utils import WebFetchUtils


class WebFetchTool:
    """
    Built-in tool for fetching web resources via HTTP GET requests.
    
    This tool allows agents to retrieve content from web URLs, with support for:
    - Basic HTTP/HTTPS GET requests
    - Timeout configuration
    - Content type detection
    - Response size limits
    - Error handling
    - Multiple output modes (raw, summary, metadata)
    """
    
    # Tool metadata
    NAME = "web_fetch"
    DESCRIPTION = "Fetch content from a web URL using HTTP GET request with multiple output modes"
    VERSION = "1.1.0"
    CATEGORY = "integration"
    
    # Default configuration
    DEFAULT_TIMEOUT = 30  # seconds
    DEFAULT_MAX_SIZE = 10 * 1024 * 1024  # 10MB
    DEFAULT_USER_AGENT = "FinalBoss-WebFetchTool/1.0"
    CONTEXT_LENGTH_WARNING_THRESHOLD = 50000  # 50k characters
    CONTEXT_LENGTH_HARD_LIMIT = 100000  # 100k characters
    
    # Supported content types
    SUPPORTED_CONTENT_TYPES = {
        'text/html', 'text/plain', 'text/xml', 'text/css', 'text/javascript',
        'application/json', 'application/xml', 'application/javascript',
        'application/pdf', 'application/zip', 'application/octet-stream'
    }
    
    # Output modes
    OUTPUT_MODES = WebFetchSchemas.OUTPUT_MODES
    
    def __init__(self, config: Optional[Dict[str, Any]] = None, db_session: Optional[Any] = None):
        """
        Initialize the web fetch tool with optional configuration.
        
        Args:
            config: Optional configuration dictionary
            db_session: Optional database session for accessing inference backends
        """
        self.config = config or {}
        self.db_session = db_session
        self.timeout = self.config.get('timeout', self.DEFAULT_TIMEOUT)
        self.max_size = self.config.get('max_size', self.DEFAULT_MAX_SIZE)
        self.user_agent = self.config.get('user_agent', self.DEFAULT_USER_AGENT)
        self.allow_redirects = self.config.get('allow_redirects', True)
        self.default_output_mode = self.config.get('default_output_mode', 'auto')
        
        # Initialize extractors and processors
        self.text_extractor = TextExtractor(config, db_session)
        self.smart_extractor = SmartTextExtractor(config, db_session)
        self.wikipedia_extractor = WikipediaExtractor(config, db_session)
        self.summarizer = Summarizer(config, db_session)
        self.auto_processor = AutoModeProcessor(config, db_session)
    
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the web fetch tool with the given parameters.
        
        Args:
            parameters: Dictionary containing:
                - url (required): The URL to fetch
                - output_mode (optional): Output mode ('raw', 'text', 'smart_text', 'auto', 'summary', 'metadata')
                - timeout (optional): Override default timeout
                - headers (optional): Additional HTTP headers
                - follow_redirects (optional): Whether to follow redirects
        
        Returns:
            Dictionary containing response data and metadata
        """
        start_time = time.time()
        
        try:
            # Validate required parameters
            if 'url' not in parameters:
                return WebFetchUtils.create_error_response(
                    "Missing required parameter: url", start_time
                )
            
            url = parameters['url']
            if not isinstance(url, str) or not url.strip():
                return WebFetchUtils.create_error_response(
                    "URL must be a non-empty string", start_time
                )
            
            # Get output mode
            output_mode = parameters.get('output_mode', self.default_output_mode)
            if output_mode not in self.OUTPUT_MODES:
                return WebFetchUtils.create_error_response(
                    f"Invalid output_mode. Must be one of: {list(self.OUTPUT_MODES.keys())}", 
                    start_time, output_mode=output_mode
                )
            
            # Validate URL format
            if not WebFetchUtils.validate_url(url):
                return WebFetchUtils.create_error_response(
                    "Invalid URL format. Must be HTTP or HTTPS.", 
                    start_time, output_mode=output_mode, url=url
                )
            
            # Prepare request configuration
            timeout = parameters.get('timeout', self.timeout)
            follow_redirects = parameters.get('follow_redirects', self.allow_redirects)
            custom_headers = parameters.get('headers', {})
            
            # Prepare headers
            headers = {
                'User-Agent': self.user_agent,
                'Accept': '*/*',
                'Accept-Encoding': 'gzip, deflate',
            }
            if isinstance(custom_headers, dict):
                headers.update(custom_headers)
            
            # Make the HTTP request
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=follow_redirects) as client:
                response = await client.get(url, headers=headers)
                response.raise_for_status()
                
                # Get response metadata
                final_url = str(response.url)
                status_code = response.status_code
                content_type = response.headers.get('content-type', 'application/octet-stream')
                response_headers = dict(response.headers)
                redirected = final_url != url
                
                # Check content size
                content_bytes = response.content
                if len(content_bytes) > self.max_size:
                    return WebFetchUtils.create_error_response(
                        f"Response too large: {len(content_bytes)} bytes (max: {self.max_size})",
                        start_time, status_code=status_code, output_mode=output_mode, url=url
                    )
                
                # Process content based on output mode
                processed_content, content_encoding, processing_errors = await self._process_content(
                    content_bytes, content_type, url, final_url, output_mode
                )
                
                # Check for context length warning
                context_warning = WebFetchUtils.get_content_length_warning(
                    processed_content if isinstance(processed_content, str) else "",
                    self.CONTEXT_LENGTH_WARNING_THRESHOLD
                )
                
                # Create success response
                response_data = WebFetchUtils.create_success_response(
                    url=url,
                    final_url=final_url,
                    status_code=status_code,
                    content_type=content_type,
                    content_length=len(content_bytes),
                    content=processed_content or "",
                    headers=response_headers if output_mode != 'metadata' else {},
                    start_time=start_time,
                    output_mode=output_mode,
                    redirected=redirected,
                    context_length_warning=context_warning,
                    content_encoding=content_encoding
                )
                
                # Add any processing errors
                response_data.update(processing_errors)
                
                return response_data
        
        except httpx.HTTPStatusError as e:
            return WebFetchUtils.create_error_response(
                f"HTTP error {e.response.status_code}: {e.response.reason_phrase}",
                start_time,
                status_code=e.response.status_code,
                output_mode=parameters.get('output_mode', self.default_output_mode),
                url=parameters.get('url')
            )
        except httpx.TimeoutException:
            return WebFetchUtils.create_error_response(
                f"Request timed out after {parameters.get('timeout', self.timeout)} seconds",
                start_time,
                output_mode=parameters.get('output_mode', self.default_output_mode),
                url=parameters.get('url')
            )
        except Exception as e:
            return WebFetchUtils.create_error_response(
                f"Unexpected error: {str(e)}",
                start_time,
                output_mode=parameters.get('output_mode', self.default_output_mode),
                url=parameters.get('url')
            )
    
    async def _process_content(
        self, 
        content_bytes: bytes, 
        content_type: str, 
        url: str, 
        final_url: str, 
        output_mode: str
    ) -> tuple[Optional[str], str, Dict[str, Any]]:
        """
        Process content based on the specified output mode.
        
        Args:
            content_bytes: Raw content bytes
            content_type: Content type from response
            url: Original URL
            final_url: Final URL after redirects
            output_mode: Requested output mode
            
        Returns:
            Tuple of (processed_content, content_encoding, processing_errors)
        """
        processing_errors = {}
        
        try:
            # Decode content
            if WebFetchUtils.should_use_base64_encoding(content_type):
                if output_mode == 'metadata':
                    return None, 'base64', processing_errors
                else:
                    return base64.b64encode(content_bytes).decode('utf-8'), 'base64', processing_errors
            else:
                try:
                    content_str = content_bytes.decode('utf-8')
                except UnicodeDecodeError:
                    try:
                        content_str = content_bytes.decode('latin-1')
                    except UnicodeDecodeError:
                        content_str = content_bytes.decode('utf-8', errors='replace')
            
            # Handle metadata mode
            if output_mode == 'metadata':
                return None, 'text', processing_errors
            
            # Handle raw mode
            if output_mode == 'raw':
                return content_str, 'text', processing_errors
            
            # Handle text mode
            if output_mode == 'text':
                try:
                    return await self.text_extractor.extract(content_str, final_url, content_type), 'text', processing_errors
                except Exception as e:
                    processing_errors['text_extraction_error'] = str(e)
                    return content_str, 'text', processing_errors
            
            # Handle smart_text mode
            if output_mode == 'smart_text':
                try:
                    return await self.smart_extractor.extract(content_str, final_url, content_type), 'text', processing_errors
                except Exception as e:
                    processing_errors['smart_extraction_error'] = str(e)
                    # Fallback to text extraction
                    try:
                        return await self.text_extractor.extract(content_str, final_url, content_type), 'text', processing_errors
                    except Exception:
                        return content_str, 'text', processing_errors
            
            # Handle summary mode
            if output_mode == 'summary':
                try:
                    # First extract text, then summarize
                    text_content = await self.text_extractor.extract(content_str, final_url, content_type)
                    return await self.summarizer.extract(text_content, final_url, content_type), 'text', processing_errors
                except Exception as e:
                    processing_errors['summarization_error'] = str(e)
                    # Fallback to text extraction
                    try:
                        return await self.text_extractor.extract(content_str, final_url, content_type), 'text', processing_errors
                    except Exception:
                        return content_str, 'text', processing_errors
            
            # Handle auto mode
            if output_mode == 'auto':
                try:
                    return await self.auto_processor.process(content_str, final_url, content_type), 'text', processing_errors
                except Exception as e:
                    processing_errors['auto_processing_error'] = str(e)
                    # Fallback to text extraction
                    try:
                        return await self.text_extractor.extract(content_str, final_url, content_type), 'text', processing_errors
                    except Exception:
                        return content_str, 'text', processing_errors
            
            # Default fallback
            return content_str, 'text', processing_errors
            
        except Exception as e:
            processing_errors['content_processing_error'] = str(e)
            return str(content_bytes), 'text', processing_errors
    
    @classmethod
    def get_input_schema(cls) -> Dict[str, Any]:
        """Get the JSON schema for tool input parameters."""
        return WebFetchSchemas.get_input_schema()
    
    @classmethod
    def get_output_schema(cls) -> Dict[str, Any]:
        """Get the JSON schema for tool output."""
        return WebFetchSchemas.get_output_schema()
    
    @classmethod
    def get_config_schema(cls) -> Dict[str, Any]:
        """Get the JSON schema for tool configuration."""
        return WebFetchSchemas.get_config_schema()
