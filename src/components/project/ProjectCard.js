import React from 'react';

const ProjectCard = ({ project, health, metrics, onStatusChange, onDelete, onClick }) => {
  const formatUptime = (percentage) => {
    if (percentage === null || percentage === undefined) return 'N/A';
    return `${percentage.toFixed(1)}%`;
  };

  const getStatusVariant = (status) => {
    switch (status) {
      case 'active':
        return 'card-success';
      case 'error':
        return 'card-danger';
      case 'draft':
      case 'paused':
      case 'initializing':
        return 'card-warning';
      case 'stopped':
      case 'archived':
        return 'card-info';
      default:
        return 'card';
    }
  };

  const getStatusIndicatorClass = (status) => {
    switch (status) {
      case 'active':
        return 'online';
      case 'error':
        return 'error';
      case 'draft':
      case 'paused':
      case 'initializing':
        return 'warning';
      case 'stopped':
      case 'archived':
        return 'success';
      default:
        return 'offline';
    }
  };

  return (
    <div className={`card ${getStatusVariant(project.status)} card-interactive project-card-interactive`} onClick={onClick}>
      <div className="card-header">
        <div>
          <h3 className="card-title">{project.name}</h3>
          <p className="card-subtitle">{project.slug}</p>
        </div>
        <div 
          className={`status-indicator ${getStatusIndicatorClass(project.status)}`}
          title={project.status}
        ></div>
      </div>

      <div className="card-body">
        <div className="card-meta">
          <div className="card-meta-item">
            <span>{project.project_type?.replace('_', ' ') || 'Custom'}</span>
          </div>
          <div className="card-meta-item">
            <span>v{project.version || '1.0.0'}</span>
          </div>
        </div>
        
        {project.description && (
          <p className="text-gray-300" style={{ margin: 'var(--space-3) 0' }}>
            {project.description}
          </p>
        )}

        <div className="project-metrics">
          <div className="project-metric">
            <div className="project-metric-value">{project.agent_count || 0}</div>
            <div className="project-metric-label">Agents</div>
          </div>
          <div className="project-metric">
            <div className="project-metric-value">{project.resource_count || 0}</div>
            <div className="project-metric-label">Resources</div>
          </div>
          <div className="project-metric">
            <div className="project-metric-value">
              {metrics?.uptime_percentage ? formatUptime(metrics.uptime_percentage) : 'N/A'}
            </div>
            <div className="project-metric-label">Uptime</div>
          </div>
        </div>

        {health && (
          <div className="project-health">
            <span className={`project-health-status ${health.is_healthy ? 'healthy' : 'unhealthy'}`}>
              {health.is_healthy ? '✓ Healthy' : '✗ Unhealthy'}
            </span>
            {health.response_time_ms && (
              <span className="project-health-timing">
                {health.response_time_ms}ms
              </span>
            )}
          </div>
        )}
      </div>

      <div className="card-footer project-card-actions" onClick={(e) => e.stopPropagation()}>
        <select
          value={project.status}
          onChange={(e) => onStatusChange(project.id, e.target.value)}
          className="form-select project-status-selector"
        >
          <option value="draft">Draft</option>
          <option value="initializing">Initializing</option>
          <option value="active">Active</option>
          <option value="paused">Paused</option>
          <option value="stopped">Stopped</option>
          <option value="archived">Archived</option>
          <option value="error">Error</option>
        </select>
        <button
          className="btn btn-danger btn-sm"
          onClick={() => onDelete(project.id)}
          title="Delete Project"
        >
          🗑️
        </button>
      </div>
    </div>
  );
};

export default ProjectCard;