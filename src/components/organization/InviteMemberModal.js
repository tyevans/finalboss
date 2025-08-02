import React, { useState } from 'react';

const InviteMemberModal = ({ 
  isOpen, 
  onClose, 
  onSubmit, 
  organization 
}) => {
  const [formData, setFormData] = useState({
    email: '',
    role: 'member'
  });
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (isSubmitting) return;
    
    setIsSubmitting(true);
    try {
      await onSubmit(formData.email, formData.role);
      // Reset form on successful submission
      setFormData({ email: '', role: 'member' });
    } catch (error) {
      console.error('Error inviting member:', error);
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleClose = () => {
    // Reset form when closing
    setFormData({ email: '', role: 'member' });
    onClose();
  };

  if (!isOpen) return null;

  const availableRoles = [
    { value: 'viewer', label: 'Viewer', description: 'Can view organization data' },
    { value: 'member', label: 'Member', description: 'Can participate in organization activities' },
    { value: 'admin', label: 'Admin', description: 'Can manage members and settings' },
    ...(organization?.user_role === 'owner' ? [
      { value: 'owner', label: 'Owner', description: 'Full control over the organization' }
    ] : [])
  ];

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h3>👥 Invite Member to {organization?.name}</h3>
          <button className="modal-close-btn" onClick={handleClose}>×</button>
        </div>
        
        <form onSubmit={handleSubmit} className="modal-form modal-body">
          <div className="modal-form-group">
            <label htmlFor="invite-email" className="form-label">Email Address *</label>
            <input
              id="invite-email"
              type="email"
              className="form-input"
              placeholder="colleague@company.com"
              value={formData.email}
              onChange={(e) => setFormData({...formData, email: e.target.value})}
              required
              autoComplete="email"
              disabled={isSubmitting}
            />
            <div className="modal-form-help">
              The person will receive an invitation email to join the organization
            </div>
          </div>

          <div className="modal-form-group">
            <label className="form-label">Role *</label>
            <div className="modal-grid modal-grid-cols-1" style={{ gap: 'var(--space-3)' }}>
              {availableRoles.map(role => (
                <label key={role.value} className="flex items-start gap-3 p-3 border border-glass-border rounded-lg hover:bg-glass-bg cursor-pointer transition-colors">
                  <input
                    type="radio"
                    name="role"
                    value={role.value}
                    checked={formData.role === role.value}
                    onChange={(e) => setFormData({...formData, role: e.target.value})}
                    disabled={isSubmitting}
                    className="form-checkbox mt-1"
                  />
                  <div className="flex-1">
                    <div className="font-medium text-white">{role.label}</div>
                    <div className="text-sm text-gray-400">{role.description}</div>
                  </div>
                </label>
              ))}
            </div>
          </div>

          {organization && (
            <div className="modal-section">
              <h4 className="modal-section-title">Organization Information</h4>
              <div className="modal-details-grid">
                <div className="modal-detail-item">
                  <label>Organization:</label>
                  <span>{organization.name}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Current Members:</label>
                  <span>{organization.member_count || 0}/{organization.max_users}</span>
                </div>
                <div className="modal-detail-item">
                  <label>Your Role:</label>
                  <span className={`status-badge status-${organization.user_role === 'owner' ? 'active' : 'pending'}`}>
                    {organization.user_role}
                  </span>
                </div>
              </div>
            </div>
          )}

          <div className="modal-actions">
            <button 
              type="button" 
              className="btn btn-secondary" 
              onClick={handleClose}
              disabled={isSubmitting}
            >
              Cancel
            </button>
            <button 
              type="submit" 
              className="btn btn-primary"
              disabled={isSubmitting}
            >
              {isSubmitting ? (
                <span className="flex items-center gap-2">
                  <div className="spinner-tiny"></div>
                  Sending...
                </span>
              ) : (
                'Send Invitation'
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default InviteMemberModal;
