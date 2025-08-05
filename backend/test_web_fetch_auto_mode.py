#!/usr/bin/env python3
"""
Test script for the enhanced WebFetchTool with auto mode and context management.
"""

import asyncio
import sys
import os

# Add the backend path to import our modules
sys.path.append(os.path.join(os.path.dirname(__file__)))

async def test_web_fetch_enhanced():
    """Test the enhanced WebFetchTool with auto mode and context management."""
    
    print("Testing Enhanced WebFetchTool with Auto Mode")
    print("=" * 60)
    
    # Test URLs
    test_urls = [
        ("https://httpbin.org/html", "Simple HTML page"),
        ("https://en.wikipedia.org/wiki/Donald_Knuth", "Wikipedia (Large content)"),
        ("https://httpbin.org/json", "JSON response")
    ]
    
    try:
        from finalboss.builtin_tools.web_fetch import WebFetchTool
        
        # Initialize tool with default auto mode
        tool = WebFetchTool()
        
        for url, description in test_urls:
            print(f"\n{description}: {url}")
            print("-" * 50)
            
            try:
                # Test auto mode (default)
                result = await tool.execute({"url": url})
                
                print(f"Success: {result['success']}")
                print(f"Output mode: {result.get('output_mode', 'N/A')}")
                print(f"Status code: {result.get('status_code', 'N/A')}")
                print(f"Content type: {result.get('content_type', 'N/A')}")
                print(f"Content length: {result.get('content_length', 0)} characters")
                print(f"Context warning: {result.get('context_length_warning', False)}")
                print(f"Execution time: {result.get('execution_time_ms', 0)}ms")
                
                if result.get('content'):
                    content_preview = str(result['content'])[:300]
                    print(f"Content preview: {content_preview}...")
                    
                    # Check if content was truncated
                    if "[Content truncated to fit context limits]" in str(result['content']):
                        print("✓ Content was automatically truncated for context management")
                
                if result.get('error'):
                    print(f"Error: {result['error']}")
                    
                for error_key in ['auto_processing_error', 'text_extraction_error', 'smart_extraction_error']:
                    if result.get(error_key):
                        print(f"{error_key}: {result[error_key]}")
                        
            except Exception as e:
                print(f"Exception during test: {e}")
    
    except ImportError as e:
        print(f"Import error: {e}")
        print("Note: This is expected in a development environment without proper dependencies")
    
    print("\n" + "=" * 60)
    print("Enhanced WebFetchTool test completed!")
    
    # Test output modes
    print("\nTesting different output modes:")
    print("-" * 30)
    
    output_modes = ['auto', 'text', 'raw', 'metadata']
    test_url = "https://httpbin.org/html"
    
    try:
        from finalboss.builtin_tools.web_fetch import WebFetchTool
        tool = WebFetchTool()
        
        for mode in output_modes:
            print(f"\nMode: {mode}")
            try:
                result = await tool.execute({
                    "url": test_url,
                    "output_mode": mode
                })
                print(f"  Success: {result['success']}")
                print(f"  Content length: {result.get('content_length', 0)}")
                print(f"  Context warning: {result.get('context_length_warning', False)}")
                
                if result.get('error'):
                    print(f"  Error: {result['error']}")
                    
            except Exception as e:
                print(f"  Exception: {e}")
                
    except ImportError:
        print("Note: Dependency import issues expected in development environment")


def test_configuration():
    """Test the new configuration options."""
    print("\n" + "=" * 60)
    print("Testing Configuration and Schemas")
    print("=" * 60)
    
    try:
        from finalboss.builtin_tools.web_fetch import WebFetchTool
        
        # Test new output modes
        print(f"Available output modes: {list(WebFetchTool.OUTPUT_MODES.keys())}")
        
        for mode, description in WebFetchTool.OUTPUT_MODES.items():
            print(f"  {mode}: {description}")
        
        # Test thresholds
        print(f"\nContext warning threshold: {WebFetchTool.CONTEXT_LENGTH_WARNING_THRESHOLD:,} characters")
        print(f"Context hard limit: {WebFetchTool.CONTEXT_LENGTH_HARD_LIMIT:,} characters")
        
        # Test schemas
        input_schema = WebFetchTool.get_input_schema()
        output_schema = WebFetchTool.get_output_schema()
        config_schema = WebFetchTool.get_config_schema()
        
        print(f"\nInput schema default mode: {input_schema['properties']['output_mode']['default']}")
        print(f"Config schema default mode: {config_schema['properties']['default_output_mode']['default']}")
        
        print(f"Output schema includes context_length_warning: {'context_length_warning' in output_schema['properties']}")
        print(f"Output schema includes auto_processing_error: {'auto_processing_error' in output_schema['properties']}")
        
    except ImportError as e:
        print(f"Import error: {e}")


if __name__ == "__main__":
    asyncio.run(test_web_fetch_enhanced())
    test_configuration()
