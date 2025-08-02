import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';

const AgentFleetCard = ({ currentOrganization, onNavigateToAgents }) => {
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [agentHealth, setAgentHealth] = useState({});

  useEffect(() => {
    if (currentOrganization) {
      loadAgents();
    }
  }, [currentOrganization]);

  const loadAgents = async () => {
    try {
      setLoading(true);
      const filters = {
        organization_id: currentOrganization.id,
        limit: 5 // Only show first 5 agents for overview
      };
      
      const agentsData = await apiClient.getAgents(filters);
      setAgents(agentsData);

      // Load health for each agent
      for (const agent of agentsData) {
        try {
          const health = await apiClient.getAgentHealth(agent.id);
          setAgentHealth(prev => ({ ...prev, [agent.id]: health }));
        } catch (err) {
          console.warn(`Failed to load health for agent ${agent.id}:`, err);
        }
      }
    } catch (err) {
      console.error('Failed to load agents:', err);
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    const colors = {
      inactive: '#6b7280',
      starting: '#f59e0b',
      active: '#10b981',
      busy: '#3b82f6',
      paused: '#f59e0b',
      error: '#ef4444',
      stopping: '#f59e0b',
      stopped: '#6b7280'
    };
    return colors[status] || '#6b7280';
  };

  const getStatusIndicatorClass = (status) => {
    switch (status) {
      case 'active':
      case 'busy':
        return 'online';
      case 'error':
        return 'error';
      case 'starting':
      case 'stopping':
      case 'paused':
        return 'warning';
      default:
        return 'offline';
    }
  };

  return (
    <div className="card">
      <div className="card-header">
        <h3 className="card-title">Agent Fleet</h3>
        <button 
          className="btn btn-primary btn-sm"
          onClick={() => onNavigateToAgents && onNavigateToAgents()}
        >
          + Deploy Agent
        </button>
      </div>
      <div className="card-body">
        {loading ? (
          <div className="flex flex-col items-center gap-4 py-6">
            <div className="loading-spinner"></div>
            <p className="text-gray-400 text-sm">Loading agents...</p>
          </div>
        ) : !currentOrganization ? (
          <div className="empty-state py-6">
            <p className="text-gray-400">Select an organization to view agents</p>
          </div>
        ) : agents.length === 0 ? (
          <div className="empty-state py-6">
            <div className="empty-state-icon">🤖</div>
            <p className="empty-state-title">No agents deployed yet</p>
            <p className="empty-state-description">Deploy your first agent to get started</p>
            <button 
              className="btn btn-primary"
              onClick={() => onNavigateToAgents && onNavigateToAgents()}
            >
              Create First Agent
            </button>
          </div>
        ) : (
          <div className="list">
            {agents.map(agent => {
              const health = agentHealth[agent.id];
              return (
                <div key={agent.id} className="list-item flex items-center gap-3">
                  <div className={`status-indicator ${getStatusIndicatorClass(agent.status)}`}></div>
                  <div className="flex-1 min-w-0">
                    <div className="font-medium text-white text-sm truncate">
                      {agent.name}
                    </div>
                    <div className="text-xs text-gray-400 mt-1">
                      {agent.agent_type.replace('_', ' ')} • v{agent.version}
                    </div>
                    <div className="text-xs text-gray-500 mt-1">
                      {agent.total_requests} requests 
                      {agent.total_requests > 0 && 
                        ` • ${((agent.successful_requests / agent.total_requests) * 100).toFixed(0)}% success`
                      }
                      {health?.response_time_ms && (
                        <span> • {health.response_time_ms}ms</span>
                      )}
                    </div>
                  </div>
                  <div>
                    <button 
                      className="btn btn-sm"
                      onClick={() => onNavigateToAgents && onNavigateToAgents()}
                    >
                      Configure
                    </button>
                  </div>
                </div>
              );
            })}
            {agents.length >= 5 && (
              <div className="text-center mt-4">
                <button 
                  className="btn btn-secondary"
                  onClick={() => onNavigateToAgents && onNavigateToAgents()}
                >
                  View All Agents ({agents.length}+)
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default AgentFleetCard;
