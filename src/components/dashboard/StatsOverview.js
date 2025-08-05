import React, { useState, useEffect } from 'react';
import apiClient from '../../api';

const StatsOverview = ({ organizationStats, currentOrganization }) => {
  const [resourceStats, setResourceStats] = useState({
    agents: { total: 0, active: 0, error: 0 },
    backends: { total: 0, active: 0, error: 0 },
    users: { total: 0, active: 0 },
    loading: false
  });

  useEffect(() => {
    if (currentOrganization) {
      loadResourceStats();
    }
  }, [currentOrganization]);

  const loadResourceStats = async () => {
    try {
      setResourceStats(prev => ({ ...prev, loading: true }));

      // Load agents
      const agents = await apiClient.agents.getAgents({
        organization_id: currentOrganization.id,
        limit: 1000
      });

      // Load inference backends
      const backends = await apiClient.inference.getInferenceBackends({
        organization_id: currentOrganization.id,
        limit: 1000
      });

      // Load organization members
      const members = await apiClient.organizations.getOrganizationMembers(currentOrganization.id);

      setResourceStats({
        agents: {
          total: agents.length,
          active: agents.filter(a => a.status === 'active').length,
          error: agents.filter(a => a.status === 'error').length
        },
        backends: {
          total: backends.length,
          active: backends.filter(b => b.status === 'active').length,
          error: backends.filter(b => b.status === 'error').length
        },
        users: {
          total: members.length,
          active: members.filter(m => m.is_active && m.user?.is_active).length
        },
        loading: false
      });
    } catch (err) {
      console.error('Failed to load resource stats:', err);
      setResourceStats(prev => ({ ...prev, loading: false }));
    }
  };

  return (
    <section className="stats-grid">
      <div className="card card-sm text-center">
        <div className="stat-icon">🤖</div>
        {resourceStats.loading ? (
          <div className="flex justify-center items-center py-4">
            <div className="spinner-tiny"></div>
          </div>
        ) : (
          <>
            <div className="stat-value">{resourceStats.agents.total}</div>
            <div className="stat-label">Agents</div>
            <div className="stat-detail">
              <span className="stat-active">{resourceStats.agents.active} active</span>
              {resourceStats.agents.error > 0 && (
                <span className="stat-error">, {resourceStats.agents.error} error</span>
              )}
            </div>
          </>
        )}
      </div>
      <div className="card card-sm text-center">
        <div className="stat-icon">🏢</div>
        <div className="stat-value">{organizationStats.totalOrgs}</div>
        <div className="stat-label">Organizations</div>
        <div className="stat-detail">{organizationStats.ownedOrgs} owned</div>
      </div>
      <div className="card card-sm text-center">
        <div className="stat-icon">👥</div>
        {resourceStats.loading ? (
          <div className="flex justify-center items-center py-4">
            <div className="spinner-tiny"></div>
          </div>
        ) : (
          <>
            <div className="stat-value">{resourceStats.users.total}</div>
            <div className="stat-label">Team Members</div>
            <div className="stat-detail">
              <span className="stat-active">{resourceStats.users.active} active</span>
            </div>
          </>
        )}
      </div>
      <div className="card card-sm text-center">
        <div className="stat-icon">🧠</div>
        {resourceStats.loading ? (
          <div className="flex justify-center items-center py-4">
            <div className="spinner-tiny"></div>
          </div>
        ) : (
          <>
            <div className="stat-value">{resourceStats.backends.total}</div>
            <div className="stat-label">Backends</div>
            <div className="stat-detail">
              <span className="stat-active">{resourceStats.backends.active} active</span>
              {resourceStats.backends.error > 0 && (
                <span className="stat-error">, {resourceStats.backends.error} error</span>
              )}
            </div>
          </>
        )}
      </div>
    </section>
  );
};

export default StatsOverview;
