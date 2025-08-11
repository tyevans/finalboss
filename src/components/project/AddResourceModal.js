import React, { useState } from 'react';
import { X, Package, FileText, Link, Database, Code } from 'lucide-react';
import apiClient from '../../api';
import './AddResourceModal.css';

const AddResourceModal = ({ isOpen, onClose, projectId, onResourceAdded }) => {
  const [resourceData, setResourceData] = useState({
    name: '',
    resource_type: 'document',
    description: '',
    content: '',
    url: '',
    visibility: 'project',
    metadata: {}
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const resourceTypes = [
    { value: 'document', label: 'Document', icon: FileText },
    { value: 'api', label: 'API Endpoint', icon: Link },
    { value: 'database', label: 'Database', icon: Database },
    { value: 'code', label: 'Code Repository', icon: Code },
    { value: 'file', label: 'File', icon: Package },
    { value: 'other', label: 'Other', icon: Package }
  ];

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setResourceData(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!resourceData.name.trim()) {
      setError('Resource name is required');
      return;
    }

    try {
      setLoading(true);
      setError(null);

      // Create the resource
      const newResource = await apiClient.projects.createProjectResource(projectId, {
        name: resourceData.name,
        resource_type: resourceData.resource_type,
        description: resourceData.description,
        content: resourceData.content || undefined,
        url: resourceData.url || undefined,
        visibility: resourceData.visibility,
        metadata: resourceData.metadata
      });

      // Notify parent component
      if (onResourceAdded) {
        onResourceAdded(newResource);
      }

      // Close modal and reset
      onClose();
      setResourceData({
        name: '',
        resource_type: 'document',
        description: '',
        content: '',
        url: '',
        visibility: 'project',
        metadata: {}
      });
    } catch (err) {
      setError(err.message || 'Failed to create resource');
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  const SelectedIcon = resourceTypes.find(rt => rt.value === resourceData.resource_type)?.icon || Package;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content add-resource-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2 className="modal-title">
            <Package className="modal-icon" />
            Add Resource to Project
          </h2>
          <button onClick={onClose} className="modal-close-btn">
            <X className="icon" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="modal-body">
          {error && (
            <div className="error-message">
              {error}
            </div>
          )}

          <div className="form-group">
            <label htmlFor="name">Resource Name *</label>
            <input
              type="text"
              id="name"
              name="name"
              value={resourceData.name}
              onChange={handleInputChange}
              placeholder="Enter resource name"
              className="form-input"
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="resource_type">Resource Type</label>
            <div className="resource-type-grid">
              {resourceTypes.map(type => {
                const Icon = type.icon;
                return (
                  <button
                    key={type.value}
                    type="button"
                    className={`resource-type-btn ${resourceData.resource_type === type.value ? 'selected' : ''}`}
                    onClick={() => setResourceData(prev => ({ ...prev, resource_type: type.value }))}
                  >
                    <Icon className="resource-type-icon" />
                    <span>{type.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="description">Description</label>
            <textarea
              id="description"
              name="description"
              value={resourceData.description}
              onChange={handleInputChange}
              placeholder="Describe this resource..."
              className="form-textarea"
              rows="3"
            />
          </div>

          {(resourceData.resource_type === 'api' || resourceData.resource_type === 'code') && (
            <div className="form-group">
              <label htmlFor="url">URL</label>
              <input
                type="url"
                id="url"
                name="url"
                value={resourceData.url}
                onChange={handleInputChange}
                placeholder="https://example.com/api"
                className="form-input"
              />
            </div>
          )}

          {(resourceData.resource_type === 'document' || resourceData.resource_type === 'file') && (
            <div className="form-group">
              <label htmlFor="content">Content</label>
              <textarea
                id="content"
                name="content"
                value={resourceData.content}
                onChange={handleInputChange}
                placeholder="Enter content or paste text here..."
                className="form-textarea"
                rows="5"
              />
            </div>
          )}

          <div className="form-group">
            <label htmlFor="visibility">Visibility</label>
            <select
              id="visibility"
              name="visibility"
              value={resourceData.visibility}
              onChange={handleInputChange}
              className="form-select"
            >
              <option value="project">Project Only</option>
              <option value="organization">Organization Wide</option>
              <option value="private">Private</option>
              <option value="public">Public</option>
            </select>
          </div>

          <div className="resource-preview">
            <div className="preview-header">
              <SelectedIcon className="preview-icon" />
              <div className="preview-info">
                <span className="preview-name">{resourceData.name || 'Resource Name'}</span>
                <span className="preview-type">{resourceData.resource_type}</span>
              </div>
            </div>
            {resourceData.description && (
              <p className="preview-description">{resourceData.description}</p>
            )}
          </div>
        </form>

        <div className="modal-footer">
          <button type="button" onClick={onClose} className="btn btn-secondary">
            Cancel
          </button>
          <button
            type="submit"
            onClick={handleSubmit}
            disabled={loading || !resourceData.name.trim()}
            className="btn btn-primary"
          >
            {loading ? 'Creating...' : 'Create Resource'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default AddResourceModal;