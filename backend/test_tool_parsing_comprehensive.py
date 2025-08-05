"""
Comprehensive tests for the new simplified tool call parsing system.
Tests the parse_tool_calls method with various input formats.
"""

import pytest
from services.tool_execution_service import ToolExecutionService
from unittest.mock import Mock


class TestToolCallParsing:
    
    def setup_method(self):
        """Setup test fixtures"""
        self.mock_db = Mock()
        self.service = ToolExecutionService(self.mock_db)
    
    def test_simple_tool_call_parsing(self):
        """Test basic USE_TOOL format parsing"""
        response_text = """
I need to search for information.

USE_TOOL: web-search
PARAMETERS: {"query": "python testing"}

Now I'll analyze the results.
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 1
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[0]["parameters"] == {"query": "python testing"}
    
    def test_multiple_tool_calls(self):
        """Test parsing multiple tool calls in sequence"""
        response_text = """
First I'll search for information:

USE_TOOL: web-search
PARAMETERS: {"query": "artificial intelligence"}

Then I'll fetch a specific page:

USE_TOOL: web-fetch
PARAMETERS: {"url": "https://example.com", "timeout": 30}

Done with both tools.
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 2
        
        # First tool call
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[0]["parameters"] == {"query": "artificial intelligence"}
        
        # Second tool call
        assert tool_calls[1]["name"] == "web-fetch"
        assert tool_calls[1]["parameters"] == {"url": "https://example.com", "timeout": 30}
    
    def test_case_insensitive_parsing(self):
        """Test that USE_TOOL and PARAMETERS are case insensitive"""
        response_text = """
use_tool: web-search
parameters: {"query": "test"}
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 1
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[0]["parameters"] == {"query": "test"}
    
    def test_mixed_case_parsing(self):
        """Test mixed case variations"""
        response_text = """
USE_tool: web-fetch
Parameters: {"url": "https://test.com"}
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 1
        assert tool_calls[0]["name"] == "web-fetch"
        assert tool_calls[0]["parameters"] == {"url": "https://test.com"}
    
    def test_empty_parameters(self):
        """Test tool calls with empty parameters"""
        response_text = """
USE_TOOL: web-search
PARAMETERS: {}
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 1
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[0]["parameters"] == {}
    
    def test_missing_parameters(self):
        """Test tool calls without PARAMETERS line"""
        response_text = """
USE_TOOL: web-search

Some other text here.
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 1
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[0]["parameters"] == {}
    
    def test_parameters_with_single_quotes(self):
        """Test parameters using single quotes (should be converted)"""
        response_text = """
USE_TOOL: web-search
PARAMETERS: {'query': 'test search', 'limit': 5}
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 1
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[0]["parameters"] == {"query": "test search", "limit": 5}
    
    def test_complex_parameters(self):
        """Test complex parameter structures"""
        response_text = """
USE_TOOL: web-fetch
PARAMETERS: {
    "url": "https://example.com/api",
    "timeout": 60,
    "headers": {"Authorization": "Bearer token"},
    "retry": true
}
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 1
        assert tool_calls[0]["name"] == "web-fetch"
        expected_params = {
            "url": "https://example.com/api",
            "timeout": 60,
            "headers": {"Authorization": "Bearer token"},
            "retry": True
        }
        assert tool_calls[0]["parameters"] == expected_params
    
    def test_malformed_json_fallback(self):
        """Test fallback to eval() for malformed JSON"""
        response_text = """
USE_TOOL: web-search
PARAMETERS: {'query': "test", 'limit': 5}
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 1
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[0]["parameters"] == {"query": "test", "limit": 5}
    
    def test_invalid_parameters_fallback(self):
        """Test handling of completely invalid parameters"""
        response_text = """
USE_TOOL: web-search
PARAMETERS: this is not valid json or python
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 1
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[0]["parameters"] == {}
    
    def test_tool_names_with_hyphens_and_underscores(self):
        """Test various tool name formats"""
        response_text = """
USE_TOOL: web-search
PARAMETERS: {"query": "test1"}

USE_TOOL: data_processor
PARAMETERS: {"input": "test2"}

USE_TOOL: tool-with-many-hyphens
PARAMETERS: {"value": "test3"}
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 3
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[1]["name"] == "data_processor"
        assert tool_calls[2]["name"] == "tool-with-many-hyphens"
    
    def test_extra_whitespace_handling(self):
        """Test handling of extra whitespace"""
        response_text = """
  USE_TOOL:   web-search  
  PARAMETERS:   {"query": "test"}  

Some other text.
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 1
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[0]["parameters"] == {"query": "test"}
    
    def test_parameters_on_same_line_as_use_tool(self):
        """Test edge case where PARAMETERS might be on same line (should not match)"""
        response_text = """
USE_TOOL: web-search PARAMETERS: {"query": "test"}
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        # This should not parse because PARAMETERS is not on separate line
        assert len(tool_calls) == 1 
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[0]["parameters"] == {}  # Empty because PARAMETERS not found on separate line
    
    def test_no_tool_calls(self):
        """Test text with no tool calls"""
        response_text = """
This is just regular text with no tool calls.
The user is asking about something but I don't need tools.
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        assert len(tool_calls) == 0
    
    def test_interrupted_tool_call(self):
        """Test tool call interrupted by another USE_TOOL"""
        response_text = """
USE_TOOL: web-search
USE_TOOL: web-fetch
PARAMETERS: {"url": "https://example.com"}
        """
        
        tool_calls = self.service.parse_tool_calls(response_text)
        
        # Should parse both, first with empty params, second with URL
        assert len(tool_calls) == 2
        assert tool_calls[0]["name"] == "web-search"
        assert tool_calls[0]["parameters"] == {}
        assert tool_calls[1]["name"] == "web-fetch"
        assert tool_calls[1]["parameters"] == {"url": "https://example.com"}


if __name__ == "__main__":
    # Run tests directly
    test_instance = TestToolCallParsing()
    test_instance.setup_method()
    
    # Run all test methods
    test_methods = [method for method in dir(test_instance) if method.startswith('test_')]
    
    passed = 0
    failed = 0
    
    for method_name in test_methods:
        try:
            print(f"Running {method_name}...")
            method = getattr(test_instance, method_name)
            method()
            print(f"✅ {method_name} PASSED")
            passed += 1
        except Exception as e:
            print(f"❌ {method_name} FAILED: {e}")
            failed += 1
    
    print(f"\n=== RESULTS ===")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Total: {passed + failed}")