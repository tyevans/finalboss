import React from 'react';
import UserAvatar from './UserAvatar';

const UserDetailsModal = ({ 
  user, 
  member, 
  onClose, 
  onUpdateRole, 
  onRemoveUser, 
  onAddUser, 
  currentOrganization, 
  orgMembers,
  getRoleColor,
  formatDate 
}) => {
  const isUserInOrg = orgMembers.some(m => m.user_id === user.id || m.user?.id === user.id);

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-lg" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="flex items-center gap-4">
            <UserAvatar user={user} size="large" />
            <div>
              <h2>{user.display_name || user.username}</h2>
              <p className="text-gray-300">{user.email}</p>
              {member && (
                <div 
                  className="status-badge"
                  style={{ 
                    backgroundColor: getRoleColor(member.role),
                    color: 'white',
                    marginTop: '0.5rem'
                  }}
                >
                  {member.role}
                </div>
              )}
            </div>
          </div>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>
        <div className="modal-body">
          <div className="modal-grid modal-grid-cols-1">
            <div className="modal-section">
              <h3 className="modal-section-title">Personal Information</h3>
              <div className="modal-details-grid">
                <div className="modal-detail-item">
                  <label>Username:</label>
                  <span>@{user.username}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Display Name:</label>
                  <span>{user.display_name || 'Not set'}</span>
                </div>
                <div className="modal-detail-item">
                  <label>First Name:</label>
                  <span>{user.first_name || 'Not set'}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Last Name:</label>
                  <span>{user.last_name || 'Not set'}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Timezone:</label>
                  <span>{user.timezone || 'UTC'}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Language:</label>
                  <span>{user.language || 'en'}</span>
                </div>
                {user.bio && (
                  <div className="modal-detail-item full-width">
                    <label>Bio:</label>
                    <span>{user.bio}</span>
                  </div>
                )}
              </div>
            </div>

            <div className="modal-section">
              <h3 className="modal-section-title">Account Status</h3>
              <div className="modal-details-grid">
                <div className="modal-detail-item">
                  <label>Status:</label>
                  <span className={`status-badge ${user.is_active ? 'status-active' : 'status-inactive'}`}>
                    {user.is_active ? 'Active' : 'Inactive'}
                  </span>
                </div>
                <div className="modal-detail-item">
                  <label>Verified:</label>
                  <span className={`status-badge ${user.is_verified ? 'status-success' : 'status-warning'}`}>
                    {user.is_verified ? 'Verified' : 'Unverified'}
                  </span>
                </div>
                <div className="modal-detail-item">
                  <label>Created:</label>
                  <span>{formatDate(user.created_at)}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Updated:</label>
                  <span>{formatDate(user.updated_at)}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Last Login:</label>
                  <span>{formatDate(user.last_login_at)}</span>
                </div>
              </div>
            </div>

            {member && (
              <div className="modal-section">
                <h3 className="modal-section-title">Organization Membership</h3>
                <div className="modal-details-grid">
                  <div className="modal-detail-item">
                    <label>Role:</label>
                    <span 
                      className="status-badge"
                      style={{ 
                        backgroundColor: getRoleColor(member.role),
                        color: 'white'
                      }}
                    >
                      {member.role}
                    </span>
                  </div>
                  <div className="modal-detail-item">
                    <label>Member Since:</label>
                    <span>{formatDate(member.created_at)}</span>
                  </div>
                  <div className="modal-detail-item">
                    <label>Invitation Accepted:</label>
                    <span>{formatDate(member.invitation_accepted_at)}</span>
                  </div>
                  <div className="modal-detail-item">
                    <label>Membership Status:</label>
                    <span className={`status-badge ${member.is_active ? 'status-active' : 'status-inactive'}`}>
                      {member.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
        <div className="modal-actions">
          {member && onUpdateRole && (
            <select
              value={member.role}
              onChange={(e) => onUpdateRole(user.id, e.target.value)}
              className="form-select"
            >
              <option value="owner">Owner</option>
              <option value="admin">Admin</option>
              <option value="member">Member</option>
              <option value="viewer">Viewer</option>
            </select>
          )}
          
          {!isUserInOrg && onAddUser && (
            <select
              onChange={(e) => {
                if (e.target.value) {
                  onAddUser(user.id, e.target.value);
                  onClose();
                }
              }}
              className="form-select"
              defaultValue=""
            >
              <option value="" disabled>Add to Organization</option>
              <option value="admin">As Admin</option>
              <option value="member">As Member</option>
              <option value="viewer">As Viewer</option>
            </select>
          )}
          
          {member && onRemoveUser && (
            <button className="btn btn-danger" onClick={() => onRemoveUser(user.id)}>
              Remove from Organization
            </button>
          )}
          
          <button className="btn btn-secondary" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

export default UserDetailsModal;
