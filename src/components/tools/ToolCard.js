import React from 'react';
import { formatCategory, formatType, formatDate, getCategoryColor } from '../../utils/toolUtils';
import './ToolCard.css';

const ToolCard = ({ tool, onView, onEdit, onDelete }) => {
  return (
    <div className="tool-card">
      <div className="tool-header">
        <div className="tool-header-info">
          <h3 className="tool-name">{tool.name}</h3>
          <p className="tool-slug">{tool.slug}</p>
        </div>
        <div className="tool-header-status">
          <span className={`tool-status tool-status-${tool.status}`}>
            {formatCategory(tool.status)}
          </span>
        </div>
      </div>

      <div className="tool-body">
        <div className="tool-meta">
          <span 
            className="tool-category"
            style={{ 
              backgroundColor: `${getCategoryColor(tool.category)}20`,
              color: getCategoryColor(tool.category),
              borderColor: `${getCategoryColor(tool.category)}40`
            }}
          >
            {formatCategory(tool.category)}
          </span>
          <span className="tool-type">
            {formatType(tool.tool_type)}
          </span>
          <span className="tool-version">v{tool.version}</span>
          {tool.is_public && (
            <span className="tool-scope tool-scope-public" title="Public tool available to all organizations">
              🌐 Public
            </span>
          )}
          {!tool.is_public && tool.organization_id && (
            <span className="tool-scope tool-scope-org" title="Organization-specific tool">
              🏢 Org
            </span>
          )}
        </div>

        {tool.description && (
          <p className="tool-description">{tool.description}</p>
        )}

        <div className="tool-stats">
          <div className="tool-stat">
            <span className="stat-value">{tool.total_uses}</span>
            <span className="stat-label">Uses</span>
          </div>
          <div className="tool-stat">
            <span className="stat-value">
              {tool.total_uses > 0 
                ? `${(tool.success_rate * 100).toFixed(1)}%`
                : 'N/A'
              }
            </span>
            <span className="stat-label">Success Rate</span>
          </div>
          <div className="tool-stat">
            <span className="stat-value">
              {tool.average_execution_time_ms 
                ? `${tool.average_execution_time_ms}ms`
                : 'N/A'
              }
            </span>
            <span className="stat-label">Avg Time</span>
          </div>
        </div>

        <div className="tool-dates">
          <div className="tool-date">
            <span className="date-label">Created:</span>
            <span className="date-value">{formatDate(tool.created_at)}</span>
          </div>
          <div className="tool-date">
            <span className="date-label">Last Used:</span>
            <span className="date-value">
              {tool.last_used_at ? formatDate(tool.last_used_at) : 'Never'}
            </span>
          </div>
        </div>
      </div>

      <div className="tool-footer">
        <div className="tool-actions">
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => onView && onView(tool)}
            title="View Details"
          >
            👁️
          </button>
          <button
            className="btn btn-secondary btn-sm"
            onClick={() => onEdit && onEdit(tool)}
            title="Edit Tool"
          >
            ✏️
          </button>
          <button
            className="btn btn-danger btn-sm"
            onClick={() => onDelete && onDelete(tool?.id)}
            title="Delete Tool"
            disabled={!tool?.id}
          >
            🗑️
          </button>
        </div>
      </div>
    </div>
  );
};

export default ToolCard;
