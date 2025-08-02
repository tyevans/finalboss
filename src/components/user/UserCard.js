import React from 'react';
import UserAvatar from './UserAvatar';

const UserCard = ({ 
  user, 
  member, 
  onClick, 
  onUpdateRole, 
  onRemoveUser, 
  onAddUser,
  isUserInOrg = false,
  getRoleColor,
  formatDate,
  showMemberActions = false,
  showAddActions = false
}) => {
  return (
    <div className="card card-interactive" onClick={onClick}>
      <div className="card-header">
        <div className="flex items-center gap-4">
          <UserAvatar user={user} />
          <div className="user-info">
            <h3 className="card-title">{user.display_name || user.username}</h3>
            <p className="card-subtitle">{user.email}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {member && (
            <div 
              className="status-badge"
              style={{ 
                backgroundColor: getRoleColor(member.role),
                color: 'white'
              }}
            >
              {member.role}
            </div>
          )}
          {isUserInOrg && (
            <div className="status-badge status-success" title="Already a member">
              ✓ Member
            </div>
          )}
          <span className={`status-badge ${user.is_active ? 'status-active' : 'status-inactive'}`}>
            {user.is_active ? 'Active' : 'Inactive'}
          </span>
        </div>
      </div>

      <div className="card-body">
        <div className="modal-details-grid">
          {showMemberActions && member && (
            <>
              <div className="modal-detail-item">
                <label>Member Since:</label>
                <span>{formatDate(member.created_at)}</span>
              </div>
              <div className="modal-detail-item">
                <label>Last Login:</label>
                <span>{formatDate(user.last_login_at)}</span>
              </div>
            </>
          )}
          {showAddActions && (
            <>
              <div className="modal-detail-item">
                <label>Username:</label>
                <span>@{user.username}</span>
              </div>
              <div className="modal-detail-item">
                <label>Joined:</label>
                <span>{formatDate(user.created_at)}</span>
              </div>
              <div className="modal-detail-item">
                <label>Last Login:</label>
                <span>{formatDate(user.last_login_at)}</span>
              </div>
            </>
          )}
        </div>
      </div>

      <div className="card-footer" onClick={(e) => e.stopPropagation()}>
        <div className="card-actions">
          {showMemberActions && onUpdateRole && (
            <>
              <select
                value={member.role}
                onChange={(e) => onUpdateRole(e.target.value)}
                className="form-select"
              >
                <option value="owner">Owner</option>
                <option value="admin">Admin</option>
                <option value="member">Member</option>
                <option value="viewer">Viewer</option>
              </select>
              <button
                className="btn btn-danger btn-sm"
                onClick={onRemoveUser}
                title="Remove from organization"
              >
                Remove
              </button>
            </>
          )}
          
          {showAddActions && !isUserInOrg && onAddUser && (
            <select
              onChange={(e) => {
                if (e.target.value) {
                  onAddUser(e.target.value);
                  e.target.value = '';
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
          
          {showAddActions && isUserInOrg && (
            <span className="status-badge status-success">Already Member</span>
          )}
        </div>
      </div>
    </div>
  );
};

export default UserCard;
