import React from 'react';

const OrganizationDetails = ({ organization, memberCount }) => {
  if (!organization) {
    return (
      <div className="card">
        <div className="empty-state">
          <div className="empty-state-icon">🏢</div>
          <h3 className="empty-state-title">No Organization Selected</h3>
          <p className="empty-state-description">Select an organization from the sidebar to view its details</p>
        </div>
      </div>
    );
  }

  return (
    <div className="card">
      <div className="card-header">
        <div className="flex items-center gap-4">
          <h3 className="card-title">{organization.name}</h3>
          <span className={`status-badge status-${organization.subscription_tier === 'free' ? 'inactive' : 'active'}`}>
            {organization.subscription_tier}
          </span>
        </div>
      </div>
      
      <div className="card-body">
        {organization.description && (
          <p className="text-gray-300 mb-6">{organization.description}</p>
        )}
        
        <div className="org-info-grid">
          <div className="org-info-item">
            <span className="info-label">Members</span>
            <span className="info-value">{memberCount}/{organization.max_users}</span>
          </div>
          <div className="org-info-item">
            <span className="info-label">Created</span>
            <span className="info-value">
              {new Date(organization.created_at).toLocaleDateString()}
            </span>
          </div>
          <div className="org-info-item">
            <span className="info-label">Your Role</span>
            <span className="info-value">
              <span className={`status-badge status-${organization.user_role === 'owner' ? 'active' : 'pending'}`}>
                {organization.user_role}
              </span>
            </span>
          </div>
          {organization.website_url && (
            <div className="org-info-item">
              <span className="info-label">Website</span>
              <a 
                href={organization.website_url} 
                target="_blank" 
                rel="noopener noreferrer"
                className="info-value text-primary hover:text-primary-300"
              >
                {organization.website_url}
              </a>
            </div>
          )}
        </div>

        {(organization.user_role === 'owner' || organization.user_role === 'admin') && (
          <div className="flex gap-4 mt-6">
            <button className="btn btn-secondary">
              ⚙️ Settings
            </button>
            {organization.user_role === 'owner' && (
              <button className="btn btn-danger">
                🗑️ Delete Organization
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default OrganizationDetails;
