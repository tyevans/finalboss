import React, { useState } from 'react';

const InviteUserModal = ({ onClose, onInvite, userRoles, currentOrganization }) => {
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('member');

  const handleSubmit = (e) => {
    e.preventDefault();
    onInvite(email, role);
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content modal-md" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Invite User to {currentOrganization.name}</h2>
          <button className="modal-close-btn" onClick={onClose}>✕</button>
        </div>
        <form onSubmit={handleSubmit} className="modal-form modal-body">
          <div className="modal-form-group">
            <label className="form-label" htmlFor="email">Email Address *</label>
            <input
              type="email"
              id="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              placeholder="user@example.com"
              className="form-input"
            />
          </div>

          <div className="modal-form-group">
            <label className="form-label" htmlFor="role">Role</label>
            <select
              id="role"
              value={role}
              onChange={(e) => setRole(e.target.value)}
              className="form-select"
            >
              {userRoles.filter(r => r !== 'owner').map(roleOption => (
                <option key={roleOption} value={roleOption}>
                  {roleOption.charAt(0).toUpperCase() + roleOption.slice(1)}
                </option>
              ))}
            </select>
          </div>

          <div className="modal-info">
            <h4>Role Permissions:</h4>
            <ul>
              <li><strong>Admin:</strong> Full access except organization deletion</li>
              <li><strong>Member:</strong> Can view and edit content</li>
              <li><strong>Viewer:</strong> Read-only access</li>
            </ul>
          </div>

          <div className="modal-actions">
            <button type="button" className="btn btn-secondary" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="btn btn-primary">
              Send Invitation
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default InviteUserModal;
