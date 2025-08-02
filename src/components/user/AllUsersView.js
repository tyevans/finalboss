import React from 'react';
import UserCard from './UserCard';

const AllUsersView = ({ 
  users, 
  currentOrganization, 
  orgMembers, 
  onAddUser, 
  onSelectUser, 
  searchQuery, 
  formatDate 
}) => {
  // Ensure arrays are always arrays
  const usersArray = Array.isArray(users) ? users : [];
  const orgMembersArray = Array.isArray(orgMembers) ? orgMembers : [];
  
  const isUserInOrg = (userId) => {
    return orgMembersArray.some(member => member.user_id === userId || member.user?.id === userId);
  };

  if (usersArray.length === 0 && searchQuery) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">🔍</div>
        <h3 className="empty-state-title">No Users Found</h3>
        <p className="empty-state-description">No users match your search criteria. Try a different search term.</p>
      </div>
    );
  }

  if (usersArray.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">👥</div>
        <h3 className="empty-state-title">No Users Found</h3>
        <p className="empty-state-description">No users are available to display.</p>
      </div>
    );
  }

  return (
    <div className="card-grid grid-cols-3">
      {usersArray.map(user => (
        <UserCard
          key={user.id}
          user={user}
          onClick={() => onSelectUser(user)}
          onAddUser={(role) => onAddUser(user.id, role)}
          isUserInOrg={isUserInOrg(user.id)}
          formatDate={formatDate}
          showAddActions={true}
        />
      ))}
    </div>
  );
};

export default AllUsersView;
