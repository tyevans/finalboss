import React from 'react';

const UserAvatar = ({ user, size = 'medium' }) => {
  const sizeClass = `avatar-${size}`;
  
  if (user.avatar_url) {
    return (
      <div className={`user-avatar ${sizeClass}`}>
        <img src={user.avatar_url} alt={user.display_name || user.username} />
      </div>
    );
  }

  return (
    <div className={`user-avatar ${sizeClass}`}>
      <div className="avatar-placeholder">
        {(user.display_name || user.username || 'U').charAt(0).toUpperCase()}
      </div>
    </div>
  );
};

export default UserAvatar;
