import React, { useState } from 'react';
import ConsolidatedDashboardSidebar from './ConsolidatedDashboardSidebar';
import BreadcrumbNav from './BreadcrumbNav';
import DashboardHeader from './DashboardHeader';

const ModernDashboardLayout = ({ 
  children,
  user,
  logout,
  activeTab,
  currentOrganization,
  userOrganizations,
  setCurrentOrganization,
  onNavigateToOrganizations,
  navigationPath = []
}) => {
  const [isCollapsed, setIsCollapsed] = useState(false);

  return (
    <div className={`dashboard-layout ${isCollapsed ? 'sidebar-collapsed' : ''}`}>
      {/* Consolidated Navigation Sidebar */}
      <ConsolidatedDashboardSidebar
        activeTab={activeTab}
        currentOrganization={currentOrganization}
        userOrganizations={userOrganizations}
        setCurrentOrganization={setCurrentOrganization}
        onNavigateToOrganizations={onNavigateToOrganizations}
        isCollapsed={isCollapsed}
        setIsCollapsed={setIsCollapsed}
      />

      {/* Main Content Area - Header, Breadcrumb, and Content */}
      <div className="main-content-area">
        {/* Header */}
        <DashboardHeader
          user={user}
          logout={logout}
          isCollapsed={isCollapsed}
        />

        {/* Breadcrumb Navigation */}
        <BreadcrumbNav
          activeTab={activeTab}
          currentOrganization={currentOrganization}
          navigationPath={navigationPath}
        />

        {/* Main Content */}
        <main className="main-content">
          {children}
        </main>
      </div>
    </div>
  );
};

export default ModernDashboardLayout;
