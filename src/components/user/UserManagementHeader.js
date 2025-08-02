import React from 'react';

const UserManagementHeader = ({ currentOrganization, onInviteUser }) => {
  return (
    <div className="section-header">
      <div className="header-left">
        <div>
          <h2 className="section-title">User Management</h2>
          <p className="section-subtitle">for {currentOrganization.name}</p>
        </div>
      </div>
      <div className="header-right">
        <button 
          className="btn btn-primary"
          onClick={onInviteUser}
        >
          <span className="icon">📧</span>
          Invite User
        </button>
      </div>
    </div>
  );
};

export default UserManagementHeader;
