import React from 'react';

const BackendCard = ({ backend, health, metrics, onUpdate, onDelete, onClick, onConfigure }) => {
  const formatNumber = (num) => {
    if (num >= 1000000) {
      return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
      return (num / 1000).toFixed(1) + 'K';
    }
    return num.toString();
  };

  const handleToggleDefault = async (e) => {
    e.stopPropagation();
    await onUpdate(backend.id, { is_default: !backend.is_default });
  };

  const handleToggleStatus = async (e) => {
    e.stopPropagation();
    const newStatus = backend.status === 'active' ? 'inactive' : 'active';
    await onUpdate(backend.id, { status: newStatus });
  };

  const handleConfigure = (e) => {
    e.stopPropagation();
    onConfigure(backend);
  };

  const handleDelete = (e) => {
    e.stopPropagation();
    onDelete(backend.id);
  };

  return (
    <div className="card card-interactive" onClick={onClick}>
      <div className="card-header">
        <div>
          <h3 className="card-title">{backend.name}</h3>
          <div className="flex items-center gap-2" style={{ marginTop: '0.5rem' }}>
            <span className="card-badge card-badge-primary">{backend.backend_type}</span>
            {backend.is_default && (
              <span className="card-badge card-badge-success">Default</span>
            )}
            <span className={`status-badge status-${backend.status}`}>
              {backend.status}
            </span>
          </div>
        </div>
        <div className="card-actions">
          <button
            className="card-action config-action text-blue-400"
            onClick={handleConfigure}
            title="Configure Backend"
          >
            ⚙️
          </button>
          <button
            className={`card-action ${backend.status === 'active' ? 'text-green-400' : 'text-gray-400'}`}
            onClick={handleToggleStatus}
            title={backend.status === 'active' ? 'Deactivate Backend' : 'Activate Backend'}
            disabled={backend.status === 'error' || backend.status === 'maintenance'}
          >
            {backend.status === 'active' ? '🟢' : '🔴'}
          </button>
          <button
            className={`card-action ${backend.is_default ? 'text-yellow-400' : 'text-gray-400'}`}
            onClick={handleToggleDefault}
            title={backend.is_default ? 'Remove as default' : 'Set as default'}
          >
            {backend.is_default ? '★' : '☆'}
          </button>
          <button
            className="card-action text-red-400"
            onClick={handleDelete}
            title="Delete Backend"
          >
            🗑️
          </button>
        </div>
      </div>

      <div className="card-body">
        {backend.description && (
          <p className="card-subtitle" style={{ marginBottom: '1rem' }}>
            {backend.description}
          </p>
        )}

        <div className="stats-grid grid-cols-3">
          <div className="stat-card">
            <div className="stat-value">{formatNumber(backend.total_requests)}</div>
            <div className="stat-label">Requests</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">
              {backend.total_requests > 0 
                ? `${((backend.successful_requests / backend.total_requests) * 100).toFixed(1)}%`
                : 'N/A'
              }
            </div>
            <div className="stat-label">Success Rate</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{formatNumber(backend.total_tokens_used)}</div>
            <div className="stat-label">Tokens Used</div>
          </div>
        </div>

        <div className="card-meta">
          <div className="card-meta-item">
            <span className="info-label">Rate Limit:</span>
            <span className="info-value">
              {backend.max_requests_per_minute ? `${backend.max_requests_per_minute}/min` : 'Unlimited'}
            </span>
          </div>
          <div className="card-meta-item">
            <span className="info-label">Max Tokens:</span>
            <span className="info-value">
              {backend.max_tokens_per_request ? formatNumber(backend.max_tokens_per_request) : 'Unlimited'}
            </span>
          </div>
        </div>

        {health && (
          <div className="card-meta" style={{ marginTop: '1rem' }}>
            <div className="card-meta-item">
              <span className="info-label">Health:</span>
              <span className={`status-badge ${health.is_healthy ? 'status-active' : 'status-error'}`}>
                {health.is_healthy ? 'Healthy' : 'Unhealthy'}
              </span>
            </div>
            {health.response_time_ms && (
              <div className="card-meta-item">
                <span className="info-label">Response:</span>
                <span className="info-value">{health.response_time_ms}ms</span>
              </div>
            )}
            {health.consecutive_failures > 0 && (
              <div className="card-meta-item">
                <span className="info-label">Failures:</span>
                <span className="info-value text-warning">{health.consecutive_failures}</span>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default BackendCard;
