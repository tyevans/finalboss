import React from 'react';

const TemplateManagementHeader = ({ onCreateTemplate }) => {
  return (
    <div className="section-header">
      <div className="header-left">
        <div>
          <h2 className="section-title">Project Template Management</h2>
          <p className="section-subtitle">Manage reusable project templates</p>
        </div>
      </div>
      <div className="header-right">
        <button 
          className="btn btn-primary"
          onClick={onCreateTemplate}
        >
          <span className="icon">📋</span>
          Create Template
        </button>
      </div>
    </div>
  );
};

export default TemplateManagementHeader;
