import React, { useState, useEffect, useRef, useCallback } from 'react';
import { apiClient } from '../../apiClient';
import { Send, Bot, User, Settings, History, Brain, RotateCcw, Download, Trash2 } from 'lucide-react';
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
  
  // WebSocket state
  const [websocket, setWebsocket] = useState(null);
  const [wsConnectionStatus, setWsConnectionStatus] = useState('disconnected');
  const [streamingMessage, setStreamingMessage] = useState('');
  const [currentStreamingMessageId, setCurrentStreamingMessageId] = useState(null);
  
  const messagesEndRef = useRef(null);
  const chatStartTime = useRef(Date.now());
  const reconnectAttempts = useRef(0);
  const maxReconnectAttempts = 3;

  useEffect(() => {
    if (currentOrganization && agent && session) {
      initializeChat();
    }
  }, [currentOrganization, agent, session]);

  useEffect(() => {
    scrollToBottom();
  }, [messages, isTyping, streamingMessage]);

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
      const ws = apiClient.createChatWebSocket(session.id);
      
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
    switch (eventData.event_type) {
      case 'message_start':
        setIsTyping(true);
        setStreamingMessage('');
        setCurrentStreamingMessageId(eventData.message_id);
        break;
        
      case 'message_chunk':
        if (eventData.message_id === currentStreamingMessageId) {
          setStreamingMessage(prev => prev + eventData.chunk);
        }
        break;
        
      case 'message_complete':
        setIsTyping(false);
        if (eventData.message_id === currentStreamingMessageId) {
          // Add the completed message to the messages list
          const completedMessage = {
            id: eventData.message_id,
            type: 'agent',
            content: eventData.full_content,
            timestamp: new Date(eventData.timestamp),
            tokens: eventData.tokens_used,
            cost: eventData.cost,
            processingTime: eventData.processing_time_ms,
            status: 'completed',
            streamed: true
          };
          
          setMessages(prev => [...prev, completedMessage]);
          setStreamingMessage('');
          setCurrentStreamingMessageId(null);
        }
        break;
        
      case 'message_error':
        setIsTyping(false);
        setError(`Streaming error: ${eventData.error_message}`);
        setStreamingMessage('');
        setCurrentStreamingMessageId(null);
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
      const response = await apiClient.getInferenceBackends({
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
      const sessionMessages = await apiClient.getChatSessionMessages(session.id, {
        per_page: 100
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
        apiClient.sendStreamingMessage(websocket, messageData);
      } else {
        // Use HTTP for non-streaming or when WebSocket unavailable
        setIsTyping(true);
        
        const response = await apiClient.sendChatMessage(messageData);
        
        // Add agent message to the UI
        const agentMessage = {
          id: response.agent_message.id,
          type: 'agent',
          content: response.agent_message.content,
          timestamp: new Date(response.agent_message.created_at),
          tokens: response.agent_message.tokens_used,
          cost: response.agent_message.cost,
          processingTime: response.agent_message.processing_time_ms,
          status: response.agent_message.status,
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
        await apiClient.archiveChatSession(session.id);
        
        // Create a new session 
        const newSessionData = {
          agent_id: agent.id,
          title: `New Chat - ${new Date().toLocaleDateString()}`,
          memory_enabled: session.memory_enabled,
          default_inference_backend_id: session.default_inference_backend_id,
          default_temperature: session.default_temperature,
          default_max_tokens: session.default_max_tokens
        };
        
        const newSession = await apiClient.createChatSession(newSessionData);
        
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

  const renderMessage = (message) => {
    const isUser = message.type === 'user';
    const isSystem = message.type === 'system';
    const isError = message.type === 'error';
    const isAgent = message.type === 'agent';
    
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
                {message.content}
              </ReactMarkdown>
            ) : (
              message.content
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
            {isTyping && (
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
                        {streamingMessage}
                      </ReactMarkdown>
                      <span className="streaming-cursor">|</span>
                    </div>
                  ) : (
                    <div className="typing-indicator">
                      <span></span>
                      <span></span>
                      <span></span>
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
