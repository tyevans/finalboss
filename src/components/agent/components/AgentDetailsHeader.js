import React from 'react';
import { Link } from 'react-router-dom';
import PropTypes from 'prop-types';

const AgentDetailsHeader = ({
  agent,
  health,
  editMode,
  formData,
  savingChanges,
  onNavigateToChat,
  onShowToolsModal,
  onEditMode,
  onSave,
  onCancel,
  onDelete,
  onFormChange,
  onStatusChange
}) => {
  const getStatusBadgeClass = (status) => {
    switch (status) {
      case 'active':
      case 'busy':
        return 'status-badge--success';
      case 'error':
        return 'status-badge--error';
      case 'starting':
      case 'stopping':
      case 'paused':
        return 'status-badge--warning';
      default:
        return 'status-badge--neutral';
    }
  };

  return (
    <div className="agent-details-header">
      <nav className="agent-details-header__breadcrumb" aria-label="Breadcrumb">
        <Link to="/agents" className="breadcrumb-link">Agents</Link>
        <span className="breadcrumb-separator" aria-hidden="true">/</span>
        <span className="breadcrumb-current" aria-current="page">{agent.name}</span>
      </nav>

      <div className="agent-details-header__main">
        <div className="agent-details-header__info">
          <h1 className="agent-details-title">
            {editMode ? (
              <input
                type="text"
                value={formData.name}
                onChange={(e) => onFormChange('name', e.target.value)}
                className="agent-details-input agent-details-input--title"
              />
            ) : (
              agent.name
            )}
          </h1>
          <div className="agent-details-meta">
            <span className={`status-badge ${getStatusBadgeClass(agent.status)}`}>
              {agent.status}
            </span>
            <span className="agent-type-badge">
              {agent.agent_type.replace('_', ' ')}
            </span>
            <span className="agent-version">v{agent.version}</span>
          </div>
        </div>

        <div className="agent-details-header__actions">
          {editMode ? (
            <>
              <button
                className="btn btn--secondary"
                onClick={onCancel}
                disabled={savingChanges}
              >
                Cancel
              </button>
              <button
                className="btn btn--primary"
                onClick={onSave}
                disabled={savingChanges}
              >
                {savingChanges ? 'Saving...' : 'Save Changes'}
              </button>
            </>
          ) : (
            <>
              <button
                className="btn btn--secondary"
                onClick={onNavigateToChat}
              >
                Open Chat
              </button>
              <button
                className="btn btn--secondary"
                onClick={onShowToolsModal}
              >
                Manage Tools
              </button>
              <button
                className="btn btn--primary"
                onClick={onEditMode}
              >
                Edit Agent
              </button>
              <button
                className="btn btn--danger"
                onClick={onDelete}
              >
                Delete
              </button>
            </>
          )}
        </div>
      </div>

      {/* Quick Actions Bar */}
      <div className="agent-details-quick-actions">
        <select
          value={agent.status}
          onChange={(e) => onStatusChange(e.target.value)}
          className="status-select"
          disabled={editMode}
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

        {health && (
          <div className="health-indicator">
            <span className={`health-badge ${health.is_healthy ? 'health-badge--healthy' : 'health-badge--unhealthy'}`}>
              {health.is_healthy ? 'Healthy' : 'Unhealthy'}
            </span>
            {health.response_time_ms && (
              <span className="health-timing">{health.response_time_ms}ms</span>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

AgentDetailsHeader.propTypes = {
  agent: PropTypes.object.isRequired,
  health: PropTypes.object,
  editMode: PropTypes.bool.isRequired,
  formData: PropTypes.object.isRequired,
  savingChanges: PropTypes.bool.isRequired,
  onNavigateToChat: PropTypes.func.isRequired,
  onShowToolsModal: PropTypes.func.isRequired,
  onEditMode: PropTypes.func.isRequired,
  onSave: PropTypes.func.isRequired,
  onCancel: PropTypes.func.isRequired,
  onDelete: PropTypes.func.isRequired,
  onFormChange: PropTypes.func.isRequired,
  onStatusChange: PropTypes.func.isRequired
};

export default AgentDetailsHeader;