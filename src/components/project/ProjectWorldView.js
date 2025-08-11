import React, { useState, useEffect, useCallback } from 'react';
import { useParams } from 'react-router-dom';
import { 
  Play, 
  Pause, 
  Stop, 
  RefreshCw, 
  Users, 
  FileText, 
  Activity,
  Settings,
  Zap,
  Clock,
  AlertCircle
} from 'lucide-react';
import './ProjectWorldView.css';

const ProjectWorldView = () => {
  const { projectId } = useParams();
  const [worldState, setWorldState] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isInitialized, setIsInitialized] = useState(false);
  const [refreshInterval, setRefreshInterval] = useState(null);

  // Fetch world state
  const fetchWorldState = useCallback(async () => {
    try {
      const response = await fetch(`/api/projects/${projectId}/world/state`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });

      if (!response.ok) {
        throw new Error(`Failed to fetch world state: ${response.statusText}`);
      }

      const data = await response.json();
      setWorldState(data);
      setIsInitialized(data.world_status !== 'not_initialized');
      setError(null);
    } catch (err) {
      console.error('Error fetching world state:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [projectId]);

  // Initialize world
  const initializeWorld = async (autoStart = false) => {
    setLoading(true);
    try {
      const response = await fetch(`/api/projects/${projectId}/world/initialize`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({ auto_start: autoStart })
      });

      if (!response.ok) {
        throw new Error('Failed to initialize world');
      }

      await fetchWorldState();
    } catch (err) {
      console.error('Error initializing world:', err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Control world simulation
  const controlWorld = async (action) => {
    setLoading(true);
    try {
      const response = await fetch(`/api/projects/${projectId}/world/${action}`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });

      if (!response.ok) {
        throw new Error(`Failed to ${action} world`);
      }

      await fetchWorldState();
    } catch (err) {
      console.error(`Error ${action} world:`, err);
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  // Setup auto-refresh when world is running
  useEffect(() => {
    if (worldState?.world_status === 'running') {
      const interval = setInterval(fetchWorldState, 2000); // Refresh every 2 seconds
      setRefreshInterval(interval);
      return () => clearInterval(interval);
    } else {
      if (refreshInterval) {
        clearInterval(refreshInterval);
        setRefreshInterval(null);
      }
    }
  }, [worldState?.world_status, fetchWorldState]);

  // Initial fetch
  useEffect(() => {
    fetchWorldState();
  }, [fetchWorldState]);

  // Get status color
  const getStatusColor = (status) => {
    switch (status) {
      case 'running': return 'var(--color-success)';
      case 'paused': return 'var(--color-warning)';
      case 'stopped': return 'var(--color-error)';
      case 'error': return 'var(--color-error)';
      default: return 'var(--text-secondary)';
    }
  };

  // Format uptime
  const formatUptime = (seconds) => {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = Math.floor(seconds % 60);
    return `${hours}h ${minutes}m ${secs}s`;
  };

  if (loading && !worldState) {
    return (
      <div className="project-world-view">
        <div className="loading-container">
          <RefreshCw className="spinning" size={32} />
          <p>Loading world state...</p>
        </div>
      </div>
    );
  }

  if (!isInitialized) {
    return (
      <div className="project-world-view">
        <div className="world-not-initialized">
          <AlertCircle size={48} />
          <h2>Project World Not Initialized</h2>
          <p>The ECS world for this project has not been initialized yet.</p>
          <div className="init-actions">
            <button 
              className="btn btn-primary"
              onClick={() => initializeWorld(false)}
              disabled={loading}
            >
              Initialize World
            </button>
            <button 
              className="btn btn-success"
              onClick={() => initializeWorld(true)}
              disabled={loading}
            >
              <Play size={16} />
              Initialize & Start
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="project-world-view">
      {/* Header with controls */}
      <div className="world-header">
        <div className="world-info">
          <h2>{worldState?.project_name || 'Project World'}</h2>
          <div className="world-status" style={{ color: getStatusColor(worldState?.world_status) }}>
            <Activity size={16} />
            <span>{worldState?.world_status || 'Unknown'}</span>
          </div>
        </div>

        <div className="world-controls">
          {worldState?.world_status === 'stopped' && (
            <button 
              className="btn btn-success"
              onClick={() => controlWorld('start')}
              disabled={loading}
            >
              <Play size={16} />
              Start
            </button>
          )}
          
          {worldState?.world_status === 'running' && (
            <button 
              className="btn btn-warning"
              onClick={() => controlWorld('pause')}
              disabled={loading}
            >
              <Pause size={16} />
              Pause
            </button>
          )}
          
          {worldState?.world_status === 'paused' && (
            <button 
              className="btn btn-success"
              onClick={() => controlWorld('resume')}
              disabled={loading}
            >
              <Play size={16} />
              Resume
            </button>
          )}
          
          {(worldState?.world_status === 'running' || worldState?.world_status === 'paused') && (
            <button 
              className="btn btn-danger"
              onClick={() => controlWorld('stop')}
              disabled={loading}
            >
              <Stop size={16} />
              Stop
            </button>
          )}

          <button 
            className="btn btn-secondary"
            onClick={fetchWorldState}
            disabled={loading}
          >
            <RefreshCw size={16} className={loading ? 'spinning' : ''} />
            Refresh
          </button>
        </div>
      </div>

      {/* Metrics Grid */}
      <div className="metrics-grid">
        {/* Simulation Metrics */}
        <div className="metric-card">
          <div className="metric-header">
            <Zap size={20} />
            <h3>Simulation</h3>
          </div>
          <div className="metric-content">
            <div className="metric-item">
              <span className="metric-label">Simulation Time</span>
              <span className="metric-value">
                {formatUptime(worldState?.simulation_time || 0)}
              </span>
            </div>
            <div className="metric-item">
              <span className="metric-label">Frame Count</span>
              <span className="metric-value">
                {worldState?.frame_count?.toLocaleString() || 0}
              </span>
            </div>
            <div className="metric-item">
              <span className="metric-label">Target FPS</span>
              <span className="metric-value">
                {worldState?.config?.target_fps || 30}
              </span>
            </div>
          </div>
        </div>

        {/* Agent Metrics */}
        <div className="metric-card">
          <div className="metric-header">
            <Users size={20} />
            <h3>Agents</h3>
          </div>
          <div className="metric-content">
            <div className="metric-item">
              <span className="metric-label">Total Agents</span>
              <span className="metric-value">{worldState?.agent_count || 0}</span>
            </div>
            <div className="metric-item">
              <span className="metric-label">Active</span>
              <span className="metric-value">
                {worldState?.agents?.filter(a => a.active).length || 0}
              </span>
            </div>
            <div className="metric-item">
              <span className="metric-label">Types</span>
              <span className="metric-value">
                {[...new Set(worldState?.agents?.map(a => a.type) || [])].length}
              </span>
            </div>
          </div>
        </div>

        {/* Task Metrics */}
        <div className="metric-card">
          <div className="metric-header">
            <FileText size={20} />
            <h3>Tasks</h3>
          </div>
          <div className="metric-content">
            <div className="metric-item">
              <span className="metric-label">Active</span>
              <span className="metric-value">
                {worldState?.task_stats?.active || 0}
              </span>
            </div>
            <div className="metric-item">
              <span className="metric-label">Completed</span>
              <span className="metric-value">
                {worldState?.task_stats?.completed || 0}
              </span>
            </div>
            <div className="metric-item">
              <span className="metric-label">Total</span>
              <span className="metric-value">
                {worldState?.task_stats?.total || 0}
              </span>
            </div>
          </div>
        </div>

        {/* Performance Metrics */}
        <div className="metric-card">
          <div className="metric-header">
            <Activity size={20} />
            <h3>Performance</h3>
          </div>
          <div className="metric-content">
            <div className="metric-item">
              <span className="metric-label">Requests</span>
              <span className="metric-value">
                {worldState?.metrics?.total_requests || 0}
              </span>
            </div>
            <div className="metric-item">
              <span className="metric-label">Success Rate</span>
              <span className="metric-value">
                {(worldState?.metrics?.success_rate || 0).toFixed(1)}%
              </span>
            </div>
            <div className="metric-item">
              <span className="metric-label">Avg Response</span>
              <span className="metric-value">
                {(worldState?.metrics?.average_response_time_ms || 0).toFixed(0)}ms
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Agents List */}
      {worldState?.agents && worldState.agents.length > 0 && (
        <div className="world-section">
          <h3>
            <Users size={20} />
            Active Agents
          </h3>
          <div className="agents-list">
            {worldState.agents.map(agent => (
              <div key={agent.id} className="agent-item">
                <div className="agent-info">
                  <span className="agent-name">{agent.name}</span>
                  <span className="agent-type">{agent.type}</span>
                </div>
                <div className={`agent-status ${agent.active ? 'active' : 'inactive'}`}>
                  {agent.active ? 'Active' : 'Inactive'}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tasks List */}
      {worldState?.tasks && worldState.tasks.length > 0 && (
        <div className="world-section">
          <h3>
            <FileText size={20} />
            Active Tasks
          </h3>
          <div className="tasks-list">
            {worldState.tasks.map(task => (
              <div key={task.id} className="task-item">
                <div className="task-info">
                  <span className="task-name">{task.name}</span>
                  <span className="task-priority">Priority: {task.priority}</span>
                </div>
                <div className={`task-status status-${task.status}`}>
                  {task.status}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Configuration */}
      <div className="world-section">
        <h3>
          <Settings size={20} />
          Configuration
        </h3>
        <div className="config-grid">
          <div className="config-item">
            <span className="config-label">Environment</span>
            <span className="config-value">
              {worldState?.config?.deployment_environment || 'development'}
            </span>
          </div>
          <div className="config-item">
            <span className="config-label">Uptime</span>
            <span className="config-value">
              {formatUptime(worldState?.metrics?.uptime_seconds || 0)}
            </span>
          </div>
          {worldState?.config?.features && Object.keys(worldState.config.features).length > 0 && (
            <div className="config-item full-width">
              <span className="config-label">Features</span>
              <div className="features-list">
                {Object.entries(worldState.config.features).map(([key, value]) => (
                  <span key={key} className={`feature-badge ${value ? 'enabled' : 'disabled'}`}>
                    {key}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {error && (
        <div className="error-message">
          <AlertCircle size={16} />
          {error}
        </div>
      )}
    </div>
  );
};

export default ProjectWorldView;