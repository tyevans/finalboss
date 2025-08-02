import React from 'react';

const BackendManagementHeader = ({ currentOrganization, onCreateBackend }) => (
  <div className="section-header">
    <div>
      <h1 className="section-title">Inference Backends</h1>
      <p className="section-subtitle">for {currentOrganization.name}</p>
    </div>
    <button 
      className="btn btn-primary"
      onClick={onCreateBackend}
    >
      <span>➕</span>
      Add Backend
    </button>
  </div>
);

export default BackendManagementHeader;
