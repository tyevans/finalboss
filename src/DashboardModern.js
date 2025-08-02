import React, { useState, useEffect } from 'react';
import { useAuth } from './AuthContext';
import { apiClient } from './apiClient';
import { OrganizationManagement } from './components/organization';
import { AgentManagement, AgentFleetCard } from './components/agent';
import { InferenceBackendManagement } from './components/infrastructure';
import { UserManagement } from './components/user';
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

/**
 * Modern Dashboard Component
 * 
 * This dashboard implementation follows our design system principles:
 * 
 * Edward Tufte - "Data-Ink Ratio":
 * - High information density with minimal visual noise
 * - Clear visual hierarchy through consistent component structure
 * - Semantic glass-morphism effects rather than decorative elements
 * 
 * Mike Bostock - "Functional Visual Design":
 * - Purposeful interactions with clear feedback
 * - Responsive grid layouts that maintain functionality
 * - Logical component grouping for scannable interface
 * 
 * Dieter Rams - "Less But Better":
 * - Every UI element serves a clear purpose
 * - Consolidated component architecture reduces complexity
 * - Honest design that clearly communicates system state
 */

const Dashboard = () => {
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
      <div className="container">
        <div className="grid grid-cols-1 gap-8">
          <WelcomeSection 
            user={user} 
            currentOrganization={currentOrganization}
            onNavigateToProjects={handleNavigateToProjects}
            onNavigateToTemplates={handleNavigateToTemplates}
          />
          
          {currentOrganization && (
            <>
              <StatsOverview 
                currentOrganization={currentOrganization} 
                organizationStats={organizationStats}
              />
              
              {/* Following Tufte's principle: High information density with clear visual hierarchy */}
              <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
                <ProjectDashboardCard currentOrganization={currentOrganization} />
                <AgentFleetCard currentOrganization={currentOrganization} />
                <TemplateDashboardCard currentUser={user} />
              </div>
              
              {/* Bostock's principle: Functional visual design with purposeful grouping */}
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
              <div className="empty-state glass-container">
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
    </div>
  );      case 'agents':
        return (
          <div className="dashboard-content">
            <div className="container">
              <AgentManagement currentOrganization={currentOrganization} />
            </div>
          </div>
        );

      case 'projects':
        return (
          <div className="dashboard-content">
            <div className="container">
              <ProjectManagement currentOrganization={currentOrganization} />
            </div>
          </div>
        );

      case 'templates':
        return (
          <div className="dashboard-content">
            <div className="container">
              <TemplateManagement currentUser={user} />
            </div>
          </div>
        );

      case 'backends':
        return (
          <div className="dashboard-content">
            <div className="container">
              <InferenceBackendManagement currentOrganization={currentOrganization} />
            </div>
          </div>
        );

      case 'users':
        return (
          <div className="dashboard-content">
            <div className="container">
              <UserManagement currentOrganization={currentOrganization} />
            </div>
          </div>
        );

      case 'organizations':
        return (
          <div className="dashboard-content">
            <div className="container">
              <OrganizationManagement currentUser={user} />
            </div>
          </div>
        );

      default:
        return (
          <div className="dashboard-content">
            <div className="container">
              {/* Rams' principle: Honest design that communicates state clearly */}
              <div className="error-container glass-container">
                <div className="error-state-icon">🔍</div>
                <h2 className="error-title">Page Not Found</h2>
                <p className="error-message">
                  The requested page could not be found. Return to the dashboard to continue.
                </p>
                <button 
                  className="btn btn-primary"
                  onClick={() => setActiveTab('overview')}
                >
                  Return to Dashboard
                </button>
              </div>
            </div>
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

export default Dashboard;
