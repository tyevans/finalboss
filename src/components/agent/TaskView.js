import React, { useState, useEffect, useCallback } from 'react';
import { Card, CardContent, Typography, Box, Chip, LinearProgress, IconButton, Collapse, List, ListItem, ListItemText, ListItemIcon, Divider, Alert, Button, CircularProgress } from '@mui/material';
import { ExpandMore, ExpandLess, CheckCircle, Error, HourglassEmpty, PlayArrow, Cancel, Refresh, Assignment, SubdirectoryArrowRight } from '@mui/icons-material';
import { format } from 'date-fns';
import { useAuth } from '../../AuthContext';
import { API_URL } from '../../config';

const TaskView = ({ agentId, onTaskComplete }) => {
  const [tasks, setTasks] = useState([]);
  const [expandedTasks, setExpandedTasks] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [eventSource, setEventSource] = useState(null);
  const [taskStatus, setTaskStatus] = useState(null);
  const { getToken } = useAuth();

  const fetchTasks = useCallback(async () => {
    try {
      const token = await getToken();
      const response = await fetch(`${API_URL}/api/v1/tasks/agents/${agentId}/tasks`, {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      });

      if (!response.ok) throw new Error('Failed to fetch tasks');
      
      const data = await response.json();
      setTasks(data);
      setError(null);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [agentId, getToken]);

  const fetchTaskStatus = useCallback(async () => {
    try {
      const token = await getToken();
      const response = await fetch(`${API_URL}/api/v1/tasks/agents/${agentId}/status`, {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      });

      if (!response.ok) return;
      
      const data = await response.json();
      setTaskStatus(data);
    } catch (err) {
      console.error('Failed to fetch task status:', err);
    }
  }, [agentId, getToken]);

  useEffect(() => {
    fetchTasks();
    fetchTaskStatus();

    // Set up SSE for real-time events
    const setupEventSource = async () => {
      const token = await getToken();
      const source = new EventSource(
        `${API_URL}/api/v1/tasks/agents/${agentId}/events/stream`,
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

      source.onerror = (err) => {
        console.error('SSE error:', err);
        source.close();
      };

      setEventSource(source);
    };

    setupEventSource();

    return () => {
      if (eventSource) {
        eventSource.close();
      }
    };
  }, [agentId, fetchTasks, fetchTaskStatus, getToken]);

  const handleTaskEvent = (event) => {
    console.log('Task event:', event);
    
    // Update task list on relevant events
    if (event.type === 'task_completed' || event.type === 'task_failed') {
      fetchTasks();
      fetchTaskStatus();
      
      if (onTaskComplete) {
        onTaskComplete(event);
      }
    }
  };

  const toggleTaskExpansion = (taskId) => {
    setExpandedTasks(prev => ({
      ...prev,
      [taskId]: !prev[taskId]
    }));
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'completed':
        return <CheckCircle color="success" />;
      case 'failed':
        return <Error color="error" />;
      case 'in_progress':
      case 'delegated':
        return <CircularProgress size={20} />;
      case 'pending':
        return <HourglassEmpty color="action" />;
      case 'cancelled':
        return <Cancel color="disabled" />;
      default:
        return <Assignment color="action" />;
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'completed':
        return 'success';
      case 'failed':
        return 'error';
      case 'in_progress':
      case 'delegated':
        return 'primary';
      case 'pending':
        return 'warning';
      case 'cancelled':
        return 'default';
      default:
        return 'default';
    }
  };

  const renderTaskTree = (task, depth = 0) => {
    const isExpanded = expandedTasks[task.id];
    const hasSubtasks = task.subtasks && task.subtasks.length > 0;

    return (
      <Box key={task.id} sx={{ ml: depth * 2 }}>
        <ListItem
          sx={{
            bgcolor: depth === 0 ? 'background.paper' : 'background.default',
            borderRadius: 1,
            mb: 1,
            '&:hover': {
              bgcolor: 'action.hover',
            },
          }}
        >
          <ListItemIcon>
            {getStatusIcon(task.status)}
          </ListItemIcon>
          
          <ListItemText
            primary={
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Typography variant="subtitle1">{task.title}</Typography>
                <Chip
                  label={task.status}
                  size="small"
                  color={getStatusColor(task.status)}
                  variant="outlined"
                />
                {task.priority !== 'medium' && (
                  <Chip
                    label={task.priority}
                    size="small"
                    color={task.priority === 'critical' ? 'error' : task.priority === 'high' ? 'warning' : 'default'}
                  />
                )}
              </Box>
            }
            secondary={
              <Box>
                {task.description && (
                  <Typography variant="body2" color="text.secondary">
                    {task.description}
                  </Typography>
                )}
                <Box sx={{ display: 'flex', gap: 2, mt: 1 }}>
                  {task.task_type && (
                    <Typography variant="caption" color="text.secondary">
                      Type: {task.task_type}
                    </Typography>
                  )}
                  {task.depth_level > 0 && (
                    <Typography variant="caption" color="text.secondary">
                      Depth: {task.depth_level}
                    </Typography>
                  )}
                  {task.started_at && (
                    <Typography variant="caption" color="text.secondary">
                      Started: {format(new Date(task.started_at), 'HH:mm:ss')}
                    </Typography>
                  )}
                  {task.completed_at && (
                    <Typography variant="caption" color="text.secondary">
                      Completed: {format(new Date(task.completed_at), 'HH:mm:ss')}
                    </Typography>
                  )}
                </Box>
              </Box>
            }
          />
          
          {hasSubtasks && (
            <IconButton onClick={() => toggleTaskExpansion(task.id)}>
              {isExpanded ? <ExpandLess /> : <ExpandMore />}
            </IconButton>
          )}
        </ListItem>

        {hasSubtasks && (
          <Collapse in={isExpanded}>
            <Box sx={{ ml: 2, pl: 2, borderLeft: '2px solid', borderColor: 'divider' }}>
              {task.subtasks.map(subtask => renderTaskTree(subtask, depth + 1))}
            </Box>
          </Collapse>
        )}

        {task.output_result && isExpanded && (
          <Box sx={{ ml: depth * 2 + 4, mb: 2 }}>
            <Card variant="outlined">
              <CardContent>
                <Typography variant="caption" color="text.secondary">
                  Output:
                </Typography>
                <Typography variant="body2" component="pre" sx={{ whiteSpace: 'pre-wrap' }}>
                  {JSON.stringify(task.output_result, null, 2)}
                </Typography>
              </CardContent>
            </Card>
          </Box>
        )}

        {task.error_message && (
          <Alert severity="error" sx={{ ml: depth * 2 + 4, mb: 2 }}>
            {task.error_message}
          </Alert>
        )}
      </Box>
    );
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  if (error) {
    return (
      <Alert severity="error" action={
        <Button onClick={fetchTasks}>Retry</Button>
      }>
        {error}
      </Alert>
    );
  }

  return (
    <Box>
      {taskStatus && (
        <Card sx={{ mb: 2 }}>
          <CardContent>
            <Typography variant="h6" gutterBottom>
              Task Execution Status
            </Typography>
            
            <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
              <Chip
                label={`State: ${taskStatus.current_state}`}
                color="primary"
                variant="outlined"
              />
              <Chip
                label={`Pending: ${taskStatus.pending_tasks}`}
                color="warning"
              />
              <Chip
                label={`Completed: ${taskStatus.completed_tasks}`}
                color="success"
              />
              {taskStatus.failed_tasks > 0 && (
                <Chip
                  label={`Failed: ${taskStatus.failed_tasks}`}
                  color="error"
                />
              )}
            </Box>

            {taskStatus.active_task && (
              <Box>
                <Typography variant="subtitle2" color="text.secondary">
                  Active Task:
                </Typography>
                <Typography variant="body2">
                  {taskStatus.active_task.title} ({taskStatus.active_task.type})
                </Typography>
              </Box>
            )}

            {taskStatus.subtasks && (
              <Box sx={{ mt: 2 }}>
                <Typography variant="subtitle2" color="text.secondary">
                  Subtasks:
                </Typography>
                <LinearProgress
                  variant="determinate"
                  value={(taskStatus.subtasks.completed / taskStatus.subtasks.total) * 100}
                  sx={{ mt: 1 }}
                />
                <Typography variant="caption" color="text.secondary">
                  {taskStatus.subtasks.completed} of {taskStatus.subtasks.total} completed
                </Typography>
              </Box>
            )}
          </CardContent>
        </Card>
      )}

      <Card>
        <CardContent>
          <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', mb: 2 }}>
            <Typography variant="h6">
              Tasks ({tasks.length})
            </Typography>
            <IconButton onClick={fetchTasks}>
              <Refresh />
            </IconButton>
          </Box>

          <Divider sx={{ mb: 2 }} />

          {tasks.length === 0 ? (
            <Typography color="text.secondary" textAlign="center" py={4}>
              No tasks available
            </Typography>
          ) : (
            <List>
              {tasks.filter(task => !task.parent_task_id).map(task => renderTaskTree(task))}
            </List>
          )}
        </CardContent>
      </Card>
    </Box>
  );
};

export default TaskView;