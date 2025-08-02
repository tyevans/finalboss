import React from 'react';

const DashboardHeader = ({ 
  user, 
  logout, 
  activeTab, 
  setActiveTab, 
  currentOrganization, 
  userOrganizations, 
  setCurrentOrganization, 
  onNavigateToOrganizations 
}) => {
  return (
    <header className="dashboard-header">
      <div className="header-content">
        <div className="header-left">
          <h1 className="dashboard-title">🤖 FINALBOSS</h1>
          <div className="organization-context">
            <select 
              className="org-context-selector"
              value={currentOrganization?.id || ''}
              onChange={(e) => {
                const selectedOrg = Array.isArray(userOrganizations) 
                  ? userOrganizations.find(org => org.id === e.target.value)
                  : null;
                setCurrentOrganization(selectedOrg);
              }}
              title="Switch Organization"
            >
              {(!Array.isArray(userOrganizations) || userOrganizations.length === 0) && (
                <option value="">No organizations</option>
              )}
              {Array.isArray(userOrganizations) && userOrganizations.map(org => (
                <option key={org.id} value={org.id}>
                  🏢 {org.name}
                </option>
              ))}
            </select>
          </div>
        </div>
        <div className="header-right">
          <nav className="dashboard-nav">
            <button 
              className={`nav-btn ${activeTab === 'overview' ? 'active' : ''}`}
              onClick={() => setActiveTab('overview')}
            >
              📊 Overview
            </button>
            <button 
              className={`nav-btn ${activeTab === 'agents' ? 'active' : ''}`}
              onClick={() => setActiveTab('agents')}
            >
              🤖 Agents
            </button>
            <button 
              className={`nav-btn ${activeTab === 'backends' ? 'active' : ''}`}
              onClick={() => setActiveTab('backends')}
            >
              🔧 Backends
            </button>
            <button 
              className={`nav-btn ${activeTab === 'users' ? 'active' : ''}`}
              onClick={() => setActiveTab('users')}
            >
              👥 Users
            </button>
            <button 
              className={`nav-btn ${activeTab === 'organizations' ? 'active' : ''}`}
              onClick={() => setActiveTab('organizations')}
            >
              🏢 Organizations
            </button>
          </nav>
          <div className="user-menu">
            <span className="user-name">
              {user?.firstName || user?.username || 'User'}
            </span>
            <button 
              className="profile-btn"
              onClick={() => window.open('http://localhost:8080/realms/finalboss/account', '_blank')}
              title="Manage Profile"
            >
              👤 Profile
            </button>
            <button className="logout-btn" onClick={logout}>
              Sign Out
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};

export default DashboardHeader;
