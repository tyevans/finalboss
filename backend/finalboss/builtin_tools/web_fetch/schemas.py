"""JSON schemas for web fetch tool input/output validation."""

from typing import Dict, Any


class WebFetchSchemas:
    """Container for all web fetch tool JSON schemas."""
    
    # Tool metadata
    OUTPUT_MODES = {
        'raw': 'Return the complete raw content',
        'text': 'Extract plain text from HTML content',
        'smart_text': 'Use AI to analyze structure and extract targeted text content',
        'auto': 'Automatically choose best extraction method based on content length and type',
        'summary': 'Summarize the content using AI',
        'metadata': 'Return only metadata (headers, status, etc.)'
    }
    
    # Default configuration
    DEFAULT_TIMEOUT = 30  # seconds
    DEFAULT_MAX_SIZE = 10 * 1024 * 1024  # 10MB
    DEFAULT_USER_AGENT = "FinalBoss-WebFetchTool/1.0"
    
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
                "output_mode": {
                    "type": "string",
                    "description": "Output mode for the content",
                    "enum": list(cls.OUTPUT_MODES.keys()),
                    "default": "auto"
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
                "output_mode": {
                    "type": ["string", "null"],
                    "description": "The output mode used",
                    "enum": list(cls.OUTPUT_MODES.keys()) + [None]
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
                    "description": "Response content (format depends on output_mode)"
                },
                "content_encoding": {
                    "type": ["string", "null"],
                    "description": "Content encoding used ('text' or 'base64')"
                },
                "headers": {
                    "type": "object",
                    "description": "Response headers (omitted in metadata mode)",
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
                "context_length_warning": {
                    "type": "boolean",
                    "description": "Whether the content length might be too long for LLM context"
                },
                "error": {
                    "type": ["string", "null"],
                    "description": "Error message if the request failed"
                },
                "text_extraction_error": {
                    "type": ["string", "null"],
                    "description": "Error message if text extraction failed (text mode only)"
                },
                "auto_processing_error": {
                    "type": ["string", "null"],
                    "description": "Error message if auto processing failed (auto mode only)"
                },
                "smart_extraction_error": {
                    "type": ["string", "null"],
                    "description": "Error message if smart text extraction failed (smart_text mode only)"
                },
                "summarization_error": {
                    "type": ["string", "null"],
                    "description": "Error message if summarization failed (summary mode only)"
                }
            },
            "required": [
                "success", "execution_time_ms", "content_length", 
                "headers", "redirected", "context_length_warning", "error"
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
                },
                "default_output_mode": {
                    "type": "string",
                    "description": "Default output mode for content",
                    "enum": list(cls.OUTPUT_MODES.keys()),
                    "default": "auto"
                }
            },
            "additionalProperties": False
        }
