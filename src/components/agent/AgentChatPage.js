import React, { useState, useEffect, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import AgentChatInterface from '../agent/AgentChatInterface';
import { Bot } from 'lucide-react';
import './styles/index.css';

// Extracted components
import SearchHeader from './components/SearchHeader';
import QuickContinueCard from './components/QuickContinueCard';
import TabNavigation from './components/TabNavigation';
import RecentConversations from './components/RecentConversations';
import NewChatSection from './components/NewChatSection';
import EmptyState from './components/EmptyState';

// Custom hooks
import { useChatData } from './hooks/useChatData';

const AgentChatPage = ({ currentOrganization }) => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [selectedSession, setSelectedSession] = useState(null);
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [activeTab, setActiveTab] = useState('recent');
  const [incognitoMode, setIncognitoMode] = useState(false);
  
  const {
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
  } = useChatData(currentOrganization);

  // Enhanced filtering and search functionality
  const filteredSessions = useMemo(() => {
    if (!searchQuery) return chatSessions;
    
    return chatSessions.filter(session => {
      const agent = agents.find(a => a.id === session.agent_id);
      const searchLower = searchQuery.toLowerCase();
      
      return (
        session.title?.toLowerCase().includes(searchLower) ||
        agent?.name?.toLowerCase().includes(searchLower) ||
        agent?.description?.toLowerCase().includes(searchLower)
      );
    });
  }, [chatSessions, agents, searchQuery]);

  const filteredAgents = useMemo(() => {
    if (!searchQuery) return agents;
    
    return agents.filter(agent => {
      const searchLower = searchQuery.toLowerCase();
      return (
        agent.name.toLowerCase().includes(searchLower) ||
        agent.description?.toLowerCase().includes(searchLower) ||
        agent.agent_type.toLowerCase().includes(searchLower)
      );
    });
  }, [agents, searchQuery]);

  const recentSession = chatSessions[0]; // Most recent conversation

  useEffect(() => {
    // Check if session ID is in URL params
    const sessionId = searchParams.get('session');
    if (sessionId && chatSessions.length > 0) {
      const session = chatSessions.find(s => s.id === sessionId);
      if (session && session.status === 'active') {
        setSelectedSession(session);
        // Also find and set the agent for the session
        const agent = agents.find(a => a.id === session.agent_id);
        if (agent) {
          setSelectedAgent(agent);
        }
      } else if (session && session.status !== 'active') {
        // Session exists but is not active - clear URL and show error
        console.warn('Session in URL is not active:', sessionId);
        setSearchParams({});
        setError('The session in the URL is no longer active. Please start a new conversation.');
      }
    }
    
    // Check if agent ID is in URL params (for creating new session)
    const agentId = searchParams.get('agent');
    if (agentId && agents.length > 0 && !sessionId) {
      const agent = agents.find(a => a.id === agentId);
      if (agent) {
        setSelectedAgent(agent);
        // Automatically create new session
        createNewSession(agent.id).then(newSession => {
          setSelectedSession(newSession);
          setSearchParams({ session: newSession.id });
        }).catch(err => {
          console.error('Failed to auto-create session:', err);
          setError('Failed to create new chat session');
        });
      }
    }
  }, [searchParams, agents, chatSessions]);


  const handleAgentSelect = async (agent) => {
    setSelectedAgent(agent);
    try {
      const newSession = await createNewSession(agent.id);
      setSelectedSession(newSession);
      setSearchParams({ session: newSession.id });
    } catch (err) {
      console.error('Failed to create new session:', err);
      setError('Failed to create new chat session');
    }
  };

  const handleSessionSelect = (session) => {
    // Check if session is still active
    if (session.status !== 'active') {
      console.warn('Attempted to select inactive session:', session.id);
      setError('This session is no longer active. Please start a new conversation.');
      return;
    }
    
    setSelectedSession(session);
    const agent = agents.find(a => a.id === session.agent_id);
    if (agent) {
      setSelectedAgent(agent);
    }
    setSearchParams({ session: session.id });
  };

  const handleCloseChat = async () => {
    // Delete the session if it's empty or in incognito mode
    if (selectedSession && (selectedSession.message_count === 0 || incognitoMode)) {
      await deleteSession(selectedSession.id);
    }
    
    setSelectedSession(null);
    setSelectedAgent(null);
    setSearchParams({});
    setIncognitoMode(false); // Reset incognito mode
  };

  const handleSessionUpdate = (updatedSession) => {
    updateSession(updatedSession);
    if (selectedSession?.id === updatedSession.id) {
      setSelectedSession(updatedSession);
    }
  };



  if (selectedSession && selectedAgent) {
    return (
      <div className="agent-chat-page-container">
        <AgentChatInterface
          agent={selectedAgent}
          session={selectedSession}
          currentOrganization={currentOrganization}
          onClose={handleCloseChat}
          onSessionUpdate={handleSessionUpdate}
          incognitoMode={incognitoMode}
          onIncognitoToggle={setIncognitoMode}
        />
      </div>
    );
  }

  return (
    <div className="agent-chat-page">
      <SearchHeader 
        searchQuery={searchQuery}
        onSearchChange={setSearchQuery}
      />

      <div className="chat-page-content">
        {loading ? (
          <div className="loading-section">
            <div className="loading-spinner"></div>
            <p className="loading-text">Loading your conversations...</p>
          </div>
        ) : error ? (
          <div className="error-container card">
            <div className="error-state-icon">⚠️</div>
            <h3 className="error-title">Unable to Load Chat Data</h3>
            <p className="error-message">{error}</p>
            <button onClick={loadAgents} className="btn btn-primary">
              Try Again
            </button>
          </div>
        ) : agents.length === 0 ? (
          <EmptyState
            icon={Bot}
            title="No Agents Available"
            description="Create and activate agents to start having conversations."
            actionLabel="Create Your First Agent"
            onAction={() => window.location.href = '/agents'}
          />
        ) : (
          <>
            <QuickContinueCard
              recentSession={recentSession}
              agents={agents}
              onSessionSelect={handleSessionSelect}
            />

            <TabNavigation
              activeTab={activeTab}
              onTabChange={setActiveTab}
              sessionCount={filteredSessions.length}
              agentCount={filteredAgents.length}
            />

            {activeTab === 'recent' && (
              <RecentConversations
                filteredSessions={filteredSessions}
                agents={agents}
                searchQuery={searchQuery}
                currentPage={currentPage}
                totalPages={totalPages}
                totalSessions={totalSessions}
                hasNextPage={hasNextPage}
                loadingMore={loadingMore}
                onSessionSelect={handleSessionSelect}
                onPageChange={goToPage}
                onLoadMore={loadMoreSessions}
                onTabChange={setActiveTab}
              />
            )}

            {activeTab === 'agents' && (
              <NewChatSection
                favoriteAgents={favoriteAgents}
                filteredAgents={filteredAgents}
                agents={agents}
                searchQuery={searchQuery}
                onAgentSelect={handleAgentSelect}
                onToggleFavorite={toggleFavoriteAgent}
              />
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default AgentChatPage;
