"""
Tests for tool formatting in both Ollama and OpenAI backends.
Verifies that tools are correctly formatted for system prompts.
"""

import os
import json
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from models.tool import Tool
from services.inference_service import InferenceService
from unittest.mock import Mock


class TestToolFormatting:
    
    @classmethod
    def setup_class(cls):
        """Setup database connection and create test tools"""
        db_url = os.getenv('DATABASE_URL', 'postgresql://finalboss:finalboss_password@localhost:5432/finalboss')
        cls.engine = create_engine(db_url)
        Session = sessionmaker(bind=cls.engine)
        cls.session = Session()
        
        # Get actual tools from database
        cls.web_tools = cls.session.query(Tool).filter(Tool.slug.like('%web%')).all()
        cls.inference_service = InferenceService(cls.session)
    
    @classmethod
    def teardown_class(cls):
        """Cleanup database connection"""
        cls.session.close()
    
    def test_ollama_tool_formatting_structure(self):
        """Test that Ollama tool formatting has correct structure"""
        formatted = self.inference_service._format_tools_for_ollama(self.web_tools)
        
        # Check top-level structure
        assert "tools" in formatted
        assert "tool_definitions" in formatted
        assert "available_tool_names" in formatted
        assert isinstance(formatted["tools"], list)
        assert isinstance(formatted["tool_definitions"], dict)
        assert isinstance(formatted["available_tool_names"], list)
        
        # Check that we have tools
        assert len(formatted["tools"]) > 0
        print(f"Found {len(formatted['tools'])} tools for Ollama formatting")
    
    def test_ollama_tool_fields(self):
        """Test that each Ollama-formatted tool has required fields"""
        formatted = self.inference_service._format_tools_for_ollama(self.web_tools)
        
        for tool_def in formatted["tools"]:
            # Required fields for system prompt construction
            assert "name" in tool_def, "Tool must have 'name' field (slug)"
            assert "display_name" in tool_def, "Tool must have 'display_name' field"
            assert "purpose" in tool_def, "Tool must have 'purpose' field"
            assert "parameters" in tool_def, "Tool must have 'parameters' field"
            assert "example" in tool_def, "Tool must have 'example' field"
            
            # Verify name is the slug (should contain hyphens, not spaces)
            assert "-" in tool_def["name"] or "_" in tool_def["name"] or tool_def["name"].islower(), \
                f"Tool name '{tool_def['name']}' should be slug format, not display name"
            
            # Verify display_name is human readable (may contain spaces)
            assert tool_def["display_name"], "Display name should not be empty"
            
            # Verify example uses the correct format
            assert "USE_TOOL:" in tool_def["example"], "Example should use USE_TOOL format"
            assert "PARAMETERS:" in tool_def["example"], "Example should use PARAMETERS format"
            
            print(f"✅ Tool: {tool_def['name']} -> {tool_def['display_name']}")
    
    def test_openai_tool_formatting_structure(self):
        """Test that OpenAI tool formatting has correct structure"""
        formatted = self.inference_service._format_tools_for_openai(self.web_tools)
        
        # Check top-level structure
        assert "tools" in formatted
        assert "tool_definitions" in formatted
        assert "available_tool_names" in formatted
        assert isinstance(formatted["tools"], list)
        assert isinstance(formatted["tool_definitions"], dict)
        assert isinstance(formatted["available_tool_names"], list)
        
        # Check that we have tools
        assert len(formatted["tools"]) > 0
        print(f"Found {len(formatted['tools'])} tools for OpenAI formatting")
    
    def test_openai_tool_fields(self):
        """Test that each OpenAI-formatted tool has required fields"""
        formatted = self.inference_service._format_tools_for_openai(self.web_tools)
        
        for tool_def in formatted["tools"]:
            # OpenAI function calling format
            assert "type" in tool_def, "Tool must have 'type' field"
            assert tool_def["type"] == "function", "Tool type must be 'function'"
            assert "function" in tool_def, "Tool must have 'function' field"
            
            # Function definition
            func_def = tool_def["function"]
            assert "name" in func_def, "Function must have 'name' field"
            assert "description" in func_def, "Function must have 'description' field"
            assert "parameters" in func_def, "Function must have 'parameters' field"
            
            # Fields needed for system prompt construction (added in fix)
            assert "name" in tool_def, "Tool must have 'name' field (slug) for system prompt"
            assert "display_name" in tool_def, "Tool must have 'display_name' field for system prompt"
            assert "purpose" in tool_def, "Tool must have 'purpose' field for system prompt"
            assert "example" in tool_def, "Tool must have 'example' field for system prompt"
            
            # Verify name consistency
            assert tool_def["name"] == func_def["name"], "Tool name and function name should match"
            
            print(f"✅ Tool: {tool_def['name']} -> {tool_def['display_name']}")
    
    def test_tool_name_consistency(self):
        """Test that both formats use consistent tool names (slugs)"""
        ollama_formatted = self.inference_service._format_tools_for_ollama(self.web_tools)
        openai_formatted = self.inference_service._format_tools_for_openai(self.web_tools)
        
        ollama_names = set(tool["name"] for tool in ollama_formatted["tools"])
        openai_names = set(tool["name"] for tool in openai_formatted["tools"])
        
        assert ollama_names == openai_names, "Both formats should use same tool names (slugs)"
        
        # Verify they match available_tool_names
        assert set(ollama_formatted["available_tool_names"]) == ollama_names
        assert set(openai_formatted["available_tool_names"]) == openai_names
        
        print(f"✅ Consistent tool names: {ollama_names}")
    
    def test_tool_examples_format(self):
        """Test that tool examples use correct format"""
        formatted = self.inference_service._format_tools_for_ollama(self.web_tools)
        
        for tool_def in formatted["tools"]:
            example = tool_def["example"]
            lines = example.strip().split('\n')
            
            # Should have exactly 2 lines: USE_TOOL and PARAMETERS
            assert len(lines) == 2, f"Example should have 2 lines, got {len(lines)}: {example}"
            
            # First line should be USE_TOOL with correct tool name
            use_tool_line = lines[0].strip()
            assert use_tool_line.startswith("USE_TOOL:"), f"First line should start with USE_TOOL:, got: {use_tool_line}"
            tool_name_in_example = use_tool_line.split(":", 1)[1].strip()
            assert tool_name_in_example == tool_def["name"], \
                f"Tool name in example '{tool_name_in_example}' should match tool name '{tool_def['name']}'"
            
            # Second line should be PARAMETERS with valid JSON
            params_line = lines[1].strip()
            assert params_line.startswith("PARAMETERS:"), f"Second line should start with PARAMETERS:, got: {params_line}"
            params_json = params_line.split(":", 1)[1].strip()
            
            # Should be valid JSON
            try:
                json.loads(params_json)
            except json.JSONDecodeError:
                assert False, f"Parameters should be valid JSON, got: {params_json}"
            
            print(f"✅ Example format valid for {tool_def['name']}")
    
    def test_parameter_structure(self):
        """Test that parameter structures are correct"""
        formatted = self.inference_service._format_tools_for_ollama(self.web_tools)
        
        for tool_def in formatted["tools"]:
            params = tool_def["parameters"]
            
            # Should have required and optional lists
            assert "required" in params, "Parameters should have 'required' list"
            assert "optional" in params, "Parameters should have 'optional' list"
            assert isinstance(params["required"], list), "Required should be a list"
            assert isinstance(params["optional"], list), "Optional should be a list"
            
            # Each parameter should have name, type, description
            for param_list in [params["required"], params["optional"]]:
                for param in param_list:
                    assert "name" in param, "Parameter should have 'name'"
                    assert "type" in param, "Parameter should have 'type'"
                    assert "description" in param, "Parameter should have 'description'"
                    assert isinstance(param["name"], str), "Parameter name should be string"
                    assert isinstance(param["type"], str), "Parameter type should be string"
            
            print(f"✅ Parameter structure valid for {tool_def['name']}")
    
    def test_web_tools_specific_content(self):
        """Test specific content for web tools"""
        formatted = self.inference_service._format_tools_for_ollama(self.web_tools)
        
        # Find web-search and web-fetch tools
        web_search_tool = None
        web_fetch_tool = None
        
        for tool_def in formatted["tools"]:
            if tool_def["name"] == "web-search":
                web_search_tool = tool_def
            elif tool_def["name"] == "web-fetch":
                web_fetch_tool = tool_def
        
        assert web_search_tool is not None, "Should have web-search tool"
        assert web_fetch_tool is not None, "Should have web-fetch tool"
        
        # Test web-search specific content
        assert "search" in web_search_tool["purpose"].lower(), "Web search purpose should mention search"
        assert "query" in str(web_search_tool["parameters"]).lower(), "Web search should have query parameter"
        
        # Test web-fetch specific content  
        assert "fetch" in web_fetch_tool["purpose"].lower() or "get" in web_fetch_tool["purpose"].lower(), \
            "Web fetch purpose should mention fetch or get"
        assert "url" in str(web_fetch_tool["parameters"]).lower(), "Web fetch should have url parameter"
        
        print(f"✅ Web-search purpose: {web_search_tool['purpose']}")
        print(f"✅ Web-fetch purpose: {web_fetch_tool['purpose']}")


if __name__ == "__main__":
    # Run tests directly
    test_instance = TestToolFormatting()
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
                failed += 1
        
        print(f"\n=== RESULTS ===")
        print(f"Passed: {passed}")
        print(f"Failed: {failed}")
        print(f"Total: {passed + failed}")
        
    finally:
        test_instance.teardown_class()