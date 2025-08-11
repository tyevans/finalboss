import React, { useState, useEffect } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from './AuthContext';
import apiClient from './api';
import { OrganizationManagement } from './components/organization';
import { AgentFleetCard, AgentChatPage } from './components/agent';
import ECSAgentManagement from './components/agent/ECSAgentManagement';
import EnhancedAgentChat from './components/agent/EnhancedAgentChat';
import AgentDetailsPage from './components/agent/AgentDetailsPage';
import ECSChat from './components/agent/ECSChat';
import { InferenceBackendManagement } from './components/infrastructure';
import { UserManagement } from './components/user';
import { ProjectManagement, ProjectDashboardCard, ProjectView } from './components/project';
import { ToolsManagement } from './components/tools';
import { MCPServerManagement } from './components/mcp';
import { 
  WelcomeSection, 
  StatsOverview, 
  RecentActivityCard, 
  PerformanceMetricsCard, 
  QuickActionsCard,
  ToolsCard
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
  const navigate = useNavigate();
  const location = useLocation();
  
  // Extract tab from URL path
  const getActiveTabFromPath = () => {
    const path = location.pathname;
    if (path === '/organizations') return 'organizations';
    if (path === '/projects') return 'projects';
    if (path.startsWith('/projects/')) return 'project-detail';
    if (path.startsWith('/agents/')) return 'agent-detail';
    if (path === '/agents' || path === '/agents-ecs') return 'agents';
    if (path === '/chat') return 'chat';
    if (path === '/chat-ecs') return 'chat-ecs';
    if (path === '/tools') return 'tools';
    if (path === '/mcp-servers') return 'mcp-servers';
    if (path === '/backends') return 'backends';
    if (path === '/users') return 'users';
    return 'overview'; // Default to overview for /dashboard and any other paths
  };

  const [activeTab, setActiveTab] = useState(getActiveTabFromPath());
  const [currentOrganization, setCurrentOrganization] = useState(null);
  const [navigationPath, setNavigationPath] = useState([]);

  // Update active tab when URL changes
  useEffect(() => {
    setActiveTab(getActiveTabFromPath());
  }, [location.pathname]);

  const handleNavigateToOrganizations = () => {
    navigate('/organizations');
    setNavigationPath([]);
  };

  const handleNavigateToProjects = () => {
    navigate('/projects');
    setNavigationPath([]);
  };


  const handleNavigateToTools = () => {
    navigate('/tools');
    setNavigationPath([]);
  };

  const handleNavigate = (targetId) => {
    const routeMap = {
      'overview': '/dashboard',
      'organizations': '/organizations',
      'projects': '/projects',
      'agents': '/agents',
      'chat': '/chat',
      'chat-ecs': '/chat-ecs',
      'tools': '/tools',
      'backends': '/backends',
      'users': '/users'
    };
    
    navigate(routeMap[targetId] || '/dashboard');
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
                <AgentFleetCard 
                  currentOrganization={currentOrganization} 
                />
                <ToolsCard 
                  currentOrganization={currentOrganization}
                />
              </div>
              
              {/* Bostock's principle: Functional visual design with purposeful grouping */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <RecentActivityCard currentOrganization={currentOrganization} />
                <PerformanceMetricsCard currentOrganization={currentOrganization} />
              </div>
              
              <QuickActionsCard 
                currentOrganization={currentOrganization}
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
  );

      case 'agents':
        return (
          <div className="dashboard-content">
            <div className="container">
              <ECSAgentManagement currentOrganization={currentOrganization} />
            </div>
          </div>
        );

      case 'chat':
        return (
          <div className="dashboard-content">
            <AgentChatPage currentOrganization={currentOrganization} />
          </div>
        );

      case 'chat-ecs':
        return (
          <div className="dashboard-content">
            <div className="container">
              <ECSChat />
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

      case 'project-detail':
        return (
          <div className="dashboard-content">
            <div className="container">
              <ProjectView currentOrganization={currentOrganization} />
            </div>
          </div>
        );
      case 'agent-detail':
        return (
          <div className="dashboard-content">
            <div className="container">
              <AgentDetailsPage currentOrganization={currentOrganization} />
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

      case 'tools':
        return (
          <div className="dashboard-content">
            <div className="container">
              <ToolsManagement currentOrganization={currentOrganization} />
            </div>
          </div>
        );

      case 'mcp-servers':
        return (
          <div className="dashboard-content">
            <div className="container">
              <MCPServerManagement organizationId={currentOrganization?.id} />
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
                  onClick={() => navigate('/dashboard')}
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
      currentOrganization={currentOrganization}
      userOrganizations={userOrganizations}
      setCurrentOrganization={setCurrentOrganization}
      onNavigateToOrganizations={handleNavigateToOrganizations}
      navigationPath={navigationPath}
    >
      {renderTabContent()}
    </ModernDashboardLayout>
  );
};

export default Dashboard;
