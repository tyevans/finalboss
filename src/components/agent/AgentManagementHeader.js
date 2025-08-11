import React from 'react';

const AgentManagementHeader = ({ currentOrganization, onCreateAgent }) => {
  return (
    <div className="section-header">
      <div className="header-left">
        <div>
          <h2 className="section-title">Agent Management</h2>
          {currentOrganization && (
            <p className="section-subtitle">for {currentOrganization.name}</p>
          )}
        </div>
      </div>
      <div className="header-right">
        <button 
          className="btn btn-primary"
          onClick={onCreateAgent}
        >
          <span className="icon">➕</span>
          Create Agent
        </button>
      </div>
    </div>
  );
};

export default AgentManagementHeader;
