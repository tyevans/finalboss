import React, { useState, useEffect, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import apiClient from '../../api';
import AgentChatInterface from '../agent/AgentChatInterface';
import { 
  Bot, MessageCircle, Brain, Users, Plus, History, Search, 
  Star, ArrowRight, Clock, Filter, Zap, Heart, Target,
  BookOpen, Coffee, Code, Lightbulb, Sparkles, ChevronLeft,
  ChevronRight, MoreHorizontal
} from 'lucide-react';
import './AgentChatPage.css';

const AgentChatPage = ({ currentOrganization }) => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [agents, setAgents] = useState([]);
  const [chatSessions, setChatSessions] = useState([]);
  const [selectedSession, setSelectedSession] = useState(null);
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [activeTab, setActiveTab] = useState('recent');
  const [favoriteAgents, setFavoriteAgents] = useState([]);
  const [showNewSessionModal, setShowNewSessionModal] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalSessions, setTotalSessions] = useState(0);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasNextPage, setHasNextPage] = useState(false);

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
        // Automatically create new session instead of showing modal
        createNewSession(agent.id).catch(err => {
          console.error('Failed to auto-create session:', err);
          setError('Failed to create new chat session');
        });
      }
    }
  }, [searchParams, agents, chatSessions]);

  const loadAgents = async () => {
    try {
      setLoading(true);
      const agentsData = await apiClient.getAgents({
        organization_id: currentOrganization.id,
        status: 'active' // Only show active agents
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
      // This would load from user preferences in a real app
      // For now, we'll use the most frequently used agents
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
        per_page: 6, // Small page size to showcase pagination
        page: page
      });
      
      console.log('Pagination response:', {
        page: sessionsResponse.page,
        per_page: sessionsResponse.per_page,
        total: sessionsResponse.total,
        total_pages: sessionsResponse.total_pages,
        sessions_count: sessionsResponse.sessions?.length
      });
      
      // Use sessions directly from paginated response (server-side pagination)
      const activeSessions = sessionsResponse.sessions || [];
      
      // For pagination, always replace the sessions (don't append)
      // Only append when using "Load More" functionality
      if (append && page > 1) {
        setChatSessions(prev => [...prev, ...activeSessions]);
      } else {
        setChatSessions(activeSessions);
      }
      
      // Update pagination state using the response from server
      setTotalSessions(sessionsResponse.total || 0);
      setTotalPages(sessionsResponse.total_pages || 1);
      setCurrentPage(sessionsResponse.page || page);
      setHasNextPage(sessionsResponse.page < sessionsResponse.total_pages);
      
    } catch (err) {
      console.error('Failed to load chat sessions:', err);
      if (!append) {
        setChatSessions([]);
      }
      // Don't show error to user for this, as it's not critical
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
        auto_title: !sessionTitle // Only auto-generate if no title provided
      };
      
      const newSession = await apiClient.createChatSession(sessionData);
      
      // Update sessions list with new session at the top
      setChatSessions(prev => [newSession, ...prev]);
      
      // Set the new session as active
      setSelectedSession(newSession);
      setSearchParams({ session: newSession.id });
      setShowNewSessionModal(false);
      
      // Clear any existing errors
      setError(null);
      
      return newSession;
    } catch (err) {
      const errorMessage = err.message || 'Failed to create chat session';
      setError(errorMessage);
      console.error('Failed to create chat session:', err);
      throw err;
    }
  };

  const handleAgentSelect = async (agent) => {
    setSelectedAgent(agent);
    
    // Always create a new session when selecting an agent
    // This ensures we don't get stuck in closed sessions
    try {
      await createNewSession(agent.id);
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

  const handleCloseChat = () => {
    setSelectedSession(null);
    setSelectedAgent(null);
    setSearchParams({});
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
      loadChatSessions(page, false); // Never append when changing pages
      // Scroll to top of conversations
      document.querySelector('.recent-conversations-section')?.scrollIntoView({ behavior: 'smooth' });
    }
  };

  const handleSessionUpdate = (updatedSession) => {
    setChatSessions(prev => 
      prev.map(s => s.id === updatedSession.id ? updatedSession : s)
    );
    if (selectedSession?.id === updatedSession.id) {
      setSelectedSession(updatedSession);
    }
  };

  const getAgentTypeIcon = (type) => {
    switch (type) {
      case 'conversational':
        return MessageCircle;
      case 'analytical':
        return Brain;
      case 'collaborative':
        return Users;
      case 'creative':
        return Lightbulb;
      case 'technical':
        return Code;
      default:
        return Bot;
    }
  };

  const getAgentPersonalityIcon = (agent) => {
    // Assign personality icons based on agent characteristics
    if (agent.name.toLowerCase().includes('creative')) return Sparkles;
    if (agent.name.toLowerCase().includes('analyst')) return Target;
    if (agent.name.toLowerCase().includes('writer')) return BookOpen;
    if (agent.name.toLowerCase().includes('code')) return Code;
    return Heart;
  };

  const getConversationPreview = (session) => {
    // In a real app, this would fetch the last message
    // For now, we'll generate a helpful preview based on session data
    const agent = agents.find(a => a.id === session.agent_id);
    if (!agent) return "Continue conversation...";
    
    const messageCount = session.message_count || 0;
    if (messageCount === 0) return "Start your conversation";
    if (messageCount === 1) return "Waiting for your response...";
    
    // Generate contextual preview based on agent type
    switch (agent.agent_type) {
      case 'analytical':
        return "Data analysis in progress...";
      case 'creative':
        return "Exploring creative ideas...";
      case 'technical':
        return "Working on technical solution...";
      default:
        return `${messageCount} messages exchanged`;
    }
  };

  const formatLastActivity = (timestamp) => {
    if (!timestamp) return 'Never';
    
    const now = new Date();
    const lastActivity = new Date(timestamp);
    const diffMs = now - lastActivity;
    const diffMinutes = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMinutes < 1) return 'Just now';
    if (diffMinutes < 60) return `${diffMinutes}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return lastActivity.toLocaleDateString();
  };

  const renderPagination = () => {
    if (searchQuery || filteredSessions.length === 0 || totalPages <= 1) {
      return null;
    }

    return (
      <div className="pagination-section">
        <div className="pagination-info">
          <span className="showing-text">
            Showing {((currentPage - 1) * 6) + 1} to {Math.min(currentPage * 6, totalSessions)} of {totalSessions} conversations
          </span>
        </div>
        
        <div className="pagination-controls">
          <button
            className="pagination-btn"
            onClick={() => goToPage(currentPage - 1)}
            disabled={currentPage === 1}
          >
            <ChevronLeft className="pagination-icon" />
            Previous
          </button>
          
          <div className="page-numbers">
            {(() => {
              const pages = [];
              const maxVisiblePages = 5;
              let startPage = Math.max(1, currentPage - Math.floor(maxVisiblePages / 2));
              let endPage = Math.min(totalPages, startPage + maxVisiblePages - 1);
              
              // Adjust start if we're near the end
              if (endPage - startPage + 1 < maxVisiblePages) {
                startPage = Math.max(1, endPage - maxVisiblePages + 1);
              }
              
              // First page
              if (startPage > 1) {
                pages.push(
                  <button
                    key={1}
                    className={`page-btn ${currentPage === 1 ? 'active' : ''}`}
                    onClick={() => goToPage(1)}
                  >
                    1
                  </button>
                );
                if (startPage > 2) {
                  pages.push(
                    <span key="ellipsis-start" className="page-ellipsis">
                      <MoreHorizontal className="ellipsis-icon" />
                    </span>
                  );
                }
              }
              
              // Visible pages
              for (let i = startPage; i <= endPage; i++) {
                pages.push(
                  <button
                    key={i}
                    className={`page-btn ${currentPage === i ? 'active' : ''}`}
                    onClick={() => goToPage(i)}
                  >
                    {i}
                  </button>
                );
              }
              
              // Last page
              if (endPage < totalPages) {
                if (endPage < totalPages - 1) {
                  pages.push(
                    <span key="ellipsis-end" className="page-ellipsis">
                      <MoreHorizontal className="ellipsis-icon" />
                    </span>
                  );
                }
                pages.push(
                  <button
                    key={totalPages}
                    className={`page-btn ${currentPage === totalPages ? 'active' : ''}`}
                    onClick={() => goToPage(totalPages)}
                  >
                    {totalPages}
                  </button>
                );
              }
              
              return pages;
            })()}
          </div>
          
          <button
            className="pagination-btn"
            onClick={() => goToPage(currentPage + 1)}
            disabled={currentPage === totalPages}
          >
            Next
            <ChevronRight className="pagination-icon" />
          </button>
        </div>
        
        {/* Load More Option */}
        {hasNextPage && (
          <div className="load-more-section">
            <button
              className="btn btn-secondary load-more-btn"
              onClick={loadMoreSessions}
              disabled={loadingMore}
            >
              {loadingMore ? (
                <>
                  <div className="loading-spinner-sm"></div>
                  Loading more...
                </>
              ) : (
                <>
                  <Plus className="btn-icon" />
                  Load More Conversations
                </>
              )}
            </button>
          </div>
        )}
      </div>
    );
  };

  if (selectedSession && selectedAgent) {
    return (
      <AgentChatInterface
        agent={selectedAgent}
        session={selectedSession}
        currentOrganization={currentOrganization}
        onClose={handleCloseChat}
        onSessionUpdate={handleSessionUpdate}
      />
    );
  }

  return (
    <div className="agent-chat-page">
      {/* Search Header */}
      <div className="search-header">
        <div className="search-container">
          <div className="search-input-wrapper">
            <Search className="search-icon" />
            <input
              type="text"
              placeholder="Search conversations and agents..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="search-input"
            />
          </div>
        </div>
      </div>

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
          <div className="empty-state card">
            <div className="empty-state-icon">
              <Bot />
            </div>
            <h3 className="empty-state-title">No Agents Available</h3>
            <p className="empty-state-description">
              Create and activate agents to start having conversations.
            </p>
            <button 
              onClick={() => window.location.href = '/agents'} 
              className="btn btn-primary"
            >
              <Plus className="btn-icon" />
              Create Your First Agent
            </button>
          </div>
        ) : (
          <>
            {/* Quick Continue - Compact Hero */}
            {recentSession && (
              <div className="quick-continue-section">
                <div className="quick-continue-card">
                  <div className="quick-continue-content">
                    <div className="continue-info">
                      <div className="continue-badge">
                        <Clock className="badge-icon" />
                        Recent
                      </div>
                      <div className="continue-details">
                        <h3 className="continue-title">
                          {recentSession.title || 'Continue conversation'}
                        </h3>
                        <div className="continue-meta">
                          {(() => {
                            const agent = agents.find(a => a.id === recentSession.agent_id);
                            const IconComponent = getAgentTypeIcon(agent?.agent_type);
                            return agent ? (
                              <>
                                <IconComponent className="agent-meta-icon" />
                                <span className="agent-name">{agent.name}</span>
                                <span className="separator">•</span>
                                <span className="last-activity">
                                  {formatLastActivity(recentSession.last_message_at)}
                                </span>
                              </>
                            ) : null;
                          })()}
                        </div>
                      </div>
                    </div>
                    <button
                      onClick={() => handleSessionSelect(recentSession)}
                      className="btn btn-primary continue-btn"
                    >
                      <MessageCircle className="btn-icon" />
                      Continue
                      <ArrowRight className="btn-arrow" />
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* Tab Navigation */}
            <div className="tab-navigation">
              <button
                className={`tab-btn ${activeTab === 'recent' ? 'active' : ''}`}
                onClick={() => setActiveTab('recent')}
              >
                <History className="tab-icon" />
                Recent Conversations
                {filteredSessions.length > 0 && (
                  <span className="tab-count">{filteredSessions.length}</span>
                )}
              </button>
              <button
                className={`tab-btn ${activeTab === 'agents' ? 'active' : ''}`}
                onClick={() => setActiveTab('agents')}
              >
                <Plus className="tab-icon" />
                Start New Chat
                {filteredAgents.length > 0 && (
                  <span className="tab-count">{filteredAgents.length}</span>
                )}
              </button>
            </div>

            {/* Tab Content */}
            {activeTab === 'recent' && (
              <div className="recent-conversations-section">
                {filteredSessions.length === 0 ? (
                  <div className="empty-state card">
                    <div className="empty-state-icon">
                      <History />
                    </div>
                    <h3 className="empty-state-title">
                      {searchQuery ? 'No conversations found' : 'No recent conversations'}
                    </h3>
                    <p className="empty-state-description">
                      {searchQuery 
                        ? 'Try adjusting your search terms'
                        : 'Start a conversation with an agent to see it here'
                      }
                    </p>
                    {!searchQuery && (
                      <button
                        onClick={() => setActiveTab('agents')}
                        className="btn btn-primary"
                      >
                        <Plus className="btn-icon" />
                        Start Your First Chat
                      </button>
                    )}
                  </div>
                ) : (
                  <>
                    <div className="conversations-grid">
                      {filteredSessions.map(session => {
                        const agent = agents.find(a => a.id === session.agent_id);
                        const IconComponent = getAgentTypeIcon(agent?.agent_type);
                        
                        return (
                          <div
                            key={session.id}
                            className="conversation-card card card-interactive"
                            onClick={() => handleSessionSelect(session)}
                          >
                            <div className="conversation-header">
                              <div className="agent-avatar">
                                <IconComponent className="avatar-icon" />
                              </div>
                              <div className="conversation-meta">
                                <h3 className="conversation-title">
                                  {session.title || 'Untitled Conversation'}
                                </h3>
                                <p className="agent-name">{agent?.name || 'Unknown Agent'}</p>
                              </div>
                              <div className="conversation-stats">
                                <span className="message-count">
                                  {session.message_count} msgs
                                </span>
                              </div>
                            </div>
                            
                            <div className="conversation-preview">
                              <p>{getConversationPreview(session)}</p>
                            </div>
                            
                            <div className="conversation-footer">
                              <span className="last-activity">
                                {formatLastActivity(session.last_message_at)}
                              </span>
                              <span className="conversation-cost">
                                ${session.total_cost.toFixed(4)}
                              </span>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                    
                    {renderPagination()}
                  </>
                )}
              </div>
            )}

            {activeTab === 'agents' && (
              <div className="new-chat-section">
                {/* Quick Start - Favorite Agents */}
                {favoriteAgents.length > 0 && !searchQuery && (
                  <div className="quick-start-section">
                    <h3 className="section-title">
                      <Zap className="section-icon" />
                      Quick Start
                    </h3>
                    <div className="quick-agents-grid">
                      {favoriteAgents.slice(0, 3).map(agentId => {
                        const agent = agents.find(a => a.id === agentId);
                        if (!agent) return null;
                        
                        const IconComponent = getAgentTypeIcon(agent.agent_type);
                        
                        return (
                          <div
                            key={agent.id}
                            className="quick-agent-card card card-interactive"
                            onClick={() => handleAgentSelect(agent)}
                          >
                            <div className="quick-agent-content">
                              <IconComponent className="quick-agent-icon" />
                              <span className="quick-agent-name">{agent.name}</span>
                              <Star className="favorite-indicator" />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {/* All Agents */}
                <div className="agents-browser-section">
                  <h3 className="section-title">
                    <Bot className="section-icon" />
                    {searchQuery ? 'Search Results' : 'All Agents'}
                  </h3>
                  
                  {filteredAgents.length === 0 ? (
                    <div className="empty-state card">
                      <div className="empty-state-icon">
                        <Search />
                      </div>
                      <h3 className="empty-state-title">No agents found</h3>
                      <p className="empty-state-description">
                        Try adjusting your search terms or create a new agent
                      </p>
                    </div>
                  ) : (
                    <div className="agents-grid">
                      {filteredAgents.map(agent => {
                        const IconComponent = getAgentTypeIcon(agent.agent_type);
                        const PersonalityIcon = getAgentPersonalityIcon(agent);
                        const isFavorite = favoriteAgents.includes(agent.id);
                        
                        return (
                          <div
                            key={agent.id}
                            className="agent-card card card-interactive"
                            onClick={() => handleAgentSelect(agent)}
                          >
                            <div className="agent-card-header">
                              <div className="agent-avatar">
                                <IconComponent className="avatar-icon" />
                              </div>
                              <div className="agent-info">
                                <h3 className="agent-name">{agent.name}</h3>
                                <div className="agent-type-badge">
                                  <PersonalityIcon className="type-icon" />
                                  {agent.agent_type.replace('_', ' ')}
                                </div>
                              </div>
                              <button
                                className={`favorite-btn ${isFavorite ? 'active' : ''}`}
                                onClick={(e) => {
                                  e.stopPropagation();
                                  toggleFavoriteAgent(agent.id);
                                }}
                              >
                                <Star className="star-icon" />
                              </button>
                            </div>
                            
                            <div className="agent-card-body">
                              <p className="agent-description">
                                {agent.description || 'A helpful AI assistant ready to chat'}
                              </p>
                              
                              <div className="agent-capabilities">
                                <div className="capability-tag">
                                  💬 Conversational
                                </div>
                                {agent.agent_type === 'analytical' && (
                                  <div className="capability-tag">📊 Analysis</div>
                                )}
                                {agent.agent_type === 'creative' && (
                                  <div className="capability-tag">🎨 Creative</div>
                                )}
                                {agent.agent_type === 'technical' && (
                                  <div className="capability-tag">⚙️ Technical</div>
                                )}
                              </div>
                            </div>
                            
                            <div className="agent-card-footer">
                              <div className="agent-stats">
                                <span className="stat">
                                  {agent.total_requests || 0} chats
                                </span>
                                <span className="last-used">
                                  {formatLastActivity(agent.last_activity_at)}
                                </span>
                              </div>
                              <div className="start-chat-btn">
                                <MessageCircle className="chat-icon" />
                                Start Chat
                              </div>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default AgentChatPage;
