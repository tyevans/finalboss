#!/usr/bin/env python3
"""
Test script for the enhanced WebFetchTool with output modes
"""

import asyncio
import sys
import os

# Add the backend directory to the path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def test_web_fetch_tool():
    """Test the WebFetchTool with different output modes"""
    from finalboss.builtin_tools.web_fetch import WebFetchTool
    
    print("Testing WebFetchTool with different output modes...")
    print("=" * 60)
    
    # Test configuration
    config = {
        "timeout": 10,
        "max_size": 1024 * 1024,  # 1MB
        "default_output_mode": "raw"
    }
    
    # Create tool instance
    tool = WebFetchTool(config=config)
    
    # Test URL
    test_url = "https://httpbin.org/json"
    
    # Test 1: Raw mode
    print("\n1. Testing RAW mode:")
    print("-" * 30)
    try:
        result = await tool.execute({
            "url": test_url,
            "output_mode": "raw"
        })
        print(f"Success: {result['success']}")
        print(f"Output mode: {result.get('output_mode', 'N/A')}")
        print(f"Status code: {result.get('status_code', 'N/A')}")
        print(f"Content type: {result.get('content_type', 'N/A')}")
        print(f"Content length: {result.get('content_length', 0)} bytes")
        print(f"Content preview: {str(result.get('content', ''))[:200]}...")
        print(f"Execution time: {result.get('execution_time_ms', 0)}ms")
        if result.get('error'):
            print(f"Error: {result['error']}")
    except Exception as e:
        print(f"Exception: {e}")
    
    # Test 2: Metadata mode
    print("\n2. Testing METADATA mode:")
    print("-" * 30)
    try:
        result = await tool.execute({
            "url": test_url,
            "output_mode": "metadata"
        })
        print(f"Success: {result['success']}")
        print(f"Output mode: {result.get('output_mode', 'N/A')}")
        print(f"Status code: {result.get('status_code', 'N/A')}")
        print(f"Content type: {result.get('content_type', 'N/A')}")
        print(f"Content length: {result.get('content_length', 0)} bytes")
        print(f"Headers count: {len(result.get('headers', {}))}")
        print(f"Has content: {'content' in result and result['content'] is not None}")
        print(f"Execution time: {result.get('execution_time_ms', 0)}ms")
        if result.get('error'):
            print(f"Error: {result['error']}")
    except Exception as e:
        print(f"Exception: {e}")
    
    # Test 3: Summary mode (without database - should fail gracefully)
    print("\n3. Testing SUMMARY mode (without DB - expected to fail):")
    print("-" * 30)
    try:
        result = await tool.execute({
            "url": test_url,
            "output_mode": "summary"
        })
        print(f"Success: {result['success']}")
        print(f"Output mode: {result.get('output_mode', 'N/A')}")
        if result.get('summarization_error'):
            print(f"Summarization error: {result['summarization_error']}")
        if result.get('error'):
            print(f"Error: {result['error']}")
        print(f"Execution time: {result.get('execution_time_ms', 0)}ms")
    except Exception as e:
        print(f"Exception: {e}")
    
    # Test 4: Invalid output mode
    print("\n4. Testing INVALID output mode:")
    print("-" * 30)
    try:
        result = await tool.execute({
            "url": test_url,
            "output_mode": "invalid_mode"
        })
        print(f"Success: {result['success']}")
        print(f"Error: {result.get('error', 'N/A')}")
    except Exception as e:
        print(f"Exception: {e}")
    
    # Test 5: Schema validation
    print("\n5. Testing schemas:")
    print("-" * 30)
    
    input_schema = WebFetchTool.get_input_schema()
    output_schema = WebFetchTool.get_output_schema()
    config_schema = WebFetchTool.get_config_schema()
    
    print(f"Input schema properties: {list(input_schema['properties'].keys())}")
    print(f"Output schema properties: {list(output_schema['properties'].keys())}")
    print(f"Config schema properties: {list(config_schema['properties'].keys())}")
    
    print(f"Supported output modes: {list(WebFetchTool.OUTPUT_MODES.keys())}")
    for mode, desc in WebFetchTool.OUTPUT_MODES.items():
        print(f"  - {mode}: {desc}")
    
    print("\n" + "=" * 60)
    print("WebFetchTool test completed!")

if __name__ == "__main__":
    asyncio.run(test_web_fetch_tool())
