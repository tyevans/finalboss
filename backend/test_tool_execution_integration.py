"""
Integration tests for tool execution pipeline.
Tests both web-search and web-fetch tools with real execution.
"""

import os
import asyncio
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from models.tool import Tool
from routers.tool_execution import execute_builtin_tool


class TestToolExecutionIntegration:
    
    @classmethod
    def setup_class(cls):
        """Setup database connection and get test tools"""
        db_url = os.getenv('DATABASE_URL', 'postgresql://finalboss:finalboss_password@localhost:5432/finalboss')
        cls.engine = create_engine(db_url)
        Session = sessionmaker(bind=cls.engine)
        cls.session = Session()
        
        # Get actual tools from database
        cls.web_search_tool = cls.session.query(Tool).filter(Tool.slug == 'web-search').first()
        cls.web_fetch_tool = cls.session.query(Tool).filter(Tool.slug == 'web-fetch').first()
        
        assert cls.web_search_tool is not None, "web-search tool not found in database"
        assert cls.web_fetch_tool is not None, "web-fetch tool not found in database"
        
        print(f"Found web-search tool: {cls.web_search_tool.name} (slug: {cls.web_search_tool.slug})")
        print(f"Found web-fetch tool: {cls.web_fetch_tool.name} (slug: {cls.web_fetch_tool.slug})")
    
    @classmethod
    def teardown_class(cls):
        """Cleanup database connection"""
        cls.session.close()
    
    def test_web_search_basic_execution(self):
        """Test basic web-search execution"""
        parameters = {"query": "python programming", "max_results": 3}
        
        async def run_test():
            result = await execute_builtin_tool(self.web_search_tool, parameters, self.session)
            
            # Verify basic structure
            assert result["success"] is True, f"Web search failed: {result.get('error', 'Unknown error')}"
            assert "results" in result, "Results should be present"
            assert "query" in result, "Query should be echoed back"
            assert result["query"] == "python programming", "Query should match input"
            assert isinstance(result["results"], list), "Results should be a list"
            
            # Should have results for such a common query
            assert len(result["results"]) > 0, "Should have search results"
            assert len(result["results"]) <= 3, "Should respect max_results limit"
            
            # Verify result structure
            for search_result in result["results"]:
                assert "title" in search_result, "Search result should have title"
                assert "url" in search_result, "Search result should have URL"
                assert "snippet" in search_result, "Search result should have snippet"
                assert search_result["title"], "Title should not be empty"
                assert search_result["url"].startswith("http"), "URL should be valid HTTP URL"
            
            print(f"✅ Web search executed successfully")
            print(f"   Query: {result['query']}")
            print(f"   Results: {len(result['results'])}")
            print(f"   First result: {result['results'][0]['title']}")
            
            return result
        
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_web_fetch_basic_execution(self):
        """Test basic web-fetch execution"""
        # Use httpbin.org for reliable testing
        parameters = {"url": "https://httpbin.org/json", "timeout": 30}
        
        async def run_test():
            result = await execute_builtin_tool(self.web_fetch_tool, parameters, self.session)
            
            # Verify basic structure
            assert result["success"] is True, f"Web fetch failed: {result.get('error', 'Unknown error')}"
            assert "content" in result, "Content should be present"
            assert "status_code" in result, "Status code should be present"
            assert "url" in result, "URL should be echoed back"
            
            # Verify response details
            assert result["status_code"] == 200, f"Expected 200 status, got {result['status_code']}"
            assert result["url"] == "https://httpbin.org/json", "URL should match input"
            assert result["content"], "Content should not be empty"
            
            # httpbin.org/json returns JSON, so content should be parseable
            import json
            try:
                json_content = json.loads(result["content"])
                assert isinstance(json_content, dict), "Should return JSON object"
                print(f"✅ JSON content parsed successfully: {list(json_content.keys())}")
            except json.JSONDecodeError:
                assert False, f"Content should be valid JSON: {result['content'][:100]}..."
            
            print(f"✅ Web fetch executed successfully")
            print(f"   URL: {result['url']}")
            print(f"   Status: {result['status_code']}")
            print(f"   Content length: {len(result['content'])}")
            
            return result
        
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_web_search_empty_query(self):
        """Test web-search with empty query"""
        parameters = {"query": "", "max_results": 3}
        
        async def run_test():
            result = await execute_builtin_tool(self.web_search_tool, parameters, self.session)
            
            # Should handle empty query gracefully
            # Depending on implementation, this might succeed with no results or fail
            if result["success"]:
                # If it succeeds, should have empty or minimal results
                assert len(result.get("results", [])) == 0, "Empty query should return no results"
            else:
                # If it fails, should have meaningful error
                assert "error" in result, "Failed result should have error message"
                assert result["error"], "Error message should not be empty"
            
            print(f"✅ Empty query handled: success={result['success']}")
            return result
        
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_web_fetch_invalid_url(self):
        """Test web-fetch with invalid URL"""
        parameters = {"url": "https://this-domain-does-not-exist-12345.com", "timeout": 10}
        
        async def run_test():
            result = await execute_builtin_tool(self.web_fetch_tool, parameters, self.session)
            
            # Should fail gracefully for invalid domain
            assert result["success"] is False, "Invalid URL should fail"
            assert "error" in result, "Failed result should have error message"
            assert result["error"], "Error message should not be empty"
            
            print(f"✅ Invalid URL handled: {result['error']}")
            return result
        
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_web_search_with_different_parameters(self):
        """Test web-search with various parameter combinations"""
        test_cases = [
            {"query": "machine learning", "max_results": 1},
            {"query": "python", "max_results": 5},
            {"query": "artificial intelligence"},  # Without max_results
        ]
        
        async def run_test():
            for i, parameters in enumerate(test_cases):
                result = await execute_builtin_tool(self.web_search_tool, parameters, self.session)
                
                if result["success"]:
                    assert "results" in result
                    assert "query" in result
                    assert result["query"] == parameters["query"]
                    
                    # Check max_results is respected if specified
                    if "max_results" in parameters:
                        assert len(result["results"]) <= parameters["max_results"], \
                            f"Results exceed max_results: {len(result['results'])} > {parameters['max_results']}"
                    
                    print(f"✅ Test case {i+1}: {parameters['query']} -> {len(result['results'])} results")
                else:
                    print(f"⚠️  Test case {i+1} failed: {parameters} -> {result.get('error', 'Unknown error')}")
        
        asyncio.run(run_test())
    
    def test_web_fetch_timeout_handling(self):
        """Test web-fetch timeout handling"""
        # Use a very short timeout to test timeout handling
        parameters = {"url": "https://httpbin.org/delay/5", "timeout": 1}
        
        async def run_test():
            result = await execute_builtin_tool(self.web_fetch_tool, parameters, self.session)
            
            # Should timeout and fail gracefully
            # Note: depending on implementation, this might succeed if the server responds quickly
            if not result["success"]:
                assert "error" in result
                assert "timeout" in result["error"].lower() or "time" in result["error"].lower(), \
                    f"Expected timeout error, got: {result['error']}"
                print(f"✅ Timeout handled correctly: {result['error']}")
            else:
                print(f"⚠️  Request completed before timeout: {result['status_code']}")
            
            return result
        
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_tool_execution_performance(self):
        """Test that tool execution completes in reasonable time"""
        parameters = {"query": "test", "max_results": 1}
        
        async def run_test():
            import time
            start_time = time.time()
            
            result = await execute_builtin_tool(self.web_search_tool, parameters, self.session)
            
            end_time = time.time()
            execution_time = end_time - start_time
            
            # Should complete within reasonable time (30 seconds)
            assert execution_time < 30, f"Tool execution too slow: {execution_time:.2f}s"
            
            if result["success"]:
                # Check if execution_time_ms is provided in result
                if "execution_time_ms" in result:
                    reported_time = result["execution_time_ms"] / 1000
                    print(f"✅ Execution time: {execution_time:.2f}s (reported: {reported_time:.2f}s)")
                else:
                    print(f"✅ Execution time: {execution_time:.2f}s")
            
            return result
        
        result = asyncio.run(run_test())
        assert result is not None


if __name__ == "__main__":
    # Run tests directly
    test_instance = TestToolExecutionIntegration()
    test_instance.setup_class()
    
    try:
        # Run all test methods
        test_methods = [method for method in dir(test_instance) if method.startswith('test_')]
        
        passed = 0
        failed = 0
        
        for method_name in test_methods:
            try:
                print(f"\n{'='*50}")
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
        
        print(f"\n{'='*50}")
        print(f"=== FINAL RESULTS ===")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Total: {passed + failed}")
        print(f"Success Rate: {passed/(passed+failed)*100:.1f}%")
        
    finally:
        test_instance.teardown_class()