import React, { useState, useEffect } from 'react';
import { ChevronLeft, ChevronRight, Search, Home, Users, Settings, Layers, Cpu, Building2, FileText, Bot, Package } from 'lucide-react';

const NavigationSidebar = ({ 
  activeTab, 
  setActiveTab, 
  currentOrganization,
  userOrganizations,
  isCollapsed,
  setIsCollapsed,
  onNavigateToOrganizations 
}) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [hoveredItem, setHoveredItem] = useState(null);

  // Navigation structure with hierarchy and metadata
  const navigationStructure = [
    {
      id: 'overview',
      label: 'Dashboard',
      icon: Home,
      shortcut: '⌘1',
      primary: true
    },
    {
      id: 'projects',
      label: 'Projects',
      icon: Package,
      shortcut: '⌘2',
      primary: true,
      badge: 'count', // Will show project count
      description: 'Manage your projects and deployments'
    },
    {
      id: 'agents',
      label: 'Agents',
      icon: Bot,
      shortcut: '⌘3',
      primary: true,
      badge: 'count',
      description: 'AI agents and automation'
    },
    {
      id: 'templates',
      label: 'Templates',
      icon: FileText,
      shortcut: '⌘4',
      primary: true,
      badge: 'count',
      description: 'Project templates and blueprints'
    },
    {
      id: 'backends',
      label: 'Inference Backends',
      icon: Cpu,
      shortcut: '⌘5',
      primary: true,
      badge: 'status',
      description: 'AI model backends and APIs'
    },
    {
      id: 'separator1',
      type: 'separator'
    },
    {
      id: 'users',
      label: 'Team Members',
      icon: Users,
      shortcut: '⌘6',
      primary: false,
      badge: 'count',
      description: 'Manage team members and permissions'
    },
    {
      id: 'organizations',
      label: 'Organizations',
      icon: Building2,
      shortcut: '⌘7',
      primary: false,
      description: 'Organization settings and management'
    },
    {
      id: 'separator2',
      type: 'separator'
    },
    {
      id: 'settings',
      label: 'Settings',
      icon: Settings,
      primary: false,
      description: 'Application preferences and configuration'
    }
  ];

  // Filter navigation based on search
  const filteredNavigation = navigationStructure.filter(item => {
    if (item.type === 'separator') return !searchQuery;
    return !searchQuery || item.label.toLowerCase().includes(searchQuery.toLowerCase());
  });

  // Mock function to get counts - replace with actual data
  const getBadgeContent = (item) => {
    switch (item.badge) {
      case 'count':
        return Math.floor(Math.random() * 99) + 1; // Replace with actual counts
      case 'status':
        return '●'; // Status indicator
      default:
        return null;
    }
  };

  // Keyboard navigation
  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.metaKey || e.ctrlKey) {
        const number = parseInt(e.key);
        if (number >= 1 && number <= 7) {
          e.preventDefault();
          const item = navigationStructure.find(item => item.shortcut === `⌘${number}`);
          if (item) setActiveTab(item.id);
        }
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [setActiveTab]);

  return (
    <nav className={`navigation-sidebar ${isCollapsed ? 'collapsed' : 'expanded'}`}>
      {/* Sidebar Header */}
      <div className="sidebar-header">
        {!isCollapsed && (
          <div className="sidebar-search">
            <Search className="search-icon" size={16} />
            <input
              type="text"
              placeholder="Search navigation..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="search-input"
            />
          </div>
        )}
        <button
          className="sidebar-toggle"
          onClick={() => setIsCollapsed(!isCollapsed)}
          title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          {isCollapsed ? <ChevronRight size={16} /> : <ChevronLeft size={16} />}
        </button>
      </div>

      {/* Organization Context */}
      {currentOrganization && (
        <div className="organization-context">
          <div className="org-indicator">
            <Building2 size={16} />
            {!isCollapsed && (
              <div className="org-info">
                <div className="org-name">{currentOrganization.name}</div>
                <div className="org-role">Administrator</div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Navigation Items */}
      <div className="navigation-items">
        {filteredNavigation.map(item => {
          if (item.type === 'separator') {
            return <div key={item.id} className="nav-separator" />;
          }

          const Icon = item.icon;
          const isActive = activeTab === item.id;
          const isHovered = hoveredItem === item.id;
          const badgeContent = getBadgeContent(item);

          return (
            <div
              key={item.id}
              className={`nav-item ${isActive ? 'active' : ''} ${item.primary ? 'primary' : 'secondary'}`}
              onClick={() => setActiveTab(item.id)}
              onMouseEnter={() => setHoveredItem(item.id)}
              onMouseLeave={() => setHoveredItem(null)}
              title={isCollapsed ? item.label : item.description}
            >
              <div className="nav-item-content">
                <div className="nav-icon">
                  <Icon size={16} />
                </div>
                {!isCollapsed && (
                  <>
                    <div className="nav-label">{item.label}</div>
                    {badgeContent && (
                      <div className={`nav-badge ${item.badge}`}>
                        {badgeContent}
                      </div>
                    )}
                    {item.shortcut && (
                      <div className="nav-shortcut">{item.shortcut}</div>
                    )}
                  </>
                )}
              </div>
              
              {/* Tooltip for collapsed state */}
              {isCollapsed && isHovered && (
                <div className="nav-tooltip">
                  <div className="tooltip-content">
                    <div className="tooltip-label">{item.label}</div>
                    {item.description && (
                      <div className="tooltip-description">{item.description}</div>
                    )}
                    {item.shortcut && (
                      <div className="tooltip-shortcut">{item.shortcut}</div>
                    )}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Quick Actions */}
      {!isCollapsed && (
        <div className="sidebar-footer">
          <div className="quick-actions">
            <button className="quick-action" title="Create new project">
              + New Project
            </button>
          </div>
        </div>
      )}
    </nav>
  );
};

export default NavigationSidebar;
