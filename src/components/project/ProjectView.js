import React, { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import apiClient from '../../api';
import { 
  ArrowLeft, Settings, Users, Package, Wrench, Activity, 
  Calendar, Globe, Server, Database, GitBranch, Play, 
  Pause, RotateCcw, Trash2, Edit3, Plus, RefreshCw,
  Cpu, Zap, CheckCircle, XCircle, Clock, AlertCircle,
  Folder, File, FileText, FileCode, Image, Archive
} from 'lucide-react';
import AddAgentModal from './AddAgentModal';
import AddResourceModal from './AddResourceModal';
import './ProjectView.css';

const ProjectView = ({ currentOrganization }) => {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [health, setHealth] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [worldState, setWorldState] = useState(null);
  const [worldMetrics, setWorldMetrics] = useState(null);
  const [agents, setAgents] = useState([]);
  const [resources, setResources] = useState([]);
  const [filesystemResources, setFilesystemResources] = useState([]);
  const [wsConnection, setWsConnection] = useState(null);
  const [isWorldInitialized, setIsWorldInitialized] = useState(false);
  const [worldControlLoading, setWorldControlLoading] = useState(false);
  const [showAddAgentModal, setShowAddAgentModal] = useState(false);
  const [showAddResourceModal, setShowAddResourceModal] = useState(false);
  const wsRef = useRef(null);

  useEffect(() => {
    if (currentOrganization && projectId) {
      loadProject();
      loadWorldState();
      loadAgents();
      loadResources();
      loadFilesystemResources();
      connectToWorld();
    }

    return () => {
      // Cleanup WebSocket on unmount
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [currentOrganization, projectId]);

  const loadProject = async () => {
    try {
      setLoading(true);
      setError(null);

      // Load project details
      const projectData = await apiClient.projects.getProject(projectId);
      setProject(projectData);

      // Load project health
      try {
        const healthData = await apiClient.projects.getProjectHealth(projectId);
        setHealth(healthData);
      } catch (err) {
        console.warn('Failed to load project health:', err);
        setHealth({ status: 'unknown', message: 'Health data unavailable' });
      }

      // Load real metrics from API
      try {
        const metricsData = await apiClient.projects.getProjectWorldMetrics(projectId);
        setWorldMetrics(metricsData);
        setMetrics({
          totalAgents: metricsData.agent_metrics?.total_agents || 0,
          activeAgents: metricsData.agent_metrics?.active_agents || 0,
          totalResources: 0,
          totalQueries: 0,
          totalTools: 0,
          lastActivity: null
        });
      } catch (err) {
        console.warn('Failed to load metrics:', err);
      }

    } catch (err) {
      setError(err.message || 'Failed to load project');
    } finally {
      setLoading(false);
    }
  };

  const loadWorldState = async () => {
    try {
      const state = await apiClient.projects.getProjectWorldState(projectId);
      setWorldState(state);
      setIsWorldInitialized(state.world_status !== 'not_initialized');
    } catch (err) {
      console.warn('Failed to load world state:', err);
    }
  };

  const loadAgents = async () => {
    try {
      const agentsData = await apiClient.projects.getProjectAgents(projectId, {
        include_agent_details: true
      });
      setAgents(agentsData);
    } catch (err) {
      console.warn('Failed to load agents:', err);
    }
  };

  const loadResources = async () => {
    try {
      const resourcesData = await apiClient.projects.getProjectResources(projectId);
      setResources(resourcesData);
    } catch (err) {
      console.warn('Failed to load resources:', err);
    }
  };

  const loadFilesystemResources = async () => {
    try {
      const filesystemData = await apiClient.projects.getProjectFilesystemResources(projectId);
      setFilesystemResources(filesystemData);
      // Update the total resources count to include filesystem resources
      setMetrics(prev => ({
        ...prev,
        totalResources: filesystemData.length
      }));
    } catch (err) {
      console.warn('Failed to load filesystem resources:', err);
    }
  };

  const connectToWorld = () => {
    const ws = apiClient.projects.connectToProjectWorld(projectId, {
      onOpen: () => {
        console.log('Connected to project world');
        ws.requestState();
      },
      onWorldState: (state) => {
        setWorldState(state);
        setIsWorldInitialized(state.world_status !== 'not_initialized');
      },
      onWorldUpdate: (state) => {
        setWorldState(state);
        // Update metrics from world updates
        if (state.metrics) {
          setWorldMetrics(state.metrics);
        }
      },
      onWorldEvent: (eventType, data) => {
        console.log('World event:', eventType, data);
        // Handle specific events if needed
      },
      onMetrics: (metrics) => {
        setWorldMetrics(metrics);
      },
      onError: (error) => {
        console.error('WebSocket error:', error);
      },
      onClose: () => {
        console.log('Disconnected from project world');
      }
    });

    wsRef.current = ws;
    setWsConnection(ws);
  };

  const handleWorldControl = async (command) => {
    setWorldControlLoading(true);
    try {
      if (command === 'initialize') {
        await apiClient.projects.initializeProjectWorld(projectId, true);
        setIsWorldInitialized(true);
      } else if (wsRef.current) {
        wsRef.current.sendControl(command);
      }
    } catch (err) {
      setError(err.message || `Failed to ${command} world`);
    } finally {
      setWorldControlLoading(false);
    }
  };

  const handleStatusChange = async (newStatus) => {
    try {
      const updatedProject = await apiClient.projects.updateProject(projectId, { status: newStatus });
      setProject(updatedProject);
    } catch (err) {
      setError(err.message || 'Failed to update project status');
    }
  };

  const handleAddAgent = () => {
    setShowAddAgentModal(true);
  };

  const handleAddResource = () => {
    setShowAddResourceModal(true);
  };

  const handleAgentAdded = async (agent) => {
    // Reload agents list
    await loadAgents();
    // Reload world state to get updated agent count
    await loadWorldState();
  };

  const handleResourceAdded = async (resource) => {
    // Reload resources list
    await loadResources();
  };

  const getProjectTypeIcon = (type) => {
    switch (type) {
      case '2d_world': return Globe;
      case 'chat_bot': return Users;
      case 'event_processor': return Activity;
      case 'web_app': return Globe;
      case 'api_service': return Server;
      case 'data_pipeline': return Database;
      case 'game': return Play;
      case 'workflow': return GitBranch;
      default: return Package;
    }
  };

  const getStatusClass = (status) => {
    switch (status) {
      case 'active': return 'status-active';
      case 'paused': return 'status-paused';
      case 'stopped': return 'status-stopped';
      case 'error': return 'status-error';
      case 'initializing': return 'status-initializing';
      case 'draft': return 'status-draft';
      default: return 'status-default';
    }
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'Never';
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const getFileIcon = (extension) => {
    if (!extension) return File;
    
    const iconMap = {
      '.py': FileCode,
      '.js': FileCode,
      '.jsx': FileCode,
      '.ts': FileCode,
      '.tsx': FileCode,
      '.css': FileCode,
      '.html': FileCode,
      '.json': FileText,
      '.md': FileText,
      '.txt': FileText,
      '.yaml': FileText,
      '.yml': FileText,
      '.png': Image,
      '.jpg': Image,
      '.jpeg': Image,
      '.gif': Image,
      '.svg': Image,
      '.zip': Archive,
      '.tar': Archive,
      '.gz': Archive
    };
    
    return iconMap[extension.toLowerCase()] || File;
  };

  const formatFileSize = (bytes) => {
    if (!bytes || bytes === 0) return '0 B';
    
    const units = ['B', 'KB', 'MB', 'GB'];
    const k = 1024;
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    
    return `${(bytes / Math.pow(k, i)).toFixed(1)} ${units[i]}`;
  };

  if (loading) {
    return (
      <div className="project-view">
        <div className="project-view-container">
          <div className="loading-section">
            <div className="loading-spinner"></div>
            <p className="loading-text">Loading project...</p>
          </div>
        </div>
      </div>
    );
  }

  if (error || !project) {
    return (
      <div className="project-view">
        <div className="project-view-container">
          <div className="error-container card">
            <div className="error-state-icon">⚠️</div>
            <h3 className="error-title">Failed to Load Project</h3>
            <p className="error-message">{error || 'Project not found'}</p>
            <div className="error-actions">
              <button onClick={() => navigate(-1)} className="btn btn-secondary">
                <ArrowLeft className="btn-icon" />
                Go Back
              </button>
              <button onClick={loadProject} className="btn btn-primary">
                Try Again
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  const TypeIcon = getProjectTypeIcon(project.project_type);

  return (
    <div className="project-view">
      <div className="project-view-container">
        {/* Navigation Header */}
        <div className="project-nav-header">
          <button onClick={() => navigate(-1)} className="btn btn-secondary back-btn">
            <ArrowLeft className="btn-icon" />
            Back to Projects
          </button>
          <div className="project-nav-actions">
            <button
              onClick={() => navigate(`/projects/${projectId}/settings`)}
              className="btn btn-secondary"
            >
              <Settings className="btn-icon" />
              Settings
            </button>
          </div>
        </div>

        {/* Project Hero Card */}
        <div className="project-hero-card">
          <div className="project-hero-header">
            <div className="project-hero-info">
              <div className="project-icon-wrapper">
                <TypeIcon className="project-type-icon" />
              </div>
              <div className="project-basic-info">
                <h1 className="project-title">{project.name}</h1>
                <div className="project-meta">
                  <span className="project-type">{project.project_type.replace('_', ' ')}</span>
                  <span className="separator">•</span>
                  <span 
                    className={`project-status ${getStatusClass(project.status)}`}
                  >
                    {project.status}
                  </span>
                  <span className="separator">•</span>
                  <span className="project-created">
                    Created {formatDate(project.created_at)}
                  </span>
                </div>
              </div>
            </div>
            <div className="project-hero-actions">
              {project.status === 'active' ? (
                <button
                  onClick={() => handleStatusChange('paused')}
                  className="btn btn-warning"
                >
                  <Pause className="btn-icon" />
                  Pause
                </button>
              ) : project.status === 'paused' ? (
                <button
                  onClick={() => handleStatusChange('active')}
                  className="btn btn-primary"
                >
                  <Play className="btn-icon" />
                  Resume
                </button>
              ) : (
                <button
                  onClick={() => handleStatusChange('active')}
                  className="btn btn-primary"
                >
                  <Play className="btn-icon" />
                  Start
                </button>
              )}
            </div>
          </div>

          {project.description && (
            <div className="project-description">
              <p>{project.description}</p>
            </div>
          )}

          <div className="project-hero-stats">
            <div className="stat-card">
              <div className="stat-icon">
                <Users className="icon" />
              </div>
              <div className="stat-content">
                <div className="stat-value">{metrics?.totalAgents || 0}</div>
                <div className="stat-label">Agents</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon">
                <Package className="icon" />
              </div>
              <div className="stat-content">
                <div className="stat-value">{metrics?.totalResources || 0}</div>
                <div className="stat-label">Resources</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon">
                <Wrench className="icon" />
              </div>
              <div className="stat-content">
                <div className="stat-value">{metrics?.totalTools || 0}</div>
                <div className="stat-label">Tools</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-icon">
                <Activity className="icon" />
              </div>
              <div className="stat-content">
                <div className="stat-value">{metrics?.totalQueries || 0}</div>
                <div className="stat-label">Queries</div>
              </div>
            </div>
          </div>

          {health && (
            <div className="project-health-section">
              <div className="health-header">
                <h3 className="health-title">Project Health</h3>
                <div 
                  className={`health-status ${getStatusClass(health.status)}`}
                >
                  {health.status}
                </div>
              </div>
              {health.message && (
                <p className="health-message">{health.message}</p>
              )}
            </div>
          )}

          <div className="project-hero-footer">
            <div className="project-timestamps">
              <div className="timestamp">
                <Calendar className="timestamp-icon" />
                <span>Last updated: {formatDate(project.updated_at)}</span>
              </div>
              {metrics?.lastActivity && (
                <div className="timestamp">
                  <Activity className="timestamp-icon" />
                  <span>Last activity: {formatDate(metrics.lastActivity)}</span>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* World Management Section */}
        <div className="project-sections">
          <div className="world-management-section card">
            <div className="section-header">
              <h3 className="section-title">
                <Cpu className="section-icon" />
                World Simulation
              </h3>
              <div className="world-controls">
                {!isWorldInitialized ? (
                  <button
                    onClick={() => handleWorldControl('initialize')}
                    disabled={worldControlLoading}
                    className="btn btn-primary"
                  >
                    <Zap className="btn-icon" />
                    Initialize World
                  </button>
                ) : (
                  <>
                    {worldState?.world_status === 'running' ? (
                      <>
                        <button
                          onClick={() => handleWorldControl('pause')}
                          disabled={worldControlLoading}
                          className="btn btn-warning"
                        >
                          <Pause className="btn-icon" />
                          Pause
                        </button>
                        <button
                          onClick={() => handleWorldControl('stop')}
                          disabled={worldControlLoading}
                          className="btn btn-danger"
                        >
                          <XCircle className="btn-icon" />
                          Stop
                        </button>
                      </>
                    ) : worldState?.world_status === 'paused' ? (
                      <>
                        <button
                          onClick={() => handleWorldControl('resume')}
                          disabled={worldControlLoading}
                          className="btn btn-primary"
                        >
                          <Play className="btn-icon" />
                          Resume
                        </button>
                        <button
                          onClick={() => handleWorldControl('stop')}
                          disabled={worldControlLoading}
                          className="btn btn-danger"
                        >
                          <XCircle className="btn-icon" />
                          Stop
                        </button>
                      </>
                    ) : (
                      <button
                        onClick={() => handleWorldControl('start')}
                        disabled={worldControlLoading}
                        className="btn btn-primary"
                      >
                        <Play className="btn-icon" />
                        Start
                      </button>
                    )}
                  </>
                )}
              </div>
            </div>

            {worldState && (
              <div className="world-status-grid">
                <div className="world-status-item">
                  <span className="status-label">Status:</span>
                  <span className={`status-value ${getStatusClass(worldState.world_status)}`}>
                    {worldState.world_status}
                  </span>
                </div>
                <div className="world-status-item">
                  <span className="status-label">Simulation Time:</span>
                  <span className="status-value">{worldState.simulation_time?.toFixed(2)}s</span>
                </div>
                <div className="world-status-item">
                  <span className="status-label">Frame Count:</span>
                  <span className="status-value">{worldState.frame_count || 0}</span>
                </div>
                <div className="world-status-item">
                  <span className="status-label">Target FPS:</span>
                  <span className="status-value">{worldState.config?.target_fps || 30}</span>
                </div>
              </div>
            )}

            {worldMetrics && (
              <div className="world-metrics">
                <h4>Performance Metrics</h4>
                <div className="metrics-grid">
                  <div className="metric-item">
                    <Clock className="metric-icon" />
                    <div className="metric-content">
                      <div className="metric-value">
                        {worldMetrics.performance?.average_response_time_ms?.toFixed(2) || '0'}ms
                      </div>
                      <div className="metric-label">Avg Response Time</div>
                    </div>
                  </div>
                  <div className="metric-item">
                    <CheckCircle className="metric-icon" />
                    <div className="metric-content">
                      <div className="metric-value">
                        {(worldMetrics.performance?.success_rate * 100)?.toFixed(1) || '0'}%
                      </div>
                      <div className="metric-label">Success Rate</div>
                    </div>
                  </div>
                  <div className="metric-item">
                    <Activity className="metric-icon" />
                    <div className="metric-content">
                      <div className="metric-value">
                        {worldMetrics.performance?.total_requests || 0}
                      </div>
                      <div className="metric-label">Total Requests</div>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Agents Management Section */}
          <div className="agents-management-section card">
            <div className="section-header">
              <h3 className="section-title">
                <Users className="section-icon" />
                Agents ({agents.length})
              </h3>
              <button onClick={handleAddAgent} className="btn btn-primary">
                <Plus className="btn-icon" />
                Add Agent
              </button>
            </div>

            {agents.length > 0 ? (
              <div className="agents-list">
                {agents.map((projectAgent) => (
                  <div key={projectAgent.id} className="agent-item">
                    <div className="agent-info">
                      <span className="agent-name">{projectAgent.agent?.name || 'Unknown Agent'}</span>
                      <span className="agent-type">{projectAgent.agent?.agent_type || 'Unknown Type'}</span>
                    </div>
                    <div className="agent-status">
                      <span className={`status-badge ${projectAgent.is_active ? 'active' : 'inactive'}`}>
                        {projectAgent.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="empty-state">
                <Users className="empty-icon" />
                <p>No agents assigned to this project</p>
                <button onClick={handleAddAgent} className="btn btn-secondary">
                  Add First Agent
                </button>
              </div>
            )}
          </div>

          {/* Resources Management Section */}
          <div className="resources-management-section card">
            <div className="section-header">
              <h3 className="section-title">
                <Package className="section-icon" />
                Resources ({filesystemResources.length})
              </h3>
              <div className="resource-actions">
                <button onClick={loadFilesystemResources} className="btn btn-secondary">
                  <RefreshCw className="btn-icon" />
                  Refresh
                </button>
                <button onClick={handleAddResource} className="btn btn-primary">
                  <Plus className="btn-icon" />
                  Add Resource
                </button>
              </div>
            </div>

            {filesystemResources.length > 0 ? (
              <div className="filesystem-resources">
                <div className="resource-stats">
                  <div className="stat-item">
                    <Folder className="stat-icon" />
                    <span>{filesystemResources.filter(r => r.is_directory).length} directories</span>
                  </div>
                  <div className="stat-item">
                    <File className="stat-icon" />
                    <span>{filesystemResources.filter(r => !r.is_directory).length} files</span>
                  </div>
                </div>
                
                <div className="resources-tree">
                  <div className="tree-header">
                    <h4>Filesystem Structure</h4>
                  </div>
                  <div className="tree-content">
                    {filesystemResources
                      .filter(r => r.is_directory)
                      .slice(0, 10)
                      .map((resource) => (
                        <div key={resource.id} className="resource-item directory">
                          <Folder className="resource-icon" />
                          <span className="resource-name">{resource.name}</span>
                          <span className="resource-path">{resource.path}</span>
                        </div>
                      ))}
                    
                    {filesystemResources
                      .filter(r => !r.is_directory)
                      .slice(0, 20)
                      .map((resource) => {
                        const IconComponent = getFileIcon(resource.extension);
                        return (
                          <div key={resource.id} className="resource-item file">
                            <IconComponent className="resource-icon" />
                            <span className="resource-name">{resource.name}</span>
                            {resource.language && (
                              <span className="resource-language">{resource.language}</span>
                            )}
                            <span className="resource-size">{formatFileSize(resource.size)}</span>
                          </div>
                        );
                      })}
                    
                    {filesystemResources.length > 30 && (
                      <div className="resource-item more">
                        <span>... and {filesystemResources.length - 30} more items</span>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ) : (
              <div className="empty-state">
                <Package className="empty-icon" />
                <p>No filesystem resources found</p>
                <p className="empty-hint">Initialize the world with a workspace to see filesystem resources</p>
              </div>
            )}
          </div>
        </div>

        {/* Modals */}
        <AddAgentModal
          isOpen={showAddAgentModal}
          onClose={() => setShowAddAgentModal(false)}
          projectId={projectId}
          onAgentAdded={handleAgentAdded}
        />

        <AddResourceModal
          isOpen={showAddResourceModal}
          onClose={() => setShowAddResourceModal(false)}
          projectId={projectId}
          onResourceAdded={handleResourceAdded}
        />
      </div>
    </div>
  );
};

export default ProjectView;