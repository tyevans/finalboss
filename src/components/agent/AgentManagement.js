import React, { useState, useEffect } from 'react';
import apiClient from '../../api';
import AgentManagementHeader from './AgentManagementHeader';
import AgentFilters from './AgentFilters';
import AgentGrid from './AgentGrid';
import CreateAgentModal from './CreateAgentModal';
import AgentDetailsModal from './AgentDetailsModal';
import AgentQueryInterface from './AgentQueryInterface';
import AgentToolsModal from './AgentToolsModal';
import './AgentManagement.css';

const AgentManagement = ({ currentOrganization }) => {
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [filterStatus, setFilterStatus] = useState('');
  const [filterType, setFilterType] = useState('');
  const [agentMetrics, setAgentMetrics] = useState({});
  const [agentHealth, setAgentHealth] = useState({});
  const [showQueryInterface, setShowQueryInterface] = useState(false);
  const [queryAgent, setQueryAgent] = useState(null);
  const [showToolsModal, setShowToolsModal] = useState(false);
  const [toolsAgent, setToolsAgent] = useState(null);

  // Agent Types from the API schema
  const agentTypes = [
    'conversational',
    'task_executor', 
    'monitor',
    'orchestrator',
    'analytics',
    'integration',
    'custom'
  ];

  const agentStatuses = [
    'inactive',
    'starting',
    'active',
    'busy',
    'paused',
    'error',
    'stopping',
    'stopped'
  ];

  useEffect(() => {
    if (currentOrganization) {
      loadAgents();
    }
  }, [currentOrganization, filterStatus, filterType]);

  const loadAgents = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const filters = {
        organization_id: currentOrganization.id,
        limit: 50
      };
      
      if (filterStatus) filters.status = filterStatus;
      if (filterType) filters.agent_type = filterType;

      const agentsData = await apiClient.agents.getAgents(filters);
      setAgents(agentsData);

      // Load health and metrics for each agent
      for (const agent of agentsData) {
        try {
          const [health, metrics] = await Promise.all([
            apiClient.agents.getAgentHealth(agent.id),
            apiClient.agents.getAgentMetrics(agent.id)
          ]);
          
          setAgentHealth(prev => ({ ...prev, [agent.id]: health }));
          setAgentMetrics(prev => ({ ...prev, [agent.id]: metrics }));
        } catch (err) {
          console.warn(`Failed to load health/metrics for agent ${agent.id}:`, err);
        }
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateAgent = async (agentData) => {
    try {
      const newAgent = await apiClient.agents.createAgent({
        ...agentData,
        organization_id: currentOrganization.id
      });
      setAgents(prev => [newAgent, ...prev]);
      setShowCreateForm(false);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleUpdateAgentStatus = async (agentId, status) => {
    try {
      const updatedAgent = await apiClient.agents.updateAgentStatus(agentId, { status });
      setAgents(prev => prev.map(agent => 
        agent.id === agentId ? updatedAgent : agent
      ));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteAgent = async (agentId) => {
    if (window.confirm('Are you sure you want to delete this agent?')) {
      try {
        await apiClient.agents.deleteAgent(agentId);
        setAgents(prev => prev.filter(agent => agent.id !== agentId));
        setSelectedAgent(null);
      } catch (err) {
        setError(err.message);
      }
    }
  };

  const handleQueryAgent = (agent) => {
    setQueryAgent(agent);
    setShowQueryInterface(true);
    setSelectedAgent(null); // Close the details modal
  };

  const handleManageTools = (agent) => {
    setToolsAgent(agent);
    setShowToolsModal(true);
  };

  const handleToolsUpdate = () => {
    // Optionally reload agent data or metrics if needed
    loadAgents();
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  if (!currentOrganization) {
    return (
      <div className="main-content">
        <div className="container">
          <div className="empty-state">
            <div className="empty-state-icon">🤖</div>
            <h3 className="empty-state-title">Select an Organization</h3>
            <p className="empty-state-description">Choose an organization to manage its agents.</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="main-content">
      <div className="container">
        <AgentManagementHeader 
          currentOrganization={currentOrganization}
          onCreateAgent={() => setShowCreateForm(true)}
        />

        <AgentFilters
          filterStatus={filterStatus}
          setFilterStatus={setFilterStatus}
          filterType={filterType}
          setFilterType={setFilterType}
          agentStatuses={agentStatuses}
          agentTypes={agentTypes}
          onRefresh={loadAgents}
          loading={loading}
        />

        {error && (
          <div className="error-container">
            <h3 className="error-title">Error Loading Agents</h3>
            <p className="error-message">{error}</p>
            <button 
              onClick={() => {
                setError(null);
                loadAgents();
              }} 
              className="btn btn-primary"
            >
              Try Again
            </button>
          </div>
        )}

        {loading ? (
          <div className="loading-container">
            <div className="loading-spinner"></div>
            <p className="loading-text">Loading agents...</p>
          </div>
        ) : (
          <AgentGrid
            agents={agents}
            agentHealth={agentHealth}
            agentMetrics={agentMetrics}
            onStatusChange={handleUpdateAgentStatus}
            onDelete={handleDeleteAgent}
            onAgentClick={setSelectedAgent}
            onCreateFirst={() => setShowCreateForm(true)}
            onManageTools={handleManageTools}
          />
        )}

        {/* Create Agent Modal */}
        {showCreateForm && (
          <CreateAgentModal
            onClose={() => setShowCreateForm(false)}
            onCreate={handleCreateAgent}
            agentTypes={agentTypes}
            currentOrganization={currentOrganization}
          />
        )}

                {/* Agent Details Modal */}
        {selectedAgent && (
          <AgentDetailsModal
            agent={selectedAgent}
            health={agentHealth[selectedAgent.id]}
            metrics={agentMetrics[selectedAgent.id]}
            currentOrganization={currentOrganization}
            onClose={() => setSelectedAgent(null)}
            onStatusChange={handleUpdateAgentStatus}
            onDelete={handleDeleteAgent}
            onQueryAgent={handleQueryAgent}
          />
        )}

        {/* Agent Query Interface */}
        {showQueryInterface && queryAgent && (
          <div className="modal-overlay" onClick={() => {
            setShowQueryInterface(false);
            setQueryAgent(null);
          }}>
            <div className="modal-content modal-xl" onClick={(e) => e.stopPropagation()}>
              <AgentQueryInterface
                agent={queryAgent}
                currentOrganization={currentOrganization}
                onClose={() => {
                  setShowQueryInterface(false);
                  setQueryAgent(null);
                }}
              />
            </div>
          </div>
        )}

        {/* Agent Tools Modal */}
        {showToolsModal && toolsAgent && (
          <AgentToolsModal
            agent={toolsAgent}
            currentOrganization={currentOrganization}
            onClose={() => {
              setShowToolsModal(false);
              setToolsAgent(null);
            }}
            onUpdate={handleToolsUpdate}
          />
        )}
      </div>
    </div>
  );
};

export default AgentManagement;
