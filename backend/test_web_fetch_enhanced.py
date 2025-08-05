#!/usr/bin/env python3
"""Test script for the enhanced WebFetchTool with new response modes."""

import asyncio
import sys
import os

# Add the backend path to import our modules
sys.path.append(os.path.join(os.path.dirname(__file__)))

from finalboss.builtin_tools.web_fetch import WebFetchTool


async def test_web_fetch_modes():
    """Test different output modes of the WebFetchTool."""
    
    # Initialize the tool (without database session for basic testing)
    tool = WebFetchTool()
    
    # Test URL - a simple webpage
    test_url = "https://httpbin.org/html"
    
    print("Testing WebFetchTool Enhanced Modes")
    print("=" * 50)
    
    # Test 1: Raw mode (original functionality)
    print("\n1. Testing RAW mode:")
    result = await tool.execute({
        "url": test_url,
        "output_mode": "raw"
    })
    print(f"Success: {result['success']}")
    print(f"Output mode: {result['output_mode']}")
    print(f"Content length: {result['content_length']}")
    print(f"Context warning: {result['context_length_warning']}")
    if result['content']:
        print(f"Content preview: {result['content'][:200]}...")
    
    # Test 2: Text mode (new functionality)
    print("\n2. Testing TEXT mode:")
    result = await tool.execute({
        "url": test_url,
        "output_mode": "text"
    })
    print(f"Success: {result['success']}")
    print(f"Output mode: {result['output_mode']}")
    print(f"Content length: {result['content_length']}")
    print(f"Context warning: {result['context_length_warning']}")
    if result['content']:
        print(f"Extracted text preview: {result['content'][:200]}...")
    if result.get('text_extraction_error'):
        print(f"Text extraction error: {result['text_extraction_error']}")
    
    # Test 3: Smart text mode (new functionality) - will fail without DB
    print("\n3. Testing SMART_TEXT mode:")
    result = await tool.execute({
        "url": test_url,
        "output_mode": "smart_text"
    })
    print(f"Success: {result['success']}")
    print(f"Output mode: {result['output_mode']}")
    print(f"Content length: {result['content_length']}")
    print(f"Context warning: {result['context_length_warning']}")
    if result['content']:
        print(f"Smart extracted text preview: {result['content'][:200]}...")
    if result.get('smart_extraction_error'):
        print(f"Smart extraction error: {result['smart_extraction_error']}")
    
    # Test 4: Metadata mode
    print("\n4. Testing METADATA mode:")
    result = await tool.execute({
        "url": test_url,
        "output_mode": "metadata"
    })
    print(f"Success: {result['success']}")
    print(f"Output mode: {result['output_mode']}")
    print(f"Status code: {result['status_code']}")
    print(f"Content type: {result['content_type']}")
    print(f"Content length: {result['content_length']}")
    print(f"Context warning: {result['context_length_warning']}")
    
    # Test 5: Error handling
    print("\n5. Testing error handling (invalid URL):")
    result = await tool.execute({
        "url": "not-a-url",
        "output_mode": "text"
    })
    print(f"Success: {result['success']}")
    print(f"Error: {result['error']}")
    print(f"Context warning: {result['context_length_warning']}")


def test_schemas():
    """Test the schema methods."""
    print("\n" + "=" * 50)
    print("Testing Schema Methods")
    print("=" * 50)
    
    # Test input schema
    input_schema = WebFetchTool.get_input_schema()
    print(f"\nInput schema output modes: {input_schema['properties']['output_mode']['enum']}")
    
    # Test output schema
    output_schema = WebFetchTool.get_output_schema()
    print(f"Output schema includes context_length_warning: {'context_length_warning' in output_schema['properties']}")
    print(f"Output schema includes text_extraction_error: {'text_extraction_error' in output_schema['properties']}")
    print(f"Output schema includes smart_extraction_error: {'smart_extraction_error' in output_schema['properties']}")
    
    # Test config schema
    config_schema = WebFetchTool.get_config_schema()
    print(f"Config schema default output mode: {config_schema['properties']['default_output_mode']['default']}")


async def main():
    """Main test function."""
    try:
        await test_web_fetch_modes()
        test_schemas()
        print("\n" + "=" * 50)
        print("All tests completed!")
    except Exception as e:
        print(f"Test failed with error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
