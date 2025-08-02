import React from 'react';

const ProjectManagementHeader = ({ currentOrganization, onCreateProject }) => {
  return (
    <div className="section-header">
      <div className="header-left">
        <div>
          <h2 className="section-title">Project Management</h2>
          <p className="section-subtitle">for {currentOrganization.name}</p>
        </div>
      </div>
      <div className="header-right">
        <button 
          className="btn btn-primary"
          onClick={onCreateProject}
        >
          <span className="icon">➕</span>
          Create Project
        </button>
      </div>
    </div>
  );
};

export default ProjectManagementHeader;
