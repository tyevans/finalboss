import React, { useState } from 'react';
import apiClient from '../../api';

const MCPServerDetailsModal = ({ server, onClose, onUpdate }) => {
  const [editing, setEditing] = useState(false);
  const [formData, setFormData] = useState({
    name: server.name,
    description: server.description || '',
    base_url: server.base_url,
    timeout_seconds: server.timeout_seconds,
    max_retries: server.max_retries,
    is_enabled: server.is_enabled
  });
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(null);

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const handleSave = async () => {
    setSaving(true);
    setError(null);

    try {
      const updatedServer = await apiClient.mcp.updateMCPServer(server.id, formData);
      onUpdate(updatedServer);
      setEditing(false);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update server');
    } finally {
      setSaving(false);
    }
  };

  const handleCancel = () => {
    setFormData({
      name: server.name,
      description: server.description || '',
      base_url: server.base_url,
      timeout_seconds: server.timeout_seconds,
      max_retries: server.max_retries,
      is_enabled: server.is_enabled
    });
    setEditing(false);
    setError(null);
  };

  const formatDate = (dateString) => {
    return dateString 
      ? new Date(dateString).toLocaleString()
      : 'Never';
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>{server.name} Details</h2>
          <button className="modal-close" onClick={onClose}>&times;</button>
        </div>

        <div className="modal-body">
          {editing ? (
            <form className="server-edit-form">
              <div className="form-group">
                <label>Name</label>
                <input
                  type="text"
                  name="name"
                  value={formData.name}
                  onChange={handleInputChange}
                  required
                />
              </div>

              <div className="form-group">
                <label>Description</label>
                <textarea
                  name="description"
                  value={formData.description}
                  onChange={handleInputChange}
                  rows={3}
                />
              </div>

              <div className="form-group">
                <label>Base URL</label>
                <input
                  type="url"
                  name="base_url"
                  value={formData.base_url}
                  onChange={handleInputChange}
                  required
                />
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label>Timeout (seconds)</label>
                  <input
                    type="number"
                    name="timeout_seconds"
                    value={formData.timeout_seconds}
                    onChange={handleInputChange}
                    min="1"
                    max="300"
                  />
                </div>

                <div className="form-group">
                  <label>Max Retries</label>
                  <input
                    type="number"
                    name="max_retries"
                    value={formData.max_retries}
                    onChange={handleInputChange}
                    min="0"
                    max="10"
                  />
                </div>
              </div>

              <div className="form-group">
                <label className="checkbox-label">
                  <input
                    type="checkbox"
                    name="is_enabled"
                    checked={formData.is_enabled}
                    onChange={handleInputChange}
                  />
                  Enable Server
                </label>
              </div>

              {error && (
                <div className="error-message">
                  {error}
                </div>
              )}
            </form>
          ) : (
            <div className="server-details">
              <div className="details-section">
                <h3>Basic Information</h3>
                <div className="detail-grid">
                  <div className="detail-item">
                    <span className="label">Name:</span>
                    <span className="value">{server.name}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Slug:</span>
                    <span className="value">{server.slug}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Description:</span>
                    <span className="value">{server.description || 'No description'}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Vendor:</span>
                    <span className="value">{server.vendor || 'Unknown'}</span>
                  </div>
                </div>
              </div>

              <div className="details-section">
                <h3>Connection Settings</h3>
                <div className="detail-grid">
                  <div className="detail-item">
                    <span className="label">Base URL:</span>
                    <span className="value code">{server.base_url}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Transport:</span>
                    <span className="value">{server.transport}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Auth Type:</span>
                    <span className="value">{server.auth_type}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Timeout:</span>
                    <span className="value">{server.timeout_seconds}s</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Max Retries:</span>
                    <span className="value">{server.max_retries}</span>
                  </div>
                </div>
              </div>

              <div className="details-section">
                <h3>Status & Health</h3>
                <div className="detail-grid">
                  <div className="detail-item">
                    <span className="label">Status:</span>
                    <span className={`value status-badge ${server.status}`}>
                      {server.status}
                    </span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Enabled:</span>
                    <span className="value">{server.is_enabled ? 'Yes' : 'No'}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Last Health Check:</span>
                    <span className="value">{formatDate(server.last_health_check)}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Last Connected:</span>
                    <span className="value">{formatDate(server.last_connected_at)}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Consecutive Failures:</span>
                    <span className="value">{server.consecutive_failures}</span>
                  </div>
                </div>
              </div>

              <div className="details-section">
                <h3>Tools & Discovery</h3>
                <div className="detail-grid">
                  <div className="detail-item">
                    <span className="label">Discovered Tools:</span>
                    <span className="value">{server.discovered_tool_count}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Last Discovery:</span>
                    <span className="value">{formatDate(server.last_tool_discovery)}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Auto Discovery:</span>
                    <span className="value">{server.auto_discover_tools ? 'Yes' : 'No'}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Supports Tools:</span>
                    <span className="value">{server.supports_tools ? 'Yes' : 'No'}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Supports Resources:</span>
                    <span className="value">{server.supports_resources ? 'Yes' : 'No'}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Supports Prompts:</span>
                    <span className="value">{server.supports_prompts ? 'Yes' : 'No'}</span>
                  </div>
                </div>
              </div>

              <div className="details-section">
                <h3>Usage Statistics</h3>
                <div className="detail-grid">
                  <div className="detail-item">
                    <span className="label">Total Requests:</span>
                    <span className="value">{server.total_requests}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Successful Requests:</span>
                    <span className="value">{server.successful_requests}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Failed Requests:</span>
                    <span className="value">{server.failed_requests}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Success Rate:</span>
                    <span className="value">{server.success_rate ? server.success_rate.toFixed(1) : 0}%</span>
                  </div>
                </div>
              </div>

              <div className="details-section">
                <h3>Metadata</h3>
                <div className="detail-grid">
                  <div className="detail-item">
                    <span className="label">Created:</span>
                    <span className="value">{formatDate(server.created_at)}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Last Updated:</span>
                    <span className="value">{formatDate(server.updated_at)}</span>
                  </div>
                  <div className="detail-item">
                    <span className="label">Shared:</span>
                    <span className="value">{server.is_shared ? 'Yes' : 'No'}</span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        <div className="modal-footer">
          {editing ? (
            <>
              <button 
                type="button" 
                className="btn btn-secondary"
                onClick={handleCancel}
                disabled={saving}
              >
                Cancel
              </button>
              <button 
                type="button"
                className={`btn btn-primary ${saving ? 'loading' : ''}`}
                onClick={handleSave}
                disabled={saving}
              >
                {saving ? 'Saving...' : 'Save Changes'}
              </button>
            </>
          ) : (
            <>
              <button 
                type="button" 
                className="btn btn-secondary"
                onClick={onClose}
              >
                Close
              </button>
              <button 
                type="button"
                className="btn btn-primary"
                onClick={() => setEditing(true)}
              >
                Edit Server
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default MCPServerDetailsModal;