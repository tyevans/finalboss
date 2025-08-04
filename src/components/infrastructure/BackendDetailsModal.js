import React, { useState } from 'react';
import BackendConfigModal from './BackendConfigModal';

const BackendDetailsModal = ({ backend, health, metrics, onClose, onUpdate, onDelete }) => {
  const [showConfigModal, setShowConfigModal] = useState(false);
  const formatNumber = (num) => {
    if (num >= 1000000) {
      return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
      return (num / 1000).toFixed(1) + 'K';
    }
    return num.toString();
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

  // Don't render the details modal when config modal is open
  if (showConfigModal) {
    return (
      <BackendConfigModal
        backend={backend}
        onClose={() => setShowConfigModal(false)}
        onConfigUpdated={() => {
          setShowConfigModal(false);
          // Optionally trigger a refresh of the parent component
        }}
      />
    );
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-xl" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>{backend.name}</h2>
            <div className="flex items-center gap-2 mt-2">
              <span className="card-badge card-badge-primary">{backend.backend_type}</span>
              {backend.is_default && (
                <span className="card-badge card-badge-success">Default</span>
              )}
              <span className={`status-badge status-${backend.status}`}>
                {backend.status}
              </span>
            </div>
          </div>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>
        
        <div className="modal-body">
          <div className="modal-grid modal-grid-cols-2">
            <div className="modal-section">
              <h3 className="modal-section-title">General Information</h3>
              <div className="modal-detail-item">
                <label>Type:</label>
                <span>{backend.backend_type}</span>
              </div>
              <div className="modal-detail-item">
                <label>Status:</label>
                <span className={`status-badge status-${backend.status}`}>
                  {backend.status}
                </span>
              </div>
              <div className="modal-detail-item">
                <label>Default:</label>
                <span>{backend.is_default ? 'Yes' : 'No'}</span>
              </div>
              <div className="modal-detail-item">
                <label>Timeout:</label>
                <span>{backend.timeout_seconds}s</span>
              </div>
              <div className="modal-detail-item">
                <label>Health Check Interval:</label>
                <span>{backend.health_check_interval_seconds}s</span>
              </div>
              <div className="modal-detail-item">
                <label>Consecutive Failures:</label>
                <span>{backend.consecutive_failures}</span>
              </div>
              {backend.description && (
                <div className="modal-detail-item full-width">
                  <label>Description:</label>
                  <p>{backend.description}</p>
                </div>
              )}
            </div>

            <div className="modal-section">
              <h3 className="modal-section-title">Rate Limits</h3>
              <div className="modal-detail-item">
                <label>Max Requests/Minute:</label>
                <span>{backend.max_requests_per_minute || 'Unlimited'}</span>
              </div>
              <div className="modal-detail-item">
                <label>Max Tokens/Request:</label>
                <span>{backend.max_tokens_per_request ? formatNumber(backend.max_tokens_per_request) : 'Unlimited'}</span>
              </div>
            </div>

            <div className="modal-section">
              <h3 className="modal-section-title">Usage Statistics</h3>
              <div className="modal-detail-item">
                <label>Total Requests:</label>
                <span>{formatNumber(backend.total_requests)}</span>
              </div>
              <div className="modal-detail-item">
                <label>Successful:</label>
                <span>{formatNumber(backend.successful_requests)}</span>
              </div>
              <div className="modal-detail-item">
                <label>Failed:</label>
                <span>{formatNumber(backend.failed_requests)}</span>
              </div>
              <div className="modal-detail-item">
                <label>Success Rate:</label>
                <span>
                  {backend.total_requests > 0 
                    ? `${((backend.successful_requests / backend.total_requests) * 100).toFixed(1)}%`
                    : 'N/A'
                  }
                </span>
              </div>
              <div className="modal-detail-item">
                <label>Total Tokens Used:</label>
                <span>{formatNumber(backend.total_tokens_used)}</span>
              </div>
            </div>

            {health && (
              <div className="modal-section">
                <h3 className="modal-section-title">Health Status</h3>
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
                <div className="modal-detail-item">
                  <label>Consecutive Failures:</label>
                  <span>{health.consecutive_failures}</span>
                </div>
                {health.error_message && (
                  <div className="modal-detail-item full-width">
                    <label>Error:</label>
                    <span className="text-danger">{health.error_message}</span>
                  </div>
                )}
              </div>
            )}

            {metrics && (
              <div className="modal-section">
                <h3 className="modal-section-title">Advanced Metrics</h3>
                <div className="modal-detail-item">
                  <label>Success Rate:</label>
                  <span>{(metrics.success_rate * 100).toFixed(1)}%</span>
                </div>
                <div className="modal-detail-item">
                  <label>Error Rate:</label>
                  <span>{(metrics.error_rate * 100).toFixed(1)}%</span>
                </div>
                <div className="modal-detail-item">
                  <label>Avg Response Time:</label>
                  <span>{metrics.average_response_time_ms ? `${metrics.average_response_time_ms}ms` : 'N/A'}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Last Used:</label>
                  <span>{formatDate(metrics.last_used_at)}</span>
                </div>
              </div>
            )}

            <div className="modal-section">
              <h3 className="modal-section-title">Timestamps</h3>
              <div className="modal-detail-item">
                <label>Created:</label>
                <span>{formatDate(backend.created_at)}</span>
              </div>
              <div className="modal-detail-item">
                <label>Updated:</label>
                <span>{formatDate(backend.updated_at)}</span>
              </div>
              <div className="modal-detail-item">
                <label>Last Used:</label>
                <span>{formatDate(backend.last_used_at)}</span>
              </div>
              <div className="modal-detail-item">
                <label>Last Health Check:</label>
                <span>{formatDate(backend.last_health_check)}</span>
              </div>
            </div>
          </div>
        </div>
        
        <div className="modal-actions">
          <button 
            className="btn btn-primary"
            onClick={() => setShowConfigModal(true)}
          >
            Configure
          </button>
          <button 
            className={`btn ${backend.status === 'active' ? 'btn-warning' : 'btn-success'}`}
            onClick={() => onUpdate(backend.id, { 
              status: backend.status === 'active' ? 'inactive' : 'active' 
            })}
            disabled={backend.status === 'error' || backend.status === 'maintenance'}
          >
            {backend.status === 'active' ? 'Deactivate' : 'Activate'}
          </button>
          <button 
            className={`btn ${backend.is_default ? 'btn-warning' : 'btn-secondary'}`}
            onClick={() => onUpdate(backend.id, { is_default: !backend.is_default })}
          >
            {backend.is_default ? 'Remove Default' : 'Set as Default'}
          </button>
          <button className="btn btn-danger" onClick={() => onDelete(backend.id)}>
            Delete Backend
          </button>
          <button className="btn btn-secondary" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

export default BackendDetailsModal;
