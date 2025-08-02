import React from 'react';

const OrganizationInfo = ({ currentOrganization, userOrganizations, onNavigateToOrganizations }) => {
  const orgsArray = Array.isArray(userOrganizations) ? userOrganizations : [];
  
  if (!currentOrganization && orgsArray.length === 0) {
    return (
      <section className="no-organization-section">
        <div className="card">
          <div className="card-body">
            <div className="empty-state">
              <div className="empty-state-icon">🏢</div>
              <h3 className="empty-state-title">No Organizations Found</h3>
              <p className="empty-state-description">You need to be part of an organization to manage agents and resources.</p>
              <button 
                className="btn btn-primary"
                onClick={() => onNavigateToOrganizations()}
              >
                Create or Join Organization
              </button>
            </div>
          </div>
        </div>
      </section>
    );
  }

  if (!currentOrganization) {
    return null;
  }

  return (
    <section className="current-organization-info">
      <div className="card">
        <div className="card-header">
          <div>
            <h3 className="card-title">Current Organization</h3>
            <p className="card-subtitle">{currentOrganization.name}</p>
          </div>
          <button 
            className="btn btn-secondary btn-sm"
            onClick={() => onNavigateToOrganizations()}
          >
            Manage Organizations
          </button>
        </div>
        <div className="card-body">
          <div className="org-info-grid">
            <div className="org-info-item">
              <span className="info-label">Role</span>
              <span className="info-value">
                <span className={`status-badge status-${currentOrganization.user_role}`}>
                  {currentOrganization.user_role}
                </span>
              </span>
            </div>
            <div className="org-info-item">
              <span className="info-label">Members</span>
              <span className="info-value">{currentOrganization.member_count || 0}</span>
            </div>
            <div className="org-info-item">
              <span className="info-label">Created</span>
              <span className="info-value">
                {currentOrganization.created_at 
                  ? new Date(currentOrganization.created_at).toLocaleDateString()
                  : 'Unknown'
                }
              </span>
            </div>
            {currentOrganization.description && (
              <div className="org-info-item full-width">
                <span className="info-label">Description</span>
                <span className="info-value">{currentOrganization.description}</span>
              </div>
            )}
          </div>
        </div>
      </div>
    </section>
  );
};

export default OrganizationInfo;
