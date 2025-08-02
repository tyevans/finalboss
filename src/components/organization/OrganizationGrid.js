import React from 'react';

const OrganizationGrid = ({
  organizations,
  organizationMetrics,
  organizationMembers,
  onUpdate,
  onDelete,
  onOrganizationClick,
  onCreateFirst,
  onInviteMember,
  onRemoveMember,
  onUpdateMemberRole
}) => {
  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  };

  const getInitials = (name) => {
    return name
      .split(' ')
      .map(word => word.charAt(0))
      .join('')
      .toUpperCase()
      .slice(0, 2);
  };

  const renderMembersPreview = (orgId) => {
    const members = organizationMembers[orgId] || [];
    const visibleMembers = members.slice(0, 3);
    const remainingCount = members.length - visibleMembers.length;

    return (
      <div className="members-preview">
        <div className="member-avatars">
          {visibleMembers.map((member, index) => (
            <div key={member.id || index} className="member-avatar">
              {getInitials(member.name || member.email || 'User')}
            </div>
          ))}
          {remainingCount > 0 && (
            <div className="member-avatar">
              +{remainingCount}
            </div>
          )}
        </div>
        <span className="members-count">
          {members.length} member{members.length !== 1 ? 's' : ''}
        </span>
      </div>
    );
  };

  if (organizations.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">🏢</div>
        <h3 className="empty-state-title">No Organizations Found</h3>
        <p className="empty-state-description">
          Create your first organization to start collaborating with your team.
        </p>
        <button onClick={onCreateFirst} className="btn btn-primary">
          <span className="btn-icon">+</span>
          Create Your First Organization
        </button>
      </div>
    );
  }

  return (
    <div className="organization-grid">
      {organizations.map((org) => {
        const metrics = organizationMetrics[org.id] || {};
        
        return (
          <div 
            key={org.id} 
            className="organization-card"
            onClick={() => onOrganizationClick(org)}
          >
            <div className="organization-header">
              <div className="flex-1">
                <h3 className="organization-title">{org.name}</h3>
                <div className="flex items-center gap-2 mt-2">
                  <span className={`organization-status status-badge ${org.status || 'active'}`}>
                    {org.status || 'active'}
                  </span>
                  <span className={`organization-role status-badge ${org.role || 'member'}`}>
                    {org.role || 'member'}
                  </span>
                </div>
              </div>
              
              <div className="organization-actions" onClick={(e) => e.stopPropagation()}>
                <button
                  className="organization-action-btn"
                  onClick={() => onOrganizationClick(org)}
                  title="View details"
                >
                  👁️
                </button>
                {(org.role === 'owner' || org.role === 'admin') && (
                  <button
                    className="organization-action-btn danger"
                    onClick={() => onDelete(org.id)}
                    title="Delete organization"
                  >
                    🗑️
                  </button>
                )}
              </div>
            </div>

            {org.description && (
              <p className="organization-description">{org.description}</p>
            )}

            <div className="organization-stats">
              <div className="stat-item">
                <span className="stat-value">{metrics.memberCount || 0}</span>
                <span className="stat-label">Members</span>
              </div>
              <div className="stat-item">
                <span className="stat-value">
                  {org.projects_count || 0}
                </span>
                <span className="stat-label">Projects</span>
              </div>
              <div className="stat-item">
                <span className="stat-value">
                  {org.agents_count || 0}
                </span>
                <span className="stat-label">Agents</span>
              </div>
            </div>

            {renderMembersPreview(org.id)}

            <div className="organization-meta">
              <span className="organization-created">
                Created {formatDate(org.created_at)}
              </span>
            </div>
          </div>
        );
      })}
    </div>
  );
};

export default OrganizationGrid;
