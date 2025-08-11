import { useState, useEffect, useCallback } from 'react';
import apiClient from '../../../api';

const useAgentData = (agentId, activeTab) => {
  const [agent, setAgent] = useState(null);
  const [health, setHealth] = useState(null);
  const [metrics, setMetrics] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [currentOrganization, setCurrentOrganization] = useState(null);
  const [chatSessions, setChatSessions] = useState([]);
  const [recentQueries, setRecentQueries] = useState([]);
  const [performanceData, setPerformanceData] = useState(null);

  const loadChatSessions = useCallback(async () => {
    try {
      const sessions = await apiClient.chat.getChatSessions({ agent_id: agentId });
      const sessionsData = Array.isArray(sessions) ? sessions : (sessions.items || sessions.data || []);
      setChatSessions(sessionsData);
    } catch (err) {
      console.error('Failed to load chat sessions:', err);
    }
  }, [agentId]);

  const loadRecentQueries = useCallback(async () => {
    try {
      const queries = await apiClient.agents.getAgentQueryHistory(agentId, { limit: 10 });
      const queriesData = Array.isArray(queries) ? queries : (queries.items || queries.data || []);
      setRecentQueries(queriesData);
    } catch (err) {
      console.error('Failed to load queries:', err);
      setRecentQueries([]);
    }
  }, [agentId]);

  const loadPerformanceData = useCallback(async () => {
    try {
      const metrics = await apiClient.agents.getAgentMetrics(agentId);
      const performance = {
        total_requests: metrics.total_requests || 0,
        successful_requests: metrics.successful_requests || 0,
        failed_requests: metrics.failed_requests || 0,
        avg_response_time: metrics.avg_response_time || 0,
        min_response_time: metrics.min_response_time || 0,
        max_response_time: metrics.max_response_time || 0,
        ...metrics
      };
      setPerformanceData(performance);
    } catch (err) {
      console.error('Failed to load performance data:', err);
    }
  }, [agentId]);

  const loadAgentData = useCallback(async () => {
    try {
      setLoading(true);
      setError(null);
      
      const [agentData, healthData, metricsData] = await Promise.all([
        apiClient.agents.getAgent(agentId),
        apiClient.agents.getAgentHealth(agentId),
        apiClient.agents.getAgentMetrics(agentId)
      ]);
      
      setAgent(agentData);
      setHealth(healthData);
      setMetrics(metricsData);
      
      // Fetch the organization data if we have organization_id
      if (agentData.organization_id) {
        try {
          const orgData = await apiClient.organizations.getOrganization(agentData.organization_id);
          setCurrentOrganization(orgData);
        } catch (err) {
          console.error('Failed to fetch organization:', err);
        }
      }
      
      // Load additional data based on active tab
      if (activeTab === 'sessions') {
        await loadChatSessions();
      } else if (activeTab === 'queries') {
        await loadRecentQueries();
      } else if (activeTab === 'performance') {
        await loadPerformanceData();
      }
    } catch (err) {
      console.error('Failed to load agent:', err);
      setError(err.message || 'Failed to load agent details');
    } finally {
      setLoading(false);
    }
  }, [agentId, activeTab, loadChatSessions, loadRecentQueries, loadPerformanceData]);

  useEffect(() => {
    loadAgentData();
  }, [loadAgentData]);

  const updateAgentStatus = async (newStatus) => {
    try {
      await apiClient.agents.updateAgentStatus(agentId, { status: newStatus });
      setAgent(prev => ({ ...prev, status: newStatus }));
    } catch (err) {
      console.error('Failed to update status:', err);
      throw err;
    }
  };

  const updateAgent = async (formData) => {
    try {
      const updatedAgent = await apiClient.agents.updateAgent(agentId, formData);
      setAgent(updatedAgent);
      return updatedAgent;
    } catch (err) {
      console.error('Failed to save changes:', err);
      throw err;
    }
  };

  const deleteAgent = async () => {
    try {
      await apiClient.agents.deleteAgent(agentId);
    } catch (err) {
      console.error('Failed to delete agent:', err);
      throw err;
    }
  };

  return {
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
  };
};

export default useAgentData;