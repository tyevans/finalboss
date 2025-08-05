"""
End-to-end integration tests for the complete tool usage flow.
Tests the full pipeline: LLM response -> parse tool calls -> execute tools -> return results.
"""

import os
import asyncio
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from models.tool import Tool
from models.agent import Agent
from services.tool_execution_service import ToolExecutionService


class TestCompleteToolFlow:
    
    @classmethod
    def setup_class(cls):
        """Setup database connection and test data"""
        db_url = os.getenv('DATABASE_URL', 'postgresql://finalboss:finalboss_password@localhost:5432/finalboss')
        cls.engine = create_engine(db_url)
        Session = sessionmaker(bind=cls.engine)
        cls.session = Session()
        
        # Get test tools and create a test agent
        cls.tool_service = ToolExecutionService(cls.session)
        cls.web_search_tool = cls.session.query(Tool).filter(Tool.slug == 'web-search').first()
        cls.web_fetch_tool = cls.session.query(Tool).filter(Tool.slug == 'web-fetch').first()
        
        # Get any available agent for testing
        cls.test_agent = cls.session.query(Agent).first()
        
        assert cls.web_search_tool is not None, "web-search tool not found"
        assert cls.web_fetch_tool is not None, "web-fetch tool not found"
        assert cls.test_agent is not None, "No agent found for testing"
        
        print(f"Using test agent: {cls.test_agent.name} (ID: {cls.test_agent.id})")
        print(f"Available tools: web-search, web-fetch")
    
    @classmethod
    def teardown_class(cls):
        """Cleanup database connection"""
        cls.session.close()
    
    def test_single_tool_call_flow(self):
        """Test complete flow with single tool call"""
        # Simulate LLM response with tool call
        llm_response = """
I'll search for information about Python testing.

USE_TOOL: web-search
PARAMETERS: {"query": "python unit testing best practices", "max_results": 3}

Let me get those results for you.
        """
        
        async def run_test():
            # Step 1: Parse tool calls from LLM response
            tool_calls = self.tool_service.parse_tool_calls(llm_response)
            
            assert len(tool_calls) == 1, f"Expected 1 tool call, got {len(tool_calls)}"
            
            tool_call = tool_calls[0]
            assert tool_call["name"] == "web-search", f"Expected web-search, got {tool_call['name']}"
            assert "query" in tool_call["parameters"], "Expected query parameter"
            assert tool_call["parameters"]["query"] == "python unit testing best practices"
            assert tool_call["parameters"]["max_results"] == 3
            
            print(f"✅ Parsed tool call: {tool_call['name']} with {len(tool_call['parameters'])} parameters")
            
            # Step 2: Execute the tool call
            result = await self.tool_service.execute_tool_call(self.test_agent, tool_call)
            
            assert result["success"] is True, f"Tool execution failed: {result.get('error', 'Unknown error')}"
            assert "results" in result, "Expected search results"
            assert len(result["results"]) > 0, "Expected some search results"
            assert len(result["results"]) <= 3, "Results should respect max_results limit"
            
            print(f"✅ Executed tool successfully: {len(result['results'])} results")
            print(f"   First result: {result['results'][0]['title']}")
            
            # Step 3: Verify complete flow worked
            return {"tool_calls": tool_calls, "execution_result": result}
        
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_multiple_tool_calls_flow(self):
        """Test complete flow with multiple tool calls"""
        # Simulate LLM response with multiple tool calls
        llm_response = """
I'll first search for information, then fetch a specific page.

USE_TOOL: web-search
PARAMETERS: {"query": "python requests library", "max_results": 1}

Now let me fetch some JSON data:

USE_TOOL: web-fetch
PARAMETERS: {"url": "https://httpbin.org/json", "timeout": 30}

Both tasks are now complete.
        """
        
        async def run_test():
            # Step 1: Parse multiple tool calls
            tool_calls = self.tool_service.parse_tool_calls(llm_response)
            
            assert len(tool_calls) == 2, f"Expected 2 tool calls, got {len(tool_calls)}"
            
            # Verify first tool call
            assert tool_calls[0]["name"] == "web-search"
            assert tool_calls[0]["parameters"]["query"] == "python requests library"
            assert tool_calls[0]["parameters"]["max_results"] == 1
            
            # Verify second tool call
            assert tool_calls[1]["name"] == "web-fetch"
            assert tool_calls[1]["parameters"]["url"] == "https://httpbin.org/json"
            assert tool_calls[1]["parameters"]["timeout"] == 30
            
            print(f"✅ Parsed {len(tool_calls)} tool calls")
            
            # Step 2: Execute all tool calls
            results = await self.tool_service.execute_tool_calls(self.test_agent, tool_calls)
            
            assert len(results) == 2, f"Expected 2 results, got {len(results)}"
            
            # Verify first result (web-search)
            search_result = results[0]
            assert search_result["success"] is True, f"Search failed: {search_result.get('error', 'Unknown')}"
            assert search_result["tool_name"] == "web-search"
            assert "result" in search_result
            assert "results" in search_result["result"]
            
            # Verify second result (web-fetch)
            fetch_result = results[1]
            assert fetch_result["success"] is True, f"Fetch failed: {fetch_result.get('error', 'Unknown')}"
            assert fetch_result["tool_name"] == "web-fetch"
            assert "result" in fetch_result
            assert "content" in fetch_result["result"]
            
            print(f"✅ Executed all tools successfully")
            print(f"   Search results: {len(search_result['result']['results'])}")
            print(f"   Fetch status: {fetch_result['result']['status_code']}")
            
            return {"tool_calls": tool_calls, "execution_results": results}
        
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_malformed_tool_call_handling(self):
        """Test handling of malformed tool calls"""
        # Simulate LLM response with malformed tool call
        llm_response = """
I'll try to search but make some formatting mistakes.

USE_TOOL: web-search
PARAMETERS: {this is not valid json

Let me also try an invalid tool:

USE_TOOL: nonexistent-tool
PARAMETERS: {"query": "test"}

And a correctly formatted one:

USE_TOOL: web-search
PARAMETERS: {"query": "valid query"}
        """
        
        async def run_test():
            # Step 1: Parse tool calls (should handle malformed ones gracefully)
            tool_calls = self.tool_service.parse_tool_calls(llm_response)
            
            # Should get at least the valid ones
            assert len(tool_calls) >= 1, "Should parse at least one valid tool call"
            
            # Find the valid tool call
            valid_calls = [tc for tc in tool_calls if tc["name"] == "web-search" and tc["parameters"].get("query") == "valid query"]
            assert len(valid_calls) == 1, "Should have one valid web-search call"
            
            print(f"✅ Parsed {len(tool_calls)} tool calls from malformed input")
            
            # Step 2: Execute tool calls (should handle invalid tools gracefully)
            results = await self.tool_service.execute_tool_calls(self.test_agent, tool_calls)
            
            assert len(results) == len(tool_calls), "Should have results for all parsed calls"
            
            # Check that valid calls succeeded and invalid ones failed appropriately
            success_count = sum(1 for r in results if r["success"])
            assert success_count >= 1, "At least one tool call should succeed"
            
            print(f"✅ Executed tools: {success_count}/{len(results)} succeeded")
            
            return {"tool_calls": tool_calls, "execution_results": results}
        
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_case_insensitive_tool_calls(self):
        """Test that tool calls work with different cases"""
        # Simulate LLM response with different case variations
        llm_response = """
Let me try different case variations:

use_tool: web-search
parameters: {"query": "lowercase test"}

USE_Tool: web-search
Parameters: {"query": "mixed case test"}
        """
        
        async def run_test():
            # Step 1: Parse case-insensitive tool calls
            tool_calls = self.tool_service.parse_tool_calls(llm_response)
            
            assert len(tool_calls) == 2, f"Expected 2 tool calls, got {len(tool_calls)}"
            
            for tool_call in tool_calls:
                assert tool_call["name"] == "web-search"
                assert "query" in tool_call["parameters"]
                assert "test" in tool_call["parameters"]["query"]
            
            print(f"✅ Parsed {len(tool_calls)} case-insensitive tool calls")
            
            # Step 2: Execute the tools
            results = await self.tool_service.execute_tool_calls(self.test_agent, tool_calls)
            
            assert len(results) == 2, "Should execute both tool calls"
            
            for result in results:
                assert result["success"] is True, f"Tool call failed: {result.get('error', 'Unknown')}"
                assert result["tool_name"] == "web-search"
            
            print(f"✅ Both case-insensitive calls executed successfully")
            
            return {"tool_calls": tool_calls, "execution_results": results}
        
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_multiline_json_parameters(self):
        """Test tool calls with multiline JSON parameters"""
        llm_response = """
I'll use a tool with complex parameters:

USE_TOOL: web-fetch
PARAMETERS: {
    "url": "https://httpbin.org/post",
    "method": "POST",
    "headers": {
        "Content-Type": "application/json",
        "User-Agent": "Test Agent"
    },
    "timeout": 30
}

This should work with multiline JSON.
        """
        
        async def run_test():
            # Step 1: Parse multiline JSON parameters
            tool_calls = self.tool_service.parse_tool_calls(llm_response)
            
            assert len(tool_calls) == 1, f"Expected 1 tool call, got {len(tool_calls)}"
            
            tool_call = tool_calls[0]
            assert tool_call["name"] == "web-fetch"
            
            params = tool_call["parameters"]
            assert params["url"] == "https://httpbin.org/post"
            assert params["timeout"] == 30
            assert "headers" in params
            assert params["headers"]["Content-Type"] == "application/json"
            assert params["headers"]["User-Agent"] == "Test Agent"
            
            print(f"✅ Parsed multiline JSON parameters successfully")
            print(f"   URL: {params['url']}")
            print(f"   Headers: {len(params['headers'])} items")
            
            # Note: We won't execute this since it's a POST request to httpbin
            # and our web-fetch tool might not support POST method
            
            return {"tool_calls": tool_calls}
        
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_performance_with_large_response(self):
        """Test performance with large LLM response containing tool calls"""
        # Create a large response with tool calls embedded
        large_text = "This is a long explanation. " * 1000  # ~30KB of text
        
        llm_response = f"""
{large_text}

Now I'll use a tool:

USE_TOOL: web-search
PARAMETERS: {{"query": "performance test", "max_results": 1}}

{large_text}

And another tool:

USE_TOOL: web-fetch
PARAMETERS: {{"url": "https://httpbin.org/json"}}

{large_text}
        """
        
        async def run_test():
            import time
            
            start_time = time.time()
            
            # Step 1: Parse tool calls from large response
            tool_calls = self.tool_service.parse_tool_calls(llm_response)
            
            parse_time = time.time() - start_time
            
            assert len(tool_calls) == 2, f"Expected 2 tool calls, got {len(tool_calls)}"
            assert parse_time < 1.0, f"Parsing took too long: {parse_time:.2f}s"
            
            print(f"✅ Parsed large response in {parse_time:.3f}s")
            print(f"   Response size: {len(llm_response):,} characters")
            print(f"   Tool calls found: {len(tool_calls)}")
            
            # Step 2: Execute one tool call to verify it works
            if tool_calls:
                search_call = next((tc for tc in tool_calls if tc["name"] == "web-search"), None)
                if search_call:
                    exec_start = time.time()
                    result = await self.tool_service.execute_tool_call(self.test_agent, search_call)
                    exec_time = time.time() - exec_start
                    
                    assert result["success"] is True, "Tool execution should succeed"
                    print(f"✅ Executed tool in {exec_time:.3f}s")
            
            return {"parse_time": parse_time, "tool_calls": tool_calls, "response_size": len(llm_response)}
        
        result = asyncio.run(run_test())
        assert result is not None


if __name__ == "__main__":
    # Run tests directly
    test_instance = TestCompleteToolFlow()
    test_instance.setup_class()
    
    try:
        # Run all test methods (exclude test_agent attribute)
        test_methods = [method for method in dir(test_instance) 
                       if method.startswith('test_') and callable(getattr(test_instance, method))]
        
        passed = 0
        failed = 0
        
        for method_name in test_methods:
            try:
                print(f"\n{'='*60}")
                print(f"Running {method_name}...")
                method = getattr(test_instance, method_name)
                method()
                print(f"✅ {method_name} PASSED")
                passed += 1
            except Exception as e:
                print(f"❌ {method_name} FAILED: {e}")
                import traceback
                traceback.print_exc()
                failed += 1
        
        print(f"\n{'='*60}")
        print(f"=== FINAL RESULTS ===")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Total: {passed + failed}")
        print(f"Success Rate: {passed/(passed+failed)*100:.1f}%")
        
        if failed == 0:
            print("🎉 ALL TESTS PASSED! The complete tool flow is working correctly.")
        
    finally:
        test_instance.teardown_class()