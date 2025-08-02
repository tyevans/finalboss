import React from 'react';

const MembersList = ({ 
  members, 
  organization,
  onInviteClick,
  onRemoveMember,
  onUpdateMemberRole 
}) => {
  const canManageMembers = organization?.user_role === 'owner' || organization?.user_role === 'admin';
  
  // Ensure members is always an array
  const membersArray = Array.isArray(members) ? members : [];
  
  const canEditMember = (memberRole) => {
    if (organization?.user_role === 'owner') return true;
    if (organization?.user_role === 'admin' && !['owner', 'admin'].includes(memberRole)) return true;
    return false;
  };

  return (
    <div className="card">
      <div className="card-header">
        <h4 className="card-title">👥 Members ({membersArray.length})</h4>
        {canManageMembers && (
          <button 
            className="btn btn-sm btn-primary"
            onClick={onInviteClick}
            title="Invite Member"
          >
            + Invite
          </button>
        )}
      </div>

      <div className="card-body">
        {membersArray.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-icon">👥</div>
            <h3 className="empty-state-title">No Members</h3>
            <p className="empty-state-description">This organization doesn't have any members yet</p>
            {canManageMembers && (
              <button className="btn btn-primary" onClick={onInviteClick}>
                Invite your first member
              </button>
            )}
          </div>
        ) : (
          <div className="list">
            {membersArray.map(member => (
              <div key={member.user.id} className="list-item">
                <div className="flex items-center gap-4">
                  <div className="card-avatar">
                    {member.user.first_name?.[0]}{member.user.last_name?.[0]}
                  </div>
                  
                  <div className="flex-1">
                    <div className="font-medium text-white">
                      {member.user.first_name} {member.user.last_name}
                    </div>
                    <div className="text-sm text-gray-400">{member.user.email}</div>
                    <div className="text-xs text-gray-500">
                      Joined {new Date(member.created_at || member.user.created_at).toLocaleDateString()}
                    </div>
                  </div>
                  
                  <div className="flex items-center gap-3">
                    <select 
                      value={member.role}
                      onChange={(e) => onUpdateMemberRole(member.user.id, e.target.value)}
                      disabled={!canEditMember(member.role)}
                      className="form-select"
                      style={{ minWidth: '120px' }}
                    >
                      <option value="viewer">Viewer</option>
                      <option value="member">Member</option>
                      <option value="admin">Admin</option>
                      <option value="owner">Owner</option>
                    </select>
                    
                    {canEditMember(member.role) && (
                      <button 
                        className="btn btn-sm btn-danger"
                        onClick={() => onRemoveMember(member.user.id)}
                        title="Remove member"
                      >
                        🗑️
                      </button>
                    )}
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

export default MembersList;
