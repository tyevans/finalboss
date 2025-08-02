import React from 'react';

const TemplateCard = ({ 
  template, 
  usage, 
  onToggleActive, 
  onDelete, 
  onClick, 
  currentUser 
}) => {
  const getTypeIcon = (type) => {
    switch (type) {
      case '2d_world':
        return '🌍';
      case 'chat_bot':
        return '🤖';
      case 'event_processor':
        return '⚡';
      case 'web_app':
        return '🌐';
      case 'api_service':
        return '🔌';
      case 'data_pipeline':
        return '📊';
      case 'game':
        return '🎮';
      case 'workflow':
        return '🔄';
      case 'custom':
        return '⚙️';
      default:
        return '📋';
    }
  };

  const getStatusVariant = (isActive) => {
    return isActive ? 'card-success' : 'card-warning';
  };

  const getVisibilityIcon = (isPublic) => {
    return isPublic ? '🌐' : '🔒';
  };

  const formatUsageCount = (count) => {
    if (count >= 1000) return `${(count / 1000).toFixed(1)}K`;
    return count ? count.toString() : '0';
  };

  return (
    <div 
      className={`card ${getStatusVariant(template.is_active)} card-interactive template-card-interactive`} 
      onClick={onClick}
    >
      <div className="card-header">
        <div className="template-header-content">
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
          <div className="template-title-section">
            <h3 className="card-title">{template.name}</h3>
            <p className="card-subtitle">{template.slug}</p>
          </div>
        </div>
        <div className="template-badges">
          <span 
            className="template-visibility-badge" 
            title={template.is_public ? 'Public Template' : 'Private Template'}
          >
            {getVisibilityIcon(template.is_public)}
          </span>
          <div 
            className={`status-indicator ${template.is_active ? 'online' : 'warning'}`}
            title={template.is_active ? 'Active' : 'Inactive'}
          ></div>
        </div>
      </div>

      <div className="card-body">
        <div className="card-meta">
          <div className="card-meta-item">
            <span>{template.template_type ? template.template_type.replace('_', ' ') : 'Template'}</span>
          </div>
          <div className="card-meta-item">
            <span>v{template.version}</span>
          </div>
          {template.category && (
            <div className="card-meta-item">
              <span>{template.category}</span>
            </div>
          )}
        </div>
        
        {template.description && (
          <p className="template-description">
            {template.description}
          </p>
        )}

        <div className="template-metrics">
          <div className="template-metric">
            <div className="template-metric-value">
              {usage ? formatUsageCount(usage.total_projects) : '0'}
            </div>
            <div className="template-metric-label">Projects</div>
          </div>
          
          {template.features && template.features.length > 0 && (
            <div className="template-metric">
              <div className="template-metric-value">{template.features.length}</div>
              <div className="template-metric-label">Features</div>
            </div>
          )}
          
          {template.required_resources && template.required_resources.length > 0 && (
            <div className="template-metric">
              <div className="template-metric-value">{template.required_resources.length}</div>
              <div className="template-metric-label">Resources</div>
            </div>
          )}
        </div>

        {template.features && template.features.length > 0 && (
          <div className="template-features">
            <div className="template-features-title">Features:</div>
            <div className="template-features-list">
              {template.features.slice(0, 3).map((feature, index) => (
                <span key={index} className="template-feature-tag">
                  {feature}
                </span>
              ))}
              {template.features.length > 3 && (
                <span className="template-feature-tag template-feature-more">
                  +{template.features.length - 3} more
                </span>
              )}
            </div>
          </div>
        )}
      </div>

      <div className="card-footer template-card-actions" onClick={(e) => e.stopPropagation()}>
        <button
          className={`btn btn-sm ${template.is_active ? 'btn-warning' : 'btn-success'}`}
          onClick={() => onToggleActive(template.id, !template.is_active)}
          title={template.is_active ? 'Deactivate Template' : 'Activate Template'}
        >
          {template.is_active ? '⏸️' : '▶️'}
        </button>
        
        {template.documentation_url && (
          <a
            href={template.documentation_url}
            target="_blank"
            rel="noopener noreferrer"
            className="btn btn-secondary btn-sm"
            title="View Documentation"
            onClick={(e) => e.stopPropagation()}
          >
            📖
          </a>
        )}

        <button
          className="btn btn-danger btn-sm"
          onClick={() => onDelete(template.id)}
          title="Delete Template"
        >
          🗑️
        </button>
      </div>
    </div>
  );
};

export default TemplateCard;
