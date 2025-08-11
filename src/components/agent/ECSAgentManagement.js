import React, { useState, useEffect } from 'react';
import agentsApi from '../../api/agentsApi';
import ecsApi from '../../api/ecsApi';
import AgentManagementHeader from './AgentManagementHeader';
import AgentFilters from './AgentFilters';
import AgentGrid from './AgentGrid';
import CreateAgentModal from './CreateAgentModal';
import AgentQueryInterface from './AgentQueryInterface';
import AgentToolsModal from './AgentToolsModal';
import './AgentManagement.css';

const ECSAgentManagement = ({ currentOrganization }) => {
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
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
      
      const agentsData = await agentsApi.getAgents({ organization_id: currentOrganization.id });
      setAgents(agentsData);

      // Load status for each agent
      for (const agent of agentsData) {
        try {
          const status = await ecsApi.agents.getStatus(agent.id);
          setAgentHealth(prev => ({ ...prev, [agent.id]: status }));
        } catch (err) {
          console.warn(`Failed to load status for agent ${agent.id}:`, err);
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
      const newAgent = await agentsApi.createAgent({ ...agentData, organization_id: currentOrganization.id });
      setAgents(prev => [newAgent, ...prev]);
      setShowCreateForm(false);
      loadAgents(); // Reload to get ECS entity status
    } catch (err) {
      setError(err.message);
    }
  };

  const handleUpdateAgent = async (agentId, updates) => {
    try {
      const updatedAgent = await agentsApi.updateAgent(agentId, updates);
      setAgents(prev => 
        prev.map(agent => agent.id === agentId ? updatedAgent : agent)
      );
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteAgent = async (agentId) => {
    try {
      await agentsApi.deleteAgent(agentId);
      setAgents(prev => prev.filter(agent => agent.id !== agentId));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleQuery = (agent) => {
    setQueryAgent(agent);
    setShowQueryInterface(true);
  };

  const handleManageTools = (agent) => {
    setToolsAgent(agent);
    setShowToolsModal(true);
  };

  const filteredAgents = agents.filter(agent => {
    if (filterStatus && agent.status !== filterStatus) return false;
    if (filterType && agent.agent_type !== filterType) return false;
    return true;
  });

  if (!currentOrganization) {
    return (
      <div className="main-content">
        <div className="container">
          <div className="empty-state">
            <div className="empty-state-icon">🤖</div>
            <h3 className="empty-state-title">Select an Organization</h3>
            <p className="empty-state-description">Choose an organization to manage its ECS agents.</p>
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
          <h3 className="error-title">Error Loading ECS Agents</h3>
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
          <p className="loading-text">Loading ECS agents...</p>
        </div>
      ) : null}
      
      {!loading && !error && (
        <AgentGrid
          agents={filteredAgents}
          agentHealth={agentHealth}
          agentMetrics={agentMetrics}
          onStatusChange={handleUpdateAgent}
          onDelete={handleDeleteAgent}
          onCreateFirst={() => setShowCreateForm(true)}
          onManageTools={handleManageTools}
        />
      )}

      {showCreateForm && (
        <CreateAgentModal
          onClose={() => setShowCreateForm(false)}
          onCreate={handleCreateAgent}
          agentTypes={agentTypes}
          currentOrganization={currentOrganization}
        />
      )}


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

      {showToolsModal && toolsAgent && (
        <AgentToolsModal
          agent={toolsAgent}
          currentOrganization={currentOrganization}
          onClose={() => {
            setShowToolsModal(false);
            setToolsAgent(null);
          }}
          onUpdate={() => loadAgents()}
        />
      )}
      </div>
    </div>
  );
};

export default ECSAgentManagement;