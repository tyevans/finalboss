import React, { useState, useEffect } from 'react';
import { useAuth } from './AuthContext';
import { apiClient } from './apiClient';
import { OrganizationManagement } from './components/organization';
import { AgentManagement, AgentFleetCard } from './components/agent';
import { InferenceBackendManagement } from './components/infrastructure';
import { UserManagement } from './components/user';
import { OrganizationInfo } from './components/organization';
import { ProjectManagement, ProjectDashboardCard } from './components/project';
import { TemplateManagement, TemplateDashboardCard } from './components/template';
import { 
  WelcomeSection, 
  StatsOverview, 
  RecentActivityCard, 
  PerformanceMetricsCard, 
  QuickActionsCard 
} from './components/dashboard';
import ModernDashboardLayout from './components/dashboard/ModernDashboardLayout';

const ModernDashboard = () => {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState('overview');
  const [currentOrganization, setCurrentOrganization] = useState(null);
  const [navigationPath, setNavigationPath] = useState([]);

  const handleNavigateToOrganizations = () => {
    setActiveTab('organizations');
    setNavigationPath([]);
  };

  const handleNavigateToProjects = () => {
    setActiveTab('projects');
    setNavigationPath([]);
  };

  const handleNavigateToTemplates = () => {
    setActiveTab('templates');
    setNavigationPath([]);
  };

  const handleNavigate = (targetId) => {
    setActiveTab(targetId);
    setNavigationPath([]);
  };

  const [userOrganizations, setUserOrganizations] = useState([]);
  const [organizationStats, setOrganizationStats] = useState({
    totalOrgs: 0,
    totalMembers: 0,
    ownedOrgs: 0
  });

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
        
        // Set the first organization as current if none is set
        if (!currentOrganization) {
          setCurrentOrganization(orgs[0]);
        }
        
        // Calculate organization stats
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
                onNavigateToTemplates={handleNavigateToTemplates}
              />
              
              {currentOrganization && (
                <>
                  <StatsOverview currentOrganization={currentOrganization} />
                  
                  <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
                    <ProjectDashboardCard currentOrganization={currentOrganization} />
                    <AgentFleetCard currentOrganization={currentOrganization} />
                    <TemplateDashboardCard currentUser={user} />
                  </div>
                  
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <RecentActivityCard currentOrganization={currentOrganization} />
                    <PerformanceMetricsCard currentOrganization={currentOrganization} />
                  </div>
                  
                  <QuickActionsCard 
                    currentOrganization={currentOrganization}
                    onNavigateToProjects={handleNavigateToProjects}
                    onNavigateToTemplates={handleNavigateToTemplates}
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

      case 'templates':
        return <TemplateManagement currentUser={user} />;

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
              onClick={() => setActiveTab('overview')}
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
      setActiveTab={setActiveTab}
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
