import React from 'react';
import { Star } from 'lucide-react';
import { getAgentTypeIcon } from '../utils/agentUtils';

const QuickAgentCard = ({ agent, onSelect }) => {
  const IconComponent = getAgentTypeIcon(agent.agent_type);
  
  return (
    <div
      className="quick-agent-card card card-interactive"
      onClick={() => onSelect(agent)}
    >
      <div className="quick-agent-content">
        <IconComponent className="quick-agent-icon" />
        <span className="quick-agent-name">{agent.name}</span>
        <Star className="favorite-indicator" />
      </div>
    </div>
  );
};

export default QuickAgentCard;