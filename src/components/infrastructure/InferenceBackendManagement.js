import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';

const InferenceBackendManagement = ({ currentOrganization }) => {
  const [backends, setBackends] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedBackend, setSelectedBackend] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [filterStatus, setFilterStatus] = useState('');
  const [filterType, setFilterType] = useState('');
  const [backendMetrics, setBackendMetrics] = useState({});
  const [backendHealth, setBackendHealth] = useState({});

  // Backend Types from the API schema
  const backendTypes = [
    'dummy',
    'ollama', 
    'openai',
    'deepseek',
    'gemini',
    'grok',
    'anthropic'
  ];

  const backendStatuses = [
    'inactive',
    'active',
    'error',
    'maintenance'
  ];

  useEffect(() => {
    if (currentOrganization) {
      loadBackends();
    }
  }, [currentOrganization, filterStatus, filterType]);

  const loadBackends = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const filters = {
        organization_id: currentOrganization.id,
        limit: 50
      };
      
      if (filterStatus) filters.status = filterStatus;
      if (filterType) filters.backend_type = filterType;

      const backendsData = await apiClient.getInferenceBackends(filters);
      setBackends(backendsData);

      // Load health and metrics for each backend
      for (const backend of backendsData) {
        try {
          const [health, metrics] = await Promise.all([
            apiClient.getBackendHealth(backend.id),
            apiClient.getBackendMetrics(backend.id)
          ]);
          
          setBackendHealth(prev => ({ ...prev, [backend.id]: health }));
          setBackendMetrics(prev => ({ ...prev, [backend.id]: metrics }));
        } catch (err) {
          console.warn(`Failed to load health/metrics for backend ${backend.id}:`, err);
        }
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateBackend = async (backendData) => {
    try {
      const newBackend = await apiClient.createInferenceBackend({
        ...backendData,
        organization_id: currentOrganization.id
      });
      setBackends(prev => [newBackend, ...prev]);
      setShowCreateForm(false);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleUpdateBackend = async (backendId, backendData) => {
    try {
      const updatedBackend = await apiClient.updateInferenceBackend(backendId, backendData);
      setBackends(prev => prev.map(backend => 
        backend.id === backendId ? updatedBackend : backend
      ));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteBackend = async (backendId) => {
    if (window.confirm('Are you sure you want to delete this inference backend?')) {
      try {
        await apiClient.deleteInferenceBackend(backendId);
        setBackends(prev => prev.filter(backend => backend.id !== backendId));
        setSelectedBackend(null);
      } catch (err) {
        setError(err.message);
      }
    }
  };

  const getStatusColor = (status) => {
    const colors = {
      inactive: '#6b7280',
      active: '#10b981',
      error: '#ef4444',
      maintenance: '#f59e0b'
    };
    return colors[status] || '#6b7280';
  };

  const formatNumber = (num) => {
    if (num >= 1000000) {
      return (num / 1000000).toFixed(1) + 'M';
    } else if (num >= 1000) {
      return (num / 1000).toFixed(1) + 'K';
    }
    return num.toString();
  };

  if (!currentOrganization) {
    return (
      <div className="main-content">
        <div className="container">
          <div className="empty-state">
            <div className="empty-state-icon">🧠</div>
            <h3 className="empty-state-title">Select an Organization</h3>
            <p className="empty-state-description">Choose an organization to manage its inference backends.</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="main-content">
      <div className="container">
        <BackendManagementHeader 
          currentOrganization={currentOrganization}
          onCreateBackend={() => setShowCreateForm(true)}
        />

        <BackendFilters
          filterStatus={filterStatus}
          setFilterStatus={setFilterStatus}
          filterType={filterType}
          setFilterType={setFilterType}
          backendStatuses={backendStatuses}
          backendTypes={backendTypes}
          onRefresh={loadBackends}
          loading={loading}
        />

        {error && (
          <div className="error-container">
            <h3 className="error-title">Error Loading Backends</h3>
            <p className="error-message">{error}</p>
            <button 
              onClick={() => {
                setError(null);
                loadBackends();
              }} 
              className="btn btn-primary"
            >
              Try Again
            </button>
          </div>
        )}

        {loading ? (
          <div className="loading-container">
            <div className="loading-spinner"></div>
            <p className="loading-text">Loading backends...</p>
          </div>
        ) : (
          <BackendGrid
            backends={backends}
            backendHealth={backendHealth}
            backendMetrics={backendMetrics}
            onUpdate={handleUpdateBackend}
            onDelete={handleDeleteBackend}
            onBackendClick={setSelectedBackend}
            onCreateFirst={() => setShowCreateForm(true)}
          />
        )}

        {/* Create Backend Modal */}
        {showCreateForm && (
          <CreateBackendModal
            onClose={() => setShowCreateForm(false)}
            onCreate={handleCreateBackend}
            backendTypes={backendTypes}
            currentOrganization={currentOrganization}
          />
        )}

        {/* Backend Details Modal */}
        {selectedBackend && (
          <BackendDetailsModal
            backend={selectedBackend}
            health={backendHealth[selectedBackend.id]}
            metrics={backendMetrics[selectedBackend.id]}
            onClose={() => setSelectedBackend(null)}
            onUpdate={handleUpdateBackend}
            onDelete={handleDeleteBackend}
            formatNumber={formatNumber}
          />
        )}
      </div>
    </div>
  );
};

// Backend Management Header Component
const BackendManagementHeader = ({ currentOrganization, onCreateBackend }) => (
  <div className="section-header">
    <div>
      <h1 className="section-title">Inference Backends</h1>
      <p className="section-subtitle">for {currentOrganization.name}</p>
    </div>
    <button 
      className="btn btn-primary"
      onClick={onCreateBackend}
    >
      <span>➕</span>
      Add Backend
    </button>
  </div>
);

// Backend Filters Component
const BackendFilters = ({ 
  filterStatus, 
  setFilterStatus, 
  filterType, 
  setFilterType, 
  backendStatuses, 
  backendTypes, 
  onRefresh, 
  loading 
}) => (
  <div className="content-section">
    <div className="card">
      <div className="flex items-center gap-6">
        <div className="form-group" style={{ marginBottom: 0 }}>
          <label className="form-label">Status</label>
          <select 
            value={filterStatus} 
            onChange={(e) => setFilterStatus(e.target.value)}
            className="form-select"
          >
            <option value="">All Statuses</option>
            {backendStatuses.map(status => (
              <option key={status} value={status}>
                {status.charAt(0).toUpperCase() + status.slice(1)}
              </option>
            ))}
          </select>
        </div>
        
        <div className="form-group" style={{ marginBottom: 0 }}>
          <label className="form-label">Type</label>
          <select 
            value={filterType} 
            onChange={(e) => setFilterType(e.target.value)}
            className="form-select"
          >
            <option value="">All Types</option>
            {backendTypes.map(type => (
              <option key={type} value={type}>
                {type.charAt(0).toUpperCase() + type.slice(1)}
              </option>
            ))}
          </select>
        </div>
        
        <button 
          className="btn btn-secondary"
          onClick={onRefresh}
          disabled={loading}
        >
          <span>🔄</span>
          Refresh
        </button>
      </div>
    </div>
  </div>
);

// Backend Grid Component
const BackendGrid = ({ 
  backends, 
  backendHealth, 
  backendMetrics, 
  onUpdate, 
  onDelete, 
  onBackendClick, 
  onCreateFirst 
}) => {
  if (backends.length === 0) {
    return (
      <div className="content-section">
        <div className="empty-state">
          <div className="empty-state-icon">🧠</div>
          <h3 className="empty-state-title">No Inference Backends Found</h3>
          <p className="empty-state-description">
            Add your first inference backend to start processing AI workloads.
          </p>
          <button 
            className="btn btn-primary"
            onClick={onCreateFirst}
          >
            Add First Backend
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="content-section">
      <div className="grid grid-cols-1 gap-6">
        {backends.map(backend => (
          <BackendCard
            key={backend.id}
            backend={backend}
            health={backendHealth[backend.id]}
            metrics={backendMetrics[backend.id]}
            onUpdate={onUpdate}
            onDelete={onDelete}
            onClick={() => onBackendClick(backend)}
          />
        ))}
      </div>
    </div>
  );
};

// Backend Card Component
const BackendCard = ({ backend, health, metrics, onUpdate, onDelete, onClick }) => {
  const handleToggleDefault = async (e) => {
    e.stopPropagation();
    await onUpdate(backend.id, { is_default: !backend.is_default });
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

// Create Backend Modal Component
const CreateBackendModal = ({ onClose, onCreate, backendTypes, currentOrganization }) => {
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    backend_type: 'dummy',
    is_default: false,
    max_requests_per_minute: 60,
    max_tokens_per_request: 4096,
    timeout_seconds: 30,
    health_check_interval_seconds: 300
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    onCreate(formData);
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Add Inference Backend</h2>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>
        
        <form onSubmit={handleSubmit}>
          <div className="modal-body">
            <div className="modal-grid modal-grid-cols-2">
              <div className="form-group">
                <label htmlFor="name" className="form-label">Backend Name *</label>
                <input
                  type="text"
                  id="name"
                  className="form-input"
                  value={formData.name}
                  onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                  required
                  placeholder="My AI Backend"
                />
              </div>

              <div className="form-group">
                <label htmlFor="backend_type" className="form-label">Backend Type *</label>
                <select
                  id="backend_type"
                  className="form-select"
                  value={formData.backend_type}
                  onChange={(e) => setFormData(prev => ({ ...prev, backend_type: e.target.value }))}
                  required
                >
                  {backendTypes.map(type => (
                    <option key={type} value={type}>
                      {type.charAt(0).toUpperCase() + type.slice(1)}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group full-width">
                <label htmlFor="description" className="form-label">Description</label>
                <textarea
                  id="description"
                  className="form-input"
                  value={formData.description}
                  onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                  placeholder="What does this backend provide?"
                  rows="3"
                />
              </div>

              <div className="form-group">
                <label htmlFor="max_requests_per_minute" className="form-label">Max Requests/Minute</label>
                <input
                  type="number"
                  id="max_requests_per_minute"
                  className="form-input"
                  value={formData.max_requests_per_minute}
                  onChange={(e) => setFormData(prev => ({ ...prev, max_requests_per_minute: parseInt(e.target.value) || null }))}
                  min="1"
                  max="10000"
                  placeholder="60"
                />
              </div>

              <div className="form-group">
                <label htmlFor="max_tokens_per_request" className="form-label">Max Tokens/Request</label>
                <input
                  type="number"
                  id="max_tokens_per_request"
                  className="form-input"
                  value={formData.max_tokens_per_request}
                  onChange={(e) => setFormData(prev => ({ ...prev, max_tokens_per_request: parseInt(e.target.value) || null }))}
                  min="1"
                  max="1000000"
                  placeholder="4096"
                />
              </div>

              <div className="form-group">
                <label htmlFor="timeout_seconds" className="form-label">Timeout (seconds)</label>
                <input
                  type="number"
                  id="timeout_seconds"
                  className="form-input"
                  value={formData.timeout_seconds}
                  onChange={(e) => setFormData(prev => ({ ...prev, timeout_seconds: parseInt(e.target.value) }))}
                  min="1"
                  max="300"
                />
              </div>

              <div className="form-group">
                <label htmlFor="health_check_interval_seconds" className="form-label">Health Check Interval (seconds)</label>
                <input
                  type="number"
                  id="health_check_interval_seconds"
                  className="form-input"
                  value={formData.health_check_interval_seconds}
                  onChange={(e) => setFormData(prev => ({ ...prev, health_check_interval_seconds: parseInt(e.target.value) }))}
                  min="60"
                  max="3600"
                />
              </div>

              <div className="form-group full-width">
                <label className="form-label">
                  <input
                    type="checkbox"
                    className="form-checkbox"
                    checked={formData.is_default}
                    onChange={(e) => setFormData(prev => ({ ...prev, is_default: e.target.checked }))}
                    style={{ marginRight: '0.5rem' }}
                  />
                  Set as Default Backend
                </label>
              </div>
            </div>
          </div>

          <div className="modal-actions">
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Add Backend
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

// Backend Details Modal Component
const BackendDetailsModal = ({ backend, health, metrics, onClose, onUpdate, onDelete, formatNumber }) => {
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
      <div className="modal-content modal-xl" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>{backend.name}</h2>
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

export default InferenceBackendManagement;
