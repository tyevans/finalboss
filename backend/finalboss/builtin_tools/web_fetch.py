"""Web fetch tool for making HTTP GET requests to retrieve web resources."""

import asyncio
import base64
import time
from typing import Dict, Any, Optional
from urllib.parse import urlparse
import httpx


class WebFetchTool:
    """
    Built-in tool for fetching web resources via HTTP GET requests.
    
    This tool allows agents to retrieve content from web URLs, with support for:
    - Basic HTTP/HTTPS GET requests
    - Timeout configuration
    - Content type detection
    - Response size limits
    - Error handling
    """
    
    # Tool metadata
    NAME = "web_fetch"
    DESCRIPTION = "Fetch content from a web URL using HTTP GET request"
    VERSION = "1.0.0"
    CATEGORY = "integration"
    
    # Default configuration
    DEFAULT_TIMEOUT = 30  # seconds
    DEFAULT_MAX_SIZE = 10 * 1024 * 1024  # 10MB
    DEFAULT_USER_AGENT = "FinalBoss-WebFetchTool/1.0"
    
    # Supported content types (for basic validation)
    SUPPORTED_CONTENT_TYPES = {
        'text/html', 'text/plain', 'text/xml', 'text/css', 'text/javascript',
        'application/json', 'application/xml', 'application/javascript',
        'application/pdf', 'application/zip', 'application/octet-stream'
    }
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the web fetch tool with optional configuration.
        
        Args:
            config: Optional configuration dictionary with keys:
                - timeout: Request timeout in seconds (default: 30)
                - max_size: Maximum response size in bytes (default: 10MB)
                - user_agent: Custom user agent string
                - allow_redirects: Whether to follow redirects (default: True)
        """
        self.config = config or {}
        self.timeout = self.config.get('timeout', self.DEFAULT_TIMEOUT)
        self.max_size = self.config.get('max_size', self.DEFAULT_MAX_SIZE)
        self.user_agent = self.config.get('user_agent', self.DEFAULT_USER_AGENT)
        self.allow_redirects = self.config.get('allow_redirects', True)
    
    async def execute(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the web fetch tool with the given parameters.
        
        Args:
            parameters: Dictionary containing:
                - url (required): The URL to fetch
                - timeout (optional): Override default timeout
                - headers (optional): Additional HTTP headers
                - follow_redirects (optional): Whether to follow redirects
        
        Returns:
            Dictionary containing:
                - success: Boolean indicating if the request was successful
                - url: The requested URL
                - final_url: The final URL after redirects (if any)
                - status_code: HTTP status code
                - content_type: Response content type
                - content_length: Response content length
                - content: The response content (text or base64 for binary)
                - headers: Response headers
                - execution_time_ms: Execution time in milliseconds
                - error: Error message if the request failed
        """
        start_time = time.time()
        
        try:
            # Validate required parameters
            if 'url' not in parameters:
                return self._error_response(
                    "Missing required parameter 'url'",
                    start_time
                )
            
            url = parameters['url']
            if not isinstance(url, str) or not url.strip():
                return self._error_response(
                    "Parameter 'url' must be a non-empty string",
                    start_time
                )
            
            # Validate URL format
            try:
                parsed_url = urlparse(url)
                if not parsed_url.scheme or not parsed_url.netloc:
                    return self._error_response(
                        "Invalid URL format. URL must include scheme (http/https) and domain",
                        start_time
                    )
                if parsed_url.scheme not in ('http', 'https'):
                    return self._error_response(
                        "Only HTTP and HTTPS URLs are supported",
                        start_time
                    )
            except Exception as e:
                return self._error_response(
                    f"Invalid URL format: {str(e)}",
                    start_time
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
            
            # Configure timeout
            request_timeout = timeout
            
            # Make the HTTP request
            async with httpx.AsyncClient(timeout=request_timeout, follow_redirects=follow_redirects) as client:
                response = await client.get(url, headers=headers)
                
                # Get response metadata
                status_code = response.status_code
                content_type = response.headers.get('content-type', 'unknown')
                content_length = response.headers.get('content-length')
                final_url = str(response.url)
                
                # Check content length
                if content_length and int(content_length) > self.max_size:
                    return self._error_response(
                        f"Response size ({content_length} bytes) exceeds maximum allowed size ({self.max_size} bytes)",
                        start_time,
                        status_code=status_code
                    )
                
                # Read response content
                try:
                    # Check if content type is text-based
                    is_text = any(ct in content_type.lower() for ct in [
                        'text/', 'application/json', 'application/xml', 
                        'application/javascript', 'application/xhtml'
                    ])
                    
                    if is_text:
                        content = response.text
                        content_encoding = 'text'
                    else:
                        # For binary content, encode as base64
                        binary_content = response.content
                        content = base64.b64encode(binary_content).decode('ascii')
                        content_encoding = 'base64'
                    
                    # Check actual content size
                    if len(content) > self.max_size:
                        return self._error_response(
                            f"Response content size exceeds maximum allowed size ({self.max_size} bytes)",
                            start_time,
                            status_code=status_code
                        )
                    
                except Exception as e:
                    return self._error_response(
                        f"Failed to read response content: {str(e)}",
                        start_time,
                        status_code=status_code
                    )
                
                # Prepare response headers (convert to dict for JSON serialization)
                response_headers = dict(response.headers)
                
                # Calculate execution time
                execution_time_ms = int((time.time() - start_time) * 1000)
                
                # Return successful response
                return {
                    'success': True,
                    'url': url,
                    'final_url': final_url,
                    'status_code': status_code,
                    'content_type': content_type,
                    'content_length': len(content) if content else 0,
                    'content': content,
                    'content_encoding': content_encoding,
                    'headers': response_headers,
                    'execution_time_ms': execution_time_ms,
                    'redirected': url != final_url,
                    'error': None
                }
        
        except httpx.HTTPStatusError as e:
            return self._error_response(
                f"HTTP error {e.response.status_code}: {e.response.reason_phrase}",
                start_time,
                status_code=e.response.status_code
            )
        except httpx.TimeoutException:
            return self._error_response(
                f"Request timed out after {parameters.get('timeout', self.timeout)} seconds",
                start_time
            )
        except Exception as e:
            return self._error_response(
                f"Unexpected error: {str(e)}",
                start_time
            )
    
    def _error_response(
        self, 
        error_message: str, 
        start_time: float, 
        status_code: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Create a standardized error response.
        
        Args:
            error_message: The error message
            start_time: The start time of the request
            status_code: Optional HTTP status code
        
        Returns:
            Dictionary containing error response
        """
        execution_time_ms = int((time.time() - start_time) * 1000)
        
        return {
            'success': False,
            'url': None,
            'final_url': None,
            'status_code': status_code,
            'content_type': None,
            'content_length': 0,
            'content': None,
            'content_encoding': None,
            'headers': {},
            'execution_time_ms': execution_time_ms,
            'redirected': False,
            'error': error_message
        }
    
    @classmethod
    def get_input_schema(cls) -> Dict[str, Any]:
        """
        Get the JSON schema for tool input parameters.
        
        Returns:
            JSON schema dictionary
        """
        return {
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "The URL to fetch (must be HTTP or HTTPS)",
                    "format": "uri",
                    "pattern": "^https?://.+"
                },
                "timeout": {
                    "type": "integer",
                    "description": "Request timeout in seconds",
                    "minimum": 1,
                    "maximum": 300,
                    "default": cls.DEFAULT_TIMEOUT
                },
                "headers": {
                    "type": "object",
                    "description": "Additional HTTP headers to send",
                    "additionalProperties": {
                        "type": "string"
                    }
                },
                "follow_redirects": {
                    "type": "boolean",
                    "description": "Whether to follow HTTP redirects",
                    "default": True
                }
            },
            "required": ["url"],
            "additionalProperties": False
        }
    
    @classmethod
    def get_output_schema(cls) -> Dict[str, Any]:
        """
        Get the JSON schema for tool output.
        
        Returns:
            JSON schema dictionary
        """
        return {
            "type": "object",
            "properties": {
                "success": {
                    "type": "boolean",
                    "description": "Whether the request was successful"
                },
                "url": {
                    "type": ["string", "null"],
                    "description": "The original requested URL"
                },
                "final_url": {
                    "type": ["string", "null"],
                    "description": "The final URL after redirects"
                },
                "status_code": {
                    "type": ["integer", "null"],
                    "description": "HTTP status code"
                },
                "content_type": {
                    "type": ["string", "null"],
                    "description": "Response content type"
                },
                "content_length": {
                    "type": "integer",
                    "description": "Response content length in bytes"
                },
                "content": {
                    "type": ["string", "null"],
                    "description": "Response content (text or base64-encoded)"
                },
                "content_encoding": {
                    "type": ["string", "null"],
                    "description": "Content encoding used ('text' or 'base64')"
                },
                "headers": {
                    "type": "object",
                    "description": "Response headers",
                    "additionalProperties": {
                        "type": "string"
                    }
                },
                "execution_time_ms": {
                    "type": "integer",
                    "description": "Execution time in milliseconds"
                },
                "redirected": {
                    "type": "boolean",
                    "description": "Whether the request was redirected"
                },
                "error": {
                    "type": ["string", "null"],
                    "description": "Error message if the request failed"
                }
            },
            "required": [
                "success", "execution_time_ms", "content_length", 
                "headers", "redirected", "error"
            ]
        }
    
    @classmethod
    def get_config_schema(cls) -> Dict[str, Any]:
        """
        Get the JSON schema for tool configuration.
        
        Returns:
            JSON schema dictionary
        """
        return {
            "type": "object",
            "properties": {
                "timeout": {
                    "type": "integer",
                    "description": "Default request timeout in seconds",
                    "minimum": 1,
                    "maximum": 300,
                    "default": cls.DEFAULT_TIMEOUT
                },
                "max_size": {
                    "type": "integer",
                    "description": "Maximum response size in bytes",
                    "minimum": 1024,
                    "maximum": 100 * 1024 * 1024,
                    "default": cls.DEFAULT_MAX_SIZE
                },
                "user_agent": {
                    "type": "string",
                    "description": "Custom User-Agent header",
                    "default": cls.DEFAULT_USER_AGENT
                },
                "allow_redirects": {
                    "type": "boolean",
                    "description": "Whether to follow redirects by default",
                    "default": True
                }
            },
            "additionalProperties": False
        }
