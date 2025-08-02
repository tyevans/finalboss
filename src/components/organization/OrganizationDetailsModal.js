import React, { useState } from 'react';

const OrganizationDetailsModal = ({
  organization,
  members,
  metrics,
  onClose,
  onUpdate,
  onDelete,
  onInviteMember,
  onRemoveMember,
  onUpdateMemberRole
}) => {
  const [activeTab, setActiveTab] = useState('overview');
  const [showInviteForm, setShowInviteForm] = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('member');
  const [loading, setLoading] = useState(false);

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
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

  const handleInviteSubmit = async (e) => {
    e.preventDefault();
    if (!inviteEmail.trim()) return;

    try {
      setLoading(true);
      await onInviteMember(organization.id, inviteEmail, inviteRole);
      setInviteEmail('');
      setInviteRole('member');
      setShowInviteForm(false);
    } catch (err) {
      console.error('Error inviting member:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleRemoveMember = async (userId) => {
    if (window.confirm('Are you sure you want to remove this member?')) {
      await onRemoveMember(organization.id, userId);
    }
  };

  const handleRoleChange = async (userId, newRole) => {
    await onUpdateMemberRole(organization.id, userId, newRole);
  };

  const renderOverviewTab = () => (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="stat-card">
          <div className="stat-value">{members.length}</div>
          <div className="stat-label">Total Members</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{organization.projects_count || 0}</div>
          <div className="stat-label">Projects</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{organization.agents_count || 0}</div>
          <div className="stat-label">Agents</div>
        </div>
      </div>

      <div className="card">
        <h4 className="card-title">Organization Information</h4>
        <div className="space-y-3">
          <div className="info-row">
            <span className="info-label">Name:</span>
            <span className="info-value">{organization.name}</span>
          </div>
          {organization.description && (
            <div className="info-row">
              <span className="info-label">Description:</span>
              <span className="info-value">{organization.description}</span>
            </div>
          )}
          <div className="info-row">
            <span className="info-label">Status:</span>
            <span className={`status-badge status-${organization.status || 'active'}`}>
              {organization.status || 'active'}
            </span>
          </div>
          <div className="info-row">
            <span className="info-label">Your Role:</span>
            <span className={`status-badge status-${organization.role || 'member'}`}>
              {organization.role || 'member'}
            </span>
          </div>
          <div className="info-row">
            <span className="info-label">Created:</span>
            <span className="info-value">{formatDate(organization.created_at)}</span>
          </div>
          {organization.updated_at && (
            <div className="info-row">
              <span className="info-label">Last Updated:</span>
              <span className="info-value">{formatDate(organization.updated_at)}</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );

  const renderMembersTab = () => (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h4 className="text-lg font-medium">Members ({members.length})</h4>
        {(organization.role === 'owner' || organization.role === 'admin') && (
          <button
            onClick={() => setShowInviteForm(true)}
            className="btn btn-primary btn-sm"
          >
            + Invite Member
          </button>
        )}
      </div>

      {showInviteForm && (
        <div className="card">
          <form onSubmit={handleInviteSubmit}>
            <h5 className="card-title">Invite New Member</h5>
            <div className="modal-form-group">
              <label htmlFor="inviteEmail">Email Address</label>
              <input
                id="inviteEmail"
                type="email"
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                placeholder="Enter email address"
                required
                className="form-input"
              />
            </div>
            <div className="modal-form-group">
              <label htmlFor="inviteRole">Role</label>
              <select
                id="inviteRole"
                value={inviteRole}
                onChange={(e) => setInviteRole(e.target.value)}
                className="form-select"
              >
                <option value="member">Member</option>
                <option value="admin">Admin</option>
                {organization.role === 'owner' && (
                  <option value="owner">Owner</option>
                )}
              </select>
            </div>
            <div className="flex gap-2">
              <button
                type="submit"
                disabled={loading}
                className="btn btn-primary"
              >
                {loading ? 'Inviting...' : 'Send Invitation'}
              </button>
              <button
                type="button"
                onClick={() => setShowInviteForm(false)}
                className="btn btn-secondary"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="space-y-2">
        {members.map((member) => (
          <div key={member.id} className="card">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="member-avatar">
                  {getInitials(member.name || member.email)}
                </div>
                <div>
                  <div className="font-medium">{member.name || member.email}</div>
                  {member.name && (
                    <div className="text-sm" style={{ color: "var(--color-dark-400)" }}>{member.email}</div>
                  )}
                </div>
              </div>
              
              <div className="flex items-center gap-2">
                {(organization.role === 'owner' || organization.role === 'admin') && member.id !== organization.current_user_id && (
                  <select
                    value={member.role}
                    onChange={(e) => handleRoleChange(member.id, e.target.value)}
                    className="form-select form-select-sm"
                  >
                    <option value="viewer">Viewer</option>
                    <option value="member">Member</option>
                    <option value="admin">Admin</option>
                    {organization.role === 'owner' && (
                      <option value="owner">Owner</option>
                    )}
                  </select>
                )}
                
                <span className={`status-badge status-${member.role}`}>
                  {member.role}
                </span>
                
                {(organization.role === 'owner' || organization.role === 'admin') && member.id !== organization.current_user_id && (
                  <button
                    onClick={() => handleRemoveMember(member.id)}
                    className="btn btn-danger btn-sm"
                    title="Remove member"
                  >
                    Remove
                  </button>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>
            🏢 {organization.name}
          </h3>
          <button onClick={onClose} className="modal-close-btn">×</button>
        </div>

        <div className="modal-body">
          <div className="tabs">
            <div className="tab-list">
              <button
                className={`tab ${activeTab === 'overview' ? 'active' : ''}`}
                onClick={() => setActiveTab('overview')}
              >
                Overview
              </button>
              <button
                className={`tab ${activeTab === 'members' ? 'active' : ''}`}
                onClick={() => setActiveTab('members')}
              >
                Members ({members.length})
              </button>
            </div>

            <div className="tab-content">
              {activeTab === 'overview' && renderOverviewTab()}
              {activeTab === 'members' && renderMembersTab()}
            </div>
          </div>
        </div>

        <div className="modal-actions">
          <button onClick={onClose} className="btn btn-secondary">
            Close
          </button>
          {(organization.role === 'owner' || organization.role === 'admin') && (
            <button
              onClick={() => onDelete(organization.id)}
              className="btn btn-danger"
            >
              Delete Organization
            </button>
          )}
        </div>
      </div>
    </div>
  );
};

export default OrganizationDetailsModal;
