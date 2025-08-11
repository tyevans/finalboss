import React, { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { LoadingState, ErrorMessage } from '../common';
import AgentToolsModal from './AgentToolsModal';
import AgentDetailsHeader from './components/AgentDetailsHeader';
import AgentDetailsTabs from './components/AgentDetailsTabs';
import AgentOverviewTab from './components/AgentOverviewTab';
import AgentConfigurationTab from './components/AgentConfigurationTab';
import AgentSessionsTab from './components/AgentSessionsTab';
import AgentQueriesTab from './components/AgentQueriesTab';
import AgentPerformanceTab from './components/AgentPerformanceTab';
import AgentLogsTab from './components/AgentLogsTab';
import useAgentData from './hooks/useAgentData';
import './AgentDetailsPage.css';

const AgentDetailsPage = () => {
  const { agentId } = useParams();
  const navigate = useNavigate();
  
  const [activeTab, setActiveTab] = useState('overview');
  const [showToolsModal, setShowToolsModal] = useState(false);
  const [editMode, setEditMode] = useState(false);
  const [formData, setFormData] = useState({});
  const [savingChanges, setSavingChanges] = useState(false);

  const {
    agent,
    health,
    metrics,
    loading,
    error,
    currentOrganization,
    chatSessions,
    recentQueries,
    performanceData,
    loadAgentData,
    updateAgentStatus,
    updateAgent,
    deleteAgent
  } = useAgentData(agentId, activeTab);

  // Initialize form data when agent loads
  React.useEffect(() => {
    if (agent) {
      setFormData({
        name: agent.name,
        description: agent.description,
        status: agent.status,
        agent_type: agent.agent_type,
        config: agent.config || {}
      });
    }
  }, [agent]);

  const handleSave = async () => {
    try {
      setSavingChanges(true);
      await updateAgent(formData);
      setEditMode(false);
    } catch (err) {
      // Error handling is done in the hook
    } finally {
      setSavingChanges(false);
    }
  };

  const handleCancel = () => {
    setEditMode(false);
    setFormData({
      name: agent.name,
      description: agent.description,
      status: agent.status,
      agent_type: agent.agent_type,
      config: agent.config || {}
    });
  };

  const handleDelete = async () => {
    if (!window.confirm(`Are you sure you want to delete "${agent.name}"?`)) {
      return;
    }
    
    try {
      await deleteAgent();
      navigate('/agents');
    } catch (err) {
      // Error handling is done in the hook
    }
  };

  const handleFormChange = (field, value) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  if (loading) {
    return <LoadingState />;
  }

  if (error) {
    return <ErrorMessage message={error} />;
  }

  if (!agent) {
    return <ErrorMessage message="Agent not found" />;
  }

  return (
    <div className="agent-details-page">
      <AgentDetailsHeader
        agent={agent}
        health={health}
        editMode={editMode}
        formData={formData}
        savingChanges={savingChanges}
        onNavigateToChat={() => navigate(`/chat?agentId=${agentId}`)}
        onShowToolsModal={() => setShowToolsModal(true)}
        onEditMode={() => setEditMode(true)}
        onSave={handleSave}
        onCancel={handleCancel}
        onDelete={handleDelete}
        onFormChange={handleFormChange}
        onStatusChange={updateAgentStatus}
      />

      <AgentDetailsTabs
        activeTab={activeTab}
        onTabChange={setActiveTab}
      />

      {/* Tab Content */}
      <div className="agent-details-content">
        {activeTab === 'overview' && (
          <AgentOverviewTab
            agent={agent}
            metrics={metrics}
            editMode={editMode}
            formData={formData}
            onFormChange={handleFormChange}
            onShowToolsModal={() => setShowToolsModal(true)}
          />
        )}

        {activeTab === 'configuration' && (
          <AgentConfigurationTab agent={agent} />
        )}

        {activeTab === 'sessions' && (
          <AgentSessionsTab chatSessions={chatSessions} />
        )}

        {activeTab === 'queries' && (
          <AgentQueriesTab recentQueries={recentQueries} />
        )}

        {activeTab === 'performance' && (
          <AgentPerformanceTab performanceData={performanceData} />
        )}

        {activeTab === 'logs' && (
          <AgentLogsTab />
        )}
      </div>

      {/* Tools Modal */}
      {showToolsModal && (
        <AgentToolsModal
          agent={agent}
          currentOrganization={currentOrganization}
          onClose={() => setShowToolsModal(false)}
          onUpdate={loadAgentData}
        />
      )}
    </div>
  );
};

export default AgentDetailsPage;