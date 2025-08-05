import React, { useState, useEffect, useRef, useCallback } from 'react';
import apiClient from '../../api';
import { Send, Bot, User, Settings, History, Brain, RotateCcw, Download, Trash2, ChevronDown, ChevronUp } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import './AgentChatInterface.css';

const AgentChatInterface = ({ agent, session, currentOrganization, onClose, onSessionUpdate }) => {
  // Chat state
  const [messages, setMessages] = useState([]);
  const [currentMessage, setCurrentMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  
  // Configuration state
  const [inferenceBackends, setInferenceBackends] = useState([]);
  const [selectedBackend, setSelectedBackend] = useState('');
  const [temperature, setTemperature] = useState(0.7);
  const [maxTokens, setMaxTokens] = useState(1000);
  const [streamMode, setStreamMode] = useState(true); // Enable streaming by default
  
  // Memory and context state
  const [memoryContextEnabled, setMemoryContextEnabled] = useState(true);
  const [sessionMemory, setSessionMemory] = useState([]);
  
  // UI state
  const [showSettings, setShowSettings] = useState(false);
  const [showMemory, setShowMemory] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [collapsedThinkingSections, setCollapsedThinkingSections] = useState(new Set());
  
  // WebSocket state
  const [websocket, setWebsocket] = useState(null);
  const [wsConnectionStatus, setWsConnectionStatus] = useState('disconnected');
  const [streamingMessage, setStreamingMessage] = useState('');
  const [currentStreamingMessageId, setCurrentStreamingMessageId] = useState(null);
  
  const messagesEndRef = useRef(null);
  const chatStartTime = useRef(Date.now());
  const reconnectAttempts = useRef(0);
  const maxReconnectAttempts = 3;
  const currentStreamingMessageIdRef = useRef(null);

  useEffect(() => {
    if (currentOrganization && agent && session) {
      initializeChat();
    }
  }, [currentOrganization, agent, session]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping, streamingMessage]);

  // Force scroll to bottom when streaming message updates
  useEffect(() => {
    if (streamingMessage) {
      scrollToBottom();
    }
  }, [streamingMessage]);

  // Initialize WebSocket connection when streaming is enabled
  useEffect(() => {
    if (streamMode && session && !websocket) {
      connectWebSocket();
    } else if (!streamMode && websocket) {
      disconnectWebSocket();
    }
    
    return () => {
      if (websocket) {
        disconnectWebSocket();
      }
    };
  }, [streamMode, session]);

  // Auto-save conversation periodically
  useEffect(() => {
    const interval = setInterval(() => {
      if (messages.length > 0) {
        updateSessionMemory();
        updateChatStats();
      }
    }, 30000); // Save every 30 seconds

    return () => clearInterval(interval);
  }, [messages]);

  // Debug streaming message changes
  useEffect(() => {
    if (process.env.NODE_ENV === 'development') {
      console.log('Streaming message updated:', { 
        length: streamingMessage.length, 
        content: streamingMessage.substring(0, 50) + '...',
        isTyping,
        currentStreamingMessageId 
      });
    }
  }, [streamingMessage, isTyping, currentStreamingMessageId]);

  const initializeChat = async () => {
    try {
      // Load inference backends
      await loadInferenceBackends();
      
      // Load session messages
      await loadSessionMessages();
      
      // Set session configuration defaults
      setTemperature(session.default_temperature || 0.7);
      setMaxTokens(session.default_max_tokens || 1000);
      setMemoryContextEnabled(session.memory_enabled);
      
      if (session.default_inference_backend_id) {
        setSelectedBackend(session.default_inference_backend_id);
      }
      
    } catch (err) {
      console.error('Failed to initialize chat:', err);
      setError('Failed to initialize chat interface');
    }
  };

  const connectWebSocket = () => {
    try {
      setWsConnectionStatus('connecting');
      const ws = apiClient.chat.createWebSocket(session.id);
      
      ws.onopen = () => {
        console.log('WebSocket connected');
        setWsConnectionStatus('connected');
        setWebsocket(ws);
        reconnectAttempts.current = 0;
      };
      
      ws.onmessage = (event) => {
        try {
          const eventData = JSON.parse(event.data);
          handleWebSocketMessage(eventData);
        } catch (err) {
          console.error('Failed to parse WebSocket message:', err);
        }
      };
      
      ws.onclose = (event) => {
        console.log('WebSocket disconnected:', event.code, event.reason);
        setWsConnectionStatus('disconnected');
        setWebsocket(null);
        setIsTyping(false);
        
        // Attempt to reconnect if not manually closed
        if (event.code !== 1000 && reconnectAttempts.current < maxReconnectAttempts) {
          setTimeout(() => {
            reconnectAttempts.current++;
            console.log(`Attempting to reconnect... (${reconnectAttempts.current}/${maxReconnectAttempts})`);
            connectWebSocket();
          }, 2000 * reconnectAttempts.current); // Exponential backoff
        }
      };
      
      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        setWsConnectionStatus('error');
        setError('WebSocket connection failed');
      };
      
    } catch (err) {
      console.error('Failed to create WebSocket connection:', err);
      setWsConnectionStatus('error');
      setError('Failed to establish streaming connection');
    }
  };

  const disconnectWebSocket = () => {
    if (websocket) {
      websocket.close(1000, 'Manual disconnect');
      setWebsocket(null);
      setWsConnectionStatus('disconnected');
    }
  };

  const handleWebSocketMessage = (eventData) => {
    console.log('WebSocket message received:', eventData); // Debug log
    
    switch (eventData.event_type) {
      case 'message_start':
        console.log('Starting new message:', eventData.message_id); // Debug log
        setIsTyping(true);
        setStreamingMessage('');
        setCurrentStreamingMessageId(eventData.message_id);
        currentStreamingMessageIdRef.current = eventData.message_id;
        break;
        
      case 'message_chunk':
        console.log('Received chunk for message:', eventData.message_id, 'current:', currentStreamingMessageIdRef.current); // Debug log
        console.log('Chunk content:', eventData.chunk || eventData.content); // Debug log
        
        // Check if this chunk belongs to the current streaming message
        if (eventData.message_id === currentStreamingMessageIdRef.current || !currentStreamingMessageIdRef.current) {
          // Set the current message ID if it wasn't set
          if (!currentStreamingMessageIdRef.current) {
            setCurrentStreamingMessageId(eventData.message_id);
            currentStreamingMessageIdRef.current = eventData.message_id;
          }
          
          // Update the streaming message with the new chunk
          setStreamingMessage(prev => {
            const chunk = eventData.chunk || eventData.content || '';
            const newMessage = prev + chunk;
            console.log('Updated streaming message:', { 
              prevLength: prev.length, 
              chunkLength: chunk.length, 
              newLength: newMessage.length,
              chunkText: chunk.substring(0, 50) + (chunk.length > 50 ? '...' : '')
            }); // Debug log
            return newMessage;
          });
        }
        break;
        
      case 'message_complete':
        console.log('Message complete:', eventData.message_id); // Debug log
        setIsTyping(false);
        if (eventData.message_id === currentStreamingMessageIdRef.current || !currentStreamingMessageIdRef.current) {
          // Use the streaming message as fallback if full_content is not provided
          const finalContent = eventData.full_content || streamingMessage;
          console.log('Final message content length:', finalContent.length); // Debug log
          
          // Add the completed message to the messages list
          const completedMessage = {
            id: eventData.message_id || `agent_${Date.now()}`,
            type: 'agent',
            content: finalContent,
            timestamp: new Date(eventData.timestamp || Date.now()),
            tokens: eventData.tokens_used,
            cost: eventData.cost,
            processingTime: eventData.processing_time_ms,
            status: 'completed',
            streamed: true
          };
          
          setMessages(prev => [...prev, completedMessage]);
          
          // Clear streaming state after a small delay to ensure the final message is visible
          setTimeout(() => {
            setStreamingMessage('');
            setCurrentStreamingMessageId(null);
            currentStreamingMessageIdRef.current = null;
          }, 100);
        }
        break;
        
      case 'message_error':
        console.log('Message error:', eventData.error_message); // Debug log
        setIsTyping(false);
        setError(`Streaming error: ${eventData.error_message}`);
        setStreamingMessage('');
        setCurrentStreamingMessageId(null);
        currentStreamingMessageIdRef.current = null;
        break;
        
      case 'typing_start':
        setIsTyping(true);
        break;
        
      case 'typing_stop':
        setIsTyping(false);
        break;
        
      case 'connection_status':
        setWsConnectionStatus(eventData.data?.status || 'unknown');
        break;
        
      default:
        console.log('Unknown WebSocket event:', eventData);
    }
  };

  const loadInferenceBackends = async () => {
    try {
      const response = await apiClient.inference.getInferenceBackends({
        organization_id: currentOrganization.id
      });
      const backends = Array.isArray(response) ? response : (response.data || []);
      setInferenceBackends(backends);
      
      // Set default backend
      if (session.default_inference_backend_id) {
        setSelectedBackend(session.default_inference_backend_id);
      } else if (agent.inference_backend_id) {
        setSelectedBackend(agent.inference_backend_id);
      } else if (backends.length > 0) {
        setSelectedBackend(backends[0].id);
      }
    } catch (err) {
      console.error('Failed to load inference backends:', err);
    }
  };

  const loadSessionMessages = async () => {
    try {
      const sessionMessages = await apiClient.chat.getChatMessages(session.id, {
        limit: 100
      });
      
      // Convert API messages to UI format
      const formattedMessages = sessionMessages.map(msg => ({
        id: msg.id,
        type: msg.message_type === 'user' ? 'user' : 'agent',
        content: msg.content,
        timestamp: new Date(msg.created_at),
        tokens: msg.tokens_used,
        cost: msg.cost,
        processingTime: msg.processing_time_ms,
        status: msg.status
      }));
      
      setMessages(formattedMessages);
    } catch (err) {
      console.error('Failed to load session messages:', err);
      setMessages([]);
    }
  };

  const loadConversationHistory = async () => {
    try {
      // Session-based approach: messages are loaded via loadSessionMessages
      // Update session memory with recent assistant messages
      setSessionMemory(messages.filter(msg => msg.role === 'assistant').slice(-5));
    } catch (err) {
      console.error('Failed to load conversation history:', err);
    }
  };

  const updateSessionMemory = useCallback(() => {
    if (messages.length === 0) return;
    
    // Update session memory with recent assistant messages
    const assistantMessages = messages.filter(msg => msg.role === 'assistant');
    setSessionMemory(assistantMessages.slice(-5));
    
    // Log session context for debugging
    console.log('Updated session memory:', {
      sessionId: session.id,
      messageCount: messages.length,
      memoryItems: assistantMessages.length
    });
  }, [messages, session.id]);

  const generateConversationSummary = (messages) => {
    if (messages.length === 0) return '';
    
    const topics = messages
      .filter(msg => msg.type === 'user')
      .map(msg => msg.content)
      .join(' ');
    
    // Simple keyword extraction for summary
    const words = topics.toLowerCase().split(/\s+/);
    const commonWords = ['the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of', 'with', 'by'];
    const keywords = words
      .filter(word => word.length > 3 && !commonWords.includes(word))
      .slice(0, 5);
    
    return `Discussion about: ${keywords.join(', ')}`;
  };

  const extractKeyTopics = (messages) => {
    // Extract key topics from conversation
    return ['general conversation']; // Placeholder
  };

  const extractUserPreferences = (messages) => {
    // Extract user preferences from conversation
    return {}; // Placeholder
  };

  const updateSessionContext = (messageContext) => {
    // Update session context with new message information
    console.log('Updating session context:', messageContext);
  };

  const updateChatStats = () => {
    // Stats are now handled by the session on the backend
    // This function is kept for compatibility but doesn't do anything
  };

  const addSystemMessage = (content, type = 'system') => {
    const systemMessage = {
      id: `system_${Date.now()}`,
      type,
      content,
      timestamp: new Date()
    };
    setMessages(prev => [...prev, systemMessage]);
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSendMessage = async () => {
    if (!currentMessage.trim() || isLoading) return;
    
    setIsLoading(true);
    setError(null);
    
    // Store the message text before clearing the input
    const messageText = currentMessage.trim();
    
    // Add user message immediately to UI
    const userMessage = {
      id: `user_${Date.now()}`,
      type: 'user',
      content: messageText,
      timestamp: new Date()
    };
    
    setMessages(prev => [...prev, userMessage]);
    setCurrentMessage(''); // Clear input immediately
    
    try {
      const messageData = {
        session_id: session.id,
        message: messageText,
        inference_backend_id: selectedBackend,
        temperature: temperature,
        max_tokens: maxTokens,
        stream: streamMode,
        include_memory: memoryContextEnabled
      };
      
      if (streamMode && websocket && wsConnectionStatus === 'connected') {
        // Use WebSocket for streaming
        setIsTyping(true);
        apiClient.chat.sendStreamingMessage(websocket, messageData);
      } else {
        // Use HTTP for non-streaming or when WebSocket unavailable
        setIsTyping(true);
        
        const response = await apiClient.chat.createChatMessage(session.id, messageData);
        
        // Add agent message to the UI - handle both new and legacy response formats
        const agentMessageData = response.agent_message || response;
        const agentMessage = {
          id: agentMessageData.id,
          type: 'agent',
          content: agentMessageData.content,
          timestamp: new Date(agentMessageData.created_at || agentMessageData.timestamp),
          tokens: agentMessageData.tokens_used,
          cost: agentMessageData.cost,
          processingTime: agentMessageData.processing_time_ms,
          status: agentMessageData.status,
          streamed: false
        };
        
        setMessages(prev => [...prev, agentMessage]);
        
        // Update session info if callback provided
        if (onSessionUpdate && response.session) {
          onSessionUpdate(response.session);
        }
      }
      
    } catch (err) {
      console.error('Failed to send message:', err);
      setError(err.message || 'Failed to send message');
      
      // Remove the user message we added if there was an error
      setMessages(prev => prev.slice(0, -1));
      // Re-populate the input if there was an error
      setCurrentMessage(messageText);
    } finally {
      if (!streamMode) {
        setIsLoading(false);
        setIsTyping(false);
      } else {
        setIsLoading(false);
        // Keep typing indicator for streaming until we receive response
      }
    }
  };

  const handleStreamResponse = async (queryData) => {
    // For now, simulate streaming by showing typing indicator
    // In a real implementation, you'd handle streaming responses
    await new Promise(resolve => setTimeout(resolve, 1000));
    
    const result = await apiClient.queryAgent(agent.id, queryData);
    return {
      id: `agent_${Date.now()}`,
      type: 'agent',
      content: result.response,
      timestamp: new Date(),
      metadata: {
        backend: selectedBackend,
        processingTime: result.processing_time_ms,
        tokens: result.tokens_used,
        cost: result.cost,
        status: result.status,
        streamed: true
      }
    };
  };

  const buildConversationContext = () => {
    const recentMessages = messages.slice(-10);
    const conversationHistory = recentMessages.map(msg => ({
      role: msg.type === 'user' ? 'user' : 'assistant',
      content: msg.content,
      timestamp: msg.timestamp
    }));
    
    const context = {
      conversation_history: conversationHistory,
      session_info: {
        session_id: session.id,
        duration_seconds: Math.floor((Date.now() - chatStartTime.current) / 1000),
        message_count: messages.length
      }
    };
    
    return context;
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const clearConversation = async () => {
    if (window.confirm('Are you sure you want to clear this conversation? This will create a new session.')) {
      try {
        // Archive the current session
        await apiClient.chat.updateChatSession(session.id, { status: 'archived' });
        
        // Create a new session 
        const newSessionData = {
          agent_id: agent.id,
          title: `New Chat - ${new Date().toLocaleDateString()}`,
          memory_enabled: session.memory_enabled,
          default_inference_backend_id: session.default_inference_backend_id,
          default_temperature: session.default_temperature,
          default_max_tokens: session.default_max_tokens
        };
        
        const newSession = await apiClient.chat.createChatSession(newSessionData);
        
        // Update parent component with new session
        if (onSessionUpdate) {
          onSessionUpdate(newSession);
        }
        
        // Clear local messages
        setMessages([]);
        setError(null);
        
      } catch (err) {
        console.error('Failed to clear conversation:', err);
        setError('Failed to clear conversation');
      }
    }
  };

  const exportConversation = () => {
    const conversationData = {
      agent: agent.name,
      timestamp: new Date().toISOString(),
      messages: messages.map(msg => ({
        type: msg.type,
        content: msg.content,
        timestamp: msg.timestamp.toISOString()
      })),
      stats: {
        sessionId: session.id,
        messageCount: messages.length,
        agentName: agent.name
      },
      memory: sessionMemory
    };
    
    const blob = new Blob([JSON.stringify(conversationData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `conversation_${agent.name}_${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const formatDuration = (seconds) => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    
    if (hours > 0) {
      return `${hours}h ${minutes}m ${secs}s`;
    } else if (minutes > 0) {
      return `${minutes}m ${secs}s`;
    } else {
      return `${secs}s`;
    }
  };

  const formatLastActivity = (timestamp) => {
    if (!timestamp) return 'Never';
    
    const now = new Date();
    const lastActivity = new Date(timestamp);
    const diffMs = now - lastActivity;
    const diffMinutes = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMinutes < 1) return 'Just now';
    if (diffMinutes < 60) return `${diffMinutes}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return lastActivity.toLocaleDateString();
  };

  // Parse message content for special sections
  const parseMessageContent = (content, messageId = null, isStreaming = false) => {
    if (!content || typeof content !== 'string') return { mainContent: content, thinkingSections: [], toolCalls: [] };
    
    const thinkingSections = [];
    const toolCalls = [];
    let mainContent = content;
    
    // Extract complete thinking sections first
    const completeThinkingRegex = /<think>(.*?)<\/think>/gs;
    let thinkingMatch;
    while ((thinkingMatch = completeThinkingRegex.exec(content)) !== null) {
      thinkingSections.push({
        id: `${messageId || 'msg'}_thinking_${thinkingSections.length}`,
        content: thinkingMatch[1].trim(),
        isComplete: true
      });
    }
    
    // Remove complete thinking sections from main content
    mainContent = mainContent.replace(completeThinkingRegex, '');
    
    // Check for incomplete thinking sections (streaming case)
    if (isStreaming) {
      const incompleteThinkingRegex = /<think>([\s\S]*?)(?!<\/think>)$/;
      const incompleteMatch = incompleteThinkingRegex.exec(mainContent);
      if (incompleteMatch) {
        thinkingSections.push({
          id: `${messageId || 'msg'}_thinking_${thinkingSections.length}`,
          content: incompleteMatch[1].trim(),
          isComplete: false,
          isStreaming: true
        });
        // Remove the incomplete thinking section from main content
        mainContent = mainContent.replace(/<think>[\s\S]*$/, '');
      }
    }
    
    // Extract tool calls (looking for patterns like function_name(arguments) or <tool_call>content</tool_call>)
    const toolCallRegex = /<function_calls>([\s\S]*?)<\/antml:function_calls>/g;
    let toolMatch;
    while ((toolMatch = toolCallRegex.exec(content)) !== null) {
      toolCalls.push({
        id: `tool_${toolCalls.length}`,
        content: toolMatch[1].trim(),
        type: 'function_call'
      });
    }
    
    // Remove tool calls from main content
    mainContent = mainContent.replace(toolCallRegex, '');
    
    // Also look for simpler tool call patterns
    const simpleToolRegex = /\b([a-zA-Z_][a-zA-Z0-9_]*\([^)]*\))\b/g;
    let simpleMatch;
    while ((simpleMatch = simpleToolRegex.exec(mainContent)) !== null) {
      // Only treat as tool call if it looks like a function call with typical tool patterns
      const funcName = simpleMatch[1].split('(')[0];
      if (['search', 'read', 'write', 'execute', 'query', 'fetch', 'get', 'post', 'put', 'delete'].some(pattern => funcName.toLowerCase().includes(pattern))) {
        toolCalls.push({
          id: `simple_tool_${toolCalls.length}`,
          content: simpleMatch[1],
          type: 'simple_call'
        });
      }
    }
    
    return { mainContent: mainContent.trim(), thinkingSections, toolCalls };
  };
  
  // Toggle thinking section collapse state
  const toggleThinkingSection = (sectionId) => {
    setCollapsedThinkingSections(prev => {
      const newSet = new Set(prev);
      if (newSet.has(sectionId)) {
        newSet.delete(sectionId);
      } else {
        newSet.add(sectionId);
      }
      return newSet;
    });
  };
  
  const renderMessage = (message) => {
    const isUser = message.type === 'user';
    const isSystem = message.type === 'system';
    const isError = message.type === 'error';
    const isAgent = message.type === 'agent';
    
    const { mainContent, thinkingSections, toolCalls } = parseMessageContent(message.content, message.id, false);
    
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
          
          {/* Thinking sections */}
          {thinkingSections.length > 0 && (
            <div className="thinking-sections">
              {thinkingSections.map((section) => {
                const isCollapsed = collapsedThinkingSections.has(section.id);
                return (
                  <div key={section.id} className={`thinking-section ${isCollapsed ? 'collapsed' : ''}`}>
                    <div 
                      className="thinking-header clickable" 
                      onClick={() => toggleThinkingSection(section.id)}
                      title={isCollapsed ? 'Click to expand' : 'Click to collapse'}
                    >
                      <div className="thinking-info">
                        <Brain className="thinking-icon" />
                        <span>Thinking...</span>
                        {section.isStreaming && (
                          <span className="streaming-indicator-dot">●</span>
                        )}
                      </div>
                      {isCollapsed ? (
                        <ChevronDown className="collapse-icon" />
                      ) : (
                        <ChevronUp className="collapse-icon" />
                      )}
                    </div>
                    {!isCollapsed && (
                      <div className="thinking-content">
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {section.content}
                        </ReactMarkdown>
                        {section.isStreaming && (
                          <span className="streaming-cursor thinking-cursor">|</span>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
          
          {/* Tool calls */}
          {toolCalls.length > 0 && (
            <div className="tool-calls">
              {toolCalls.map((toolCall) => (
                <div key={toolCall.id} className={`tool-call ${toolCall.type}`}>
                  <Settings className="tool-icon" />
                  <span className="tool-content">{toolCall.content}</span>
                </div>
              ))}
            </div>
          )}
          
          {/* Main message content */}
          <div className={`message-text ${isError ? 'error' : ''}`}>
            {isAgent && !isError ? (
              <ReactMarkdown 
                remarkPlugins={[remarkGfm]}
                components={{
                  // Custom styling for code blocks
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
                  // Custom styling for links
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
                  // Custom styling for tables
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
                {mainContent}
              </ReactMarkdown>
            ) : (
              mainContent
            )}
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

  return (
    <div className="agent-chat-interface">
      {/* Header */}
      <div className="chat-header">
        <div className="chat-header-info">
          <h1 className="chat-title">
            <Bot className="title-icon" />
            {session.title || `Chat with ${agent.name}`}
          </h1>
          <div className="session-info">
            <span className="agent-name">with {agent.name}</span>
            <span className="session-id">Session: {session.id.slice(0, 8)}...</span>
          </div>
          <div className="chat-stats">
            <span>{session.message_count} messages</span>
            <span>{session.total_tokens_used} tokens</span>
            <span>${session.total_cost.toFixed(4)}</span>
            <span>{formatLastActivity(session.last_message_at)}</span>
            {streamMode && (
              <span className={`ws-status ws-${wsConnectionStatus}`}>
                {wsConnectionStatus === 'connected' && '🟢 Streaming'}
                {wsConnectionStatus === 'connecting' && '🟡 Connecting'}
                {wsConnectionStatus === 'disconnected' && '🔴 Disconnected'}
                {wsConnectionStatus === 'error' && '🔴 Error'}
              </span>
            )}
          </div>
        </div>
        <div className="chat-header-actions">
          <button
            className="btn btn-secondary"
            onClick={() => setShowMemory(!showMemory)}
            title="View Memory"
          >
            <Brain className="btn-icon" />
          </button>
          <button
            className="btn btn-secondary"
            onClick={() => setShowSettings(!showSettings)}
            title="Settings"
          >
            <Settings className="btn-icon" />
          </button>
          <button
            className="btn btn-secondary"
            onClick={exportConversation}
            title="Export Conversation"
          >
            <Download className="btn-icon" />
          </button>
          <button
            className="btn btn-warning"
            onClick={clearConversation}
            title="Clear Conversation"
          >
            <RotateCcw className="btn-icon" />
          </button>
          <button className="btn btn-secondary" onClick={onClose}>
            ✕
          </button>
        </div>
      </div>

      <div className="chat-body">
        {/* Settings Panel */}
        {showSettings && (
          <div className="chat-settings">
            <h3>Chat Settings</h3>
            <div className="settings-grid">
              <div className="setting-item">
                <label>Inference Backend:</label>
                <select
                  value={selectedBackend}
                  onChange={(e) => setSelectedBackend(e.target.value)}
                >
                  {inferenceBackends.map(backend => (
                    <option key={backend.id} value={backend.id}>
                      {backend.name} ({backend.backend_type})
                    </option>
                  ))}
                </select>
              </div>
              <div className="setting-item">
                <label>Temperature:</label>
                <input
                  type="range"
                  min="0"
                  max="2"
                  step="0.1"
                  value={temperature}
                  onChange={(e) => setTemperature(parseFloat(e.target.value))}
                />
                <span>{temperature}</span>
              </div>
              <div className="setting-item">
                <label>Max Tokens:</label>
                <input
                  type="number"
                  min="1"
                  max="8192"
                  value={maxTokens}
                  onChange={(e) => setMaxTokens(parseInt(e.target.value))}
                />
              </div>
              <div className="setting-item">
                <label>
                  <input
                    type="checkbox"
                    checked={streamMode}
                    onChange={(e) => setStreamMode(e.target.checked)}
                  />
                  Stream Response
                </label>
              </div>
              <div className="setting-item">
                <label>
                  <input
                    type="checkbox"
                    checked={memoryContextEnabled}
                    onChange={(e) => setMemoryContextEnabled(e.target.checked)}
                  />
                  Enable Memory Context
                </label>
              </div>
            </div>
          </div>
        )}

        {/* Memory Panel */}
        {showMemory && (
          <div className="chat-memory">
            <h3>Session Memory</h3>
            <div className="memory-sections">
              <div className="memory-section">
                <h4>Recent Session Messages ({sessionMemory.length})</h4>
                <div className="memory-items">
                  {sessionMemory.slice(-5).map((msg, index) => (
                    <div key={index} className="memory-item">
                      <div className="memory-summary">{msg.content?.substring(0, 100)}...</div>
                      <div className="memory-meta">
                        {msg.role} • {new Date(msg.timestamp).toLocaleDateString()}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
              <div className="memory-section">
                <h4>Session Info</h4>
                <div className="memory-items">
                  <div className="memory-item">
                    <div className="memory-content">Session ID: {session.id}</div>
                    <div className="memory-content">Messages: {messages.length}</div>
                    <div className="memory-content">Memory Enabled: {session.memory_enabled ? 'Yes' : 'No'}</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Messages */}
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
                      {(() => {
                        const { mainContent, thinkingSections, toolCalls } = parseMessageContent(streamingMessage, currentStreamingMessageId, true);
                        return (
                          <>
                            {/* Thinking sections while streaming */}
                            {thinkingSections.length > 0 && (
                              <div className="thinking-sections streaming">
                                {thinkingSections.map((section) => {
                                  const isCollapsed = collapsedThinkingSections.has(section.id);
                                  return (
                                    <div key={section.id} className={`thinking-section ${isCollapsed ? 'collapsed' : ''}`}>
                                      <div 
                                        className="thinking-header clickable" 
                                        onClick={() => toggleThinkingSection(section.id)}
                                        title={isCollapsed ? 'Click to expand' : 'Click to collapse'}
                                      >
                                        <div className="thinking-info">
                                          <Brain className="thinking-icon" />
                                          <span>Thinking...</span>
                                          {section.isStreaming && (
                                            <span className="streaming-indicator-dot">●</span>
                                          )}
                                        </div>
                                        {isCollapsed ? (
                                          <ChevronDown className="collapse-icon" />
                                        ) : (
                                          <ChevronUp className="collapse-icon" />
                                        )}
                                      </div>
                                      {!isCollapsed && (
                                        <div className="thinking-content">
                                          <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                            {section.content}
                                          </ReactMarkdown>
                                          {section.isStreaming && (
                                            <span className="streaming-cursor thinking-cursor">|</span>
                                          )}
                                        </div>
                                      )}
                                    </div>
                                  );
                                })}
                              </div>
                            )}
                            
                            {/* Tool calls while streaming */}
                            {toolCalls.length > 0 && (
                              <div className="tool-calls streaming">
                                {toolCalls.map((toolCall) => (
                                  <div key={toolCall.id} className={`tool-call ${toolCall.type}`}>
                                    <Settings className="tool-icon" />
                                    <span className="tool-content">{toolCall.content}</span>
                                  </div>
                                ))}
                              </div>
                            )}
                            
                            {/* Main streaming content */}
                            <div className="message-text streaming">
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
                                {mainContent}
                              </ReactMarkdown>
                              <span className="streaming-cursor">|</span>
                            </div>
                          </>
                        );
                      })()
                      }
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
                  {/* Show streaming status instead of debug info */}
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

        {/* Input */}
        <div className="chat-input">
          <div className="input-container">
            <textarea
              value={currentMessage}
              onChange={(e) => setCurrentMessage(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="Type your message here... (Enter to send, Shift+Enter for new line)"
              disabled={isLoading}
              rows="1"
              className="message-input"
            />
            <button
              onClick={handleSendMessage}
              disabled={isLoading || !currentMessage.trim()}
              className="send-button"
            >
              <Send className="send-icon" />
            </button>
          </div>
          {error && (
            <div className="input-error">
              {error}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default AgentChatInterface;
