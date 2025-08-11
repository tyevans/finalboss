import React from 'react';
import { Bot, User, Settings, Brain, ChevronDown, ChevronUp } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import ToolCallDisplay from '../ToolCallDisplay';

const ChatMessages = ({
  messages,
  agent,
  inferenceBackends,
  isTyping,
  streamingMessage,
  currentStreamingMessageId,
  collapsedThinkingSections,
  toolExecutionStates,
  websocket,
  onToggleThinkingSection,
  parseMessageContent,
  getContentTail,
  messagesEndRef
}) => {
  const renderMessage = (message) => {
    const isUser = message.type === 'user';
    const isSystem = message.type === 'system';
    const isError = message.type === 'error';
    const isAgent = message.type === 'agent';
    
    const parseResult = parseMessageContent(message.content, message.id, false);
    if (!parseResult) {
      console.error('parseMessageContent returned null/undefined', { message });
      return null;
    }
    const { segments } = parseResult;
    if (!segments) {
      console.error('segments is undefined in parseResult', { parseResult, message });
      return null;
    }
    
    
    return (
      <div key={message.id} className={`chat-message ${message.type}`}>
        <div className="message-avatar">
          {isUser ? (
            <User className="avatar-icon" />
          ) : isSystem ? (
            <Settings className="avatar-icon" />
          ) : (
            <Bot className="avatar-icon" />
          )}
        </div>
        <div className="message-content">
          <div className="message-header">
            <span className="message-sender">
              {isUser ? 'You' : isSystem ? 'System' : agent.name}
            </span>
            <span className="message-time">
              {message.timestamp.toLocaleTimeString()}
            </span>
          </div>
          
          <div className="message-segments">
            {segments.map((segment, index) => {
              if (segment.type === 'thinking') {
                const isCollapsed = collapsedThinkingSections.has(segment.id);
                return (
                  <div key={`${segment.id}_${index}`} className={`thinking-section ${isCollapsed ? 'collapsed' : ''} ${segment.isStreaming ? 'streaming' : ''}`}>
                    <div 
                      className="thinking-header clickable" 
                      onClick={() => onToggleThinkingSection(segment.id)}
                      title={isCollapsed ? 'Click to expand' : 'Click to collapse'}
                    >
                      <div className="thinking-info">
                        <Brain className="thinking-icon" />
                        <span>Thinking...</span>
                        {segment.isStreaming && (
                          <span className="streaming-indicator-dot">●</span>
                        )}
                      </div>
                      {isCollapsed ? (
                        <ChevronDown className="collapse-icon" />
                      ) : (
                        <ChevronUp className="collapse-icon" />
                      )}
                    </div>
                    {isCollapsed && segment.content && (
                      <div className="thinking-tail-preview">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {getContentTail(segment.content, 2)}
                        </ReactMarkdown>
                        {segment.isStreaming && (
                          <span className="streaming-cursor thinking-cursor">|</span>
                        )}
                      </div>
                    )}
                    {!isCollapsed && (
                      <div className="thinking-content">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {segment.content}
                        </ReactMarkdown>
                        {segment.isStreaming && (
                          <span className="streaming-cursor thinking-cursor">|</span>
                        )}
                      </div>
                    )}
                  </div>
                );
              } else if (segment.type === 'tool') {
                // Extract tool name from the segment
                const toolName = segment.name || 
                  (segment.content && segment.content.match(/USE_TOOL:\s*([^\n]+)/)?.[1]?.trim()) ||
                  'unknown';
                const executionState = toolExecutionStates[toolName] || {};
                return (
                  <div key={`${segment.id}_${index}`} className="tool-call-inline">
                    <ToolCallDisplay
                      toolCall={segment}
                      status={executionState.status || "pending"}
                      result={executionState.result}
                      error={executionState.error}
                      executionTime={executionState.execution_time}
                      websocket={websocket}
                      onExpand={(id, expanded) => {
                        console.log(`Tool ${id} expanded: ${expanded}`);
                      }}
                    />
                  </div>
                );
              } else if (segment.type === 'text' && segment.content) {
                return (
                  <div key={`text_${index}`} className={`message-text ${isError ? 'error' : ''}`}>
                    {isAgent && !isError ? (
                      <ReactMarkdown 
                        remarkPlugins={[remarkGfm]}
                        components={{
                          code({ node, inline, className, children, ...props }) {
                            return (
                              <code 
                                className={`${className || ''} ${inline ? 'inline-code' : 'code-block'}`} 
                                {...props}
                              >
                                {children}
                              </code>
                            );
                          },
                          a({ node, children, ...props }) {
                            return (
                              <a 
                                {...props} 
                                target="_blank" 
                                rel="noopener noreferrer"
                                className="markdown-link"
                              >
                                {children}
                              </a>
                            );
                          },
                          table({ node, children, ...props }) {
                            return (
                              <div className="table-wrapper">
                                <table className="markdown-table" {...props}>
                                  {children}
                                </table>
                              </div>
                            );
                          }
                        }}
                      >
                        {segment.content}
                      </ReactMarkdown>
                    ) : (
                      segment.content
                    )}
                  </div>
                );
              }
              return null;
            })}
          </div>
          {message.metadata && (
            <div className="message-metadata">
              {message.metadata.processingTime && (
                <span>{message.metadata.processingTime}ms</span>
              )}
              {message.metadata.tokens && (
                <span>{message.metadata.tokens} tokens</span>
              )}
              {message.metadata.cost && (
                <span>${message.metadata.cost.toFixed(4)}</span>
              )}
              {message.metadata.backend && (
                <span>{inferenceBackends.find(b => b.id === message.metadata.backend)?.name || 'Unknown'}</span>
              )}
            </div>
          )}
        </div>
      </div>
    );
  };

  const renderStreamingMessage = () => {
    const parseResult = parseMessageContent(streamingMessage, currentStreamingMessageId, true);
    if (!parseResult || !parseResult.segments) {
      console.error('Streaming parseMessageContent issue', { streamingMessage, parseResult });
      return <div>Error parsing streaming message</div>;
    }
    const { segments } = parseResult;
    return (
      <div className="message-segments streaming">
        {segments.map((segment, index) => {
          if (segment.type === 'thinking') {
            const isCollapsed = collapsedThinkingSections.has(segment.id);
            return (
              <div key={`${segment.id}_${index}`} className={`thinking-section ${isCollapsed ? 'collapsed' : ''} ${segment.isStreaming ? 'streaming' : ''}`}>
                <div 
                  className="thinking-header clickable" 
                  onClick={() => onToggleThinkingSection(segment.id)}
                  title={isCollapsed ? 'Click to expand' : 'Click to collapse'}
                >
                  <div className="thinking-info">
                    <Brain className="thinking-icon" />
                    <span>Thinking...</span>
                    {segment.isStreaming && (
                      <span className="streaming-indicator-dot">●</span>
                    )}
                  </div>
                  {isCollapsed ? (
                    <ChevronDown className="collapse-icon" />
                  ) : (
                    <ChevronUp className="collapse-icon" />
                  )}
                </div>
                {isCollapsed && segment.content && (
                  <div className="thinking-tail-preview">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {getContentTail(segment.content, 2)}
                    </ReactMarkdown>
                    {segment.isStreaming && (
                      <span className="streaming-cursor thinking-cursor">|</span>
                    )}
                  </div>
                )}
                {!isCollapsed && (
                  <div className="thinking-content">
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {segment.content}
                    </ReactMarkdown>
                    {segment.isStreaming && (
                      <span className="streaming-cursor thinking-cursor">|</span>
                    )}
                  </div>
                )}
              </div>
            );
          } else if (segment.type === 'tool') {
            // Extract tool name from the segment
            const toolName = segment.name || 
              (segment.content && segment.content.match(/USE_TOOL:\s*([^\n]+)/)?.[1]?.trim()) ||
              'unknown';
            const executionState = toolExecutionStates[toolName] || {};
            return (
              <div key={`${segment.id}_${index}`} className="tool-call-inline streaming">
                <ToolCallDisplay
                  toolCall={segment}
                  status={executionState.status || "executing"}
                  result={executionState.result}
                  error={executionState.error}
                  executionTime={executionState.execution_time}
                  websocket={websocket}
                  onExpand={(id, expanded) => {
                    console.log(`Tool ${id} expanded: ${expanded}`);
                  }}
                />
              </div>
            );
          } else if (segment.type === 'text' && segment.content) {
            return (
              <div key={`text_${index}`} className="message-text streaming">
                <ReactMarkdown 
                  remarkPlugins={[remarkGfm]}
                  components={{
                    code({ node, inline, className, children, ...props }) {
                      return (
                        <code 
                          className={`${className || ''} ${inline ? 'inline-code' : 'code-block'}`} 
                          {...props}
                        >
                          {children}
                        </code>
                      );
                    }
                  }}
                >
                  {segment.content}
                </ReactMarkdown>
                {index === segments.length - 1 && (
                  <span className="streaming-cursor">|</span>
                )}
              </div>
            );
          }
          return null;
        })}
      </div>
    );
  };

  return (
    <div className="chat-messages">
      <div className="messages-container">
        {messages.map(renderMessage)}
        {(isTyping || streamingMessage) && (
          <div className="chat-message agent typing">
            <div className="message-avatar">
              <Bot className="avatar-icon" />
            </div>
            <div className="message-content">
              <div className="message-header">
                <span className="message-sender">{agent.name}</span>
                <span className="message-time">Now</span>
              </div>
              {streamingMessage ? (
                <div className="streaming-message-container">
                  {renderStreamingMessage()}
                </div>
              ) : (
                <div className="message-text streaming">
                  <div className="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                </div>
              )}
              {streamingMessage && (
                <div className="streaming-status">
                  <span className="streaming-indicator">
                    Streaming response... ({streamingMessage.length} characters)
                  </span>
                </div>
              )}
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>
    </div>
  );
};

export default ChatMessages;