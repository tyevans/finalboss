import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  Box,
  Paper,
  TextField,
  IconButton,
  Typography,
  Avatar,
  List,
  ListItem,
  ListItemAvatar,
  ListItemText,
  Chip,
  CircularProgress,
  Divider,
  Tabs,
  Tab,
  Badge,
  Alert,
  Button,
  Collapse,
  LinearProgress,
} from '@mui/material';
import {
  Send,
  SmartToy,
  Person,
  Assignment,
  Timeline,
  Memory,
  Settings,
  ExpandMore,
  ExpandLess,
  PlayArrow,
  CheckCircle,
  Error as ErrorIcon,
} from '@mui/icons-material';
import ReactMarkdown from 'react-markdown';
import { useAuth } from '../../AuthContext';
import { API_URL } from '../../config';
import TaskView from './TaskView';
import TaskCreator from './TaskCreator';

const EnhancedAgentChat = ({ agent, session, organization, onClose }) => {
  // Chat state
  const [messages, setMessages] = useState([]);
  const [currentMessage, setCurrentMessage] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState(null);
  
  // Task state
  const [tasks, setTasks] = useState([]);
  const [activeTasks, setActiveTasks] = useState(0);
  const [taskEventSource, setTaskEventSource] = useState(null);
  const [showTaskCreator, setShowTaskCreator] = useState(false);
  const [taskExecutionProgress, setTaskExecutionProgress] = useState({});
  
  // WebSocket state
  const [websocket, setWebsocket] = useState(null);
  const [streamingMessage, setStreamingMessage] = useState('');
  const [currentStreamingMessageId, setCurrentStreamingMessageId] = useState(null);
  
  // UI state
  const [activeTab, setActiveTab] = useState(0);
  const [expandedMessages, setExpandedMessages] = useState(new Set());
  
  const messagesEndRef = useRef(null);
  const { getToken } = useAuth();

  useEffect(() => {
    if (agent && session) {
      initializeChat();
      connectWebSocket();
      connectTaskEventStream();
    }
    
    return () => {
      if (websocket) websocket.close();
      if (taskEventSource) taskEventSource.close();
    };
  }, [agent, session]);

  const initializeChat = async () => {
    try {
      // Load existing messages
      await loadSessionMessages();
      
      // Load active tasks
      await loadActiveTasks();
    } catch (err) {
      setError('Failed to initialize chat');
      console.error(err);
    }
  };

  const loadSessionMessages = async () => {
    try {
      const token = await getToken();
      const response = await fetch(
        `${API_URL}/api/v1/chat/sessions/${session.id}/messages`,
        {
          headers: {
            'Authorization': `Bearer ${token}`,
          },
        }
      );
      
      if (!response.ok) throw new Error('Failed to load messages');
      
      const data = await response.json();
      setMessages(data);
    } catch (err) {
      console.error('Failed to load messages:', err);
    }
  };

  const loadActiveTasks = async () => {
    try {
      const token = await getToken();
      const response = await fetch(
        `${API_URL}/api/v1/tasks/agents/${agent.id}/tasks?status=in_progress`,
        {
          headers: {
            'Authorization': `Bearer ${token}`,
          },
        }
      );
      
      if (!response.ok) throw new Error('Failed to load tasks');
      
      const data = await response.json();
      setTasks(data);
      setActiveTasks(data.filter(t => t.status === 'in_progress' || t.status === 'delegated').length);
    } catch (err) {
      console.error('Failed to load tasks:', err);
    }
  };

  const connectWebSocket = () => {
    const ws = new WebSocket(
      `ws://localhost:3001/api/v1/chat/sessions/${session.id}/stream`
    );
    
    ws.onopen = () => {
      console.log('Chat WebSocket connected');
    };
    
    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      handleWebSocketMessage(data);
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
    
    ws.onclose = () => {
      console.log('WebSocket closed');
      // Attempt reconnection after delay
      setTimeout(connectWebSocket, 3000);
    };
    
    setWebsocket(ws);
  };

  const connectTaskEventStream = async () => {
    const token = await getToken();
    const source = new EventSource(
      `${API_URL}/api/v1/tasks/agents/${agent.id}/events/stream`,
      {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      }
    );
    
    source.onmessage = (event) => {
      const data = JSON.parse(event.data);
      handleTaskEvent(data);
    };
    
    source.onerror = (error) => {
      console.error('Task event stream error:', error);
    };
    
    setTaskEventSource(source);
  };

  const handleWebSocketMessage = (data) => {
    switch (data.type) {
      case 'message_start':
        setCurrentStreamingMessageId(data.message_id);
        setStreamingMessage('');
        setIsLoading(false);
        break;
        
      case 'message_chunk':
        setStreamingMessage(prev => prev + data.content);
        break;
        
      case 'message_complete':
        const completeMessage = {
          id: data.message_id,
          role: 'assistant',
          content: streamingMessage + data.content,
          timestamp: new Date().toISOString(),
          tasks: data.tasks || [],
          tool_calls: data.tool_calls || [],
        };
        
        setMessages(prev => [...prev, completeMessage]);
        setStreamingMessage('');
        setCurrentStreamingMessageId(null);
        
        // Check if tasks were created
        if (data.tasks && data.tasks.length > 0) {
          loadActiveTasks();
        }
        break;
        
      case 'task_created':
        handleTaskCreated(data);
        break;
        
      case 'error':
        setError(data.message);
        setIsLoading(false);
        break;
    }
  };

  const handleTaskEvent = (event) => {
    console.log('Task event:', event);
    
    // Update task progress
    if (event.task_id) {
      setTaskExecutionProgress(prev => ({
        ...prev,
        [event.task_id]: {
          type: event.type,
          message: event.message,
          timestamp: event.timestamp,
          depth: event.depth,
        }
      }));
    }
    
    // Update active task count
    if (event.type === 'task_started') {
      setActiveTasks(prev => prev + 1);
    } else if (event.type === 'task_completed' || event.type === 'task_failed') {
      setActiveTasks(prev => Math.max(0, prev - 1));
      loadActiveTasks(); // Refresh task list
    }
    
    // Show task events in chat if significant
    if (['task_completed', 'task_failed', 'subtasks_created'].includes(event.type)) {
      const taskMessage = {
        id: `task_event_${Date.now()}`,
        role: 'system',
        content: `📋 ${event.message}`,
        timestamp: event.timestamp,
        type: 'task_event',
        data: event.data,
      };
      
      setMessages(prev => [...prev, taskMessage]);
    }
  };

  const handleTaskCreated = (data) => {
    const taskMessage = {
      id: `task_${Date.now()}`,
      role: 'system',
      content: `Created ${data.tasks.length} task(s) for execution`,
      timestamp: new Date().toISOString(),
      type: 'task_creation',
      tasks: data.tasks,
    };
    
    setMessages(prev => [...prev, taskMessage]);
    loadActiveTasks();
  };

  const sendMessage = async () => {
    if (!currentMessage.trim() || isLoading) return;
    
    const userMessage = {
      id: `msg_${Date.now()}`,
      role: 'user',
      content: currentMessage,
      timestamp: new Date().toISOString(),
    };
    
    setMessages(prev => [...prev, userMessage]);
    setCurrentMessage('');
    setIsLoading(true);
    setError(null);
    
    try {
      const token = await getToken();
      
      // Check if message contains task delegation intent
      const taskKeywords = ['create tasks', 'delegate', 'break down', 'subtasks', 'plan'];
      const shouldCreateTasks = taskKeywords.some(keyword => 
        currentMessage.toLowerCase().includes(keyword)
      );
      
      const response = await fetch(`${API_URL}/api/v1/chat/sessions/${session.id}/query`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          query: currentMessage,
          enable_tasks: shouldCreateTasks,
          stream: true,
        }),
      });
      
      if (!response.ok) {
        throw new Error('Failed to send message');
      }
      
      // Response will be handled via WebSocket
    } catch (err) {
      setError(err.message);
      setIsLoading(false);
    }
  };

  const toggleMessageExpansion = (messageId) => {
    setExpandedMessages(prev => {
      const newSet = new Set(prev);
      if (newSet.has(messageId)) {
        newSet.delete(messageId);
      } else {
        newSet.add(messageId);
      }
      return newSet;
    });
  };

  const renderMessage = (message) => {
    const isExpanded = expandedMessages.has(message.id);
    const hasTaskInfo = message.tasks && message.tasks.length > 0;
    const hasToolCalls = message.tool_calls && message.tool_calls.length > 0;
    
    return (
      <ListItem key={message.id} alignItems="flex-start" sx={{ mb: 2 }}>
        <ListItemAvatar>
          <Avatar sx={{ bgcolor: message.role === 'user' ? 'primary.main' : 'secondary.main' }}>
            {message.role === 'user' ? <Person /> : message.role === 'system' ? <Assignment /> : <SmartToy />}
          </Avatar>
        </ListItemAvatar>
        
        <ListItemText
          primary={
            <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
              <Typography variant="subtitle2">
                {message.role === 'user' ? 'You' : message.role === 'system' ? 'System' : agent.name}
              </Typography>
              {message.type === 'task_event' && (
                <Chip label="Task Update" size="small" color="info" />
              )}
              {hasTaskInfo && (
                <Chip label={`${message.tasks.length} Tasks`} size="small" color="primary" />
              )}
              {hasToolCalls && (
                <Chip label={`${message.tool_calls.length} Tools`} size="small" color="secondary" />
              )}
            </Box>
          }
          secondary={
            <Box>
              <ReactMarkdown>{message.content}</ReactMarkdown>
              
              {hasTaskInfo && (
                <Box sx={{ mt: 2 }}>
                  <Button
                    size="small"
                    onClick={() => toggleMessageExpansion(message.id)}
                    startIcon={isExpanded ? <ExpandLess /> : <ExpandMore />}
                  >
                    {isExpanded ? 'Hide' : 'Show'} Task Details
                  </Button>
                  
                  <Collapse in={isExpanded}>
                    <Box sx={{ mt: 1, p: 2, bgcolor: 'background.default', borderRadius: 1 }}>
                      {message.tasks.map((task, index) => (
                        <Box key={index} sx={{ mb: 1 }}>
                          <Typography variant="body2">
                            {index + 1}. {task.title}
                          </Typography>
                          {task.type && (
                            <Chip label={task.type} size="small" sx={{ ml: 2 }} />
                          )}
                        </Box>
                      ))}
                    </Box>
                  </Collapse>
                </Box>
              )}
              
              {message.type === 'task_event' && message.data && (
                <Box sx={{ mt: 1, p: 1, bgcolor: 'background.default', borderRadius: 1 }}>
                  <Typography variant="caption" component="pre">
                    {JSON.stringify(message.data, null, 2)}
                  </Typography>
                </Box>
              )}
            </Box>
          }
        />
      </ListItem>
    );
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, streamingMessage]);

  // Handle null agent case
  if (!agent) {
    return (
      <Box sx={{ p: 3, textAlign: 'center' }}>
        <Typography variant="h6" color="text.secondary">
          No agent selected
        </Typography>
      </Box>
    );
  }

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Paper sx={{ p: 2, borderRadius: 0 }}>
        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Avatar sx={{ bgcolor: 'primary.main' }}>
              <SmartToy />
            </Avatar>
            <Box>
              <Typography variant="h6">{agent.name}</Typography>
              <Box sx={{ display: 'flex', gap: 1 }}>
                <Chip label={agent.agent_type} size="small" />
                {activeTasks > 0 && (
                  <Chip
                    label={`${activeTasks} Active Tasks`}
                    size="small"
                    color="primary"
                    icon={<CircularProgress size={12} />}
                  />
                )}
              </Box>
            </Box>
          </Box>
          
          <Button
            variant="outlined"
            startIcon={<Assignment />}
            onClick={() => setShowTaskCreator(true)}
          >
            Create Tasks
          </Button>
        </Box>
      </Paper>
      
      {/* Tabs */}
      <Box sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Tabs value={activeTab} onChange={(e, v) => setActiveTab(v)}>
          <Tab label="Chat" />
          <Tab 
            label={
              <Badge badgeContent={activeTasks} color="primary">
                Tasks
              </Badge>
            }
          />
          <Tab label="Timeline" />
        </Tabs>
      </Box>
      
      {/* Content */}
      <Box sx={{ flex: 1, overflow: 'auto', p: 2 }}>
        {activeTab === 0 && (
          <>
            {error && (
              <Alert severity="error" sx={{ mb: 2 }}>
                {error}
              </Alert>
            )}
            
            <List>
              {messages.map(renderMessage)}
              
              {streamingMessage && (
                <ListItem alignItems="flex-start">
                  <ListItemAvatar>
                    <Avatar sx={{ bgcolor: 'secondary.main' }}>
                      <SmartToy />
                    </Avatar>
                  </ListItemAvatar>
                  <ListItemText
                    primary={agent.name}
                    secondary={
                      <Box>
                        <ReactMarkdown>{streamingMessage}</ReactMarkdown>
                        <LinearProgress sx={{ mt: 1 }} />
                      </Box>
                    }
                  />
                </ListItem>
              )}
              
              {isLoading && !streamingMessage && (
                <Box sx={{ display: 'flex', justifyContent: 'center', p: 2 }}>
                  <CircularProgress />
                </Box>
              )}
            </List>
            
            <div ref={messagesEndRef} />
          </>
        )}
        
        {activeTab === 1 && (
          <TaskView
            agentId={agent.id}
            onTaskComplete={(event) => {
              // Refresh chat to show completion
              loadSessionMessages();
            }}
          />
        )}
        
        {activeTab === 2 && (
          <Box>
            <Typography variant="h6" gutterBottom>
              Execution Timeline
            </Typography>
            {Object.entries(taskExecutionProgress).map(([taskId, progress]) => (
              <Box key={taskId} sx={{ mb: 2 }}>
                <Typography variant="body2" color="text.secondary">
                  {new Date(progress.timestamp).toLocaleTimeString()}
                </Typography>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  {progress.type === 'task_completed' ? (
                    <CheckCircle color="success" />
                  ) : progress.type === 'task_failed' ? (
                    <ErrorIcon color="error" />
                  ) : (
                    <CircularProgress size={16} />
                  )}
                  <Typography variant="body1">
                    {progress.message}
                  </Typography>
                  {progress.depth > 0 && (
                    <Chip label={`Depth: ${progress.depth}`} size="small" />
                  )}
                </Box>
              </Box>
            ))}
          </Box>
        )}
      </Box>
      
      {/* Input area - only show in chat tab */}
      {activeTab === 0 && (
        <Paper sx={{ p: 2, borderRadius: 0 }}>
          <Box sx={{ display: 'flex', gap: 1 }}>
            <TextField
              fullWidth
              placeholder="Type your message... (mention 'create tasks' to delegate work)"
              value={currentMessage}
              onChange={(e) => setCurrentMessage(e.target.value)}
              onKeyPress={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  sendMessage();
                }
              }}
              multiline
              maxRows={4}
              disabled={isLoading}
            />
            <IconButton
              color="primary"
              onClick={sendMessage}
              disabled={!currentMessage.trim() || isLoading}
            >
              <Send />
            </IconButton>
          </Box>
        </Paper>
      )}
      
      {/* Task Creator Dialog */}
      <TaskCreator
        open={showTaskCreator}
        onClose={() => setShowTaskCreator(false)}
        agentId={agent.id}
        onTasksCreated={(data) => {
          loadActiveTasks();
          setActiveTab(1); // Switch to tasks tab
        }}
      />
    </Box>
  );
};

export default EnhancedAgentChat;