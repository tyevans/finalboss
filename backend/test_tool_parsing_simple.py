#!/usr/bin/env python3
"""
Test script to verify that all three tool calling formats work properly.
This is a simplified version that extracts just the parsing logic to avoid circular imports.
"""

import json
import re
from typing import Dict, Any, List


def parse_tool_calls(response_text: str) -> List[Dict[str, Any]]:
    """
    Parse tool calls from LLM response text.
    This handles various formats the LLM might output for tool calls.
    """
    tool_calls = []
    
    # Handle multiple tool calling formats:
    # Format 1: tool-name: actual-tool-name followed by {'params': 'values'}
    # Format 2: tool-name: actual-tool-name followed by parameter: {'params': 'values'}
    # Format 3: actual-tool-name: {'params': 'values'} (original expected format)
    
    # Split response into lines for parsing
    lines = response_text.split('\n')
    
    # Look for tool-name: pattern followed by parameters
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        
        # Check for "tool-name: actual-tool-name" pattern
        tool_name_match = re.match(r'tool-name:\s*([a-zA-Z0-9_-]+)', line)
        if tool_name_match:
            tool_name = tool_name_match.group(1)
            
            # Look for parameters in subsequent lines
            params_lines = []
            j = i + 1
            params_found = False
            
            while j < len(lines):
                next_line = lines[j].strip()
                if not next_line:  # Skip empty lines
                    j += 1
                    continue
                
                # Check if this line starts with "parameter:" - if so, extract the params from it
                param_match = re.match(r'parameter:\s*(.+)', next_line)
                if param_match:
                    params_str = param_match.group(1).strip()
                    try:
                        # Try to parse as JSON (with single quotes converted)
                        params = json.loads(params_str.replace("'", '"'))
                        tool_calls.append({
                            "name": tool_name,
                            "parameters": params
                        })
                        params_found = True
                        break
                    except json.JSONDecodeError:
                        # Try to parse as Python dict
                        try:
                            params = eval(params_str)
                            if isinstance(params, dict):
                                tool_calls.append({
                                    "name": tool_name,
                                    "parameters": params
                                })
                                params_found = True
                                break
                        except Exception:
                            pass
                
                # If we find another tool-name or non-dict content, stop
                if (re.match(r'tool-name:', next_line) or 
                    (not next_line.startswith('{') and not any(c in next_line for c in ['{', '}', ':', ',']))):
                    break
                
                # Collect potential parameter lines (for format without "parameter:" prefix)
                if next_line.startswith('{'):
                    params_lines.append(next_line)
                    j += 1
                    
                    # If we have a complete dict, try to parse it
                    if next_line.endswith('}'):
                        break
                else:
                    j += 1
            
            # If we didn't find params with "parameter:" prefix, try the collected lines
            if not params_found and params_lines:
                params_str = ' '.join(params_lines)
                try:
                    # Try to parse as JSON (with single quotes converted)
                    params = json.loads(params_str.replace("'", '"'))
                    tool_calls.append({
                        "name": tool_name,
                        "parameters": params
                    })
                except json.JSONDecodeError:
                    # Try to parse as Python dict
                    try:
                        params = eval(params_str)
                        if isinstance(params, dict):
                            tool_calls.append({
                                "name": tool_name,
                                "parameters": params
                            })
                    except Exception:
                        pass
            
            i = j if j < len(lines) else len(lines)
        else:
            i += 1
    
    # If we didn't find any with the above method, try the original patterns
    if not tool_calls:
        patterns = [
            r'(\w+(?:-\w+)*)\s*:\s*(\{[^}]+\})',  # tool-name: {params} on same line
            r'(\w+(?:-\w+)*)\s*\(\s*(\{[^}]+\})\s*\)',  # tool-name({params})
        ]
        
        for pattern in patterns:
            matches = re.finditer(pattern, response_text, re.MULTILINE | re.DOTALL)
            for match in matches:
                tool_name = match.group(1)
                params_str = match.group(2)
                
                try:
                    # Try to parse parameters as JSON
                    params = json.loads(params_str.replace("'", '"'))
                    tool_calls.append({
                        "name": tool_name,
                        "parameters": params
                    })
                except json.JSONDecodeError:
                    # If JSON parsing fails, try to parse as Python dict
                    try:
                        params = eval(params_str)  # Note: eval is risky but controlled here
                        if isinstance(params, dict):
                            tool_calls.append({
                                "name": tool_name,
                                "parameters": params
                            })
                    except Exception:
                        # Skip malformed tool calls
                        continue
    
    return tool_calls


def test_format_parsing():
    """Test all three tool calling formats."""
    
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
    
    # Test mixed format scenario - this is critical!
    mixed_text = """
I need to fetch some data from a website.

tool-name: web-fetch
parameter: {'url': 'https://example.com', 'timeout': 30}

And also search for something:

web-search: {'query': 'python testing', 'limit': 5}
"""
    
    print("Testing Format 1:")
    result1 = parse_tool_calls(format1_text)
    print(f"Result: {result1}")
    print()
    
    print("Testing Format 2:")
    result2 = parse_tool_calls(format2_text)
    print(f"Result: {result2}")
    print()
    
    print("Testing Format 3:")
    result3 = parse_tool_calls(format3_text)
    print(f"Result: {result3}")
    print()
    
    print("Testing Mixed Formats:")
    result_mixed = parse_tool_calls(mixed_text)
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
