import React, { useState, useEffect } from 'react';
import { 
  Wrench, 
  ChevronRight, 
  ChevronDown, 
  Play, 
  Check, 
  X, 
  Clock, 
  Loader,
  Search,
  Globe,
  FileText,
  Database,
  Terminal,
  Code,
  Cpu,
  Settings
} from 'lucide-react';
import './ToolCallDisplay.css';

// Tool type detection patterns
const TOOL_PATTERNS = {
  // Backend USE_TOOL format - check this first as it's the actual format
  use_tool_format: /USE_TOOL:\s*([^\n]+)\nPARAMETERS:\s*(\{[\s\S]*?\})/gm,
  
  // MCP tool patterns
  mcp_search: /mcp_duckduckgo_search|web_search|search\(/i,
  mcp_fetch: /mcp_fetch_fetch|web_fetch|fetch\(/i,
  mcp_filesystem: /mcp_filesystem_\w+|read_file|write_file|list_files/i,
  mcp_memory: /mcp_memory_\w+|store_memory|recall_memory/i,
  
  // Function call patterns
  function_call: /<function_calls?>.*?<\/function_calls?>/gs,
  tool_use: /<tool_use>.*?<\/tool_use>/gs,
  invoke: /<invoke.*?>.*?<\/antml:invoke>/gs,
  
  // Simple tool patterns
  web_search: /(?:web_)?search\s*\([^)]*\)/gi,
  fetch_url: /(?:fetch|get)_url\s*\([^)]*\)/gi,
  read_file: /read_file\s*\([^)]*\)/gi,
  write_file: /write_file\s*\([^)]*\)/gi,
  execute_code: /(?:execute|run)_code\s*\([^)]*\)/gi,
  query_db: /query_(?:database|db)\s*\([^)]*\)/gi,
};

// Map tool types to icons
const TOOL_ICONS = {
  use_tool_format: Wrench,  // Main format used by backend
  mcp_search: Search,
  mcp_fetch: Globe,
  mcp_filesystem: FileText,
  mcp_memory: Database,
  web_search: Search,
  fetch_url: Globe,
  read_file: FileText,
  write_file: FileText,
  execute_code: Terminal,
  query_db: Database,
  function_call: Code,
  tool_use: Wrench,
  invoke: Cpu,
  default: Settings
};

// Extract tool details from content
const extractToolDetails = (content, toolType) => {
  // Extract tool name
  let toolName = 'Unknown Tool';
  let parameters = {};
  let executionId = null;
  
  // Handle USE_TOOL format first
  if (toolType === 'use_tool_format') {
    const match = content.match(/USE_TOOL:\s*([^\n]+)\nPARAMETERS:\s*(\{[\s\S]*?\})/);
    if (match) {
      toolName = match[1].trim();
      try {
        parameters = JSON.parse(match[2]);
      } catch (e) {
        console.error('Failed to parse tool parameters:', e, match[2]);
        parameters = { raw: match[2] };
      }
    }
  } else if (toolType === 'invoke') {
    const nameMatch = content.match(/name="([^"]+)"/);
    if (nameMatch) toolName = nameMatch[1];
    
    // Extract parameters
    const paramMatches = content.matchAll(/<parameter\s+name="([^"]+)">(.*?)<\/antml:parameter>/gs);
    for (const match of paramMatches) {
      parameters[match[1]] = match[2].trim();
    }
  } else if (toolType === 'function_call') {
    const nameMatch = content.match(/<function_name>([^<]+)<\/function_name>/);
    if (nameMatch) toolName = nameMatch[1];
    
    const argsMatch = content.match(/<arguments>(.*?)<\/arguments>/s);
    if (argsMatch) {
      try {
        parameters = JSON.parse(argsMatch[1]);
      } catch (e) {
        parameters = { raw: argsMatch[1] };
      }
    }
  } else if (content.includes('(')) {
    // Simple function call pattern
    const match = content.match(/([a-zA-Z_]\w*)\s*\((.*?)\)/);
    if (match) {
      toolName = match[1];
      // Try to parse arguments
      const args = match[2];
      if (args) {
        // Simple key=value parsing
        const argPairs = args.split(',').map(arg => arg.trim());
        argPairs.forEach(pair => {
          const [key, value] = pair.split('=').map(s => s.trim());
          if (key && value) {
            parameters[key] = value.replace(/['"]/g, '');
          }
        });
      }
    }
  }
  
  // Generate execution ID if not provided
  if (!executionId) {
    executionId = `exec_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
  }
  
  return {
    toolName,
    parameters,
    executionId,
    rawContent: content
  };
};

const ToolCallDisplay = ({ 
  toolCall, 
  status = 'pending',
  result = null,
  error = null,
  executionTime = null,
  onExpand = null,
  websocket = null 
}) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const [toolStatus, setToolStatus] = useState(status);
  const [toolResult, setToolResult] = useState(result);
  const [toolError, setToolError] = useState(error);
  const [executionStartTime, setExecutionStartTime] = useState(null);
  const [elapsedTime, setElapsedTime] = useState(executionTime);
  
  // Detect tool type
  const detectToolType = (content) => {
    for (const [type, pattern] of Object.entries(TOOL_PATTERNS)) {
      if (pattern.test(content)) {
        return type;
      }
    }
    return 'default';
  };
  
  const toolType = detectToolType(toolCall.content);
  
  // Use the tool name if it's already parsed, otherwise extract it
  const toolName = toolCall.name || extractToolDetails(toolCall.content, toolType).toolName;
  const toolDetails = {
    ...extractToolDetails(toolCall.content, toolType),
    toolName: toolName
  };
  
  // Select icon based on tool name or type
  let IconComponent = TOOL_ICONS[toolType] || TOOL_ICONS.default;
  
  // Override icon based on specific tool names
  if (toolDetails.toolName) {
    const toolNameLower = toolDetails.toolName.toLowerCase();
    if (toolNameLower.includes('search')) {
      IconComponent = Search;
    } else if (toolNameLower.includes('fetch') || toolNameLower.includes('web')) {
      IconComponent = Globe;
    } else if (toolNameLower.includes('file') || toolNameLower.includes('read') || toolNameLower.includes('write')) {
      IconComponent = FileText;
    } else if (toolNameLower.includes('database') || toolNameLower.includes('query')) {
      IconComponent = Database;
    } else if (toolNameLower.includes('code') || toolNameLower.includes('execute')) {
      IconComponent = Terminal;
    }
  }
  
  // Listen for WebSocket updates about this tool execution
  useEffect(() => {
    if (!websocket) return;
    
    const handleToolUpdate = (event) => {
      try {
        const data = JSON.parse(event.data);
        
        // Check if this update is for our tool
        if (data.event_type === 'tool_execution' && 
            data.execution_id === toolDetails.executionId) {
          
          switch (data.status) {
            case 'started':
              setToolStatus('executing');
              setExecutionStartTime(Date.now());
              break;
              
            case 'completed':
              setToolStatus('completed');
              setToolResult(data.result);
              setElapsedTime(data.execution_time);
              break;
              
            case 'failed':
              setToolStatus('failed');
              setToolError(data.error);
              setElapsedTime(data.execution_time);
              break;
              
            default:
              break;
          }
        }
      } catch (err) {
        console.error('Failed to parse tool update:', err);
      }
    };
    
    websocket.addEventListener('message', handleToolUpdate);
    
    return () => {
      websocket.removeEventListener('message', handleToolUpdate);
    };
  }, [websocket, toolDetails.executionId]);
  
  // Update elapsed time for executing tools
  useEffect(() => {
    if (toolStatus === 'executing' && executionStartTime) {
      const interval = setInterval(() => {
        setElapsedTime((Date.now() - executionStartTime) / 1000);
      }, 100);
      
      return () => clearInterval(interval);
    }
  }, [toolStatus, executionStartTime]);
  
  const handleToggleExpand = () => {
    setIsExpanded(!isExpanded);
    if (onExpand) {
      onExpand(toolCall.id, !isExpanded);
    }
  };
  
  const getStatusIcon = () => {
    switch (toolStatus) {
      case 'executing':
        return <Loader className="status-icon spinning" />;
      case 'completed':
        return <Check className="status-icon success" />;
      case 'failed':
        return <X className="status-icon error" />;
      case 'pending':
      default:
        return <Clock className="status-icon pending" />;
    }
  };
  
  const formatParameters = (params) => {
    if (!params || Object.keys(params).length === 0) {
      return 'No parameters';
    }
    
    return Object.entries(params).map(([key, value]) => (
      <div key={key} className="parameter-item">
        <span className="parameter-key">{key}:</span>
        <span className="parameter-value">
          {typeof value === 'object' ? JSON.stringify(value, null, 2) : String(value)}
        </span>
      </div>
    ));
  };
  
  const formatResult = (result) => {
    if (!result) return 'No result yet';
    
    if (typeof result === 'string') {
      // Truncate long results
      if (result.length > 200 && !isExpanded) {
        return result.substring(0, 200) + '...';
      }
      return result;
    }
    
    return (
      <pre className="result-json">
        {JSON.stringify(result, null, 2)}
      </pre>
    );
  };
  
  return (
    <div className={`tool-call-display ${toolStatus} ${isExpanded ? 'expanded' : 'collapsed'}`}>
      <div className="tool-header" onClick={handleToggleExpand}>
        <div className="tool-header-left">
          <button className="expand-toggle">
            {isExpanded ? <ChevronDown /> : <ChevronRight />}
          </button>
          <IconComponent className="tool-type-icon" />
          <span className="tool-name">{toolDetails.toolName}</span>
          {getStatusIcon()}
        </div>
        
        <div className="tool-header-right">
          {elapsedTime && (
            <span className="execution-time">
              {toolStatus === 'executing' ? (
                <>{elapsedTime.toFixed(1)}s</>
              ) : (
                <>{elapsedTime.toFixed(2)}s</>
              )}
            </span>
          )}
          {toolStatus === 'executing' && (
            <span className="executing-label">Executing...</span>
          )}
        </div>
      </div>
      
      {isExpanded && (
        <div className="tool-details">
          <div className="tool-section">
            <h4>Parameters</h4>
            <div className="parameters-list">
              {formatParameters(toolDetails.parameters)}
            </div>
          </div>
          
          {(toolResult || toolError) && (
            <div className="tool-section">
              <h4>{toolError ? 'Error' : 'Result'}</h4>
              <div className={`tool-output ${toolError ? 'error' : 'success'}`}>
                {toolError ? (
                  <div className="error-message">{toolError}</div>
                ) : (
                  <div className="result-content">{formatResult(toolResult)}</div>
                )}
              </div>
            </div>
          )}
          
          {toolStatus === 'pending' && (
            <div className="tool-section">
              <div className="pending-message">
                This tool is queued for execution
              </div>
            </div>
          )}
          
          {toolStatus === 'executing' && (
            <div className="tool-section">
              <div className="executing-message">
                <Loader className="spinning inline-icon" />
                Tool is currently executing...
              </div>
            </div>
          )}
          
          <div className="tool-metadata">
            <span className="metadata-item">
              ID: {toolDetails.executionId}
            </span>
            <span className="metadata-item">
              Type: {toolType}
            </span>
            <span className="metadata-item">
              Status: {toolStatus}
            </span>
          </div>
        </div>
      )}
    </div>
  );
};

// Enhanced tool detection function for the chat interface
export const detectToolCalls = (content) => {
  const toolCalls = [];
  let toolIdCounter = 0;
  
  // Debug logging
  if (content && content.includes('USE_TOOL')) {
    console.log('Detecting tools in content:', content);
  }
  
  // Check each pattern
  for (const [type, pattern] of Object.entries(TOOL_PATTERNS)) {
    let matches;
    
    // Reset lastIndex for global patterns
    if (pattern.global) {
      pattern.lastIndex = 0;
    }
    
    while ((matches = pattern.exec(content)) !== null) {
      console.log(`Found tool match for type ${type}:`, matches[0]);
      
      // Extract tool name if it's a USE_TOOL format
      let toolName = null;
      if (type === 'use_tool_format') {
        const nameMatch = matches[0].match(/USE_TOOL:\s*([^\n]+)/);
        if (nameMatch) {
          toolName = nameMatch[1].trim();
        }
      }
      
      toolCalls.push({
        id: `tool_${toolIdCounter++}`,
        type: type,
        name: toolName,
        content: matches[0],
        startIndex: matches.index,
        endIndex: matches.index + matches[0].length
      });
      
      // Prevent infinite loops with zero-width matches
      if (matches.index === pattern.lastIndex) {
        pattern.lastIndex++;
      }
    }
  }
  
  // Sort by start index to maintain order
  toolCalls.sort((a, b) => a.startIndex - b.startIndex);
  
  if (toolCalls.length > 0) {
    console.log('Detected tool calls:', toolCalls);
  }
  
  return toolCalls;
};

// Helper to remove tool calls from content for clean display
export const removeToolCallsFromContent = (content, toolCalls) => {
  if (!toolCalls || toolCalls.length === 0) return content;
  
  let cleanContent = content;
  
  // Remove tool calls in reverse order to maintain indices
  [...toolCalls].reverse().forEach(tool => {
    cleanContent = 
      cleanContent.substring(0, tool.startIndex) + 
      cleanContent.substring(tool.endIndex);
  });
  
  return cleanContent.trim();
};

export default ToolCallDisplay;