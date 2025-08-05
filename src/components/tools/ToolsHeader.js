import React from 'react';
import './ToolsHeader.css';

const ToolsHeader = ({ currentOrganization, onCreateTool }) => {
  return (
    <div className="section-header">
      <div className="header-left">
        <div>
          <h2 className="section-title">Tools Management</h2>
          {currentOrganization && (
            <p className="section-subtitle">for {currentOrganization.name}</p>
          )}
        </div>
      </div>
      <div className="header-right">
        <button 
          className="btn btn-primary"
          onClick={onCreateTool}
        >
          <span className="icon">🔧</span>
          Create Tool
        </button>
      </div>
    </div>
  );
};

export default ToolsHeader;
