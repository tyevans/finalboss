import React, { useState, useEffect } from 'react';
import { useAuth } from './AuthContext';
import { apiClient } from './apiClient';
import { OrganizationManager } from './components/organization';
import { AgentManagement, AgentFleetCard } from './components/agent';
import { InferenceBackendManagement } from './components/infrastructure';
import { UserManagement } from './components/user';
import { OrganizationInfo } from './components/organization';
import { 
  DashboardHeader, 
  WelcomeSection, 
  StatsOverview, 
  RecentActivityCard, 
  PerformanceMetricsCard, 
  QuickActionsCard 
} from './components/dashboard';

const Dashboard = () => {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState('overview');
  const [currentOrganization, setCurrentOrganization] = useState(null);

  const handleNavigateToOrganizations = () => {
    setActiveTab('organizations');
  };
  const [userOrganizations, setUserOrganizations] = useState([]);
  const [organizationStats, setOrganizationStats] = useState({
    totalOrgs: 0,
    totalMembers: 0,
    ownedOrgs: 0
  });

  // Test API connectivity on component mount
  useEffect(() => {
    loadUserOrganizations();
  }, []);

  const loadUserOrganizations = async () => {
    try {
      const orgs = await apiClient.getOrganizations();
      
      // Ensure orgs is always an array
      const organizationsArray = Array.isArray(orgs) ? orgs : [];
      setUserOrganizations(organizationsArray);
      
      // Set the first organization as current if none selected
      if (organizationsArray.length > 0 && !currentOrganization) {
        setCurrentOrganization(organizationsArray[0]);
      }
      
      // Calculate stats
      const stats = {
        totalOrgs: organizationsArray.length,
        totalMembers: organizationsArray.reduce((sum, org) => sum + (org.member_count || 0), 0),
        ownedOrgs: organizationsArray.filter(org => org.user_role === 'owner').length
      };
      setOrganizationStats(stats);
    } catch (error) {
      console.error('Failed to load user organizations:', error);
      // Ensure userOrganizations is always an array even on error
      setUserOrganizations([]);
      setOrganizationStats({
        totalOrgs: 0,
        totalMembers: 0,
        ownedOrgs: 0
      });
    }
  };

  return (
    <div className="min-h-screen bg-gradient-dark text-white font-family-primary">
      {/* Header */}
      <DashboardHeader 
        user={user}
        logout={logout}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        currentOrganization={currentOrganization}
        userOrganizations={userOrganizations}
        setCurrentOrganization={setCurrentOrganization}
        onNavigateToOrganizations={handleNavigateToOrganizations}
      />



      {/* Main Content */}
      <main className="container flex flex-col gap-8 p-8">
        {activeTab === 'overview' && (
          <>
            {/* Welcome Section */}
            <WelcomeSection user={user} currentOrganization={currentOrganization} />

            {/* Stats Overview */}
            <StatsOverview 
              organizationStats={organizationStats} 
              currentOrganization={currentOrganization}
            />

            {/* Organization Info */}
            <OrganizationInfo 
              currentOrganization={currentOrganization}
              userOrganizations={userOrganizations}
              onNavigateToOrganizations={handleNavigateToOrganizations}
            />

            {/* Main Grid */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              {/* Agent Management */}
              <AgentFleetCard 
                currentOrganization={currentOrganization}
                onNavigateToAgents={() => setActiveTab('agents')}
              />

              {/* Recent Activity */}
              <RecentActivityCard currentOrganization={currentOrganization} />

              {/* Performance Metrics */}
              <PerformanceMetricsCard />

              {/* Quick Actions */}
              <QuickActionsCard 
                onNavigateToOrganizations={handleNavigateToOrganizations}
                onNavigateToAgents={() => setActiveTab('agents')}
              />
            </div>
          </>
        )}

        {activeTab === 'agents' && (
          <AgentManagement currentOrganization={currentOrganization} />
        )}

        {activeTab === 'backends' && (
          <InferenceBackendManagement currentOrganization={currentOrganization} />
        )}

        {activeTab === 'users' && (
          <UserManagement currentOrganization={currentOrganization} />
        )}

        {activeTab === 'organizations' && (
          <OrganizationManager onOrganizationChange={loadUserOrganizations} />
        )}
      </main>
    </div>
  );
};

export default Dashboard;
