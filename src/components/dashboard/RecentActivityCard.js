import React, { useState, useEffect } from 'react';
import apiClient from '../../api';

const RecentActivityCard = ({ currentOrganization }) => {
  const [activities, setActivities] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (currentOrganization) {
      loadRecentActivity();
    }
  }, [currentOrganization]);

  const loadRecentActivity = async () => {
    try {
      setLoading(true);
      setError(null);

      // Since we don't have a dedicated activity endpoint, we'll
      // aggregate recent changes from various resources
      const [agents, backends] = await Promise.all([
        apiClient.agents.getAgents({
          organization_id: currentOrganization.id,
          limit: 10
        }).catch(() => []),
        apiClient.inference.getInferenceBackends({
          organization_id: currentOrganization.id,
          limit: 10
        }).catch(() => [])
      ]);

      // Create activity items from the most recently updated resources
      const agentActivities = agents.slice(0, 5).map(agent => ({
        id: `agent-${agent.id}`,
        type: 'agent',
        title: `Agent "${agent.name}" updated`,
        description: `Status: ${agent.status}`,
        time: agent.updated_at || agent.created_at,
        icon: '🤖',
        status: agent.status
      }));

      const backendActivities = backends.slice(0, 3).map(backend => ({
        id: `backend-${backend.id}`,
        type: 'backend',
        title: `Backend "${backend.name}" updated`,
        description: `Type: ${backend.backend_type}`,
        time: backend.updated_at || backend.created_at,
        icon: '🧠',
        status: backend.status
      }));

      // Combine and sort by time
      const allActivities = [...agentActivities, ...backendActivities]
        .sort((a, b) => new Date(b.time) - new Date(a.time))
        .slice(0, 6);

      setActivities(allActivities);
    } catch (err) {
      console.error('Failed to load recent activity:', err);
      setError('Failed to load recent activity');
    } finally {
      setLoading(false);
    }
  };

  const formatTimeAgo = (timestamp) => {
    if (!timestamp) return 'Unknown time';
    
    const now = new Date();
    const time = new Date(timestamp);
    const diffMs = now - time;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMins < 1) return 'Just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return time.toLocaleDateString();
  };

  const getStatusIcon = (status) => {
    switch (status) {
      case 'active': return '✓';
      case 'error': return '✗';
      case 'inactive': return '⚠';
      default: return 'ℹ';
    }
  };

  const getStatusClass = (status) => {
    switch (status) {
      case 'active': return 'success';
      case 'error': return 'error';
      case 'inactive': return 'warning';
      default: return 'info';
    }
  };

  return (
    <div className="card glass-container">
      <div className="card-header">
        <h3 className="card-title">Recent Activity</h3>
        <button 
          className="btn btn-sm"
          onClick={loadRecentActivity}
          disabled={loading}
        >
          {loading ? 'Loading...' : 'Refresh'}
        </button>
      </div>
      <div className="card-body">
        {loading && activities.length === 0 ? (
          <div className="flex flex-col items-center gap-4 py-6">
            <div className="loading-spinner"></div>
            <p className="text-gray-400 text-sm">Loading recent activity...</p>
          </div>
        ) : error ? (
          <div className="empty-state py-6">
            <div className="empty-state-icon text-4xl">⚠️</div>
            <p className="empty-state-title text-danger">{error}</p>
            <button onClick={loadRecentActivity} className="btn btn-primary mt-4">
              Retry
            </button>
          </div>
        ) : activities.length === 0 ? (
          <div className="empty-state py-6">
            <div className="empty-state-icon">📋</div>
            <p className="empty-state-title">No recent activity</p>
            <p className="empty-state-description">Activity will appear here when resources are updated</p>
          </div>
        ) : (
          <div className="list">
            {/* Following Bostock's principle: functional visual design with clear patterns */}
            {activities.map((activity) => (
              <div key={activity.id} className="activity-item">
                <div className={`activity-icon status-badge status-${getStatusClass(activity.status)}`}>
                  {getStatusIcon(activity.status)}
                </div>
                <div className="activity-info flex-1">
                  <div className="activity-title font-medium text-white text-sm">
                    {activity.title}
                  </div>
                  <div className="activity-description text-xs text-gray-400 mt-1">
                    {activity.description}
                  </div>
                </div>
                <div className="activity-time text-xs text-gray-500">
                  {formatTimeAgo(activity.time)}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default RecentActivityCard;
