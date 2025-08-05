#!/usr/bin/env python3
"""
Test script to verify that all three tool calling formats work properly.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.tool_execution_service import ToolExecutionService
from unittest.mock import Mock


def test_format_parsing():
    """Test all three tool calling formats."""
    
    # Mock database session
    mock_db = Mock()
    service = ToolExecutionService(mock_db)
    
    # Test Format 1: tool-name: actual-tool-name followed by {'params': 'values'}
    format1_text = """
tool-name: web-fetch
{'url': 'https://example.com', 'timeout': 30}
"""
    
    # Test Format 2: tool-name: actual-tool-name followed by parameter: {'params': 'values'}
    format2_text = """
tool-name: web-fetch
parameter: {'url': 'https://example.com', 'timeout': 30}
"""
    
    # Test Format 3: actual-tool-name: {'params': 'values'} (original expected format)
    format3_text = """
web-fetch: {'url': 'https://example.com', 'timeout': 30}
"""
    
    # Test mixed format scenario
    mixed_text = """
I need to fetch some data from a website.

tool-name: web-fetch
parameter: {'url': 'https://example.com', 'timeout': 30}

And also search for something:

web-search: {'query': 'python testing', 'limit': 5}
"""
    
    print("Testing Format 1:")
    result1 = service.parse_tool_calls(format1_text)
    print(f"Result: {result1}")
    print()
    
    print("Testing Format 2:")
    result2 = service.parse_tool_calls(format2_text)
    print(f"Result: {result2}")
    print()
    
    print("Testing Format 3:")
    result3 = service.parse_tool_calls(format3_text)
    print(f"Result: {result3}")
    print()
    
    print("Testing Mixed Formats:")
    result_mixed = service.parse_tool_calls(mixed_text)
    print(f"Result: {result_mixed}")
    print()
    
    # Verify results
    expected_params = {'url': 'https://example.com', 'timeout': 30}
    
    # All formats should produce the same result
    assert len(result1) == 1, f"Format 1 should find 1 tool call, found {len(result1)}"
    assert result1[0]['name'] == 'web-fetch', f"Format 1 tool name should be 'web-fetch', got {result1[0]['name']}"
    assert result1[0]['parameters'] == expected_params, f"Format 1 params mismatch: {result1[0]['parameters']}"
    
    assert len(result2) == 1, f"Format 2 should find 1 tool call, found {len(result2)}"
    assert result2[0]['name'] == 'web-fetch', f"Format 2 tool name should be 'web-fetch', got {result2[0]['name']}"
    assert result2[0]['parameters'] == expected_params, f"Format 2 params mismatch: {result2[0]['parameters']}"
    
    assert len(result3) == 1, f"Format 3 should find 1 tool call, found {len(result3)}"
    assert result3[0]['name'] == 'web-fetch', f"Format 3 tool name should be 'web-fetch', got {result3[0]['name']}"
    assert result3[0]['parameters'] == expected_params, f"Format 3 params mismatch: {result3[0]['parameters']}"
    
    # Mixed format should find both tools
    assert len(result_mixed) == 2, f"Mixed format should find 2 tool calls, found {len(result_mixed)}"
    
    print("✅ All format tests passed!")


if __name__ == "__main__":
    test_format_parsing()
