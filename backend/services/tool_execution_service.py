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
        Parse tool calls from LLM response text.
        This handles various formats the LLM might output for tool calls.
        """
        tool_calls = []
        
        # Handle multiple tool calling formats:
        # Format 1: tool-name: actual-tool-name followed by {'params': 'values'}
        # Format 2: tool-name: actual-tool-name followed by parameter: {'params': 'values'}
        # Format 3: actual-tool-name: {'params': 'values'} (original expected format)
        
        # Split response into lines for parsing
        lines = response_text.split('\n')
        
        # Look for tool-name: pattern followed by parameters
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            
            # Check for "tool-name: actual-tool-name" pattern
            tool_name_match = re.match(r'tool-name:\s*([a-zA-Z0-9_-]+)', line)
            if tool_name_match:
                tool_name = tool_name_match.group(1)
                
                # Look for parameters in subsequent lines
                params_lines = []
                j = i + 1
                params_found = False
                
                while j < len(lines):
                    next_line = lines[j].strip()
                    if not next_line:  # Skip empty lines
                        j += 1
                        continue
                    
                    # Check if this line starts with "parameter:" - if so, extract the params from it
                    param_match = re.match(r'parameter:\s*(.+)', next_line)
                    if param_match:
                        params_str = param_match.group(1).strip()
                        try:
                            # Try to parse as JSON (with single quotes converted)
                            params = json.loads(params_str.replace("'", '"'))
                            tool_calls.append({
                                "name": tool_name,
                                "parameters": params
                            })
                            params_found = True
                            break
                        except json.JSONDecodeError:
                            # Try to parse as Python dict
                            try:
                                params = eval(params_str)
                                if isinstance(params, dict):
                                    tool_calls.append({
                                        "name": tool_name,
                                        "parameters": params
                                    })
                                    params_found = True
                                    break
                            except Exception:
                                pass
                    
                    # If we find another tool-name or non-dict content, stop
                    if (re.match(r'tool-name:', next_line) or 
                        (not next_line.startswith('{') and not any(c in next_line for c in ['{', '}', ':', ',']))):
                        break
                    
                    # Collect potential parameter lines (for format without "parameter:" prefix)
                    if next_line.startswith('{'):
                        params_lines.append(next_line)
                        j += 1
                        
                        # If we have a complete dict, try to parse it
                        if next_line.endswith('}'):
                            break
                    else:
                        j += 1
                
                # If we didn't find params with "parameter:" prefix, try the collected lines
                if not params_found and params_lines:
                    params_str = ' '.join(params_lines)
                    try:
                        # Try to parse as JSON (with single quotes converted)
                        params = json.loads(params_str.replace("'", '"'))
                        tool_calls.append({
                            "name": tool_name,
                            "parameters": params
                        })
                    except json.JSONDecodeError:
                        # Try to parse as Python dict
                        try:
                            params = eval(params_str)
                            if isinstance(params, dict):
                                tool_calls.append({
                                    "name": tool_name,
                                    "parameters": params
                                })
                        except Exception:
                            pass
                
                i = j if j < len(lines) else len(lines)
            else:
                i += 1
        
        # If we didn't find any with the above method, try the original patterns
        if not tool_calls:
            patterns = [
                r'(\w+(?:-\w+)*)\s*:\s*(\{[^}]+\})',  # tool-name: {params} on same line
                r'(\w+(?:-\w+)*)\s*\(\s*(\{[^}]+\})\s*\)',  # tool-name({params})
            ]
            
            for pattern in patterns:
                matches = re.finditer(pattern, response_text, re.MULTILINE | re.DOTALL)
                for match in matches:
                    tool_name = match.group(1)
                    params_str = match.group(2)
                    
                    try:
                        # Try to parse parameters as JSON
                        params = json.loads(params_str.replace("'", '"'))
                        tool_calls.append({
                            "name": tool_name,
                            "parameters": params
                        })
                    except json.JSONDecodeError:
                        # If JSON parsing fails, try to parse as Python dict
                        try:
                            params = eval(params_str)  # Note: eval is risky but controlled here
                            if isinstance(params, dict):
                                tool_calls.append({
                                    "name": tool_name,
                                    "parameters": params
                                })
                        except Exception:
                            # Skip malformed tool calls
                            continue
        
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
        tool_results = []
        for tool_call in tool_calls:
            try:
                result = await self.execute_tool_call(agent, tool_call)
                tool_results.append({
                    "tool_name": tool_call["name"],
                    "success": True,
                    "result": result
                })
            except Exception as e:
                tool_results.append({
                    "tool_name": tool_call["name"],
                    "success": False,
                    "error": str(e)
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
