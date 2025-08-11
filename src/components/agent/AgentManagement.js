import React, { useState, useEffect, useCallback, useMemo } from 'react';
import apiClient from '../../api';
import { LoadingState, EmptyState, ErrorMessage } from '../common';
import AgentManagementHeader from './AgentManagementHeader';
import AgentFilters from './AgentFilters';
import AgentGrid from './AgentGrid';
import AgentCard from './AgentCard';
import AgentsList from './AgentsList';
import AgentViewToggle from './AgentViewToggle';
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
  const [searchTerm, setSearchTerm] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [filterType, setFilterType] = useState('');
  const [viewMode, setViewMode] = useState('grid'); // 'grid', 'list', 'compact'
  const [selectedAgents, setSelectedAgents] = useState([]);
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage, setItemsPerPage] = useState(25);
  const [totalAgents, setTotalAgents] = useState(0);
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

  const loadAgents = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      const filters = {
        organization_id: currentOrganization.id,
        limit: itemsPerPage,
        offset: (currentPage - 1) * itemsPerPage
      };
      
      if (searchTerm) filters.search = searchTerm;
      if (filterStatus) filters.status = filterStatus;
      if (filterType) filters.agent_type = filterType;

      const response = await apiClient.agents.getAgents(filters);
      
      // Handle both array response and paginated response
      let agentsData;
      if (Array.isArray(response)) {
        agentsData = response;
        setTotalAgents(response.length);
      } else {
        agentsData = response.items || response.data || [];
        setTotalAgents(response.total || response.count || 0);
      }
      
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
  }, [currentOrganization, searchTerm, filterStatus, filterType, currentPage, itemsPerPage]);

  useEffect(() => {
    if (currentOrganization) {
      loadAgents();
    }
  }, [currentOrganization, loadAgents]);

  useEffect(() => {
    // Reset to first page when filters change
    setCurrentPage(1);
  }, [searchTerm, filterStatus, filterType]);

  // Clear selection when page changes
  useEffect(() => {
    setSelectedAgents([]);
  }, [currentPage]);

  const handleSelectAgent = useCallback((agentId, selected) => {
    setSelectedAgents(prev => {
      if (selected) {
        return [...prev, agentId];
      } else {
        return prev.filter(id => id !== agentId);
      }
    });
  }, []);

  const handleSelectAll = useCallback((selected) => {
    if (selected) {
      setSelectedAgents(agents.map(agent => agent.id));
    } else {
      setSelectedAgents([]);
    }
  }, [agents]);

  const handleBulkDelete = async () => {
    if (!window.confirm(`Are you sure you want to delete ${selectedAgents.length} agents?`)) {
      return;
    }

    try {
      await Promise.all(selectedAgents.map(id => apiClient.agents.deleteAgent(id)));
      setAgents(prev => prev.filter(agent => !selectedAgents.includes(agent.id)));
      setTotalAgents(prev => prev - selectedAgents.length);
      setSelectedAgents([]);
    } catch (err) {
      console.error('Failed to delete agents:', err);
      setError(err.message || 'Failed to delete agents');
    }
  };

  const handleBulkStatusChange = async (status) => {
    try {
      await Promise.all(
        selectedAgents.map(id => 
          apiClient.agents.updateAgentStatus(id, { status })
        )
      );
      setAgents(prev => 
        prev.map(agent => 
          selectedAgents.includes(agent.id) 
            ? { ...agent, status }
            : agent
        )
      );
      setSelectedAgents([]);
    } catch (err) {
      console.error('Failed to update agent status:', err);
      setError(err.message || 'Failed to update agent status');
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

  const handlePageChange = (page) => {
    setCurrentPage(page);
  };

  const handleItemsPerPageChange = (items) => {
    setItemsPerPage(items);
    setCurrentPage(1);
  };

  const totalPages = Math.ceil(totalAgents / itemsPerPage);

  // Filter agents based on search term locally for immediate feedback
  const filteredAgents = useMemo(() => {
    if (!searchTerm) return agents;
    const searchLower = searchTerm.toLowerCase();
    return agents.filter(agent => 
      agent.name?.toLowerCase().includes(searchLower) ||
      agent.description?.toLowerCase().includes(searchLower) ||
      agent.agent_type?.toLowerCase().includes(searchLower)
    );
  }, [agents, searchTerm]);

  if (!currentOrganization) {
    return (
      <div className="main-content">
        <div className="container">
          <EmptyState
            icon="🤖"
            title="Select an Organization"
            description="Choose an organization to manage its agents."
          />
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
          searchTerm={searchTerm}
          setSearchTerm={setSearchTerm}
          filterStatus={filterStatus}
          setFilterStatus={setFilterStatus}
          filterType={filterType}
          setFilterType={setFilterType}
          agentStatuses={agentStatuses}
          agentTypes={agentTypes}
          onRefresh={loadAgents}
          loading={loading}
        />

        <ErrorMessage message={error} />

        {loading ? (
          <LoadingState message="Loading agents..." />
        ) : filteredAgents.length === 0 ? (
          <EmptyState
            icon="🤖"
            title="No Agents Found"
            description={
              searchTerm || filterStatus || filterType
                ? 'No agents match your current filters.'
                : 'Create your first agent to get started.'
            }
            actionButton={
              <button 
                className="btn btn-primary"
                onClick={() => setShowCreateForm(true)}
              >
                Create First Agent
              </button>
            }
          />
        ) : (
          <>
            <AgentViewToggle
              currentView={viewMode}
              onViewChange={setViewMode}
              agentCount={filteredAgents.length}
            />
            
            {viewMode === 'list' && (
              <AgentsList
                agents={filteredAgents}
                agentHealth={agentHealth}
                agentMetrics={agentMetrics}
                onStatusChange={handleUpdateAgentStatus}
                onDelete={handleDeleteAgent}
                onAgentClick={(agent) => setSelectedAgent(agent)}
                onManageTools={handleManageTools}
                selectedAgents={selectedAgents}
                onSelectAgent={handleSelectAgent}
                onSelectAll={handleSelectAll}
                enableBulkActions={true}
              />
            )}
            
            {viewMode === 'grid' && (
              <AgentGrid
                agents={filteredAgents}
                agentHealth={agentHealth}
                agentMetrics={agentMetrics}
                onStatusChange={handleUpdateAgentStatus}
                onDelete={handleDeleteAgent}
                onAgentClick={(agent) => setSelectedAgent(agent)}
                onCreateFirst={() => setShowCreateForm(true)}
                onManageTools={handleManageTools}
              />
            )}
            
            {viewMode === 'compact' && (
              <div className="agents-compact-grid">
                {filteredAgents.map(agent => (
                  <AgentCard
                    key={agent.id}
                    agent={agent}
                    health={agentHealth[agent.id]}
                    metrics={agentMetrics[agent.id]}
                    onStatusChange={handleUpdateAgentStatus}
                    onDelete={handleDeleteAgent}
                    onClick={() => setSelectedAgent(agent)}
                    onManageTools={handleManageTools}
                    compact={true}
                  />
                ))}
              </div>
            )}
          </>
        )}
      </div>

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
  );
};

export default AgentManagement;
