import React, { useState } from 'react';

const ProjectDetailsModal = ({ project, health, metrics, onClose, onStart, onStop, onUpdate, onDelete }) => {
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState({
    name: project.name,
    description: project.description || '',
    version: project.version || '1.0.0',
    deployment_environment: project.deployment_environment
  });

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const formatNumber = (num) => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return num ? num.toString() : '0';
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'active': return 'status-active';
      case 'draft': return 'status-inactive';
      case 'initializing': return 'status-starting';
      case 'paused': return 'status-paused';
      case 'stopped': return 'status-stopped';
      case 'error': return 'status-error';
      case 'archived': return 'status-inactive';
      default: return 'status-inactive';
    }
  };

  const handleSave = () => {
    onUpdate(project.id, formData);
    setIsEditing(false);
  };

  const handleStart = () => {
    onStart(project.id);
  };

  const handleStop = () => {
    onStop(project.id);
  };

  const handleDelete = () => {
    onDelete(project.id);
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-xl" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>{project.name}</h2>
            <div className="flex items-center gap-2 mt-2">
              <span className="card-badge card-badge-primary">{project.deployment_environment}</span>
              <span className={`status-badge ${getStatusColor(project.status)}`}>
                {project.status}
              </span>
              {project.version && (
                <span className="card-badge card-badge-secondary">v{project.version}</span>
              )}
            </div>
          </div>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>
        
        <div className="modal-body">
          <div className="modal-grid modal-grid-cols-2">
            {/* Project Information */}
            <div className="modal-section">
              <h3 className="modal-section-title">Project Information</h3>
              
              {isEditing ? (
                <div className="modal-form-group">
                  <label className="form-label">Name</label>
                  <input
                    type="text"
                    className="form-input"
                    value={formData.name}
                    onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                  />
                </div>
              ) : (
                <div className="info-item">
                  <span className="info-label">Name:</span>
                  <span className="info-value">{project.name}</span>
                </div>
              )}

              <div className="info-item">
                <span className="info-label">Slug:</span>
                <span className="info-value">{project.slug}</span>
              </div>

              <div className="info-item">
                <span className="info-label">Status:</span>
                <span className={`status-badge ${getStatusColor(project.status)}`}>
                  {project.status}
                </span>
              </div>

              {isEditing ? (
                <div className="modal-form-group">
                  <label className="form-label">Version</label>
                  <input
                    type="text"
                    className="form-input"
                    value={formData.version}
                    onChange={(e) => setFormData(prev => ({ ...prev, version: e.target.value }))}
                  />
                </div>
              ) : (
                <div className="info-item">
                  <span className="info-label">Version:</span>
                  <span className="info-value">{project.version || 'N/A'}</span>
                </div>
              )}

              {isEditing ? (
                <div className="modal-form-group">
                  <label className="form-label">Environment</label>
                  <select
                    className="form-select"
                    value={formData.deployment_environment}
                    onChange={(e) => setFormData(prev => ({ ...prev, deployment_environment: e.target.value }))}
                  >
                    <option value="development">Development</option>
                    <option value="staging">Staging</option>
                    <option value="production">Production</option>
                  </select>
                </div>
              ) : (
                <div className="info-item">
                  <span className="info-label">Environment:</span>
                  <span className="info-value">{project.deployment_environment}</span>
                </div>
              )}

              {isEditing ? (
                <div className="modal-form-group">
                  <label className="form-label">Description</label>
                  <textarea
                    className="form-input"
                    value={formData.description}
                    onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                    rows="3"
                  />
                </div>
              ) : (
                <div className="info-item">
                  <span className="info-label">Description:</span>
                  <span className="info-value">{project.description || 'No description'}</span>
                </div>
              )}

              <div className="info-item">
                <span className="info-label">Created:</span>
                <span className="info-value">{formatDate(project.created_at)}</span>
              </div>

              {project.updated_at && (
                <div className="info-item">
                  <span className="info-label">Updated:</span>
                  <span className="info-value">{formatDate(project.updated_at)}</span>
                </div>
              )}
            </div>

            {/* Statistics */}
            <div className="modal-section">
              <h3 className="modal-section-title">Statistics</h3>
              
              <div className="stats-grid grid-cols-2">
                <div className="stat-card">
                  <div className="stat-value">{project.agent_count || 0}</div>
                  <div className="stat-label">Agents</div>
                </div>
                <div className="stat-card">
                  <div className="stat-value">{project.resource_count || 0}</div>
                  <div className="stat-label">Resources</div>
                </div>
                <div className="stat-card">
                  <div className="stat-value">{formatNumber(project.total_requests || 0)}</div>
                  <div className="stat-label">Total Requests</div>
                </div>
                <div className="stat-card">
                  <div className="stat-value">
                    {project.total_uptime_minutes 
                      ? `${Math.round(project.total_uptime_minutes / 60)}h`
                      : '0h'
                    }
                  </div>
                  <div className="stat-label">Uptime</div>
                </div>
              </div>

              {/* Health Information */}
              {health && (
                <div className="mt-6">
                  <h4 className="modal-subsection-title">Health Status</h4>
                  <div className="info-item">
                    <span className="info-label">Status:</span>
                    <span className={`status-badge ${health.is_healthy ? 'status-active' : 'status-error'}`}>
                      {health.is_healthy ? 'Healthy' : 'Unhealthy'}
                    </span>
                  </div>
                  {health.last_check_at && (
                    <div className="info-item">
                      <span className="info-label">Last Check:</span>
                      <span className="info-value">{formatDate(health.last_check_at)}</span>
                    </div>
                  )}
                  {health.error_message && (
                    <div className="info-item">
                      <span className="info-label">Error:</span>
                      <span className="info-value text-danger">{health.error_message}</span>
                    </div>
                  )}
                </div>
              )}

              {/* Metrics Information */}
              {metrics && (
                <div className="mt-6">
                  <h4 className="modal-subsection-title">Performance Metrics</h4>
                  {metrics.average_response_time_ms && (
                    <div className="info-item">
                      <span className="info-label">Avg Response Time:</span>
                      <span className="info-value">{metrics.average_response_time_ms}ms</span>
                    </div>
                  )}
                  {metrics.success_rate && (
                    <div className="info-item">
                      <span className="info-label">Success Rate:</span>
                      <span className="info-value">{(metrics.success_rate * 100).toFixed(1)}%</span>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>

        <div className="modal-actions">
          {isEditing ? (
            <>
              <button className="btn btn-secondary" onClick={() => setIsEditing(false)}>
                Cancel
              </button>
              <button className="btn btn-primary" onClick={handleSave}>
                Save Changes
              </button>
            </>
          ) : (
            <>
              <button className="btn btn-danger" onClick={handleDelete}>
                Delete
              </button>
              {project.status === 'stopped' || project.status === 'draft' ? (
                <button className="btn btn-success" onClick={handleStart}>
                  Start Project
                </button>
              ) : project.status === 'active' ? (
                <button className="btn btn-warning" onClick={handleStop}>
                  Stop Project
                </button>
              ) : null}
              <button className="btn btn-secondary" onClick={() => setIsEditing(true)}>
                Edit
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default ProjectDetailsModal;
