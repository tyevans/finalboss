import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';

const CreateProjectModal = ({ onClose, onCreate, currentOrganization }) => {
  const [formData, setFormData] = useState({
    name: '',
    slug: '',
    description: '',
    project_type: 'custom',
    version: '1.0.0',
    deployment_environment: 'development',
    auto_start: false
  });

  const deploymentEnvironments = ['development', 'staging', 'production'];

  // Project types available for creation
  const projectTypes = [
    { value: '2d_world', label: '2D World', description: '2D world with canvas rendering' },
    { value: 'chat_bot', label: 'Chat Bot', description: 'Conversational bot interface' },
    { value: 'event_processor', label: 'Event Processor', description: 'Async event processing system' },
    { value: 'web_app', label: 'Web App', description: 'Web application project' },
    { value: 'api_service', label: 'API Service', description: 'REST/GraphQL API service' },
    { value: 'data_pipeline', label: 'Data Pipeline', description: 'Data processing pipeline' },
    { value: 'game', label: 'Game', description: 'Game development project' },
    { value: 'workflow', label: 'Workflow', description: 'Workflow automation' },
    { value: 'custom', label: 'Custom', description: 'Custom project type' }
  ];

  const handleSubmit = (e) => {
    e.preventDefault();
    
    // Generate slug from name if not provided
    const slug = formData.slug || formData.name.toLowerCase().replace(/[^a-z0-9]/g, '-');
    
    onCreate({
      ...formData,
      slug
    });
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Add Project</h2>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>
        
        <form onSubmit={handleSubmit}>
          <div className="modal-body">
            <div className="modal-grid modal-grid-cols-2">
              <div className="modal-form-group">
                <label htmlFor="name" className="form-label">Project Name *</label>
                <input
                  type="text"
                  id="name"
                  className="form-input"
                  value={formData.name}
                  onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                  required
                  placeholder="My Awesome Project"
                />
              </div>

              <div className="modal-form-group">
                <label htmlFor="slug" className="form-label">Slug</label>
                <input
                  type="text"
                  id="slug"
                  className="form-input"
                  value={formData.slug}
                  onChange={(e) => setFormData(prev => ({ ...prev, slug: e.target.value }))}
                  placeholder="auto-generated-from-name"
                />
              </div>

              <div className="modal-form-group">
                <label htmlFor="project_type" className="form-label">Project Type *</label>
                <select
                  id="project_type"
                  className="form-select"
                  value={formData.project_type}
                  onChange={(e) => setFormData(prev => ({ ...prev, project_type: e.target.value }))}
                  required
                >
                  {projectTypes.map(type => (
                    <option key={type.value} value={type.value}>
                      {type.label} - {type.description}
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

              <div className="modal-form-group full-width">
                <label htmlFor="description" className="form-label">Description</label>
                <textarea
                  id="description"
                  className="form-input"
                  value={formData.description}
                  onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                  placeholder="What does this project do?"
                  rows="3"
                />
              </div>

              <div className="modal-form-group">
                <label htmlFor="deployment_environment" className="form-label">Environment</label>
                <select
                  id="deployment_environment"
                  className="form-select"
                  value={formData.deployment_environment}
                  onChange={(e) => setFormData(prev => ({ ...prev, deployment_environment: e.target.value }))}
                >
                  {deploymentEnvironments.map(env => (
                    <option key={env} value={env}>
                      {env.charAt(0).toUpperCase() + env.slice(1)}
                    </option>
                  ))}
                </select>
              </div>

              <div className="modal-form-group">
                <label className="form-label">
                  <input
                    type="checkbox"
                    className="form-checkbox mr-2"
                    checked={formData.auto_start}
                    onChange={(e) => setFormData(prev => ({ ...prev, auto_start: e.target.checked }))}
                  />
                  Auto-start project after creation
                </label>
              </div>
            </div>
          </div>

          <div className="modal-actions">
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Add Project
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default CreateProjectModal;
