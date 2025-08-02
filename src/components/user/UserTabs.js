import React from 'react';

const UserTabs = ({ activeTab, onTabChange, memberCount }) => {
  return (
    <div className="content-section">
      <div className="dashboard-nav">
        <button 
          className={`nav-btn ${activeTab === 'members' ? 'active' : ''}`}
          onClick={() => onTabChange('members')}
        >
          Organization Members ({memberCount})
        </button>
        <button 
          className={`nav-btn ${activeTab === 'all-users' ? 'active' : ''}`}
          onClick={() => onTabChange('all-users')}
        >
          All Users
        </button>
      </div>
    </div>
  );
};

export default UserTabs;
