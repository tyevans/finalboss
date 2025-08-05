#!/usr/bin/env python3
"""
Test script to verify tool call parsing works correctly.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from services.tool_execution_service import ToolExecutionService
from unittest.mock import Mock

# Test the problematic format the user is seeing
test_response = """I'll try fetching the page again using the correct format.

tool-name: web-fetch
{'url': 'https://looneytunes.fandom.com/wiki/Elmer_Fudd'}
"""

# Create a mock database session
mock_db = Mock()
tool_service = ToolExecutionService(mock_db)

# Test the parsing
tool_calls = tool_service.parse_tool_calls(test_response)

print("Test Response:")
print(repr(test_response))
print("\nParsed Tool Calls:")
print(tool_calls)

# Test other formats too
test_cases = [
    "web-fetch: {'url': 'https://example.com'}",
    "web-fetch({'url': 'https://example.com'})",
    """tool-name: web-fetch
{'url': 'https://example.com', 'timeout': 30}""",
    """Let me search for that information.

tool-name: web-fetch
{'url': 'https://wikipedia.org/wiki/Python'}

This should work now."""
]

for i, test_case in enumerate(test_cases):
    print(f"\n--- Test Case {i+1} ---")
    print("Input:", repr(test_case))
    result = tool_service.parse_tool_calls(test_case)
    print("Output:", result)
