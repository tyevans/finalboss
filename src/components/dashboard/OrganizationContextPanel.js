import React, { useState } from 'react';
import { Building2, ChevronDown, Check, Users, Crown, Settings } from 'lucide-react';

const OrganizationContextPanel = ({ 
  currentOrganization, 
  userOrganizations, 
  setCurrentOrganization,
  onManageOrganizations 
}) => {
  const [isDropdownOpen, setIsDropdownOpen] = useState(false);

  const handleOrganizationSelect = (org) => {
    setCurrentOrganization(org);
    setIsDropdownOpen(false);
  };

  // Get user's role in organization
  const getUserRole = (org) => {
    // This would come from your actual data structure
    return 'Administrator'; // Placeholder
  };

  const getOrganizationStats = (org) => {
    // This would come from your actual data
    return {
      projects: Math.floor(Math.random() * 50) + 1,
      members: Math.floor(Math.random() * 20) + 1,
      agents: Math.floor(Math.random() * 10) + 1
    };
  };

  if (!Array.isArray(userOrganizations) || userOrganizations.length === 0) {
    return (
      <div className="org-context-panel empty">
        <div className="org-empty-state">
          <Building2 size={24} />
          <div className="empty-text">
            <h3>No Organizations</h3>
            <p>Create or join an organization to get started</p>
          </div>
          <button className="create-org-btn" onClick={onManageOrganizations}>
            Create Organization
          </button>
        </div>
      </div>
    );
  }

  const stats = currentOrganization ? getOrganizationStats(currentOrganization) : null;

  return (
    <div className="org-context-panel">
      {/* Current Organization Display */}
      <div className="current-org-display">
        <div 
          className="org-selector"
          onClick={() => setIsDropdownOpen(!isDropdownOpen)}
        >
          <div className="org-main-info">
            <div className="org-icon">
              <Building2 size={20} />
            </div>
            <div className="org-details">
              <div className="org-name">
                {currentOrganization?.name || 'Select Organization'}
              </div>
              {currentOrganization && (
                <div className="org-role">
                  <Crown size={12} />
                  {getUserRole(currentOrganization)}
                </div>
              )}
            </div>
          </div>
          <ChevronDown 
            className={`dropdown-arrow ${isDropdownOpen ? 'open' : ''}`} 
            size={16} 
          />
        </div>

        {/* Organization Stats */}
        {currentOrganization && stats && (
          <div className="org-stats">
            <div className="stat-item">
              <span className="stat-value">{stats.projects}</span>
              <span className="stat-label">Projects</span>
            </div>
            <div className="stat-item">
              <span className="stat-value">{stats.members}</span>
              <span className="stat-label">Members</span>
            </div>
            <div className="stat-item">
              <span className="stat-value">{stats.agents}</span>
              <span className="stat-label">Agents</span>
            </div>
          </div>
        )}
      </div>

      {/* Organization Dropdown */}
      {isDropdownOpen && (
        <>
          <div 
            className="dropdown-overlay" 
            onClick={() => setIsDropdownOpen(false)}
          />
          <div className="org-dropdown">
            <div className="dropdown-header">
              <h4>Switch Organization</h4>
            </div>
            <div className="org-list">
              {userOrganizations.map(org => {
                const isSelected = currentOrganization?.id === org.id;
                const orgStats = getOrganizationStats(org);
                
                return (
                  <div
                    key={org.id}
                    className={`org-option ${isSelected ? 'selected' : ''}`}
                    onClick={() => handleOrganizationSelect(org)}
                  >
                    <div className="org-option-main">
                      <div className="org-option-icon">
                        <Building2 size={16} />
                      </div>
                      <div className="org-option-info">
                        <div className="org-option-name">{org.name}</div>
                        <div className="org-option-role">
                          <Crown size={10} />
                          {getUserRole(org)}
                        </div>
                      </div>
                      {isSelected && (
                        <Check className="selected-icon" size={16} />
                      )}
                    </div>
                    <div className="org-option-stats">
                      <span>{orgStats.projects} projects</span>
                      <span>{orgStats.members} members</span>
                    </div>
                  </div>
                );
              })}
            </div>
            <div className="dropdown-footer">
              <button 
                className="manage-orgs-btn"
                onClick={() => {
                  setIsDropdownOpen(false);
                  onManageOrganizations();
                }}
              >
                <Settings size={14} />
                Manage Organizations
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

export default OrganizationContextPanel;
