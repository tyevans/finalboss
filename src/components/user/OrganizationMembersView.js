import React from 'react';
import UserCard from './UserCard';

const OrganizationMembersView = ({ 
  members, 
  onUpdateRole, 
  onRemoveUser, 
  onSelectUser, 
  getRoleColor, 
  formatDate 
}) => {
  // Ensure members is always an array
  const membersArray = Array.isArray(members) ? members : [];
  
  if (membersArray.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">👥</div>
        <h3 className="empty-state-title">No Members Found</h3>
        <p className="empty-state-description">This organization doesn't have any members yet. Invite users to get started.</p>
      </div>
    );
  }

  return (
    <div className="card-grid grid-cols-3">
      {membersArray.map(member => {
        const user = member.user || member;
        const userId = user.id || member.user_id;
        
        return (
          <UserCard
            key={member.id || userId}
            user={user}
            member={member}
            onClick={() => onSelectUser(user)}
            onUpdateRole={(role) => onUpdateRole(userId, role)}
            onRemoveUser={() => onRemoveUser(userId)}
            getRoleColor={getRoleColor}
            formatDate={formatDate}
            showMemberActions={true}
          />
        );
      })}
    </div>
  );
};

export default OrganizationMembersView;
