import React, { useState } from 'react';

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
  const [creating, setCreating] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    setCreating(true);
    onCreate(formData).finally(() => setCreating(false));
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
              <div className="modal-form-group">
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

              <div className="modal-form-group">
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

              <div className="modal-form-group full-width">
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

              <div className="modal-form-group">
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

              <div className="modal-form-group">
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

              <div className="modal-form-group">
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

              <div className="modal-form-group">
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

              <div className="modal-form-group full-width">
                <label className="form-label">
                  <input
                    type="checkbox"
                    className="form-checkbox mr-2"
                    checked={formData.is_default}
                    onChange={(e) => setFormData(prev => ({ ...prev, is_default: e.target.checked }))}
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
            <button 
              type="submit" 
              className="btn btn-primary"
              disabled={creating}
            >
              {creating ? 'Creating...' : 'Add Backend'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default CreateBackendModal;
