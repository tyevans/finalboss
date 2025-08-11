import React, { useState, useEffect, useRef } from 'react';
import { 
  MessageSquare, 
  Send, 
  Bot, 
  User, 
  CheckCircle,
  AlertCircle,
  Clock,
  ChevronDown,
  Loader2,
  Zap
} from 'lucide-react';
import { useAuth } from '../../AuthContext';
import apiClient from '../../api';
import '../../styles/components/chat.css';

const ECSChat = () => {
  const [agents, setAgents] = useState([]);
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [session, setSession] = useState(null);
  const [messages, setMessages] = useState([]);
  const [currentMessage, setCurrentMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isConnected, setIsConnected] = useState(false);
  const [websocket, setWebsocket] = useState(null);
  const [agentStatus, setAgentStatus] = useState(null);
  const [organizations, setOrganizations] = useState([]);
  const [selectedOrg, setSelectedOrg] = useState(null);
  const [streamingMessage, setStreamingMessage] = useState('');
  const [currentStreamingId, setCurrentStreamingId] = useState(null);
  const [showAgentSelect, setShowAgentSelect] = useState(false);
  const [activityStages, setActivityStages] = useState([]);
  const [processingState, setProcessingState] = useState('idle');
  
  const messagesEndRef = useRef(null);
  const { user } = useAuth();

  // Load organizations on mount
  useEffect(() => {
    loadOrganizations();
  }, []);

  // Load agents when organization is selected
  useEffect(() => {
    if (selectedOrg) {
      loadECSAgents();
    }
  }, [selectedOrg]);

  // Connect WebSocket when session is created
  useEffect(() => {
    if (session && session.id && selectedAgent) {
      connectWebSocket();
    }
    
    return () => {
      if (websocket) {
        websocket.close();
      }
    };
  }, [session]);

  // Auto-scroll to bottom on new messages
  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingMessage]);

  const loadOrganizations = async () => {
    try {
      const response = await apiClient.get('/organizations/');
      const data = await response.json();
      setOrganizations(data);
      if (data.length > 0) {
        setSelectedOrg(data[0]);
      }
    } catch (error) {
      console.error('Failed to load organizations:', error);
    }
  };

  const loadECSAgents = async () => {
    try {
      // Load regular agents - they can be activated in ECS on demand
      const response = await apiClient.get(`/agents/?organization_id=${selectedOrg.id}&limit=50`);
      const data = await response.json();
      setAgents(data || []);
    } catch (error) {
      console.error('Failed to load agents:', error);
      setAgents([]);
    }
  };

  const selectAgent = async (agent) => {
    setSelectedAgent(agent);
    setShowAgentSelect(false);
    
    // First, ensure agent is activated in ECS
    try {
      await apiClient.post(`/agents/${agent.id}/activate`);
      console.log('Agent activated in ECS');
    } catch (error) {
      console.log('Agent activation response:', error.response?.data);
      // Continue even if already active
    }
    
    // Create or load chat session
    try {
      // First check for existing sessions (returns paginated response)
      const sessionsResponse = await apiClient.get(`/chat/sessions?agent_id=${agent.id}`);
      const sessionsData = await sessionsResponse.json();
      
      let currentSession;
      // The API returns a paginated response with sessions array
      if (sessionsData && sessionsData.sessions && sessionsData.sessions.length > 0) {
        currentSession = sessionsData.sessions[0];
        console.log('Using existing session:', currentSession);
      } else {
        // Create new session
        const createResponse = await apiClient.post('/chat/sessions', {
          agent_id: agent.id,
          title: `Chat with ${agent.name}`,
          description: `ECS-powered chat session with ${agent.name}`
        });
        currentSession = await createResponse.json();
        console.log('Created new session:', currentSession);
      }
      
      // Validate session has an ID
      if (!currentSession || !currentSession.id) {
        console.error('Invalid session object:', currentSession);
        throw new Error('Failed to get valid session with ID');
      }
      
      setSession(currentSession);
      
      // Load existing messages
      if (currentSession.id) {
        try {
          const messagesResponse = await apiClient.get(`/chat/sessions/${currentSession.id}/messages`);
          const messagesData = await messagesResponse.json();
          // Ensure messages is always an array
          setMessages(Array.isArray(messagesData) ? messagesData : []);
        } catch (error) {
          console.error('Failed to load messages:', error);
          setMessages([]);
        }
      }
      
      // Get agent status (if available in ECS)
      try {
        const statusResponse = await apiClient.get(`/agents/${agent.id}/status`);
        const statusData = await statusResponse.json();
        setAgentStatus(statusData);
      } catch (statusError) {
        console.log('Could not get ECS status, agent may need activation');
        setAgentStatus({ is_active: false, state: 'inactive' });
      }
      
    } catch (error) {
      console.error('Failed to create/load session:', error);
    }
  };

  const connectWebSocket = () => {
    if (!session || !session.id) {
      console.error('Cannot connect WebSocket: session or session.id is missing');
      return;
    }
    
    const wsUrl = `ws://localhost:3001/api/chat/sessions/${session.id}/ws`;
    console.log('Connecting to WebSocket:', wsUrl);
    const ws = new WebSocket(wsUrl);
    
    ws.onopen = () => {
      console.log('WebSocket connected');
      setIsConnected(true);
    };
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      handleWebSocketMessage(data);
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setIsConnected(false);
    };
    
    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setIsConnected(false);
      // Attempt to reconnect after 3 seconds
      setTimeout(() => {
        if (session) {
          connectWebSocket();
        }
      }, 3000);
    };
    
    setWebsocket(ws);
  };

  const handleWebSocketMessage = (data) => {
    switch (data.type) {
      case 'connection':
        console.log('Connected to session:', data.session_id);
        addActivityStage('Connected', 'Session established with agent', 'success');
        break;
        
      case 'message_start':
        setCurrentStreamingId(data.message_id);
        setStreamingMessage('');
        setIsLoading(false);
        addActivityStage('Responding', 'Agent is generating response', 'active');
        break;
        
      case 'message_chunk':
        setStreamingMessage(prev => prev + data.content);
        break;
        
      case 'message_complete':
        const completeMessage = {
          id: data.message_id,
          role: 'assistant',
          content: streamingMessage + (data.content || ''),
          created_at: new Date().toISOString()
        };
        setMessages(prev => [...prev, completeMessage]);
        setStreamingMessage('');
        setCurrentStreamingId(null);
        addActivityStage('Response Complete', 'Message delivered', 'success');
        break;
        
      case 'agent_state':
        setAgentStatus(prev => ({
          ...prev,
          state: data.state,
          is_thinking: data.thinking
        }));
        updateAgentStateStage(data.state, data.thinking);
        break;
        
      case 'agent_event':
        if (data.event === 'thinking_started') {
          addActivityStage('Thinking', 'Processing your message', 'active');
        }
        break;
        
      case 'inference_event':
        if (data.event === 'thinking') {
          addActivityStage('Inference', 'Running AI model inference', 'active');
        }
        break;
        
      case 'task_event':
        console.log('Task event:', data);
        if (data.type === 'task_created') {
          addActivityStage('Task Created', `New task: ${data.data?.title || 'Task'}`, 'info');
        } else if (data.type === 'task_completed') {
          addActivityStage('Task Complete', `Finished: ${data.data?.title || 'Task'}`, 'success');
        }
        break;
        
      case 'message_received':
        addActivityStage('Message Received', 'Your message was received', 'success');
        break;
        
      case 'error':
        console.error('WebSocket error:', data.message);
        setIsLoading(false);
        addActivityStage('Error', data.message, 'error');
        break;
    }
  };
  
  const addActivityStage = (title, description, status) => {
    const stage = {
      id: `stage_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      title,
      description,
      status,
      timestamp: new Date().toISOString()
    };
    setActivityStages(prev => [...prev.slice(-4), stage]);
  };
  
  const updateAgentStateStage = (state, isThinking) => {
    let stageInfo = { title: '', description: '', status: 'info' };
    
    switch(state) {
      case 'idle':
        stageInfo = { title: 'Idle', description: 'Agent is waiting', status: 'default' };
        break;
      case 'thinking':
        stageInfo = { title: 'Thinking', description: 'Processing request', status: 'active' };
        break;
      case 'acting':
        stageInfo = { title: 'Acting', description: 'Executing actions', status: 'active' };
        break;
      case 'communicating':
        stageInfo = { title: 'Communicating', description: 'Preparing response', status: 'active' };
        break;
      case 'learning':
        stageInfo = { title: 'Learning', description: 'Updating knowledge', status: 'info' };
        break;
      case 'error':
        stageInfo = { title: 'Error', description: 'Encountered an issue', status: 'error' };
        break;
      default:
        stageInfo = { title: state, description: 'Processing', status: 'default' };
    }
    
    if (isThinking && state !== 'thinking') {
      stageInfo.description += ' (thinking)';
    }
    
    setProcessingState(state);
  };

  const sendMessage = async () => {
    if (!currentMessage.trim() || !websocket || !isConnected) return;
    
    const userMessage = {
      id: `msg_${Date.now()}`,
      role: 'user',
      content: currentMessage,
      created_at: new Date().toISOString()
    };
    
    setMessages(prev => [...prev, userMessage]);
    setIsLoading(true);
    
    // Send via WebSocket
    websocket.send(JSON.stringify({
      type: 'message',
      content: currentMessage,
      user_id: user?.id
    }));
    
    setCurrentMessage('');
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const getStatusIcon = () => {
    if (!agentStatus) return <Clock className="agent-status-icon" />;
    
    if (agentStatus.is_active) {
      if (agentStatus.is_thinking) {
        return <Loader2 className="agent-status-icon spinning" />;
      }
      return <CheckCircle className="agent-status-icon active" />;
    }
    return <AlertCircle className="agent-status-icon inactive" />;
  };

  const getStatusText = () => {
    if (!agentStatus) return 'Unknown';
    
    if (agentStatus.is_active) {
      if (agentStatus.is_thinking) return 'Thinking...';
      return 'Active';
    }
    return 'Inactive';
  };

  return (
    <div className="ecs-chat-container">
      <div className="chat-header">
        <div className="chat-header-content">
          <div className="chat-header-left">
            <MessageSquare className="header-icon" />
            <h2>ECS Agent Chat</h2>
            <span className="ecs-badge">
              <Zap size={14} />
              ECS Powered
            </span>
          </div>
          
          <div className="chat-header-right">
            {selectedAgent ? (
              <div className="selected-agent-info">
                <Bot className="agent-icon" />
                <div className="agent-details">
                  <span className="agent-name">{selectedAgent.name}</span>
                  <div className="agent-status">
                    {getStatusIcon()}
                    <span className="status-text">{getStatusText()}</span>
                  </div>
                </div>
                <button 
                  className="change-agent-btn"
                  onClick={() => setShowAgentSelect(true)}
                >
                  <ChevronDown />
                </button>
              </div>
            ) : (
              <button 
                className="select-agent-btn"
                onClick={() => setShowAgentSelect(true)}
              >
                Select Agent
              </button>
            )}
          </div>
        </div>
      </div>

      {showAgentSelect && (
        <div className="agent-selector-overlay" onClick={() => setShowAgentSelect(false)}>
          <div className="agent-selector" onClick={(e) => e.stopPropagation()}>
            <h3>Select an ECS Agent</h3>
            
            {selectedOrg && (
              <div className="org-selector">
                <label>Organization:</label>
                <select 
                  value={selectedOrg.id} 
                  onChange={(e) => {
                    const org = organizations.find(o => o.id === e.target.value);
                    setSelectedOrg(org);
                  }}
                >
                  {organizations.map(org => (
                    <option key={org.id} value={org.id}>{org.name}</option>
                  ))}
                </select>
              </div>
            )}
            
            <div className="agent-list">
              {agents.length === 0 ? (
                <div className="no-agents">
                  <Bot className="no-agents-icon" />
                  <p>No ECS agents available</p>
                  <span>Create an agent in the Agents (ECS) section</span>
                </div>
              ) : (
                agents.map(agent => (
                  <div 
                    key={agent.id} 
                    className="agent-item"
                    onClick={() => selectAgent(agent)}
                  >
                    <Bot className="agent-item-icon" />
                    <div className="agent-item-info">
                      <span className="agent-item-name">{agent.name}</span>
                      <span className="agent-item-type">{agent.agent_type}</span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {selectedAgent && activityStages.length > 0 && (
        <div className="activity-stages-container">
          <div className="activity-stages">
            {activityStages.map((stage) => (
              <div 
                key={stage.id} 
                className={`activity-stage stage-${stage.status}`}
              >
                <div className="stage-indicator" />
                <div className="stage-content">
                  <span className="stage-title">{stage.title}</span>
                  <span className="stage-description">{stage.description}</span>
                </div>
                <span className="stage-time">
                  {new Date(stage.timestamp).toLocaleTimeString()}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="chat-messages">
        {!selectedAgent ? (
          <div className="no-agent-selected">
            <Bot className="placeholder-icon" />
            <h3>No Agent Selected</h3>
            <p>Select an ECS agent to start chatting</p>
            <button 
              className="select-agent-prompt-btn"
              onClick={() => setShowAgentSelect(true)}
            >
              Select Agent
            </button>
          </div>
        ) : (!messages || messages.length === 0) && !streamingMessage ? (
          <div className="empty-chat">
            <Bot className="placeholder-icon" />
            <h3>Start a Conversation</h3>
            <p>Send a message to {selectedAgent.name}</p>
          </div>
        ) : (
          <div className="messages-list">
            {Array.isArray(messages) && messages.map((message) => (
              <div 
                key={message.id} 
                className={`message message-${message.role}`}
              >
                <div className="message-avatar">
                  {message.role === 'user' ? (
                    <User size={20} />
                  ) : (
                    <Bot size={20} />
                  )}
                </div>
                <div className="message-content">
                  <div className="message-header">
                    <span className="message-sender">
                      {message.role === 'user' ? 'You' : selectedAgent.name}
                    </span>
                    {message.created_at && (
                      <span className="message-time">
                        {new Date(message.created_at).toLocaleTimeString()}
                      </span>
                    )}
                  </div>
                  <div className="message-text">
                    {message.content}
                  </div>
                </div>
              </div>
            ))}
            
            {streamingMessage && (
              <div className="message message-assistant streaming">
                <div className="message-avatar">
                  <Bot size={20} />
                </div>
                <div className="message-content">
                  <div className="message-header">
                    <span className="message-sender">{selectedAgent.name}</span>
                    <span className="streaming-indicator">
                      <Loader2 className="spinning" size={14} />
                      Responding...
                    </span>
                  </div>
                  <div className="message-text">
                    {streamingMessage}
                    <span className="cursor-blink">▊</span>
                  </div>
                </div>
              </div>
            )}
            
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      <div className="chat-input-container">
        <div className="chat-input-wrapper">
          <input
            type="text"
            className="chat-input"
            placeholder={selectedAgent ? "Type your message..." : "Select an agent first"}
            value={currentMessage}
            onChange={(e) => setCurrentMessage(e.target.value)}
            onKeyPress={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
              }
            }}
            disabled={!selectedAgent || !isConnected || isLoading}
          />
          <button
            className="send-button"
            onClick={sendMessage}
            disabled={!currentMessage.trim() || !selectedAgent || !isConnected || isLoading}
          >
            {isLoading ? (
              <Loader2 className="spinning" size={20} />
            ) : (
              <Send size={20} />
            )}
          </button>
        </div>
        
        {selectedAgent && (
          <div className="connection-status">
            <div className={`status-indicator ${isConnected ? 'connected' : 'disconnected'}`} />
            <span>{isConnected ? 'Connected' : 'Connecting...'}</span>
            {processingState && processingState !== 'idle' && (
              <span className="processing-state">• {processingState}</span>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default ECSChat;