import React from 'react';
import { useNavigate } from 'react-router-dom';
import './AgentCard.css';

const AgentCard = ({ agent, health, metrics, onStatusChange, onDelete, onClick, onManageTools, compact = false }) => {
  const navigate = useNavigate();
  
  const handleCardClick = () => {
    // Navigate to agent details page
    navigate(`/agents/${agent.id}`);
  };
  const formatUptime = (percentage) => {
    if (percentage === null || percentage === undefined) return 'N/A';
    return `${percentage.toFixed(1)}%`;
  };

  const getStatusModifier = (status) => {
    switch (status) {
      case 'active':
      case 'busy':
        return 'agent-card--success';
      case 'error':
        return 'agent-card--error';
      case 'starting':
      case 'stopping':
      case 'paused':
        return 'agent-card--warning';
      case 'inactive':
      case 'stopped':
        return 'agent-card--neutral';
      default:
        return '';
    }
  };

  const getStatusBadgeClass = (status) => {
    switch (status) {
      case 'active':
      case 'busy':
        return 'agent-status-badge--success';
      case 'error':
        return 'agent-status-badge--error';
      case 'starting':
      case 'stopping':
      case 'paused':
        return 'agent-status-badge--warning';
      case 'inactive':
      case 'stopped':
        return 'agent-status-badge--neutral';
      default:
        return 'agent-status-badge--neutral';
    }
  };

  if (compact) {
    return (
      <div className={`agent-card agent-card--compact ${getStatusModifier(agent.status)}`} onClick={handleCardClick}>
        <div className="agent-card__header">
          <div className="agent-card__info">
            <h3 className="agent-card__title">{agent.name}</h3>
            <p className="agent-card__type-compact">
              {agent.agent_type.replace('_', ' ')}
            </p>
          </div>
          <div className={`agent-status-badge ${getStatusBadgeClass(agent.status)}`}>
            {agent.status}
          </div>
        </div>

        <div className="agent-card__compact-metrics">
          <span className="agent-metric-compact">
            📊 {metrics?.total_queries || 0} queries
          </span>
          <span className="agent-metric-compact">
            🔧 {agent.tools?.length || 0} tools
          </span>
        </div>

        <div className="agent-card__footer agent-card__footer--compact" onClick={(e) => e.stopPropagation()}>
          <div className="agent-card__actions">
            {agent.status === 'active' ? (
              <button
                className="agent-card__action-btn agent-card__action-btn--pause"
                onClick={() => onStatusChange(agent.id, 'paused')}
                title="Pause Agent"
              >
                ⏸️
              </button>
            ) : (
              <button
                className="agent-card__action-btn agent-card__action-btn--start"
                onClick={() => onStatusChange(agent.id, 'active')}
                title="Start Agent"
              >
                ▶️
              </button>
            )}
            {onManageTools && (
              <button
                className="agent-card__action-btn agent-card__action-btn--tools"
                onClick={() => onManageTools(agent)}
                title="Manage Tools"
              >
                🔧
              </button>
            )}
            <button
              className="agent-card__action-btn agent-card__action-btn--delete"
              onClick={() => onDelete(agent.id)}
              title="Delete Agent"
            >
              🗑️
            </button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className={`agent-card ${getStatusModifier(agent.status)}`} onClick={handleCardClick}>
      <div className="agent-card__header">
        <div className="agent-card__info">
          <h3 className="agent-card__title">{agent.name}</h3>
          <p className="agent-card__slug">{agent.slug}</p>
        </div>
        <div className={`agent-status-badge ${getStatusBadgeClass(agent.status)}`}>
          {agent.status}
        </div>
      </div>

      <div className="agent-card__body">
        <div className="agent-card__meta">
          <span className="agent-card__type">
            {agent.agent_type.replace('_', ' ')}
          </span>
          <span className="agent-card__version">v{agent.version}</span>
        </div>
        
        {agent.description && (
          <p className="agent-card__description">
            {agent.description}
          </p>
        )}

        <div className="agent-card__metrics">
          <div className="agent-metric">
            <div className="agent-metric__value">{agent.total_requests}</div>
            <div className="agent-metric__label">Requests</div>
          </div>
          <div className="agent-metric">
            <div className="agent-metric__value">
              {agent.total_requests > 0 
                ? `${((agent.successful_requests / agent.total_requests) * 100).toFixed(1)}%`
                : 'N/A'
              }
            </div>
            <div className="agent-metric__label">Success Rate</div>
          </div>
          <div className="agent-metric">
            <div className="agent-metric__value">
              {metrics?.uptime_percentage ? formatUptime(metrics.uptime_percentage) : 'N/A'}
            </div>
            <div className="agent-metric__label">Uptime</div>
          </div>
        </div>

        {health && (
          <div className="agent-card__health">
            <span className={`agent-health-badge ${health.is_healthy ? 'agent-health-badge--healthy' : 'agent-health-badge--unhealthy'}`}>
              {health.is_healthy ? '✓ Healthy' : '✗ Unhealthy'}
            </span>
            {health.response_time_ms && (
              <span className="agent-health-badge__timing">
                {health.response_time_ms}ms
              </span>
            )}
          </div>
        )}
      </div>

      <div className="agent-card__footer" onClick={(e) => e.stopPropagation()}>
        <select
          value={agent.status}
          onChange={(e) => onStatusChange(agent.id, e.target.value)}
          className="agent-card__status-select"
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
        <div className="agent-card__actions">
          {onManageTools && (
            <button
              className="agent-card__action-btn agent-card__action-btn--tools"
              onClick={() => onManageTools(agent)}
              title="Manage Tools"
            >
              🔧
            </button>
          )}
          <button
            className="agent-card__action-btn agent-card__action-btn--delete"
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
