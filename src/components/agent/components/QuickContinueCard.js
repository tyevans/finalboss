import React from 'react';
import { Clock, MessageCircle, ArrowRight } from 'lucide-react';
import { getAgentTypeIcon } from '../utils/agentUtils';
import { formatLastActivity } from '../utils/dateUtils';

const QuickContinueCard = ({ recentSession, agents, onSessionSelect }) => {
  if (!recentSession) return null;

  const agent = agents.find(a => a.id === recentSession.agent_id);
  const IconComponent = getAgentTypeIcon(agent?.agent_type);

  return (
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
                {agent && (
                  <>
                    <IconComponent className="agent-meta-icon" />
                    <span className="agent-name">{agent.name}</span>
                    <span className="separator">•</span>
                    <span className="last-activity">
                      {formatLastActivity(recentSession.last_message_at)}
                    </span>
                  </>
                )}
              </div>
            </div>
          </div>
          <button
            onClick={() => onSessionSelect(recentSession)}
            className="btn btn-primary continue-btn"
          >
            <MessageCircle className="btn-icon" />
            Continue
            <ArrowRight className="btn-arrow" />
          </button>
        </div>
      </div>
    </div>
  );
};

export default QuickContinueCard;