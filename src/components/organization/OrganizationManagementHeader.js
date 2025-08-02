import React from 'react';

const OrganizationManagementHeader = ({ currentUser, onCreateOrganization }) => {
  return (
    <div className="section-header">
      <div>
        <h2 className="section-title">🏢 Organization Management</h2>
        <p className="section-subtitle">
          Manage your organizations and team collaboration
        </p>
      </div>
      
      <div className="section-actions">
        <button 
          onClick={onCreateOrganization}
          className="btn btn-primary"
        >
          <span className="btn-icon">+</span>
          Create Organization
        </button>
      </div>
    </div>
  );
};

export default OrganizationManagementHeader;
