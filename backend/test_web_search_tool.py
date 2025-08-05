#!/usr/bin/env python3
"""Test script for the WebSearchTool."""

import asyncio
import sys
import os

# Add the backend directory to the Python path
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.append(backend_dir)

from finalboss.builtin_tools.web_search import WebSearchTool


async def test_web_search():
    """Test the web search tool with various queries."""
    
    print("🔍 Testing Web Search Tool")
    print("=" * 50)
    
    # Initialize the tool
    tool = WebSearchTool()
    
    # Test 1: Basic text search
    print("\n1. Testing basic text search...")
    try:
        result = await tool.execute({
            'query': 'python programming tutorial',
            'search_type': 'text',
            'max_results': 3
        })
        
        if result['success']:
            print(f"✅ Success! Found {result['total_results']} results")
            for i, item in enumerate(result['results'][:2], 1):
                print(f"   {i}. {item.get('title', 'No title')}")
                print(f"      URL: {item.get('url', 'No URL')}")
                if 'snippet' in item:
                    snippet = item['snippet'][:100] + "..." if len(item['snippet']) > 100 else item['snippet']
                    print(f"      Snippet: {snippet}")
        else:
            print(f"❌ Failed: {result['error']}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
    
    # Test 2: News search
    print("\n2. Testing news search...")
    try:
        result = await tool.execute({
            'query': 'artificial intelligence',
            'search_type': 'news',
            'max_results': 2,
            'region': 'us-en'
        })
        
        if result['success']:
            print(f"✅ Success! Found {result['total_results']} news results")
            for i, item in enumerate(result['results'], 1):
                print(f"   {i}. {item.get('title', 'No title')}")
                print(f"      Date: {item.get('date', 'No date')}")
                print(f"      Source: {item.get('news_source', 'No source')}")
        else:
            print(f"❌ Failed: {result['error']}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
    
    # Test 3: Image search
    print("\n3. Testing image search...")
    try:
        result = await tool.execute({
            'query': 'python logo',
            'search_type': 'images',
            'max_results': 2
        })
        
        if result['success']:
            print(f"✅ Success! Found {result['total_results']} image results")
            for i, item in enumerate(result['results'], 1):
                print(f"   {i}. {item.get('title', 'No title')}")
                print(f"      Image URL: {item.get('image_url', 'No image URL')}")
                if 'width' in item and 'height' in item:
                    print(f"      Size: {item['width']}x{item['height']}")
        else:
            print(f"❌ Failed: {result['error']}")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
    
    # Test 4: Error handling
    print("\n4. Testing error handling (invalid search type)...")
    try:
        result = await tool.execute({
            'query': 'test query',
            'search_type': 'invalid_type'
        })
        
        if not result['success']:
            print(f"✅ Error correctly handled: {result['error']}")
        else:
            print("❌ Should have failed but didn't")
            
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
    
    print("\n" + "=" * 50)
    print("🎉 Web Search Tool testing completed!")


if __name__ == "__main__":
    asyncio.run(test_web_search())
