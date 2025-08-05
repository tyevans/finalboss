import React, { useState, useEffect } from 'react';
import { 
  Package, Plus, Upload, Download, Trash2, Edit3, 
  File, Image, Code, Database, Globe, Link,
  Calendar, User, Eye, EyeOff, Lock, Unlock
} from 'lucide-react';
import './ProjectResourcesManagement.css';

const ProjectResourcesManagement = ({ project, currentOrganization }) => {
  const [resources, setResources] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [selectedResource, setSelectedResource] = useState(null);
  const [filterType, setFilterType] = useState('');
  const [filterVisibility, setFilterVisibility] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  // Resource types and their icons
  const resourceTypes = [
    { value: 'document', label: 'Document', icon: File },
    { value: 'image', label: 'Image', icon: Image },
    { value: 'code', label: 'Code', icon: Code },
    { value: 'data', label: 'Data', icon: Database },
    { value: 'url', label: 'URL', icon: Globe },
    { value: 'api', label: 'API Endpoint', icon: Link }
  ];

  const visibilityOptions = [
    { value: 'public', label: 'Public', icon: Eye },
    { value: 'private', label: 'Private', icon: EyeOff },
    { value: 'restricted', label: 'Restricted', icon: Lock }
  ];

  useEffect(() => {
    if (project?.id) {
      loadResources();
    }
  }, [project]);

  const loadResources = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Mock data for now - replace with actual API call
      const mockResources = [
        {
          id: '1',
          name: 'Project Documentation',
          type: 'document',
          visibility: 'public',
          size: '2.4 MB',
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          created_by: 'John Doe',
          description: 'Main project documentation and guidelines'
        },
        {
          id: '2',
          name: 'API Configuration',
          type: 'code',
          visibility: 'private',
          size: '45 KB',
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString(),
          created_by: 'Jane Smith',
          description: 'API endpoints and configuration files'
        }
      ];
      
      setResources(mockResources);
    } catch (err) {
      setError(err.message || 'Failed to load resources');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateResource = async (resourceData) => {
    try {
      // Mock creation - replace with actual API call
      const newResource = {
        id: Date.now().toString(),
        ...resourceData,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
        created_by: 'Current User',
        size: '0 KB'
      };
      
      setResources(prev => [newResource, ...prev]);
      setShowCreateForm(false);
    } catch (err) {
      setError(err.message || 'Failed to create resource');
    }
  };

  const handleDeleteResource = async (resourceId) => {
    if (window.confirm('Are you sure you want to delete this resource?')) {
      try {
        setResources(prev => prev.filter(r => r.id !== resourceId));
      } catch (err) {
        setError(err.message || 'Failed to delete resource');
      }
    }
  };

  const getResourceIcon = (type) => {
    const resourceType = resourceTypes.find(rt => rt.value === type);
    return resourceType ? resourceType.icon : File;
  };

  const getVisibilityIcon = (visibility) => {
    const visibilityOption = visibilityOptions.find(vo => vo.value === visibility);
    return visibilityOption ? visibilityOption.icon : Eye;
  };

  const getVisibilityColor = (visibility) => {
    switch (visibility) {
      case 'public': return 'var(--color-success)';
      case 'private': return 'var(--color-warning)';
      case 'restricted': return 'var(--color-error)';
      default: return 'var(--color-neutral)';
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const filteredResources = resources.filter(resource => {
    const matchesSearch = !searchQuery || 
      resource.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      resource.description?.toLowerCase().includes(searchQuery.toLowerCase());
    
    const matchesType = !filterType || resource.type === filterType;
    const matchesVisibility = !filterVisibility || resource.visibility === filterVisibility;
    
    return matchesSearch && matchesType && matchesVisibility;
  });

  return (
    <div className="project-resources-management">
      <div className="resources-header">
        <div className="resources-header-info">
          <h2 className="resources-title">
            <Package className="title-icon" />
            Project Resources
          </h2>
          <p className="resources-description">
            Manage files, documents, and other resources for this project
          </p>
        </div>
        <div className="resources-header-actions">
          <button
            onClick={() => setShowCreateForm(true)}
            className="btn btn-primary"
          >
            <Plus className="btn-icon" />
            Add Resource
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="resources-filters">
        <div className="search-input-wrapper">
          <input
            type="text"
            placeholder="Search resources..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="search-input"
          />
        </div>
        <div className="filter-controls">
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="filter-select"
          >
            <option value="">All Types</option>
            {resourceTypes.map(type => (
              <option key={type.value} value={type.value}>
                {type.label}
              </option>
            ))}
          </select>
          <select
            value={filterVisibility}
            onChange={(e) => setFilterVisibility(e.target.value)}
            className="filter-select"
          >
            <option value="">All Visibility</option>
            {visibilityOptions.map(option => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Resources Grid */}
      {loading ? (
        <div className="loading-section">
          <div className="loading-spinner"></div>
          <p className="loading-text">Loading resources...</p>
        </div>
      ) : error ? (
        <div className="error-container">
          <div className="error-state-icon">⚠️</div>
          <h3 className="error-title">Failed to Load Resources</h3>
          <p className="error-message">{error}</p>
          <button onClick={loadResources} className="btn btn-primary">
            Try Again
          </button>
        </div>
      ) : filteredResources.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-icon">
            <Package />
          </div>
          <h3 className="empty-state-title">
            {searchQuery || filterType || filterVisibility ? 'No resources found' : 'No resources yet'}
          </h3>
          <p className="empty-state-description">
            {searchQuery || filterType || filterVisibility 
              ? 'Try adjusting your filters or search terms'
              : 'Add your first resource to get started'
            }
          </p>
          {!searchQuery && !filterType && !filterVisibility && (
            <button
              onClick={() => setShowCreateForm(true)}
              className="btn btn-primary"
            >
              <Plus className="btn-icon" />
              Add First Resource
            </button>
          )}
        </div>
      ) : (
        <div className="resources-grid">
          {filteredResources.map(resource => {
            const ResourceIcon = getResourceIcon(resource.type);
            const VisibilityIcon = getVisibilityIcon(resource.visibility);
            
            return (
              <div key={resource.id} className="resource-card">
                <div className="resource-header">
                  <div className="resource-icon">
                    <ResourceIcon className="icon" />
                  </div>
                  <div className="resource-visibility">
                    <VisibilityIcon 
                      className="visibility-icon"
                      style={{ color: getVisibilityColor(resource.visibility) }}
                    />
                  </div>
                </div>
                
                <div className="resource-content">
                  <h3 className="resource-name">{resource.name}</h3>
                  <p className="resource-description">
                    {resource.description || 'No description provided'}
                  </p>
                  
                  <div className="resource-meta">
                    <div className="resource-type">
                      {resourceTypes.find(t => t.value === resource.type)?.label || resource.type}
                    </div>
                    <div className="resource-size">{resource.size}</div>
                  </div>
                </div>
                
                <div className="resource-footer">
                  <div className="resource-timestamps">
                    <div className="timestamp">
                      <Calendar className="timestamp-icon" />
                      <span>{formatDate(resource.created_at)}</span>
                    </div>
                    <div className="created-by">
                      <User className="user-icon" />
                      <span>{resource.created_by}</span>
                    </div>
                  </div>
                  
                  <div className="resource-actions">
                    <button
                      onClick={() => setSelectedResource(resource)}
                      className="btn btn-secondary btn-sm"
                      title="Edit"
                    >
                      <Edit3 className="btn-icon" />
                    </button>
                    <button
                      className="btn btn-secondary btn-sm"
                      title="Download"
                    >
                      <Download className="btn-icon" />
                    </button>
                    <button
                      onClick={() => handleDeleteResource(resource.id)}
                      className="btn btn-warning btn-sm"
                      title="Delete"
                    >
                      <Trash2 className="btn-icon" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Create Resource Modal */}
      {showCreateForm && (
        <CreateResourceModal
          onClose={() => setShowCreateForm(false)}
          onCreate={handleCreateResource}
          resourceTypes={resourceTypes}
          visibilityOptions={visibilityOptions}
        />
      )}

      {/* Edit Resource Modal */}
      {selectedResource && (
        <EditResourceModal
          resource={selectedResource}
          onClose={() => setSelectedResource(null)}
          onUpdate={handleCreateResource}
          resourceTypes={resourceTypes}
          visibilityOptions={visibilityOptions}
        />
      )}
    </div>
  );
};

// Create Resource Modal Component
const CreateResourceModal = ({ onClose, onCreate, resourceTypes, visibilityOptions }) => {
  const [formData, setFormData] = useState({
    name: '',
    type: 'document',
    visibility: 'public',
    description: '',
    file: null
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    onCreate(formData);
  };

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <div className="modal-header">
          <h3 className="modal-title">Add New Resource</h3>
          <button onClick={onClose} className="modal-close">×</button>
        </div>
        
        <form onSubmit={handleSubmit} className="modal-body">
          <div className="form-group">
            <label className="form-label">Resource Name</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              className="form-input"
              required
            />
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label className="form-label">Type</label>
              <select
                value={formData.type}
                onChange={(e) => setFormData(prev => ({ ...prev, type: e.target.value }))}
                className="form-select"
              >
                {resourceTypes.map(type => (
                  <option key={type.value} value={type.value}>
                    {type.label}
                  </option>
                ))}
              </select>
            </div>
            
            <div className="form-group">
              <label className="form-label">Visibility</label>
              <select
                value={formData.visibility}
                onChange={(e) => setFormData(prev => ({ ...prev, visibility: e.target.value }))}
                className="form-select"
              >
                {visibilityOptions.map(option => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
          
          <div className="form-group">
            <label className="form-label">Description</label>
            <textarea
              value={formData.description}
              onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
              className="form-textarea"
              rows="3"
            />
          </div>
          
          <div className="form-group">
            <label className="form-label">File Upload</label>
            <div className="file-upload-area">
              <Upload className="upload-icon" />
              <p>Click to upload or drag and drop</p>
              <input
                type="file"
                onChange={(e) => setFormData(prev => ({ ...prev, file: e.target.files[0] }))}
                className="file-input"
              />
            </div>
          </div>
        </form>
        
        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-secondary">
            Cancel
          </button>
          <button onClick={handleSubmit} className="btn btn-primary">
            <Plus className="btn-icon" />
            Add Resource
          </button>
        </div>
      </div>
    </div>
  );
};

// Edit Resource Modal Component  
const EditResourceModal = ({ resource, onClose, onUpdate, resourceTypes, visibilityOptions }) => {
  const [formData, setFormData] = useState({
    name: resource.name,
    type: resource.type,
    visibility: resource.visibility,
    description: resource.description || ''
  });

  const handleSubmit = (e) => {
    e.preventDefault();
    onUpdate({ ...resource, ...formData });
    onClose();
  };

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <div className="modal-header">
          <h3 className="modal-title">Edit Resource</h3>
          <button onClick={onClose} className="modal-close">×</button>
        </div>
        
        <form onSubmit={handleSubmit} className="modal-body">
          <div className="form-group">
            <label className="form-label">Resource Name</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
              className="form-input"
              required
            />
          </div>
          
          <div className="form-row">
            <div className="form-group">
              <label className="form-label">Type</label>
              <select
                value={formData.type}
                onChange={(e) => setFormData(prev => ({ ...prev, type: e.target.value }))}
                className="form-select"
              >
                {resourceTypes.map(type => (
                  <option key={type.value} value={type.value}>
                    {type.label}
                  </option>
                ))}
              </select>
            </div>
            
            <div className="form-group">
              <label className="form-label">Visibility</label>
              <select
                value={formData.visibility}
                onChange={(e) => setFormData(prev => ({ ...prev, visibility: e.target.value }))}
                className="form-select"
              >
                {visibilityOptions.map(option => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
          </div>
          
          <div className="form-group">
            <label className="form-label">Description</label>
            <textarea
              value={formData.description}
              onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
              className="form-textarea"
              rows="3"
            />
          </div>
        </form>
        
        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-secondary">
            Cancel
          </button>
          <button onClick={handleSubmit} className="btn btn-primary">
            <Edit3 className="btn-icon" />
            Update Resource
          </button>
        </div>
      </div>
    </div>
  );
};

export default ProjectResourcesManagement;