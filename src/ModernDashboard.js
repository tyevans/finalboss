import React, { useEffect, useState } from 'react';
import { useAuth } from './AuthContext';
import { useLocation, useNavigate } from 'react-router-dom';
import { apiClient } from './apiClient';
import { OrganizationManagement } from './components/organization';
import { AgentManagement, AgentFleetCard } from './components/agent';
import { InferenceBackendManagement } from './components/infrastructure';
import { UserManagement } from './components/user';
import { OrganizationInfo } from './components/organization';
import { ProjectManagement, ProjectDashboardCard } from './components/project';
import {
  WelcomeSection,
  StatsOverview,
  RecentActivityCard,
  PerformanceMetricsCard,
  QuickActionsCard
} from './components/dashboard';
import ModernDashboardLayout from './components/dashboard/ModernDashboardLayout';

const tabMap = {
  '/dashboard': 'overview',
  '/organizations': 'organizations',
  '/projects': 'projects',
  '/agents': 'agents',
  '/backends': 'backends',
  '/users': 'users',
};

const ModernDashboard = () => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [currentOrganization, setCurrentOrganization] = useState(null);
  const [navigationPath, setNavigationPath] = useState([]);
  const [userOrganizations, setUserOrganizations] = useState([]);
  const [organizationStats, setOrganizationStats] = useState({
    totalOrgs: 0,
    totalMembers: 0,
    ownedOrgs: 0
  });

  // Determine active tab from location
  const activeTab = tabMap[location.pathname] || 'overview';

  // Navigation handlers now use router
  const handleNavigateToOrganizations = () => {
    navigate('/organizations');
    setNavigationPath([]);
  };

  const handleNavigateToProjects = () => {
    navigate('/projects');
    setNavigationPath([]);
  };

  const handleNavigate = (targetId) => {
    const path = Object.keys(tabMap).find(key => tabMap[key] === targetId) || '/dashboard';
    navigate(path);
    setNavigationPath([]);
  };

  // Load user organizations on component mount
  useEffect(() => {
    loadUserOrganizations();
  }, []);

  const loadUserOrganizations = async () => {
    try {
      const orgs = await apiClient.getOrganizations();
      console.log('Loaded organizations:', orgs);
      if (Array.isArray(orgs) && orgs.length > 0) {
        setUserOrganizations(orgs);
        if (!currentOrganization) {
          setCurrentOrganization(orgs[0]);
        }
        setOrganizationStats({
          totalOrgs: orgs.length,
          totalMembers: orgs.reduce((sum, org) => sum + (org.memberCount || 0), 0),
          ownedOrgs: orgs.filter(org => org.role === 'owner').length
        });
      } else {
        console.log('No organizations found or empty array returned');
        setUserOrganizations([]);
      }
    } catch (error) {
      console.error('Failed to load organizations:', error);
      setUserOrganizations([]);
    }
  };

  const renderTabContent = () => {
    switch (activeTab) {
      case 'overview':
        return (
          <div className="dashboard-content">
            <div className="grid grid-cols-1 gap-8">
              <WelcomeSection
                user={user}
                currentOrganization={currentOrganization}
                onNavigateToProjects={handleNavigateToProjects}
              />
              {currentOrganization && (
                <>
                  <StatsOverview currentOrganization={currentOrganization} />
                  <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
                    <ProjectDashboardCard currentOrganization={currentOrganization} />
                    <AgentFleetCard currentOrganization={currentOrganization} />
                  </div>
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <RecentActivityCard currentOrganization={currentOrganization} />
                    <PerformanceMetricsCard currentOrganization={currentOrganization} />
                  </div>
                  <QuickActionsCard
                    currentOrganization={currentOrganization}
                    onNavigateToProjects={handleNavigateToProjects}
                  />
                </>
              )}
              {!currentOrganization && userOrganizations.length === 0 && (
                <div className="no-organization-section">
                  <div className="empty-state">
                    <div className="empty-state-icon">🏢</div>
                    <h3 className="empty-state-title">No Organizations</h3>
                    <p className="empty-state-description">
                      You need to be part of an organization to access the dashboard features.
                    </p>
                    <button
                      className="btn btn-primary"
                      onClick={handleNavigateToOrganizations}
                    >
                      Create or Join Organization
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        );
      case 'agents':
        return <AgentManagement currentOrganization={currentOrganization} />;
      case 'projects':
        return <ProjectManagement currentOrganization={currentOrganization} />;
      case 'backends':
        return <InferenceBackendManagement currentOrganization={currentOrganization} />;
      case 'users':
        return <UserManagement currentOrganization={currentOrganization} />;
      case 'organizations':
        return <OrganizationManagement currentUser={user} />;
      default:
        return (
          <div className="error-container">
            <h2 className="error-title">Page Not Found</h2>
            <p className="error-message">The requested page could not be found.</p>
            <button
              className="btn btn-primary"
              onClick={() => navigate('/dashboard')}
            >
              Return to Dashboard
            </button>
          </div>
        );
    }
  };

  return (
    <ModernDashboardLayout
      user={user}
      logout={logout}
      activeTab={activeTab}
      setActiveTab={handleNavigate}
      currentOrganization={currentOrganization}
      userOrganizations={userOrganizations}
      setCurrentOrganization={setCurrentOrganization}
      onNavigateToOrganizations={handleNavigateToOrganizations}
      navigationPath={navigationPath}
      onNavigate={handleNavigate}
    >
      {renderTabContent()}
    </ModernDashboardLayout>
  );
};

export default ModernDashboard;
