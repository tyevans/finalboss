import React from 'react';
import { Star, MessageCircle } from 'lucide-react';
import { getAgentTypeIcon, getAgentPersonalityIcon } from '../utils/agentUtils';
import { formatLastActivity } from '../utils/dateUtils';

const ChatAgentCard = ({ agent, isFavorite, onSelect, onToggleFavorite }) => {
  const IconComponent = getAgentTypeIcon(agent.agent_type);
  const PersonalityIcon = getAgentPersonalityIcon(agent);
  
  return (
    <div
      className="agent-card card card-interactive"
      onClick={() => onSelect(agent)}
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
            onToggleFavorite(agent.id);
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
};

export default ChatAgentCard;