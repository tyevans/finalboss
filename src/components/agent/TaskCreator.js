import React, { useState } from 'react';
import {
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
  TextField,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Box,
  IconButton,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
  Chip,
  Typography,
  Alert,
  FormControlLabel,
  Switch,
} from '@mui/material';
import { Add, Delete, DragIndicator } from '@mui/icons-material';
import { DragDropContext, Droppable, Draggable } from 'react-beautiful-dnd';
import { useAuth } from '../../AuthContext';
import { API_URL } from '../../config';

const TaskCreator = ({ open, onClose, agentId, onTasksCreated }) => {
  const [tasks, setTasks] = useState([]);
  const [currentTask, setCurrentTask] = useState({
    title: '',
    description: '',
    task_type: 'other',
    priority: 'medium',
    context: {},
  });
  const [executionStrategy, setExecutionStrategy] = useState('sequential');
  const [autoDelegate, setAutoDelegate] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const { getToken } = useAuth();

  const taskTypes = [
    'search',
    'retrieve',
    'summarize',
    'analyze',
    'compute',
    'transform',
    'validate',
    'other',
  ];

  const priorities = ['low', 'medium', 'high', 'critical'];
  const strategies = ['sequential', 'parallel', 'dependency_based'];

  const addTask = () => {
    if (!currentTask.title.trim()) {
      setError('Task title is required');
      return;
    }

    setTasks([...tasks, { ...currentTask, id: Date.now() }]);
    setCurrentTask({
      title: '',
      description: '',
      task_type: 'other',
      priority: 'medium',
      context: {},
    });
    setError(null);
  };

  const removeTask = (taskId) => {
    setTasks(tasks.filter(t => t.id !== taskId));
  };

  const onDragEnd = (result) => {
    if (!result.destination) return;

    const items = Array.from(tasks);
    const [reorderedItem] = items.splice(result.source.index, 1);
    items.splice(result.destination.index, 0, reorderedItem);

    setTasks(items);
  };

  const handleSubmit = async () => {
    if (tasks.length === 0) {
      setError('Please add at least one task');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const token = await getToken();
      
      // Format tasks for API
      const formattedTasks = tasks.map(({ id, ...task }) => ({
        ...task,
        context: task.context || {},
      }));

      let endpoint;
      let body;

      if (autoDelegate) {
        // Use delegation endpoint
        endpoint = `${API_URL}/api/v1/tasks/delegate`;
        body = {
          agent_id: agentId,
          tasks: formattedTasks,
          execution_strategy: executionStrategy,
        };
      } else {
        // Use batch creation endpoint
        endpoint = `${API_URL}/api/v1/tasks/agents/${agentId}/tasks/batch`;
        body = {
          tasks: formattedTasks,
          execution_strategy: executionStrategy,
        };
      }

      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(body),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to create tasks');
      }

      const data = await response.json();
      
      if (onTasksCreated) {
        onTasksCreated(data);
      }

      // Reset form
      setTasks([]);
      setCurrentTask({
        title: '',
        description: '',
        task_type: 'other',
        priority: 'medium',
        context: {},
      });
      
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog open={open} onClose={onClose} maxWidth="md" fullWidth>
      <DialogTitle>Create Tasks for Agent</DialogTitle>
      
      <DialogContent>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        <Box sx={{ mb: 3 }}>
          <Typography variant="subtitle1" gutterBottom>
            Add New Task
          </Typography>
          
          <Box sx={{ display: 'flex', gap: 2, mb: 2 }}>
            <TextField
              label="Task Title"
              value={currentTask.title}
              onChange={(e) => setCurrentTask({ ...currentTask, title: e.target.value })}
              fullWidth
              required
            />
            
            <FormControl sx={{ minWidth: 120 }}>
              <InputLabel>Type</InputLabel>
              <Select
                value={currentTask.task_type}
                onChange={(e) => setCurrentTask({ ...currentTask, task_type: e.target.value })}
                label="Type"
              >
                {taskTypes.map(type => (
                  <MenuItem key={type} value={type}>
                    {type}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
            
            <FormControl sx={{ minWidth: 120 }}>
              <InputLabel>Priority</InputLabel>
              <Select
                value={currentTask.priority}
                onChange={(e) => setCurrentTask({ ...currentTask, priority: e.target.value })}
                label="Priority"
              >
                {priorities.map(priority => (
                  <MenuItem key={priority} value={priority}>
                    {priority}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Box>
          
          <TextField
            label="Description (optional)"
            value={currentTask.description}
            onChange={(e) => setCurrentTask({ ...currentTask, description: e.target.value })}
            fullWidth
            multiline
            rows={2}
            sx={{ mb: 2 }}
          />
          
          <Button
            variant="contained"
            startIcon={<Add />}
            onClick={addTask}
            disabled={!currentTask.title.trim()}
          >
            Add Task
          </Button>
        </Box>

        <Box sx={{ mb: 2 }}>
          <Typography variant="subtitle1" gutterBottom>
            Task List ({tasks.length})
          </Typography>
          
          {tasks.length === 0 ? (
            <Typography color="text.secondary" textAlign="center" py={2}>
              No tasks added yet
            </Typography>
          ) : (
            <DragDropContext onDragEnd={onDragEnd}>
              <Droppable droppableId="tasks">
                {(provided) => (
                  <List {...provided.droppableProps} ref={provided.innerRef}>
                    {tasks.map((task, index) => (
                      <Draggable key={task.id} draggableId={String(task.id)} index={index}>
                        {(provided, snapshot) => (
                          <ListItem
                            ref={provided.innerRef}
                            {...provided.draggableProps}
                            sx={{
                              bgcolor: snapshot.isDragging ? 'action.selected' : 'background.paper',
                              mb: 1,
                              borderRadius: 1,
                              border: 1,
                              borderColor: 'divider',
                            }}
                          >
                            <Box {...provided.dragHandleProps} sx={{ mr: 2 }}>
                              <DragIndicator color="action" />
                            </Box>
                            
                            <ListItemText
                              primary={
                                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                                  <Typography variant="subtitle2">
                                    {index + 1}. {task.title}
                                  </Typography>
                                  <Chip label={task.task_type} size="small" />
                                  {task.priority !== 'medium' && (
                                    <Chip
                                      label={task.priority}
                                      size="small"
                                      color={task.priority === 'critical' ? 'error' : task.priority === 'high' ? 'warning' : 'default'}
                                    />
                                  )}
                                </Box>
                              }
                              secondary={task.description}
                            />
                            
                            <ListItemSecondaryAction>
                              <IconButton edge="end" onClick={() => removeTask(task.id)}>
                                <Delete />
                              </IconButton>
                            </ListItemSecondaryAction>
                          </ListItem>
                        )}
                      </Draggable>
                    ))}
                    {provided.placeholder}
                  </List>
                )}
              </Droppable>
            </DragDropContext>
          )}
        </Box>

        <Box sx={{ display: 'flex', gap: 2, alignItems: 'center' }}>
          <FormControl sx={{ minWidth: 200 }}>
            <InputLabel>Execution Strategy</InputLabel>
            <Select
              value={executionStrategy}
              onChange={(e) => setExecutionStrategy(e.target.value)}
              label="Execution Strategy"
            >
              {strategies.map(strategy => (
                <MenuItem key={strategy} value={strategy}>
                  {strategy.replace('_', ' ')}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
          
          <FormControlLabel
            control={
              <Switch
                checked={autoDelegate}
                onChange={(e) => setAutoDelegate(e.target.checked)}
              />
            }
            label="Auto-delegate to sub-agents"
          />
        </Box>

        {autoDelegate && (
          <Alert severity="info" sx={{ mt: 2 }}>
            Tasks will be automatically delegated to sub-agents for parallel execution.
            The agent will break down complex tasks and coordinate the results.
          </Alert>
        )}
      </DialogContent>

      <DialogActions>
        <Button onClick={onClose}>Cancel</Button>
        <Button
          variant="contained"
          onClick={handleSubmit}
          disabled={loading || tasks.length === 0}
        >
          {loading ? 'Creating...' : `Create ${tasks.length} Task${tasks.length !== 1 ? 's' : ''}`}
        </Button>
      </DialogActions>
    </Dialog>
  );
};

export default TaskCreator;