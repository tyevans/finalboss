import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';

const CreateAgentModal = ({ onClose, onCreate, agentTypes, currentOrganization }) => {
  const [formData, setFormData] = useState({
    name: '',
    slug: '',
    description: '',
    agent_type: 'conversational',
    version: '1.0.0',
    max_memory_mb: 1024,
    max_cpu_cores: 1,
    max_concurrent_tasks: 10,
    deployment_environment: 'development',
    auto_restart: true,
    inference_backend_id: ''
  });
  const [inferenceBackends, setInferenceBackends] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (currentOrganization) {
      loadInferenceBackends();
    }
  }, [currentOrganization]);

  const loadInferenceBackends = async () => {
    try {
      const backends = await apiClient.getInferenceBackends({
        organization_id: currentOrganization.id,
        status: 'active'
      });
      setInferenceBackends(backends);
    } catch (err) {
      console.error('Failed to load inference backends:', err);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    setLoading(true);
    
    // Clean up form data before submission
    const cleanFormData = { ...formData };
    if (!cleanFormData.inference_backend_id) {
      delete cleanFormData.inference_backend_id;
    }
    
    onCreate(cleanFormData).finally(() => setLoading(false));
  };

  const generateSlug = (name) => {
    return name.toLowerCase()
      .replace(/[^\w\s-]/g, '')
      .replace(/[\s_-]+/g, '-')
      .replace(/^-+|-+$/g, '');
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Create New Agent</h2>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>
        <form className="modal-form modal-body" onSubmit={handleSubmit}>
          <div className="modal-grid modal-grid-cols-2">
            <div className="modal-form-group">
              <label htmlFor="name" className="form-label">Agent Name *</label>
              <input
                type="text"
                id="name"
                className="form-input"
                value={formData.name}
                onChange={(e) => {
                  const name = e.target.value;
                  setFormData(prev => ({
                    ...prev,
                    name,
                    slug: generateSlug(name)
                  }));
                }}
                required
                placeholder="My Awesome Agent"
              />
            </div>

            <div className="modal-form-group">
              <label htmlFor="slug" className="form-label">Slug *</label>
              <input
                type="text"
                id="slug"
                className="form-input"
                value={formData.slug}
                onChange={(e) => setFormData(prev => ({ ...prev, slug: e.target.value }))}
                required
                pattern="^[a-z0-9-]+$"
                placeholder="my-awesome-agent"
              />
              <div className="form-help">Lowercase letters, numbers, and hyphens only</div>
            </div>

            <div className="modal-form-group full-width">
              <label htmlFor="description" className="form-label">Description</label>
              <textarea
                id="description"
                className="form-input"
                value={formData.description}
                onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                placeholder="What does this agent do?"
                rows="3"
              />
            </div>

            <div className="modal-form-group">
              <label htmlFor="agent_type" className="form-label">Agent Type</label>
              <select
                id="agent_type"
                className="form-select"
                value={formData.agent_type}
                onChange={(e) => setFormData(prev => ({ ...prev, agent_type: e.target.value }))}
              >
                {agentTypes.map(type => (
                  <option key={type} value={type}>
                    {type.charAt(0).toUpperCase() + type.slice(1).replace('_', ' ')}
                  </option>
                ))}
              </select>
            </div>

            <div className="modal-form-group">
              <label htmlFor="version" className="form-label">Version</label>
              <input
                type="text"
                id="version"
                className="form-input"
                value={formData.version}
                onChange={(e) => setFormData(prev => ({ ...prev, version: e.target.value }))}
                placeholder="1.0.0"
              />
            </div>

            <div className="modal-form-group">
              <label htmlFor="inference_backend_id" className="form-label">Inference Backend</label>
              <select
                id="inference_backend_id"
                className="form-select"
                value={formData.inference_backend_id}
                onChange={(e) => setFormData(prev => ({ ...prev, inference_backend_id: e.target.value }))}
              >
                <option value="">No Default Backend (Choose at query time)</option>
                {inferenceBackends.map(backend => (
                  <option key={backend.id} value={backend.id}>
                    {backend.name} ({backend.backend_type})
                  </option>
                ))}
              </select>
              <div className="form-help">Optional: Set a default backend for this agent</div>
            </div>

            <div className="modal-form-group">
              <label htmlFor="max_memory_mb" className="form-label">Max Memory (MB)</label>
              <input
                type="number"
                id="max_memory_mb"
                className="form-input"
                value={formData.max_memory_mb}
                onChange={(e) => setFormData(prev => ({ ...prev, max_memory_mb: parseInt(e.target.value) }))}
                min="128"
                max="32768"
              />
              <div className="form-help">128 MB - 32 GB</div>
            </div>

            <div className="modal-form-group">
              <label htmlFor="max_cpu_cores" className="form-label">Max CPU Cores</label>
              <input
                type="number"
                id="max_cpu_cores"
                className="form-input"
                value={formData.max_cpu_cores}
                onChange={(e) => setFormData(prev => ({ ...prev, max_cpu_cores: parseInt(e.target.value) }))}
                min="1"
                max="32"
              />
              <div className="form-help">1 - 32 cores</div>
            </div>

            <div className="modal-form-group">
              <label htmlFor="max_concurrent_tasks" className="form-label">Max Concurrent Tasks</label>
              <input
                type="number"
                id="max_concurrent_tasks"
                className="form-input"
                value={formData.max_concurrent_tasks}
                onChange={(e) => setFormData(prev => ({ ...prev, max_concurrent_tasks: parseInt(e.target.value) }))}
                min="1"
                max="1000"
              />
              <div className="form-help">1 - 1000 tasks</div>
            </div>

            <div className="modal-form-group">
              <label htmlFor="deployment_environment" className="form-label">Environment</label>
              <select
                id="deployment_environment"
                className="form-select"
                value={formData.deployment_environment}
                onChange={(e) => setFormData(prev => ({ ...prev, deployment_environment: e.target.value }))}
              >
                <option value="development">Development</option>
                <option value="staging">Staging</option>
                <option value="production">Production</option>
              </select>
            </div>

            <div className="modal-form-group flex items-center gap-2">
              <input
                type="checkbox"
                id="auto_restart"
                className="form-checkbox"
                checked={formData.auto_restart}
                onChange={(e) => setFormData(prev => ({ ...prev, auto_restart: e.target.checked }))}
              />
              <label htmlFor="auto_restart" className="form-label">
                Auto Restart
              </label>
            </div>
          </div>

          <div className="modal-actions">
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button 
              type="submit" 
              className="btn btn-primary"
              disabled={loading}
            >
              {loading ? 'Creating...' : 'Create Agent'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default CreateAgentModal;
