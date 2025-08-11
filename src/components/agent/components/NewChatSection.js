import React from 'react';
import { Bot, Search, Zap } from 'lucide-react';
import ChatAgentCard from './ChatAgentCard';
import QuickAgentCard from './QuickAgentCard';
import EmptyState from './EmptyState';

const NewChatSection = ({
  favoriteAgents,
  filteredAgents,
  agents,
  searchQuery,
  onAgentSelect,
  onToggleFavorite
}) => {
  return (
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
              
              return (
                <QuickAgentCard
                  key={agent.id}
                  agent={agent}
                  onSelect={onAgentSelect}
                />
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
          <EmptyState
            icon={Search}
            title="No agents found"
            description="Try adjusting your search terms or create a new agent"
          />
        ) : (
          <div className="agents-grid">
            {filteredAgents.map(agent => {
              const isFavorite = favoriteAgents.includes(agent.id);
              return (
                <ChatAgentCard
                  key={agent.id}
                  agent={agent}
                  isFavorite={isFavorite}
                  onSelect={onAgentSelect}
                  onToggleFavorite={onToggleFavorite}
                />
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};

export default NewChatSection;