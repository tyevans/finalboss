"""Utility functions for web fetch tool."""

import time
from typing import Dict, Any, Optional
from urllib.parse import urlparse


class WebFetchUtils:
    """Utility functions for web fetch operations."""
    
    @staticmethod
    def validate_url(url: str) -> bool:
        """
        Validate URL format.
        
        Args:
            url: URL to validate
            
        Returns:
            True if URL is valid
        """
        try:
            parsed = urlparse(url)
            return parsed.scheme in ('http', 'https') and bool(parsed.netloc)
        except Exception:
            return False
    
    @staticmethod
    def create_error_response(
        error_message: str, 
        start_time: float, 
        status_code: Optional[int] = None,
        output_mode: Optional[str] = None,
        url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a standardized error response.
        
        Args:
            error_message: The error message
            start_time: The start time of the request
            status_code: Optional HTTP status code
            output_mode: Optional output mode that was requested
            url: Optional URL that was requested
        
        Returns:
            Dictionary containing error response
        """
        execution_time_ms = int((time.time() - start_time) * 1000)
        
        response = {
            'success': False,
            'url': url,
            'final_url': None,
            'status_code': status_code,
            'content_type': None,
            'content_length': 0,
            'content': None,
            'content_encoding': None,
            'headers': {},
            'execution_time_ms': execution_time_ms,
            'redirected': False,
            'context_length_warning': False,
            'error': error_message
        }
        
        if output_mode:
            response['output_mode'] = output_mode
            
        return response
    
    @staticmethod
    def create_success_response(
        url: str,
        final_url: str,
        status_code: int,
        content_type: str,
        content_length: int,
        content: str,
        headers: Dict[str, str],
        start_time: float,
        output_mode: str,
        redirected: bool = False,
        context_length_warning: bool = False,
        content_encoding: str = "text"
    ) -> Dict[str, Any]:
        """
        Create a standardized success response.
        
        Args:
            url: Original URL
            final_url: Final URL after redirects
            status_code: HTTP status code
            content_type: Response content type
            content_length: Content length in bytes
            content: Processed content
            headers: Response headers
            start_time: Request start time
            output_mode: Output mode used
            redirected: Whether request was redirected
            context_length_warning: Whether content might be too long
            content_encoding: Content encoding used
            
        Returns:
            Dictionary containing success response
        """
        execution_time_ms = int((time.time() - start_time) * 1000)
        
        return {
            'success': True,
            'output_mode': output_mode,
            'url': url,
            'final_url': final_url,
            'status_code': status_code,
            'content_type': content_type,
            'content_length': content_length,
            'content': content,
            'content_encoding': content_encoding,
            'headers': headers,
            'execution_time_ms': execution_time_ms,
            'redirected': redirected,
            'context_length_warning': context_length_warning,
            'error': None
        }
    
    @staticmethod
    def should_use_base64_encoding(content_type: str) -> bool:
        """
        Determine if content should be base64 encoded.
        
        Args:
            content_type: Content type to check
            
        Returns:
            True if content should be base64 encoded
        """
        text_types = {
            'text/', 'application/json', 'application/xml', 
            'application/javascript', 'application/css'
        }
        return not any(content_type.startswith(t) for t in text_types)
    
    @staticmethod
    def get_content_length_warning(content: str, threshold: int = 50000) -> bool:
        """
        Check if content length might be problematic for LLM context.
        
        Args:
            content: Content to check
            threshold: Length threshold
            
        Returns:
            True if content might be too long
        """
        return len(content) > threshold
