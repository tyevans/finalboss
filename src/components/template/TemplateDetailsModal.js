import React, { useState } from 'react';

const TemplateDetailsModal = ({ 
  template, 
  usage, 
  onClose, 
  onUpdate, 
  onDelete, 
  onToggleActive, 
  formatDate 
}) => {
  const [isEditing, setIsEditing] = useState(false);
  const [formData, setFormData] = useState({
    name: template.name,
    description: template.description || '',
    version: template.version || '1.0.0',
    category: template.category || '',
    icon_url: template.icon_url || '',
    preview_image_url: template.preview_image_url || '',
    documentation_url: template.documentation_url || '',
    is_public: template.is_public
  });

  const getTypeIcon = (type) => {
    switch (type) {
      case '2d_world': return '🌍';
      case 'chat_bot': return '🤖';
      case 'event_processor': return '⚡';
      case 'web_app': return '🌐';
      case 'api_service': return '🔌';
      case 'data_pipeline': return '📊';
      case 'game': return '🎮';
      case 'workflow': return '🔄';
      case 'custom': return '⚙️';
      default: return '📋';
    }
  };

  const getStatusColor = (isActive) => {
    return isActive ? 'status-active' : 'status-warning';
  };

  const handleSave = () => {
    onUpdate(template.id, formData);
    setIsEditing(false);
  };

  const handleToggleActive = () => {
    onToggleActive(template.id, !template.is_active);
  };

  const handleDelete = () => {
    if (window.confirm(`Are you sure you want to delete the template "${template.name}"?`)) {
      onDelete(template.id);
    }
  };

  const formatNumber = (num) => {
    if (num >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
    if (num >= 1000) return `${(num / 1000).toFixed(1)}K`;
    return num ? num.toString() : '0';
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="modal-header-content">
            <div className="template-icon-wrapper">
              {template.icon_url ? (
                <img 
                  src={template.icon_url} 
                  alt={template.name}
                  className="template-icon"
                />
              ) : (
                <span className="template-icon template-icon-fallback">
                  {getTypeIcon(template.template_type || 'custom')}
                </span>
              )}
            </div>
            <div>
              <h2>{template.name}</h2>
              <p className="modal-subtitle">{template.slug}</p>
            </div>
          </div>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>

        <div className="modal-body">
          <div className="modal-content-grid">
            {/* Basic Information */}
            <div className="modal-section">
              <h3 className="modal-section-title">Template Information</h3>
              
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
                  <span className="info-value">{template.name}</span>
                </div>
              )}

              <div className="info-item">
                <span className="info-label">Type:</span>
                <span className="info-value">
                  {getTypeIcon(template.template_type || 'custom')} {template.template_type ? template.template_type.replace('_', ' ') : 'Template'}
                </span>
              </div>

              <div className="info-item">
                <span className="info-label">Status:</span>
                <span className={`status-badge ${getStatusColor(template.is_active)}`}>
                  {template.is_active ? 'Active' : 'Inactive'}
                </span>
              </div>

              <div className="info-item">
                <span className="info-label">Visibility:</span>
                <span className="info-value">
                  {template.is_public ? '🌐 Public' : '🔒 Private'}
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
                  <span className="info-value">{template.version || 'N/A'}</span>
                </div>
              )}

              {isEditing ? (
                <div className="modal-form-group">
                  <label className="form-label">Category</label>
                  <input
                    type="text"
                    className="form-input"
                    value={formData.category}
                    onChange={(e) => setFormData(prev => ({ ...prev, category: e.target.value }))}
                  />
                </div>
              ) : (
                <div className="info-item">
                  <span className="info-label">Category:</span>
                  <span className="info-value">{template.category || 'N/A'}</span>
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
                  <span className="info-value">{template.description || 'No description'}</span>
                </div>
              )}

              <div className="info-item">
                <span className="info-label">Created:</span>
                <span className="info-value">{formatDate(template.created_at)}</span>
              </div>

              {template.updated_at && (
                <div className="info-item">
                  <span className="info-label">Updated:</span>
                  <span className="info-value">{formatDate(template.updated_at)}</span>
                </div>
              )}
            </div>

            {/* Usage Statistics */}
            <div className="modal-section">
              <h3 className="modal-section-title">Usage Statistics</h3>
              
              <div className="stats-grid grid-cols-2">
                <div className="stat-card">
                  <div className="stat-value">{usage ? formatNumber(usage.total_projects) : '0'}</div>
                  <div className="stat-label">Projects Created</div>
                </div>
                <div className="stat-card">
                  <div className="stat-value">{usage ? formatNumber(usage.active_projects) : '0'}</div>
                  <div className="stat-label">Active Projects</div>
                </div>
              </div>

              {usage && usage.recent_usage && (
                <div className="info-item">
                  <span className="info-label">Last Used:</span>
                  <span className="info-value">{formatDate(usage.recent_usage)}</span>
                </div>
              )}
            </div>

            {/* Features & Resources */}
            {(template.features || template.required_resources || template.optional_resources) && (
              <div className="modal-section full-width">
                <h3 className="modal-section-title">Features & Resources</h3>
                
                {template.features && template.features.length > 0 && (
                  <div className="template-detail-section">
                    <h4 className="template-detail-title">Features</h4>
                    <div className="template-tags">
                      {template.features.map((feature, index) => (
                        <span key={index} className="template-tag template-tag-feature">
                          {feature}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {template.required_resources && template.required_resources.length > 0 && (
                  <div className="template-detail-section">
                    <h4 className="template-detail-title">Required Resources</h4>
                    <div className="template-tags">
                      {template.required_resources.map((resource, index) => (
                        <span key={index} className="template-tag template-tag-required">
                          {resource}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {template.optional_resources && template.optional_resources.length > 0 && (
                  <div className="template-detail-section">
                    <h4 className="template-detail-title">Optional Resources</h4>
                    <div className="template-tags">
                      {template.optional_resources.map((resource, index) => (
                        <span key={index} className="template-tag template-tag-optional">
                          {resource}
                        </span>
                      ))}
                    </div>
                  </div>
                )}

                {template.supported_agent_types && template.supported_agent_types.length > 0 && (
                  <div className="template-detail-section">
                    <h4 className="template-detail-title">Supported Agent Types</h4>
                    <div className="template-tags">
                      {template.supported_agent_types.map((agentType, index) => (
                        <span key={index} className="template-tag template-tag-agent">
                          {agentType}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* System Requirements */}
            {(template.min_memory_mb || template.max_memory_mb || template.min_cpu_cores || template.max_cpu_cores) && (
              <div className="modal-section full-width">
                <h3 className="modal-section-title">System Requirements</h3>
                
                <div className="requirements-grid">
                  {template.min_memory_mb && (
                    <div className="requirement-item">
                      <span className="requirement-label">Min Memory:</span>
                      <span className="requirement-value">{template.min_memory_mb} MB</span>
                    </div>
                  )}
                  {template.max_memory_mb && (
                    <div className="requirement-item">
                      <span className="requirement-label">Max Memory:</span>
                      <span className="requirement-value">{template.max_memory_mb} MB</span>
                    </div>
                  )}
                  {template.min_cpu_cores && (
                    <div className="requirement-item">
                      <span className="requirement-label">Min CPU:</span>
                      <span className="requirement-value">{template.min_cpu_cores} cores</span>
                    </div>
                  )}
                  {template.max_cpu_cores && (
                    <div className="requirement-item">
                      <span className="requirement-label">Max CPU:</span>
                      <span className="requirement-value">{template.max_cpu_cores} cores</span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Links */}
            {(template.documentation_url || template.preview_image_url) && (
              <div className="modal-section full-width">
                <h3 className="modal-section-title">Links & Resources</h3>
                
                {template.documentation_url && (
                  <div className="template-link">
                    <a 
                      href={template.documentation_url} 
                      target="_blank" 
                      rel="noopener noreferrer"
                      className="btn btn-secondary btn-sm"
                    >
                      📖 View Documentation
                    </a>
                  </div>
                )}

                {template.preview_image_url && (
                  <div className="template-preview">
                    <img 
                      src={template.preview_image_url} 
                      alt={`${template.name} preview`}
                      className="template-preview-image"
                    />
                  </div>
                )}
              </div>
            )}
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
              <button 
                className={`btn ${template.is_active ? 'btn-warning' : 'btn-success'}`} 
                onClick={handleToggleActive}
              >
                {template.is_active ? 'Deactivate' : 'Activate'}
              </button>
              <button className="btn btn-secondary" onClick={() => setIsEditing(true)}>
                Edit
              </button>
              <button className="btn btn-primary" onClick={onClose}>
                Close
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default TemplateDetailsModal;
