"""
Service for handling tool execution and parsing in agent queries.
"""

import json
import re
from typing import Dict, Any, List
from uuid import UUID
from sqlalchemy.orm import Session

from models.agent import Agent
from models.tool import Tool
from services.tool_service import ToolService


class ToolExecutionService:
    """Service for parsing and executing tools in agent responses."""
    
    def __init__(self, db: Session):
        self.db = db
        self.tool_service = ToolService(db)
    
    def parse_tool_calls(self, response_text: str) -> List[Dict[str, Any]]:
        """
        Parse tool calls from LLM response text using the simplified format:
        USE_TOOL: tool_name
        PARAMETERS: {"param": "value"}
        """
        tool_calls = []
        lines = response_text.split('\n')
        
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Look for USE_TOOL: pattern
            tool_match = re.match(r'USE_TOOL:\s*([a-zA-Z0-9_-]+)', line, re.IGNORECASE)
            if tool_match:
                tool_name = tool_match.group(1)
                
                # Look for PARAMETERS: in the next few lines
                parameters = {}
                j = i + 1
                while j < len(lines) and j < i + 10:  # Look ahead max 10 lines for multiline JSON
                    param_line = lines[j].strip()
                    
                    if not param_line:  # Skip empty lines
                        j += 1
                        continue
                    
                    # Check for PARAMETERS: pattern
                    param_match = re.match(r'PARAMETERS:\s*(.*)$', param_line, re.IGNORECASE)
                    if param_match:
                        params_str = param_match.group(1).strip()
                        
                        # If parameters start with { but don't end with }, collect multiline JSON
                        if params_str.startswith('{') and not params_str.endswith('}'):
                            # Collect all lines until we find closing brace
                            json_lines = [params_str]
                            k = j + 1
                            brace_count = params_str.count('{') - params_str.count('}')
                            
                            while k < len(lines) and k < i + 15 and brace_count > 0:
                                next_line = lines[k].strip()
                                if next_line:
                                    json_lines.append(next_line)
                                    brace_count += next_line.count('{') - next_line.count('}')
                                k += 1
                            
                            params_str = ' '.join(json_lines)
                        
                        # Try to parse the parameters
                        try:
                            # Parse JSON parameters
                            parameters = json.loads(params_str.replace("'", '"'))
                            break
                        except json.JSONDecodeError:
                            # Try to parse as Python dict as fallback
                            try:
                                parameters = eval(params_str) if params_str != '{}' else {}
                                if not isinstance(parameters, dict):
                                    parameters = {}
                                break
                            except:
                                parameters = {}
                                break
                    
                    # Stop if we hit another USE_TOOL or unrelated content
                    if re.match(r'USE_TOOL:\s*', param_line, re.IGNORECASE):
                        break
                    
                    j += 1
                
                tool_calls.append({
                    "name": tool_name,
                    "parameters": parameters
                })
                
                i = j
            else:
                i += 1
        
        return tool_calls
    
    async def execute_tool_call(self, agent: Agent, tool_call: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single tool call for the agent."""
        # Local import to avoid circular dependency
        from routers.tool_execution import execute_builtin_tool, execute_mcp_tool
        
        tool_name = tool_call["name"]
        parameters = tool_call["parameters"]
        
        # Find the tool by slug (name)
        available_tools = self.tool_service.get_available_tools_for_agent(agent.id)
        tool = None
        for t in available_tools:
            if t.slug == tool_name:
                tool = t
                break
        
        if not tool:
            raise ValueError(f"Tool '{tool_name}' is not available for this agent")
        
        # Execute the tool based on its type
        if tool.tool_type.value == "built_in":
            return await execute_builtin_tool(tool, parameters)
        elif tool.tool_type.value == "mcp":
            return await execute_mcp_tool(tool, parameters)
        else:
            raise ValueError(f"Tool type '{tool.tool_type.value}' is not supported")
    
    async def execute_tool_calls(self, agent: Agent, tool_calls: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Execute multiple tool calls for an agent."""
        import time
        tool_results = []
        for tool_call in tool_calls:
            start_time = time.time()
            try:
                result = await self.execute_tool_call(agent, tool_call)
                execution_time = time.time() - start_time
                tool_results.append({
                    "tool_name": tool_call["name"],
                    "success": True,
                    "result": result,
                    "execution_time": execution_time
                })
            except Exception as e:
                execution_time = time.time() - start_time
                tool_results.append({
                    "tool_name": tool_call["name"],
                    "success": False,
                    "error": str(e),
                    "execution_time": execution_time
                })
        return tool_results
    
    def format_tool_results(self, tool_results: List[Dict[str, Any]]) -> str:
        """Format tool execution results for the next LLM iteration."""
        formatted_results = []
        
        for result in tool_results:
            if result["success"]:
                result_data = result['result']
                
                # For web-fetch tools, extract the key content instead of showing full JSON
                if result['tool_name'] == 'web-fetch' and isinstance(result_data, dict):
                    if result_data.get('success') and result_data.get('content'):
                        content = result_data['content']
                        url = result_data.get('url', 'unknown URL')
                        status = result_data.get('status_code', 'unknown')
                        
                        tool_output = f"Successfully fetched content from {url} (HTTP {status}):\n\n{content}"
                        
                        # Add warnings if present
                        if result_data.get('context_length_warning'):
                            tool_output += "\n\n⚠️ Note: Content is very long, consider focusing on specific aspects."
                        if "[Content truncated to fit context limits]" in str(content):
                            tool_output += "\n\n📄 Note: Content was truncated to fit context limits."
                    else:
                        tool_output = f"Tool '{result['tool_name']}' failed: {result_data.get('error', 'Unknown error')}"
                else:
                    # For other tools, show formatted JSON
                    tool_output = f"Tool '{result['tool_name']}' executed successfully:\n{json.dumps(result_data, indent=2)}"
                
                formatted_results.append(tool_output)
            else:
                formatted_results.append(
                    f"Tool '{result['tool_name']}' failed: {result['error']}"
                )
        
        return "\n\n---\n\n".join(formatted_results)
