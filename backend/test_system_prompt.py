"""
Tests for system prompt generation and tool presentation.
Verifies that tools are correctly presented to LLMs in system prompts.
"""

import os
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine
from models.tool import Tool
from models.agent import Agent
from services.inference_service import InferenceService
from schemas.agent_query import AgentQueryRequest


class TestSystemPrompt:
    
    @classmethod
    def setup_class(cls):
        """Setup database connection and test data"""
        db_url = os.getenv('DATABASE_URL', 'postgresql://finalboss:finalboss_password@localhost:5432/finalboss')
        cls.engine = create_engine(db_url)
        Session = sessionmaker(bind=cls.engine)
        cls.session = Session()
        
        # Get test data
        cls.inference_service = InferenceService(cls.session)
        cls.web_tools = cls.session.query(Tool).filter(Tool.slug.like('%web%')).all()
        cls.test_agent = cls.session.query(Agent).first()
        
        assert len(cls.web_tools) >= 2, "Should have at least 2 web tools"
        assert cls.test_agent is not None, "Should have test agent"
        
        print(f"Testing with {len(cls.web_tools)} tools and agent: {cls.test_agent.name}")
    
    @classmethod
    def teardown_class(cls):
        """Cleanup database connection"""
        cls.session.close()
    
    def test_ollama_system_prompt_structure(self):
        """Test system prompt structure for Ollama backend"""
        # Create a test request
        request = AgentQueryRequest(message="Test message")
        
        # Format tools for Ollama
        formatted_tools = self.inference_service._format_tools_for_ollama(self.web_tools)
        
        # Build messages (this generates the system prompt)
        messages = self.inference_service._build_messages(self.test_agent, request, formatted_tools)
        
        # Find the system message
        system_message = next((msg for msg in messages if msg["role"] == "system"), None)
        assert system_message is not None, "Should have system message"
        
        system_content = system_message["content"]
        
        # Verify essential sections
        assert "=== AVAILABLE TOOLS ===" in system_content, "Should have tools section"
        assert "=== HOW TO USE TOOLS ===" in system_content, "Should have usage instructions"
        
        # Verify tool listing format
        assert "TOOL: web-search" in system_content, "Should show web-search tool with slug"
        assert "TOOL: web-fetch" in system_content, "Should show web-fetch tool with slug"
        assert "DISPLAY NAME: Web Search" in system_content, "Should show display names"
        assert "DISPLAY NAME: Web Fetch" in system_content, "Should show display names"
        
        # Verify examples use correct format
        assert "USE_TOOL: web-search" in system_content, "Examples should use correct tool slug"
        assert "USE_TOOL: web-fetch" in system_content, "Examples should use correct tool slug"
        assert "PARAMETERS:" in system_content, "Examples should show PARAMETERS format"
        
        print("✅ System prompt structure is correct")
        print(f"   Length: {len(system_content):,} characters")
        print(f"   Tools mentioned: {system_content.count('TOOL:')}")
        
        return system_content
    
    def test_system_prompt_instructions_clarity(self):
        """Test that system prompt instructions are clear about slug vs display name"""
        request = AgentQueryRequest(message="Test message")
        formatted_tools = self.inference_service._format_tools_for_ollama(self.web_tools)
        messages = self.inference_service._build_messages(self.test_agent, request, formatted_tools)
        
        system_content = messages[0]["content"]
        
        # Verify critical instructions are present
        assert "CRITICAL - USE THE SLUG, NOT THE DISPLAY NAME:" in system_content, \
            "Should have critical warning about slug vs display name"
        
        assert "✅ CORRECT: USE_TOOL: web-search" in system_content, \
            "Should show correct usage example"
        
        assert "❌ WRONG: USE_TOOL: Web Search" in system_content, \
            "Should show wrong usage example"
        
        assert "ALWAYS use the slug in USE_TOOL commands" in system_content, \
            "Should emphasize slug usage"
        
        # Verify explanation is clear
        assert "Tool slugs are lowercase with hyphens" in system_content, \
            "Should explain slug format"
        
        assert "Display names have spaces and capitals" in system_content, \
            "Should explain display name format"
        
        print("✅ System prompt instructions are clear and explicit")
        return system_content
    
    def test_tool_parameter_presentation(self):
        """Test that tool parameters are presented clearly"""
        request = AgentQueryRequest(message="Test message")
        formatted_tools = self.inference_service._format_tools_for_ollama(self.web_tools)
        messages = self.inference_service._build_messages(self.test_agent, request, formatted_tools)
        
        system_content = messages[0]["content"]
        
        # Should have parameter sections
        assert "REQUIRED:" in system_content, "Should show required parameters"
        assert "OPTIONAL:" in system_content, "Should show optional parameters"
        
        # Find individual tool sections more precisely
        lines = system_content.split('\n')
        current_tool_section = []
        tool_sections = []
        
        for line in lines:
            if line.startswith('TOOL: web-'):
                # Start of a new tool section
                if current_tool_section:
                    tool_sections.append('\n'.join(current_tool_section))
                current_tool_section = [line]
            elif current_tool_section and (line.startswith('TOOL:') or line.startswith('===')):
                # End of current tool section
                tool_sections.append('\n'.join(current_tool_section))
                current_tool_section = []
                if line.startswith('TOOL: web-'):
                    current_tool_section = [line]
            elif current_tool_section:
                # Continue current tool section
                current_tool_section.append(line)
        
        # Add final section if exists
        if current_tool_section:
            tool_sections.append('\n'.join(current_tool_section))
        
        assert len(tool_sections) >= 2, f"Should have both web tools detailed, found {len(tool_sections)}"
        
        for i, tool_section in enumerate(tool_sections):
            # Each tool should have purpose and parameters
            assert "PURPOSE:" in tool_section, f"Tool section {i} should have purpose"
            assert "EXAMPLE:" in tool_section, f"Tool section {i} should have example"
            
            # Should have parameter descriptions
            if "REQUIRED:" in tool_section:
                # Required section should have parameter details
                required_section = tool_section.split("REQUIRED:")[1].split("OPTIONAL:")[0] if "OPTIONAL:" in tool_section else tool_section.split("REQUIRED:")[1]
                assert "- " in required_section, "Required parameters should be listed with bullets"
                assert "string" in required_section or "integer" in required_section, "Should show parameter types"
        
        print("✅ Tool parameters are presented clearly")
        return system_content
    
    def test_openai_system_prompt_consistency(self):
        """Test that OpenAI system prompt is consistent with Ollama"""
        request = AgentQueryRequest(message="Test message")
        
        # Format tools for both backends
        ollama_tools = self.inference_service._format_tools_for_ollama(self.web_tools)
        openai_tools = self.inference_service._format_tools_for_openai(self.web_tools)
        
        # Build messages for both
        ollama_messages = self.inference_service._build_messages(self.test_agent, request, ollama_tools)
        openai_messages = self.inference_service._build_messages(self.test_agent, request, openai_tools)
        
        ollama_system = next(msg["content"] for msg in ollama_messages if msg["role"] == "system")
        openai_system = next(msg["content"] for msg in openai_messages if msg["role"] == "system")
        
        # Both should have the same essential instructions
        assert "=== AVAILABLE TOOLS ===" in ollama_system
        assert "=== AVAILABLE TOOLS ===" in openai_system
        
        assert "=== HOW TO USE TOOLS ===" in ollama_system
        assert "=== HOW TO USE TOOLS ===" in openai_system
        
        # Both should show the same tool names (slugs)
        assert "TOOL: web-search" in ollama_system
        assert "TOOL: web-search" in openai_system
        assert "TOOL: web-fetch" in ollama_system
        assert "TOOL: web-fetch" in openai_system
        
        # Both should have the critical warning
        assert "CRITICAL - USE THE SLUG, NOT THE DISPLAY NAME:" in ollama_system
        assert "CRITICAL - USE THE SLUG, NOT THE DISPLAY NAME:" in openai_system
        
        print("✅ Both backends have consistent system prompts")
        print(f"   Ollama system prompt: {len(ollama_system):,} chars")
        print(f"   OpenAI system prompt: {len(openai_system):,} chars")
        
        return {"ollama": ollama_system, "openai": openai_system}
    
    def test_system_prompt_without_tools(self):
        """Test system prompt generation when no tools are available"""
        request = AgentQueryRequest(message="Test message")
        
        # Use empty tools list
        empty_tools = {"tools": [], "tool_definitions": {}, "available_tool_names": []}
        
        messages = self.inference_service._build_messages(self.test_agent, request, empty_tools)
        system_content = messages[0]["content"]
        
        # Should not have tool sections
        assert "=== AVAILABLE TOOLS ===" not in system_content, "Should not have tools section"
        assert "=== HOW TO USE TOOLS ===" not in system_content, "Should not have usage instructions"
        
        # Should still have basic agent info
        assert self.test_agent.name in system_content, "Should include agent name"
        
        print("✅ System prompt works correctly without tools")
        print(f"   Length: {len(system_content):,} characters")
        
        return system_content
    
    def test_system_prompt_agent_context(self):
        """Test that agent-specific context is included"""
        request = AgentQueryRequest(message="Test message")
        formatted_tools = self.inference_service._format_tools_for_ollama(self.web_tools)
        
        messages = self.inference_service._build_messages(self.test_agent, request, formatted_tools)
        system_content = messages[0]["content"]
        
        # Should include agent name
        assert self.test_agent.name in system_content, "Should include agent name"
        
        # Check if agent has system prompt in config
        if self.test_agent.config and isinstance(self.test_agent.config, dict):
            agent_system_prompt = self.test_agent.config.get('system_prompt')
            if agent_system_prompt:
                assert agent_system_prompt in system_content, "Should include agent's custom system prompt"
                print(f"✅ Agent has custom system prompt: {len(agent_system_prompt)} chars")
            else:
                print("✅ Agent uses default system prompt")
        else:
            print("✅ Agent has no custom config")
        
        print(f"✅ Agent context properly included for: {self.test_agent.name}")
        return system_content
    
    def test_system_prompt_real_world_length(self):
        """Test that system prompt length is reasonable for real-world usage"""
        request = AgentQueryRequest(message="Test message")
        formatted_tools = self.inference_service._format_tools_for_ollama(self.web_tools)
        
        messages = self.inference_service._build_messages(self.test_agent, request, formatted_tools)
        system_content = messages[0]["content"]
        
        # Check reasonable length bounds
        assert len(system_content) > 100, "System prompt should have substantial content"
        assert len(system_content) < 50000, "System prompt should not be excessively long"
        
        # Check token estimate (rough: 1 token ≈ 4 characters)
        estimated_tokens = len(system_content) / 4
        assert estimated_tokens < 8000, f"System prompt might be too long: ~{estimated_tokens:.0f} tokens"
        
        # Count sections
        tool_count = system_content.count("TOOL:")
        example_count = system_content.count("EXAMPLE:")
        
        print("✅ System prompt length is reasonable")
        print(f"   Characters: {len(system_content):,}")
        print(f"   Estimated tokens: ~{estimated_tokens:.0f}")
        print(f"   Tools described: {tool_count}")
        print(f"   Examples provided: {example_count}")
        
        return {
            "length": len(system_content),
            "estimated_tokens": estimated_tokens,
            "tool_count": tool_count,
            "example_count": example_count
        }


if __name__ == "__main__":
    # Run tests directly
    test_instance = TestSystemPrompt()
    test_instance.setup_class()
    
    try:
        # Run all test methods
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
            print("🎉 ALL SYSTEM PROMPT TESTS PASSED!")
        
    finally:
        test_instance.teardown_class()