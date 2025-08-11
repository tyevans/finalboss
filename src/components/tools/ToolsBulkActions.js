import React, { useState } from 'react';
import './ToolsBulkActions.css';

const ToolsBulkActions = ({ 
  selectedCount, 
  onBulkDelete, 
  onBulkExport,
  onBulkStatusChange,
  onClearSelection 
}) => {
  const [showStatusMenu, setShowStatusMenu] = useState(false);
  
  if (selectedCount === 0) {
    return null;
  }
  
  const handleStatusChange = (status) => {
    onBulkStatusChange(status);
    setShowStatusMenu(false);
  };
  
  return (
    <div className="tools-bulk-actions">
      <div className="bulk-selection-info">
        <span className="selection-count">
          <strong>{selectedCount}</strong> tool{selectedCount !== 1 ? 's' : ''} selected
        </span>
        <button 
          className="clear-selection-btn"
          onClick={onClearSelection}
        >
          Clear selection
        </button>
      </div>
      
      <div className="bulk-action-buttons">
        <div className="bulk-status-dropdown">
          <button 
            className="bulk-action-btn"
            onClick={() => setShowStatusMenu(!showStatusMenu)}
          >
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor">
              <circle cx="12" cy="12" r="3"/>
              <path d="M12 1v6m0 6v6m4.22-13.22l4.24 4.24M1.54 1.54l4.24 4.24M20.46 20.46l-4.24-4.24M4.22 20.46l-4.24-4.24"/>
            </svg>
            Change Status
          </button>
          
          {showStatusMenu && (
            <div className="status-dropdown-menu">
              <button 
                className="status-option status-active"
                onClick={() => handleStatusChange('active')}
              >
                <span className="status-indicator">●</span>
                Set Active
              </button>
              <button 
                className="status-option status-inactive"
                onClick={() => handleStatusChange('inactive')}
              >
                <span className="status-indicator">○</span>
                Set Inactive
              </button>
              <button 
                className="status-option status-deprecated"
                onClick={() => handleStatusChange('deprecated')}
              >
                <span className="status-indicator">⚠</span>
                Set Deprecated
              </button>
            </div>
          )}
        </div>
        
        <button 
          className="bulk-action-btn"
          onClick={onBulkExport}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
            <polyline points="7 10 12 15 17 10"/>
            <line x1="12" y1="15" x2="12" y2="3"/>
          </svg>
          Export
        </button>
        
        <button 
          className="bulk-action-btn bulk-delete-btn"
          onClick={onBulkDelete}
        >
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor">
            <polyline points="3 6 5 6 21 6"/>
            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
          </svg>
          Delete Selected
        </button>
      </div>
    </div>
  );
};

export default ToolsBulkActions;