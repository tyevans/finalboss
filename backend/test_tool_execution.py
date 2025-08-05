"""
Tests for tool execution pipeline.
Tests both web-search and web-fetch tool execution.
"""

import os
import asyncio
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from models.tool import Tool
from routers.tool_execution import execute_builtin_tool
from unittest.mock import Mock, patch


class TestToolExecution:
    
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
    
    def test_web_search_tool_execution(self):
        """Test web-search tool execution"""
        parameters = {"query": "python testing", "max_results": 3}
        
        async def run_test():
            # Mock the WebSearchTool to avoid actual web requests
            with patch('finalboss.builtin_tools.web_search.WebSearchTool') as mock_tool_class:
                # Setup mock instance
                mock_tool_instance = Mock()
                mock_tool_class.return_value = mock_tool_instance
                
                # Mock the execute method to return fake results
                mock_tool_instance.execute.return_value = {
                    "success": True,
                    "results": [
                        {"title": "Python Testing Guide", "url": "https://example.com/test1", "snippet": "Learn Python testing"},
                        {"title": "Advanced Testing", "url": "https://example.com/test2", "snippet": "Advanced testing techniques"}
                    ],
                    "query": "python testing",
                    "total_results": 2
                }
                
                # Execute the tool
                result = await execute_builtin_tool(self.web_search_tool, parameters, self.session)
                
                # Verify the tool was called correctly
                mock_tool_class.assert_called_once()
                mock_tool_instance.execute.assert_called_once_with(parameters)
                
                # Verify the result
                assert result["success"] is True
                assert "results" in result
                assert len(result["results"]) == 2
                assert result["query"] == "python testing"
                
                print(f"✅ Web search executed successfully: {result}")
                return result
        
        # Run the async test
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_web_fetch_tool_execution(self):
        """Test web-fetch tool execution"""
        parameters = {"url": "https://httpbin.org/json", "timeout": 30}
        
        async def run_test():
            # Mock the WebFetchTool to avoid actual web requests
            with patch('finalboss.builtin_tools.web_fetch.WebFetchTool') as mock_tool_class:
                # Setup mock instance
                mock_tool_instance = Mock()
                mock_tool_class.return_value = mock_tool_instance
                
                # Mock the execute method to return fake content
                mock_tool_instance.execute.return_value = {
                    "success": True,
                    "content": '{"slideshow": {"title": "Sample JSON"}}',
                    "content_type": "application/json",
                    "status_code": 200,
                    "url": "https://httpbin.org/json",
                    "size": 42
                }
                
                # Execute the tool
                result = await execute_builtin_tool(self.web_fetch_tool, parameters, self.session)
                
                # Verify the tool was called correctly
                mock_tool_class.assert_called_once()
                mock_tool_instance.execute.assert_called_once_with(parameters)
                
                # Verify the result
                assert result["success"] is True
                assert "content" in result
                assert result["status_code"] == 200
                assert result["url"] == "https://httpbin.org/json"
                
                print(f"✅ Web fetch executed successfully: {result}")
                return result
        
        # Run the async test
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_invalid_tool_slug(self):
        """Test execution with invalid tool slug"""
        # Create a mock tool with invalid slug
        invalid_tool = Mock()
        invalid_tool.slug = "invalid-tool"
        invalid_tool.name = "Invalid Tool"
        
        parameters = {}
        
        async def run_test():
            result = await execute_builtin_tool(invalid_tool, parameters, self.session)
            
            # Should fail with implementation not found
            assert result["success"] is False
            assert "implementation not found" in result["error"].lower()
            assert "invalid-tool" in result["error"]  # Should show the slug
            
            print(f"✅ Invalid tool correctly rejected: {result}")
            return result
        
        # Run the async test
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_tool_execution_exception_handling(self):
        """Test tool execution exception handling"""
        parameters = {"query": "test"}
        
        async def run_test():
            # Mock the WebSearchTool to raise an exception
            with patch('finalboss.builtin_tools.web_search.WebSearchTool') as mock_tool_class:
                # Setup mock to raise exception on instantiation
                mock_tool_class.side_effect = Exception("Tool initialization failed")
                
                # Execute the tool
                result = await execute_builtin_tool(self.web_search_tool, parameters, self.session)
                
                # Should handle the exception gracefully
                assert result["success"] is False
                assert "error" in result
                assert "Tool initialization failed" in result["error"]
                
                print(f"✅ Exception handled correctly: {result}")
                return result
        
        # Run the async test
        result = asyncio.run(run_test())
        assert result is not None
    
    def test_web_search_parameters_validation(self):
        """Test web-search with various parameter combinations"""
        test_cases = [
            # Valid parameters
            {"query": "test", "max_results": 5},
            {"query": "python"},  # Without max_results
            {"query": "machine learning", "max_results": 10, "search_type": "text"},
            
            # Edge cases
            {"query": ""},  # Empty query
            {},  # No parameters
        ]
        
        async def run_test():
            for i, parameters in enumerate(test_cases):
                with patch('finalboss.builtin_tools.web_search.WebSearchTool') as mock_tool_class:
                    # Setup mock instance
                    mock_tool_instance = Mock()
                    mock_tool_class.return_value = mock_tool_instance
                    
                    # Mock different responses based on parameters
                    if not parameters.get("query"):
                        # Empty query should return error
                        mock_tool_instance.execute.return_value = {
                            "success": False,
                            "error": "Query parameter is required"
                        }
                    else:
                        # Valid query should return results
                        mock_tool_instance.execute.return_value = {
                            "success": True,
                            "results": [],
                            "query": parameters.get("query", ""),
                            "total_results": 0
                        }
                    
                    # Execute the tool
                    result = await execute_builtin_tool(self.web_search_tool, parameters, self.session)
                    
                    # Verify tool was called
                    mock_tool_instance.execute.assert_called_once_with(parameters)
                    
                    print(f"✅ Test case {i+1} passed: {parameters} -> {result['success']}")
        
        # Run the async test
        asyncio.run(run_test())
    
    def test_web_fetch_parameters_validation(self):
        """Test web-fetch with various parameter combinations"""
        test_cases = [
            # Valid parameters
            {"url": "https://example.com"},
            {"url": "https://example.com", "timeout": 60},
            {"url": "https://api.example.com", "headers": {"User-Agent": "Test"}},
            
            # Edge cases
            {"url": ""},  # Empty URL
            {},  # No parameters
            {"url": "invalid-url"},  # Invalid URL format
        ]
        
        async def run_test():
            for i, parameters in enumerate(test_cases):
                with patch('finalboss.builtin_tools.web_fetch.WebFetchTool') as mock_tool_class:
                    # Setup mock instance
                    mock_tool_instance = Mock()
                    mock_tool_class.return_value = mock_tool_instance
                    
                    # Mock different responses based on parameters
                    if not parameters.get("url") or parameters.get("url") == "invalid-url":
                        # Invalid URL should return error
                        mock_tool_instance.execute.return_value = {
                            "success": False,
                            "error": "Invalid or missing URL parameter"
                        }
                    else:
                        # Valid URL should return success
                        mock_tool_instance.execute.return_value = {
                            "success": True,
                            "content": "Mock content",
                            "status_code": 200,
                            "url": parameters["url"]
                        }
                    
                    # Execute the tool
                    result = await execute_builtin_tool(self.web_fetch_tool, parameters, self.session)
                    
                    # Verify tool was called
                    mock_tool_instance.execute.assert_called_once_with(parameters)
                    
                    print(f"✅ Test case {i+1} passed: {parameters} -> {result['success']}")
        
        # Run the async test
        asyncio.run(run_test())
    
    def test_tool_config_passing(self):
        """Test that tool configuration is passed correctly"""
        parameters = {"query": "test"}
        
        async def run_test():
            # Set up a tool with specific default config
            tool_with_config = Mock()
            tool_with_config.slug = "web-search"
            tool_with_config.name = "Web Search"
            tool_with_config.default_config = {"max_results": 10, "engine": "duckduckgo"}
            
            with patch('finalboss.builtin_tools.web_search.WebSearchTool') as mock_tool_class:
                # Setup mock instance
                mock_tool_instance = Mock()
                mock_tool_class.return_value = mock_tool_instance
                mock_tool_instance.execute.return_value = {"success": True, "results": []}
                
                # Execute the tool
                result = await execute_builtin_tool(tool_with_config, parameters, self.session)
                
                # Verify the tool was instantiated with the correct config
                mock_tool_class.assert_called_once_with(
                    config=tool_with_config.default_config,
                    db_session=self.session
                )
                
                print(f"✅ Tool config passed correctly: {tool_with_config.default_config}")
                return result
        
        # Run the async test
        result = asyncio.run(run_test())
        assert result is not None


if __name__ == "__main__":
    # Run tests directly
    test_instance = TestToolExecution()
    test_instance.setup_class()
    
    try:
        # Run all test methods
        test_methods = [method for method in dir(test_instance) if method.startswith('test_')]
        
        passed = 0
        failed = 0
        
        for method_name in test_methods:
            try:
                print(f"\nRunning {method_name}...")
                method = getattr(test_instance, method_name)
                method()
                print(f"✅ {method_name} PASSED")
                passed += 1
            except Exception as e:
                print(f"❌ {method_name} FAILED: {e}")
                import traceback
                traceback.print_exc()
                failed += 1
        
        print(f"\n=== RESULTS ===")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Total: {passed + failed}")
        
    finally:
        test_instance.teardown_class()