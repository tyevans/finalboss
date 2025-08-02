import React from 'react';

const OrganizationList = ({ 
  organizations, 
  selectedOrg, 
  onOrganizationSelect,
  onCreateClick 
}) => {
  // Ensure organizations is always an array
  const orgsArray = Array.isArray(organizations) ? organizations : [];
  
  return (
    <div className="card">
      <div className="card-header">
        <h3 className="card-title">Your Organizations</h3>
        <button 
          className="btn btn-sm btn-primary"
          onClick={onCreateClick}
          title="Create Organization"
        >
          + Create
        </button>
      </div>
      
      <div className="card-body">
        {orgsArray.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-icon">🏢</div>
            <h3 className="empty-state-title">No Organizations</h3>
            <p className="empty-state-description">Create your first organization to get started</p>
            <button className="btn btn-primary" onClick={onCreateClick}>
              Create Organization
            </button>
          </div>
        ) : (
          <div className="list">
            {orgsArray.map(org => (
              <div 
                key={org.id}
                className={`list-item card-interactive ${selectedOrg?.id === org.id ? 'card-selected' : ''}`}
                onClick={() => onOrganizationSelect(org)}
              >
                <div className="flex justify-between items-center">
                  <div className="flex-1">
                    <div className="font-medium text-white">{org.name}</div>
                    <div className="text-sm text-gray-400 flex items-center gap-4">
                      <span className={`status-badge status-${org.user_role === 'owner' ? 'active' : 'pending'}`}>
                        {org.user_role}
                      </span>
                      <span>{org.member_count || 0} members</span>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default OrganizationList;
