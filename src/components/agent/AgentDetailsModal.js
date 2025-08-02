import React from 'react';

const AgentDetailsModal = ({ agent, health, metrics, onClose, onStatusChange, onDelete }) => {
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

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>{agent.name}</h2>
            <div style={{ 
              fontFamily: 'var(--font-family-mono)', 
              fontSize: 'var(--font-size-sm)', 
              color: 'rgba(255, 255, 255, 0.6)',
              background: 'var(--glass-bg)',
              padding: 'var(--space-1) var(--space-2)',
              borderRadius: 'var(--radius-sm)',
              border: '1px solid var(--glass-border)',
              backdropFilter: 'var(--glass-blur)',
              marginTop: 'var(--space-1)'
            }}>
              {agent.slug}
            </div>
          </div>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>
        <div className="modal-body">
          <div className="modal-grid modal-grid-cols-1" style={{ gap: 'var(--space-6)' }}>
            <div className="modal-section">
              <h3 className="modal-section-title">General Information</h3>
              <div className="modal-details-grid">
                <div className="modal-detail-item">
                  <label>Type:</label>
                  <span>{agent.agent_type.replace('_', ' ')}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Version:</label>
                  <span>{agent.version}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Status:</label>
                  <span className={`status-badge status-${agent.status}`}>
                    {agent.status}
                  </span>
                </div>
                <div className="modal-detail-item">
                  <label>Environment:</label>
                  <span>{agent.deployment_environment}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Auto Restart:</label>
                  <span>{agent.auto_restart ? 'Yes' : 'No'}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Active:</label>
                  <span>{agent.is_active ? 'Yes' : 'No'}</span>
                </div>
              </div>
              {agent.description && (
                <div className="modal-detail-item full-width" style={{ marginTop: 'var(--space-4)' }}>
                  <label>Description:</label>
                  <div style={{
                    fontSize: 'var(--font-size-sm)',
                    color: 'rgba(255, 255, 255, 0.9)',
                    lineHeight: 'var(--line-height-relaxed)',
                    background: 'var(--glass-bg)',
                    padding: 'var(--space-3)',
                    borderRadius: 'var(--radius-md)',
                    border: '1px solid var(--glass-border)',
                    backdropFilter: 'var(--glass-blur)'
                  }}>
                    {agent.description}
                  </div>
                </div>
              )}
            </div>

            <div className="modal-section">
              <h3 className="modal-section-title">Resource Limits</h3>
              <div className="modal-details-grid">
                <div className="modal-detail-item">
                  <label>Memory:</label>
                  <span>{agent.max_memory_mb} MB</span>
                </div>
                <div className="modal-detail-item">
                  <label>CPU Cores:</label>
                  <span>{agent.max_cpu_cores}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Concurrent Tasks:</label>
                  <span>{agent.max_concurrent_tasks}</span>
                </div>
              </div>
            </div>

            <div className="modal-section">
              <h3 className="modal-section-title">Performance Statistics</h3>
              <div className="modal-details-grid">
                <div className="modal-detail-item">
                  <label>Total Requests:</label>
                  <span>{agent.total_requests}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Successful:</label>
                  <span>{agent.successful_requests}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Failed:</label>
                  <span>{agent.failed_requests}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Success Rate:</label>
                  <span>
                    {agent.total_requests > 0 
                      ? `${((agent.successful_requests / agent.total_requests) * 100).toFixed(1)}%`
                      : 'N/A'
                    }
                  </span>
                </div>
                <div className="modal-detail-item">
                  <label>Avg Response Time:</label>
                  <span>
                    {agent.average_response_time_ms ? `${agent.average_response_time_ms}ms` : 'N/A'}
                  </span>
                </div>
              </div>
            </div>

            {health && (
              <div className="modal-section">
                <h3 className="modal-section-title">Health Status</h3>
                <div className="modal-details-grid">
                  <div className="modal-detail-item">
                    <label>Status:</label>
                    <span className={`status-badge ${health.is_healthy ? 'status-active' : 'status-error'}`}>
                      {health.is_healthy ? 'Healthy' : 'Unhealthy'}
                    </span>
                  </div>
                  <div className="modal-detail-item">
                    <label>Last Check:</label>
                    <span>{formatDate(health.last_health_check)}</span>
                  </div>
                  <div className="modal-detail-item">
                    <label>Response Time:</label>
                    <span>{health.response_time_ms ? `${health.response_time_ms}ms` : 'N/A'}</span>
                  </div>
                  {health.error_message && (
                    <div className="modal-detail-item full-width">
                      <label>Error:</label>
                      <span style={{
                        color: 'var(--color-accent-red)',
                        fontFamily: 'var(--font-family-mono)',
                        background: 'rgba(255, 107, 107, 0.1)',
                        padding: 'var(--space-2)',
                        borderRadius: 'var(--radius-md)',
                        fontSize: 'var(--font-size-xs)',
                        border: '1px solid rgba(255, 107, 107, 0.3)',
                        display: 'block'
                      }}>
                        {health.error_message}
                      </span>
                    </div>
                  )}
                </div>
              </div>
            )}

            <div className="modal-section">
              <h3 className="modal-section-title">Timestamps</h3>
              <div className="modal-details-grid">
                <div className="modal-detail-item">
                  <label>Created:</label>
                  <span>{formatDate(agent.created_at)}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Updated:</label>
                  <span>{formatDate(agent.updated_at)}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Last Deployed:</label>
                  <span>{formatDate(agent.last_deployed_at)}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Last Activity:</label>
                  <span>{formatDate(agent.last_activity_at)}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div className="modal-actions modal-actions-between">
          <select
            value={agent.status}
            onChange={(e) => onStatusChange(agent.id, e.target.value)}
            className="select"
            style={{ maxWidth: '200px' }}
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
          <div style={{ display: 'flex', gap: 'var(--space-3)' }}>
            <button 
              className="btn btn-primary"
              onClick={() => onDelete(agent.id)}
            >
              Delete Agent
            </button>
            <button className="btn btn-secondary" onClick={onClose}>
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AgentDetailsModal;
