import React from 'react';
import '../../styles/DashboardHeader.css';

const DashboardHeader = ({ 
  user, 
  logout,
  isCollapsed
}) => {
  return (
    <header className={`dashboard-header-new ${isCollapsed ? 'collapsed' : ''}`}>
      <div className="header-brand">
        <a href="#" className="brand-logo">
          🤖 FINALBOSS
        </a>
      </div>
      
      <div className="user-controls">
        <div className="user-menu">
          <span className="user-name">
            {user?.firstName || user?.username || 'User'}
          </span>
          <a 
            href="http://localhost:8080/realms/finalboss/account"
            target="_blank"
            rel="noopener noreferrer"
            className="profile-btn"
            title="Manage Profile"
          >
            👤 <span>Profile</span>
          </a>
          <button className="logout-btn" onClick={logout}>
            Sign Out
          </button>
        </div>
      </div>
    </header>
  );
};

export default DashboardHeader;
