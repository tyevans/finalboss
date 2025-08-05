import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import apiClient from '../../api';
import { 
  ArrowLeft, Settings, Users, Package, Wrench, Activity, 
  Calendar, Globe, Server, Database, GitBranch, Play, 
  Pause, RotateCcw, Trash2, Edit3
} from 'lucide-react';
import './ProjectView.css';

const ProjectView = ({ currentOrganization }) => {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [health, setHealth] = useState(null);
  const [metrics, setMetrics] = useState(null);

  useEffect(() => {
    if (currentOrganization && projectId) {
      loadProject();
    }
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

      // Load project metrics (placeholder for now)
      setMetrics({
        totalAgents: 0,
        activeAgents: 0,
        totalResources: 0,
        totalQueries: 0,
        totalTools: 0,
        lastActivity: null
      });

    } catch (err) {
      setError(err.message || 'Failed to load project');
    } finally {
      setLoading(false);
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

  const getStatusColor = (status) => {
    switch (status) {
      case 'active': return 'var(--color-success)';
      case 'paused': return 'var(--color-warning)';
      case 'stopped': return 'var(--color-neutral)';
      case 'error': return 'var(--color-error)';
      case 'initializing': return 'var(--color-info)';
      case 'draft': return 'var(--color-neutral)';
      default: return 'var(--color-neutral)';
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
                    className="project-status"
                    style={{ color: getStatusColor(project.status) }}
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
                  className="health-status"
                  style={{ color: getStatusColor(health.status) }}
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

        {/* Placeholder for future components */}
        <div className="project-sections">
          <div className="section-placeholder">
            <h3>More project management tools coming soon...</h3>
            <p>Agent management, resource allocation, and tool configuration will be added here.</p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ProjectView;