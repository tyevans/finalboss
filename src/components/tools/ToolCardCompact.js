import React from 'react';
import { formatCategory, getCategoryColor } from '../../utils/toolUtils';
import './ToolCardCompact.css';

const ToolCardCompact = ({ tool, onView, onEdit, onDelete, selected, onSelect }) => {
  return (
    <div className={`tool-card-compact ${selected ? 'selected' : ''}`}>
      {onSelect && (
        <div className="compact-checkbox">
          <input
            type="checkbox"
            checked={selected}
            onChange={(e) => onSelect(tool.id, e.target.checked)}
            onClick={(e) => e.stopPropagation()}
          />
        </div>
      )}
      
      <div className="compact-main" onClick={() => onView && onView(tool)}>
        <div className="compact-header">
          <h4 className="compact-name">{tool.name}</h4>
          <span className={`compact-status status-${tool.status}`}>
            {tool.status === 'active' ? '●' : tool.status === 'inactive' ? '○' : '⚠'}
          </span>
        </div>
        
        <div className="compact-meta">
          <span 
            className="compact-category"
            style={{ 
              color: getCategoryColor(tool.category)
            }}
          >
            {formatCategory(tool.category)}
          </span>
          <span className="compact-separator">·</span>
          <span className="compact-type">{tool.tool_type}</span>
          {tool.is_public && (
            <>
              <span className="compact-separator">·</span>
              <span className="compact-public">Public</span>
            </>
          )}
        </div>
        
        {tool.description && (
          <p className="compact-description">{tool.description}</p>
        )}
        
        <div className="compact-stats">
          <div className="compact-stat">
            <span className="stat-icon">📊</span>
            <span className="stat-value">{tool.total_uses || 0}</span>
          </div>
          {tool.total_uses > 0 && (
            <div className="compact-stat">
              <span className="stat-icon">✓</span>
              <span className="stat-value">{(tool.success_rate * 100).toFixed(0)}%</span>
            </div>
          )}
          {tool.average_execution_time_ms && (
            <div className="compact-stat">
              <span className="stat-icon">⚡</span>
              <span className="stat-value">{tool.average_execution_time_ms}ms</span>
            </div>
          )}
        </div>
      </div>
      
      <div className="compact-actions">
        <button
          className="compact-action-btn"
          onClick={(e) => {
            e.stopPropagation();
            onEdit && onEdit(tool);
          }}
          title="Edit"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/>
            <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>
          </svg>
        </button>
        <button
          className="compact-action-btn delete"
          onClick={(e) => {
            e.stopPropagation();
            onDelete && onDelete(tool.id);
          }}
          title="Delete"
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <polyline points="3 6 5 6 21 6"/>
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
          </svg>
        </button>
      </div>
    </div>
  );
};

export default ToolCardCompact;