import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';
import AgentToolsModal from './AgentToolsModal';
import AgentToolsCard from './AgentToolsCard';

const AgentDetailsModal = ({ agent, health, metrics, onClose, onStatusChange, onDelete, onQueryAgent, currentOrganization }) => {
  const [inferenceBackends, setInferenceBackends] = useState([]);
  const [assignedBackend, setAssignedBackend] = useState(null);
  const [updating, setUpdating] = useState(false);
  const [showToolsModal, setShowToolsModal] = useState(false);
  const [toolsUpdated, setToolsUpdated] = useState(0);

  useEffect(() => {
    if (currentOrganization) {
      loadInferenceBackends();
    }
  }, [currentOrganization]);

  useEffect(() => {
    if (agent.inference_backend_id && inferenceBackends.length > 0) {
      const backend = inferenceBackends.find(b => b.id === agent.inference_backend_id);
      setAssignedBackend(backend);
    }
  }, [agent.inference_backend_id, inferenceBackends]);

  const loadInferenceBackends = async () => {
    try {
      const backends = await apiClient.getInferenceBackends({
        organization_id: currentOrganization.id
      });
      setInferenceBackends(backends);
    } catch (err) {
      console.error('Failed to load inference backends:', err);
    }
  };

  const handleBackendChange = async (backendId) => {
    setUpdating(true);
    try {
      const updateData = {
        inference_backend_id: backendId || null
      };
      await apiClient.updateAgent(agent.id, updateData);
      
      // Update local state
      const newBackend = backendId ? inferenceBackends.find(b => b.id === backendId) : null;
      setAssignedBackend(newBackend);
      
      // You might want to trigger a parent component refresh here
      // onUpdate?.(agent.id, updateData);
    } catch (err) {
      console.error('Failed to update agent backend:', err);
      alert('Failed to update backend assignment');
    } finally {
      setUpdating(false);
    }
  };
  const handleToolsUpdate = () => {
    setToolsUpdated(prev => prev + 1);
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

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="modal-header-info">
            <h2>{agent.name}</h2>
            <div className="agent-slug-badge">
              {agent.slug}
            </div>
          </div>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>
        <div className="modal-body">
          <div className="modal-grid modal-grid-cols-1 gap-6">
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
                <div className="modal-detail-item full-width">
                  <label>Description:</label>
                  <div className="agent-description-display">
                    {agent.description}
                  </div>
                </div>
              )}
            </div>

            <div className="modal-section">
              <h3 className="modal-section-title">
                Assigned Tools
                <button 
                  className="btn btn-secondary btn-sm ml-auto"
                  onClick={() => setShowToolsModal(true)}
                  style={{ marginLeft: 'auto' }}
                >
                  Manage Tools
                </button>
              </h3>
              <AgentToolsCard 
                agent={agent} 
                currentOrganization={currentOrganization}
                key={toolsUpdated} // Force re-render when tools are updated
              />
            </div>

            <div className="modal-section">
              <h3 className="modal-section-title">Inference Backend</h3>
              <div className="modal-details-grid">
                <div className="modal-detail-item full-width">
                  <label>Assigned Backend:</label>
                  <div className="flex items-center gap-3 mt-2">
                    <select
                      value={agent.inference_backend_id || ''}
                      onChange={(e) => handleBackendChange(e.target.value)}
                      className="form-select flex-1"
                      disabled={updating}
                    >
                      <option value="">No Default Backend</option>
                      {inferenceBackends.map(backend => (
                        <option key={backend.id} value={backend.id}>
                          {backend.name} ({backend.backend_type}) - {backend.status}
                        </option>
                      ))}
                    </select>
                    {updating && <span className="text-sm text-neutral-400">Updating...</span>}
                  </div>
                  {assignedBackend && (
                    <div className="mt-2 p-3 bg-glass-bg border border-glass-border rounded-md">
                      <div className="text-sm">
                        <strong>Current:</strong> {assignedBackend.name} ({assignedBackend.backend_type})
                        <br />
                        <span className="text-neutral-400">Status: {assignedBackend.status}</span>
                      </div>
                    </div>
                  )}
                  <div className="form-help mt-1">
                    Set a default backend for this agent. Can be overridden during queries.
                  </div>
                </div>
              </div>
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
                      <span className="text-error font-family-mono bg-error-bg p-2 rounded-md text-xs border border-error-border block">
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
          <div className="flex gap-3">
            <button 
              className="btn btn-accent"
              onClick={() => onQueryAgent(agent)}
              disabled={agent.status !== 'active'}
            >
              Query Agent
            </button>
            <button 
              className="btn btn-danger"
              onClick={() => onDelete(agent.id)}
            >
              Delete Agent
            </button>
            <button className="btn btn-secondary" onClick={onClose}>
              Close
            </button>
          </div>
        </div>
        
        {showToolsModal && (
          <AgentToolsModal
            agent={agent}
            currentOrganization={currentOrganization}
            onClose={() => setShowToolsModal(false)}
            onUpdate={handleToolsUpdate}
          />
        )}
      </div>
    </div>
  );
};

export default AgentDetailsModal;
