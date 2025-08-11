import React, { useState, useEffect, useRef, useCallback } from 'react';
import apiClient from '../../api';
import { detectToolCalls, removeToolCallsFromContent } from './ToolCallDisplay';
import ChatHeader from './components/ChatHeader';
import ChatSettings from './components/ChatSettings';
import ChatMemory from './components/ChatMemory';
import ChatMessages from './components/ChatMessages';
import ChatInput from './components/ChatInput';
import './AgentChatInterface.css';

const AgentChatInterface = ({ agent, session, currentOrganization, onClose, onSessionUpdate, incognitoMode, onIncognitoToggle }) => {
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
  const [streamMode, setStreamMode] = useState(true);
  
  // Memory and context state
  const [memoryContextEnabled, setMemoryContextEnabled] = useState(true);
  const [sessionMemory, setSessionMemory] = useState([]);
  
  // UI state
  const [showSettings, setShowSettings] = useState(false);
  const [showMemory, setShowMemory] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [collapsedThinkingSections, setCollapsedThinkingSections] = useState(new Set());
  
  // Tool execution tracking
  const [toolExecutionStates, setToolExecutionStates] = useState({});
  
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

  useEffect(() => {
    if (streamingMessage) {
      scrollToBottom();
      
      const parseResult = parseMessageContent(streamingMessage, currentStreamingMessageId, true);
      if (parseResult && parseResult.segments) {
        parseResult.segments.filter(s => s.type === 'thinking').forEach(section => {
          if (!collapsedThinkingSections.has(section.id)) {
            setCollapsedThinkingSections(prev => new Set([...prev, section.id]));
          }
        });
      }
    }
  }, [streamingMessage, currentStreamingMessageId]);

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

  useEffect(() => {
    const interval = setInterval(() => {
      if (messages.length > 0) {
        updateSessionMemory();
      }
    }, 30000);

    return () => clearInterval(interval);
  }, [messages]);

  const initializeChat = async () => {
    try {
      await loadInferenceBackends();
      await loadSessionMessages();
      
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
        
        if (event.code !== 1000 && reconnectAttempts.current < maxReconnectAttempts) {
          setTimeout(() => {
            reconnectAttempts.current++;
            console.log(`Attempting to reconnect... (${reconnectAttempts.current}/${maxReconnectAttempts})`);
            connectWebSocket();
          }, 2000 * reconnectAttempts.current);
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
    console.log('WebSocket message received:', eventData);
    
    switch (eventData.event_type) {
      case 'message_start':
        console.log('Starting new message:', eventData.message_id);
        setIsTyping(true);
        setStreamingMessage('');
        setCurrentStreamingMessageId(eventData.message_id);
        currentStreamingMessageIdRef.current = eventData.message_id;
        setCollapsedThinkingSections(new Set());
        break;
        
      case 'tool_execution':
        console.log('Tool execution update:', eventData);
        if (eventData.tool_name) {
          // Use tool name as the key for matching
          const toolKey = eventData.tool_name;
          setToolExecutionStates(prev => ({
            ...prev,
            [toolKey]: {
              execution_id: eventData.execution_id,
              tool_name: eventData.tool_name,
              parameters: eventData.parameters,
              status: eventData.status,
              result: eventData.result,
              error: eventData.error,
              execution_time: eventData.execution_time,
              timestamp: Date.now()
            }
          }));
        }
        break;
        
      case 'message_chunk':
        console.log('Received chunk for message:', eventData.message_id, 'current:', currentStreamingMessageIdRef.current);
        console.log('Chunk content:', eventData.chunk || eventData.content);
        
        if (eventData.message_id === currentStreamingMessageIdRef.current || !currentStreamingMessageIdRef.current) {
          if (!currentStreamingMessageIdRef.current) {
            setCurrentStreamingMessageId(eventData.message_id);
            currentStreamingMessageIdRef.current = eventData.message_id;
          }
          
          setStreamingMessage(prev => {
            const chunk = eventData.chunk || eventData.content || '';
            const newMessage = prev + chunk;
            console.log('Updated streaming message:', { 
              prevLength: prev.length, 
              chunkLength: chunk.length, 
              newLength: newMessage.length,
              chunkText: chunk.substring(0, 50) + (chunk.length > 50 ? '...' : '')
            });
            return newMessage;
          });
        }
        break;
        
      case 'message_complete':
        console.log('Message complete:', eventData.message_id);
        setIsTyping(false);
        if (eventData.message_id === currentStreamingMessageIdRef.current || !currentStreamingMessageIdRef.current) {
          const finalContent = eventData.full_content || streamingMessage;
          console.log('Final message content length:', finalContent.length);
          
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
          
          setTimeout(() => {
            setStreamingMessage('');
            setCurrentStreamingMessageId(null);
            currentStreamingMessageIdRef.current = null;
          }, 100);
        }
        break;
        
      case 'message_error':
        console.log('Message error:', eventData.error_message);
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
      const response = await apiClient.chat.getChatMessages(session.id, {
        limit: 100
      });
      
      // Handle both array response and object with data property
      const sessionMessages = Array.isArray(response) ? response : (response.data || response.messages || []);
      
      // Ensure we have an array
      if (!Array.isArray(sessionMessages)) {
        console.warn('Unexpected session messages format:', response);
        setMessages([]);
        return;
      }
      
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

  const updateSessionMemory = useCallback(() => {
    if (messages.length === 0) return;
    
    const assistantMessages = messages.filter(msg => msg.role === 'assistant');
    setSessionMemory(assistantMessages.slice(-5));
    
    console.log('Updated session memory:', {
      sessionId: session.id,
      messageCount: messages.length,
      memoryItems: assistantMessages.length
    });
  }, [messages, session.id]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSendMessage = async () => {
    if (!currentMessage.trim() || isLoading) return;
    
    setIsLoading(true);
    setError(null);
    
    const messageText = currentMessage.trim();
    
    const userMessage = {
      id: `user_${Date.now()}`,
      type: 'user',
      content: messageText,
      timestamp: new Date()
    };
    
    setMessages(prev => [...prev, userMessage]);
    setCurrentMessage('');
    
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
        setIsTyping(true);
        apiClient.chat.sendStreamingMessage(websocket, messageData);
      } else {
        setIsTyping(true);
        
        const response = await apiClient.chat.createChatMessage(session.id, messageData);
        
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
        
        if (onSessionUpdate && response.session) {
          onSessionUpdate(response.session);
        }
      }
      
    } catch (err) {
      console.error('Failed to send message:', err);
      setError(err.message || 'Failed to send message');
      
      setMessages(prev => prev.slice(0, -1));
      setCurrentMessage(messageText);
    } finally {
      if (!streamMode) {
        setIsLoading(false);
        setIsTyping(false);
      } else {
        setIsLoading(false);
      }
    }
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
        await apiClient.chat.updateChatSession(session.id, { status: 'archived' });
        
        const newSessionData = {
          agent_id: agent.id,
          title: `New Chat - ${new Date().toLocaleDateString()}`,
          memory_enabled: session.memory_enabled,
          default_inference_backend_id: session.default_inference_backend_id,
          default_temperature: session.default_temperature,
          default_max_tokens: session.default_max_tokens
        };
        
        const newSession = await apiClient.chat.createChatSession(newSessionData);
        
        if (onSessionUpdate) {
          onSessionUpdate(newSession);
        }
        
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

  const parseMessageContent = (content, messageId = null, isStreaming = false) => {
    const segments = [];
    
    if (!content || typeof content !== 'string') {
      console.log('parseMessageContent: non-string content', { content, type: typeof content });
      return { 
        segments: content ? [{ type: 'text', content: String(content) }] : [],
        mainContent: content ? String(content) : '',
        thinkingSections: [],
        toolCalls: []
      };
    }
    
    let remainingContent = content;
    let lastIndex = 0;
    
    // First match thinking blocks, then tool patterns
    // This ensures thinking blocks are captured as whole units
    const combinedRegex = /(<think>[\s\S]*?<\/think>|\[TOOL_CALL:[^\]]+\]|<tool_call>.*?<\/tool_call>)/gs;
    
    
    if (isStreaming) {
      // Look for incomplete thinking tag at the end
      const incompleteThinkingMatch = /<think>([\s\S]*)$/s.exec(remainingContent);
      if (incompleteThinkingMatch && !incompleteThinkingMatch[0].includes('</think>')) {
        // Split content: everything before the incomplete <think> tag + the incomplete thinking content
        const beforeIncompleteThinking = remainingContent.substring(0, incompleteThinkingMatch.index);
        const incompleteThinkingContent = incompleteThinkingMatch[1];
        
        // Process all complete content before the incomplete thinking tag
        const matches = [...beforeIncompleteThinking.matchAll(combinedRegex)];
        
        lastIndex = 0;
        for (const match of matches) {
          // Add text before this match
          if (match.index > lastIndex) {
            const textBefore = beforeIncompleteThinking.substring(lastIndex, match.index).trim();
            if (textBefore) {
              segments.push({ type: 'text', content: textBefore });
            }
          }
          
          const matchContent = match[0];
          if (matchContent.startsWith('<think>')) {
            const thinkingContent = matchContent.replace(/<think>|<\/think>/g, '').trim();
            segments.push({
              type: 'thinking',
              id: `${messageId || 'msg'}_thinking_${segments.filter(s => s.type === 'thinking').length}`,
              content: thinkingContent,
              isComplete: true
            });
          } else if (matchContent.startsWith('[TOOL_CALL:') || matchContent.startsWith('<tool_call>') || matchContent.startsWith('USE_TOOL:')) {
            const toolCall = detectToolCalls(matchContent)[0];
            if (toolCall) {
              const toolId = toolCall.id || `tool_${segments.filter(s => s.type === 'tool').length}`;
              segments.push({
                type: 'tool',
                id: toolId,
                ...toolCall
              });
            }
          }
          lastIndex = match.index + match[0].length;
        }
        
        // Add any remaining text between the last match and the incomplete thinking tag
        if (lastIndex < beforeIncompleteThinking.length) {
          const remainingText = beforeIncompleteThinking.substring(lastIndex).trim();
          if (remainingText) {
            // Check for tool calls in the remaining text
            const toolsInText = detectToolCalls(remainingText);
            if (toolsInText.length > 0) {
              let textLastIndex = 0;
              for (const tool of toolsInText) {
                const toolContent = tool.content || '';
                const toolStart = remainingText.indexOf(toolContent, textLastIndex);
                if (toolStart > textLastIndex) {
                  const beforeTool = remainingText.substring(textLastIndex, toolStart).trim();
                  if (beforeTool) {
                    segments.push({ type: 'text', content: beforeTool });
                  }
                }
                segments.push({
                  type: 'tool',
                  id: tool.id || `tool_${segments.filter(s => s.type === 'tool').length}`,
                  ...tool
                });
                textLastIndex = toolStart + toolContent.length;
              }
              if (textLastIndex < remainingText.length) {
                const afterTools = remainingText.substring(textLastIndex).trim();
                if (afterTools && !afterTools.match(/^USE_TOOL:|^PARAMETERS:/)) {
                  segments.push({ type: 'text', content: afterTools });
                }
              }
            } else {
              segments.push({ type: 'text', content: remainingText });
            }
          }
        }
        
        // Add the incomplete thinking section
        segments.push({
          type: 'thinking',
          id: `${messageId || 'msg'}_thinking_${segments.filter(s => s.type === 'thinking').length}`,
          content: incompleteThinkingContent.trim(),
          isComplete: false,
          isStreaming: true
        });
        
        const mainContent = segments.filter(s => s.type === 'text').map(s => s.content).join('\n');
        const thinkingSections = segments.filter(s => s.type === 'thinking');
        const toolCalls = segments.filter(s => s.type === 'tool');
        return { segments, mainContent, thinkingSections, toolCalls };
      }
    }
    
    const matches = [...remainingContent.matchAll(combinedRegex)];
    
    
    for (const match of matches) {
      if (match.index > lastIndex) {
        const textBefore = remainingContent.substring(lastIndex, match.index);
        if (textBefore) {
          // Check for tool calls in the text before this match
          const toolsInText = detectToolCalls(textBefore);
          if (toolsInText.length > 0) {
            let textLastIndex = 0;
            for (const tool of toolsInText) {
              const toolContent = tool.content || '';
              const toolStart = textBefore.indexOf(toolContent, textLastIndex);
              if (toolStart > textLastIndex) {
                const beforeTool = textBefore.substring(textLastIndex, toolStart).trim();
                if (beforeTool) {
                  segments.push({ type: 'text', content: beforeTool });
                }
              }
              const toolSegment = {
                ...tool,
                type: 'tool',  // Override the type to be 'tool' for rendering
                id: tool.id || `tool_${segments.filter(s => s.type === 'tool').length}`
              };
              segments.push(toolSegment);
              textLastIndex = toolStart + toolContent.length;
            }
            if (textLastIndex < textBefore.length) {
              const afterTools = textBefore.substring(textLastIndex).trim();
              if (afterTools && !afterTools.match(/^USE_TOOL:|^PARAMETERS:/)) {
                segments.push({ type: 'text', content: afterTools });
              }
            }
          } else {
            segments.push({ type: 'text', content: textBefore.trim() });
          }
        }
      }
      
      const matchContent = match[0];
      if (matchContent.startsWith('<think>')) {
        const thinkingContent = matchContent.replace(/<think>|<\/think>/g, '').trim();
        segments.push({
          type: 'thinking',
          id: `${messageId || 'msg'}_thinking_${segments ? segments.filter(s => s.type === 'thinking').length : 0}`,
          content: thinkingContent,
          isComplete: true
        });
      } else if (matchContent.startsWith('[TOOL_CALL:') || matchContent.startsWith('<tool_call>') || matchContent.startsWith('USE_TOOL:')) {
        const toolCall = detectToolCalls(matchContent)[0];
        if (toolCall) {
          // Generate a consistent ID for this tool call based on its content
          const toolId = toolCall.id || `tool_${segments.filter(s => s.type === 'tool').length}`;
          const toolSegment = {
            type: 'tool',
            id: toolId,
            ...toolCall
          };
          segments.push(toolSegment);
        }
      }
      
      lastIndex = match.index + match[0].length;
    }
    
    if (lastIndex < remainingContent.length) {
      const remainingText = remainingContent.substring(lastIndex);
      if (remainingText.trim()) {
        const toolsInText = detectToolCalls(remainingText);
        if (toolsInText.length > 0) {
          let textLastIndex = 0;
          for (const tool of toolsInText) {
            const toolContent = tool.content || '';
            const toolStart = remainingText.indexOf(toolContent, textLastIndex);
            if (toolStart > textLastIndex) {
              const beforeTool = remainingText.substring(textLastIndex, toolStart).trim();
              if (beforeTool) {
                segments.push({ type: 'text', content: beforeTool });
              }
            }
            const toolSegment = {
              ...tool,
              type: 'tool',  // Override the type to be 'tool' for rendering
              id: tool.id || `tool_${segments.filter(s => s.type === 'tool').length}`
            };
            segments.push(toolSegment);
            textLastIndex = toolStart + toolContent.length;
          }
          if (textLastIndex < remainingText.length) {
            const afterTools = remainingText.substring(textLastIndex).trim();
            if (afterTools && !afterTools.match(/^USE_TOOL:|^PARAMETERS:/)) {
              segments.push({ type: 'text', content: afterTools });
            }
          }
        } else {
          segments.push({ type: 'text', content: remainingText.trim() });
        }
      }
    }
    
    if (segments.length === 0 && content.trim()) {
      segments.push({ type: 'text', content: content.trim() });
    }
    
    const mainContent = segments.filter(s => s.type === 'text').map(s => s.content).join('\n');
    const thinkingSections = segments.filter(s => s.type === 'thinking');
    const toolCalls = segments.filter(s => s.type === 'tool');
    
    
    return { segments, mainContent, thinkingSections, toolCalls };
  };
  
  const getContentTail = (content, maxLines = 3) => {
    if (!content) return '';
    const lines = content.split('\n');
    if (lines.length <= maxLines) return content;
    
    const tailLines = lines.slice(-maxLines);
    return '...\n' + tailLines.join('\n');
  };
  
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

  return (
    <div className="agent-chat-interface">
      <ChatHeader
        session={session}
        agent={agent}
        streamMode={streamMode}
        wsConnectionStatus={wsConnectionStatus}
        showMemory={showMemory}
        showSettings={showSettings}
        incognitoMode={incognitoMode}
        onToggleMemory={() => setShowMemory(!showMemory)}
        onToggleSettings={() => setShowSettings(!showSettings)}
        onToggleIncognito={() => onIncognitoToggle(!incognitoMode)}
        onExportConversation={exportConversation}
        onClearConversation={clearConversation}
        onClose={onClose}
        formatLastActivity={formatLastActivity}
      />

      <div className="chat-body">
        {showSettings && (
          <ChatSettings
            inferenceBackends={inferenceBackends}
            selectedBackend={selectedBackend}
            temperature={temperature}
            maxTokens={maxTokens}
            streamMode={streamMode}
            memoryContextEnabled={memoryContextEnabled}
            onBackendChange={setSelectedBackend}
            onTemperatureChange={setTemperature}
            onMaxTokensChange={setMaxTokens}
            onStreamModeChange={setStreamMode}
            onMemoryContextChange={setMemoryContextEnabled}
          />
        )}

        {showMemory && (
          <ChatMemory
            session={session}
            sessionMemory={sessionMemory}
            messages={messages}
          />
        )}

        <ChatMessages
          messages={messages}
          agent={agent}
          inferenceBackends={inferenceBackends}
          isTyping={isTyping}
          streamingMessage={streamingMessage}
          currentStreamingMessageId={currentStreamingMessageId}
          collapsedThinkingSections={collapsedThinkingSections}
          toolExecutionStates={toolExecutionStates}
          websocket={websocket}
          onToggleThinkingSection={toggleThinkingSection}
          parseMessageContent={parseMessageContent}
          getContentTail={getContentTail}
          messagesEndRef={messagesEndRef}
        />

        <ChatInput
          currentMessage={currentMessage}
          isLoading={isLoading}
          error={error}
          onMessageChange={setCurrentMessage}
          onSendMessage={handleSendMessage}
          onKeyPress={handleKeyPress}
        />
      </div>
    </div>
  );
};

export default AgentChatInterface;