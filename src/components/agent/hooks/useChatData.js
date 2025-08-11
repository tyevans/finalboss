import { useState, useEffect } from 'react';
import apiClient from '../../../api';

export const useChatData = (currentOrganization) => {
  const [agents, setAgents] = useState([]);
  const [chatSessions, setChatSessions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalSessions, setTotalSessions] = useState(0);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasNextPage, setHasNextPage] = useState(false);
  const [favoriteAgents, setFavoriteAgents] = useState([]);

  useEffect(() => {
    if (currentOrganization) {
      loadAgents();
      loadChatSessions();
    }
  }, [currentOrganization]);

  useEffect(() => {
    if (agents.length > 0) {
      loadFavoriteAgents();
    }
  }, [agents]);

  const loadAgents = async () => {
    try {
      setLoading(true);
      const agentsData = await apiClient.getAgents({
        organization_id: currentOrganization.id,
        status: 'active'
      });
      setAgents(agentsData.filter(agent => agent.is_active));
    } catch (err) {
      setError(err.message || 'Failed to load agents');
    } finally {
      setLoading(false);
    }
  };

  const loadFavoriteAgents = async () => {
    try {
      if (agents.length > 0) {
        const favorites = agents
          .filter(agent => agent.total_requests > 0)
          .sort((a, b) => b.total_requests - a.total_requests)
          .slice(0, 3)
          .map(agent => agent.id);
        
        setFavoriteAgents(favorites);
      }
    } catch (err) {
      console.error('Failed to load favorite agents:', err);
    }
  };

  const loadChatSessions = async (page = 1, append = false) => {
    try {
      if (!append) setLoading(true);
      setLoadingMore(append);
      
      const sessionsResponse = await apiClient.getChatSessions({
        status: 'active',
        per_page: 6,
        page: page
      });
      
      const activeSessions = sessionsResponse.sessions || [];
      
      if (append && page > 1) {
        setChatSessions(prev => [...prev, ...activeSessions]);
      } else {
        setChatSessions(activeSessions);
      }
      
      setTotalSessions(sessionsResponse.total || 0);
      setTotalPages(sessionsResponse.total_pages || 1);
      setCurrentPage(sessionsResponse.page || page);
      setHasNextPage(sessionsResponse.page < sessionsResponse.total_pages);
      
    } catch (err) {
      console.error('Failed to load chat sessions:', err);
      if (!append) {
        setChatSessions([]);
      }
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  };

  const createNewSession = async (agentId, sessionTitle = null) => {
    try {
      const sessionData = {
        agent_id: agentId,
        title: sessionTitle,
        memory_enabled: true,
        auto_title: !sessionTitle
      };
      
      const newSession = await apiClient.createChatSession(sessionData);
      setChatSessions(prev => [newSession, ...prev]);
      setError(null);
      
      return newSession;
    } catch (err) {
      const errorMessage = err.message || 'Failed to create chat session';
      setError(errorMessage);
      console.error('Failed to create chat session:', err);
      throw err;
    }
  };

  const toggleFavoriteAgent = (agentId) => {
    setFavoriteAgents(prev => {
      if (prev.includes(agentId)) {
        return prev.filter(id => id !== agentId);
      } else {
        return [...prev, agentId];
      }
    });
  };

  const loadMoreSessions = () => {
    if (!loadingMore && hasNextPage) {
      loadChatSessions(currentPage + 1, true);
    }
  };

  const goToPage = (page) => {
    if (page !== currentPage && page >= 1 && page <= totalPages) {
      loadChatSessions(page, false);
      document.querySelector('.recent-conversations-section')?.scrollIntoView({ behavior: 'smooth' });
    }
  };

  const updateSession = (updatedSession) => {
    setChatSessions(prev => 
      prev.map(s => s.id === updatedSession.id ? updatedSession : s)
    );
  };

  const deleteSession = async (sessionId) => {
    try {
      await apiClient.deleteChatSession(sessionId);
      setChatSessions(prev => prev.filter(s => s.id !== sessionId));
      return true;
    } catch (err) {
      console.error('Failed to delete session:', err);
      return false;
    }
  };

  return {
    agents,
    chatSessions,
    loading,
    error,
    setError,
    currentPage,
    totalPages,
    totalSessions,
    loadingMore,
    hasNextPage,
    favoriteAgents,
    createNewSession,
    toggleFavoriteAgent,
    loadMoreSessions,
    goToPage,
    updateSession,
    deleteSession,
    loadAgents
  };
};