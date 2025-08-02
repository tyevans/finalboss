import React, { useState } from 'react';
import './ConsolidatedDashboardSidebar.css';
import { 
  ChevronLeft, 
  ChevronRight, 
  Home, 
  Users, 
  Settings, 
  Cpu, 
  Building2, 
  FileText, 
  Bot, 
  Package,
  ChevronDown,
  Check
} from 'lucide-react';

const ConsolidatedDashboardSidebar = ({ 
  activeTab, 
  setActiveTab, 
  currentOrganization,
  userOrganizations = [],
  setCurrentOrganization,
  onNavigateToOrganizations,
  isCollapsed,
  setIsCollapsed
}) => {
  const [orgDropdownOpen, setOrgDropdownOpen] = useState(false);

  // Simplified navigation structure following Tufte's principle of high data-ink ratio
  const navigationItems = [
    { id: 'overview', label: 'Dashboard', icon: Home, primary: true },
    { id: 'projects', label: 'Projects', icon: Package, primary: true },
    { id: 'agents', label: 'Agents', icon: Bot, primary: true },
    { id: 'templates', label: 'Templates', icon: FileText, primary: true },
    { id: 'backends', label: 'Inference Backends', icon: Cpu, primary: true },
    { id: 'users', label: 'Team', icon: Users, primary: false },
    { id: 'organizations', label: 'Organizations', icon: Building2, primary: false },
    { id: 'settings', label: 'Settings', icon: Settings, primary: false }
  ];

  const handleOrganizationSelect = (org) => {
    setCurrentOrganization(org);
    setOrgDropdownOpen(false);
  };

  // Following Bostock's principle of clear visual hierarchy
  const renderNavigationItem = (item) => {
    const Icon = item.icon;
    const isActive = activeTab === item.id;

    return (
      <button
        key={item.id}
        className={`nav-item ${isActive ? 'active' : ''} ${item.primary ? 'primary' : 'secondary'}`}
        onClick={() => setActiveTab(item.id)}
        title={isCollapsed ? item.label : undefined}
      >
        <Icon size={18} className="nav-icon" />
        {!isCollapsed && <span className="nav-label">{item.label}</span>}
      </button>
    );
  };

  // Organization selector following Rams' "less but better" principle
  const renderOrganizationSelector = () => {
    if (!currentOrganization && userOrganizations.length === 0) {
      return null;
    }

    return (
      <div className="org-selector-container">
        <button
          className={`org-selector ${orgDropdownOpen ? 'open' : ''}`}
          onClick={() => setOrgDropdownOpen(!orgDropdownOpen)}
          disabled={userOrganizations.length <= 1}
        >
          <div className="org-content">
            <Building2 size={16} className="org-icon" />
            {!isCollapsed && (
              <>
                <div className="org-info">
                  <span className="org-name">
                    {currentOrganization?.name || 'No Organization'}
                  </span>
                </div>
                {userOrganizations.length > 1 && (
                  <ChevronDown size={14} className="dropdown-icon" />
                )}
              </>
            )}
          </div>
        </button>

        {orgDropdownOpen && userOrganizations.length > 1 && (
          <>
            <div 
              className="dropdown-backdrop" 
              onClick={() => setOrgDropdownOpen(false)}
            />
            <div className="org-dropdown">
              {userOrganizations.map(org => (
                <button
                  key={org.id}
                  className={`org-option ${currentOrganization?.id === org.id ? 'selected' : ''}`}
                  onClick={() => handleOrganizationSelect(org)}
                >
                  <Building2 size={14} />
                  <span className="org-option-name">{org.name}</span>
                  {currentOrganization?.id === org.id && (
                    <Check size={14} className="selected-icon" />
                  )}
                </button>
              ))}
              <div className="org-dropdown-footer">
                <button 
                  className="manage-orgs-btn"
                  onClick={() => {
                    setOrgDropdownOpen(false);
                    onNavigateToOrganizations();
                  }}
                >
                  Manage Organizations
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    );
  };

  return (
    <nav className={`consolidated-sidebar ${isCollapsed ? 'collapsed' : 'expanded'}`}>
      {/* Header with collapse toggle */}
      <div className="sidebar-header">
        <button
          className="collapse-toggle"
          onClick={() => setIsCollapsed(!isCollapsed)}
          title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {isCollapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>

      {/* Organization Context */}
      {renderOrganizationSelector()}

      {/* Primary Navigation */}
      <div className="nav-section primary">
        {navigationItems
          .filter(item => item.primary)
          .map(renderNavigationItem)}
      </div>

      {/* Secondary Navigation */}
      <div className="nav-section secondary">
        {navigationItems
          .filter(item => !item.primary)
          .map(renderNavigationItem)}
      </div>
    </nav>
  );
};

export default ConsolidatedDashboardSidebar;
