import React from 'react';

const AgentCard = ({ agent, health, metrics, onStatusChange, onDelete, onClick, onManageTools }) => {
  const formatUptime = (percentage) => {
    if (percentage === null || percentage === undefined) return 'N/A';
    return `${percentage.toFixed(1)}%`;
  };

  const getStatusVariant = (status) => {
    // Following design system semantic color usage
    switch (status) {
      case 'active':
      case 'busy':
        return 'card-success';
      case 'error':
        return 'card-danger';
      case 'starting':
      case 'stopping':
      case 'paused':
        return 'card-warning';
      case 'inactive':
      case 'stopped':
        return 'card-neutral';
      default:
        return 'card';
    }
  };

  const getStatusIndicatorClass = (status) => {
    // Consistent with components.css status indicators
    switch (status) {
      case 'active':
      case 'busy':
        return 'status-success';
      case 'error':
        return 'status-error';
      case 'starting':
      case 'stopping':
      case 'paused':
        return 'status-warning';
      case 'inactive':
      case 'stopped':
        return 'status-neutral';
      default:
        return 'status-neutral';
    }
  };

  return (
    <div className={`card ${getStatusVariant(agent.status)} card-interactive agent-card-interactive`} onClick={onClick}>
      <div className="card-header">
        <div className="card-header-info">
          <h3 className="card-title">{agent.name}</h3>
          <p className="card-subtitle">{agent.slug}</p>
        </div>
        <div className="card-header-status">
          <div 
            className={`status-indicator ${getStatusIndicatorClass(agent.status)}`}
            title={`Status: ${agent.status}`}
          ></div>
        </div>
      </div>

      <div className="card-body">
        <div className="card-meta">
          <div className="card-meta-item">
            <span>{agent.agent_type.replace('_', ' ')}</span>
          </div>
          <div className="card-meta-item">
            <span>v{agent.version}</span>
          </div>
        </div>
        
        {agent.description && (
          <p className="agent-description">
            {agent.description}
          </p>
        )}

        <div className="agent-metrics">
          <div className="agent-metric">
            <div className="agent-metric-value">{agent.total_requests}</div>
            <div className="agent-metric-label">Requests</div>
          </div>
          <div className="agent-metric">
            <div className="agent-metric-value">
              {agent.total_requests > 0 
                ? `${((agent.successful_requests / agent.total_requests) * 100).toFixed(1)}%`
                : 'N/A'
              }
            </div>
            <div className="agent-metric-label">Success Rate</div>
          </div>
          <div className="agent-metric">
            <div className="agent-metric-value">
              {metrics?.uptime_percentage ? formatUptime(metrics.uptime_percentage) : 'N/A'}
            </div>
            <div className="agent-metric-label">Uptime</div>
          </div>
        </div>

        {health && (
          <div className="agent-health">
            <span className={`agent-health-status ${health.is_healthy ? 'healthy' : 'unhealthy'}`}>
              {health.is_healthy ? '✓ Healthy' : '✗ Unhealthy'}
            </span>
            {health.response_time_ms && (
              <span className="agent-health-timing">
                {health.response_time_ms}ms
              </span>
            )}
          </div>
        )}
      </div>

      <div className="card-footer agent-card-actions" onClick={(e) => e.stopPropagation()}>
        <select
          value={agent.status}
          onChange={(e) => onStatusChange(agent.id, e.target.value)}
          className="form-select agent-status-selector"
        >
          <option value="inactive">Inactive</option>
          <option value="starting">Starting</option>
          <option value="active">Active</option>
          <option value="busy">Busy</option>
          <option value="paused">Paused</option>
          <option value="error">Error</option>
          <option value="stopping">Stopping</option>
          <option value="stopped">Stopped</option>
        </select>
        <div className="agent-card-buttons">
          {onManageTools && (
            <button
              className="btn btn-secondary btn-sm"
              onClick={() => onManageTools(agent)}
              title="Manage Tools"
            >
              🔧
            </button>
          )}
          <button
            className="btn btn-danger btn-sm"
            onClick={() => onDelete(agent.id)}
            title="Delete Agent"
          >
            🗑️
          </button>
        </div>
      </div>
    </div>
  );
};

export default AgentCard;
