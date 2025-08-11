import React from 'react';
import { getAgentTypeIcon } from '../utils/agentUtils';
import { formatLastActivity } from '../utils/dateUtils';
import { getConversationPreview } from '../utils/chatUtils';

const ConversationCard = ({ session, agent, onSelect }) => {
  const IconComponent = getAgentTypeIcon(agent?.agent_type);
  
  return (
    <div
      className="conversation-card card card-interactive"
      onClick={() => onSelect(session)}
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
        <p>{getConversationPreview(session, agent)}</p>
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
};

export default ConversationCard;