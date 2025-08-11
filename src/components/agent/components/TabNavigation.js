import React from 'react';
import { History, Plus } from 'lucide-react';

const TabNavigation = ({ activeTab, onTabChange, sessionCount, agentCount }) => {
  return (
    <div className="tab-navigation">
      <button
        className={`tab-btn ${activeTab === 'recent' ? 'active' : ''}`}
        onClick={() => onTabChange('recent')}
      >
        <History className="tab-icon" />
        Recent Conversations
        {sessionCount > 0 && (
          <span className="tab-count">{sessionCount}</span>
        )}
      </button>
      <button
        className={`tab-btn ${activeTab === 'agents' ? 'active' : ''}`}
        onClick={() => onTabChange('agents')}
      >
        <Plus className="tab-icon" />
        Start New Chat
        {agentCount > 0 && (
          <span className="tab-count">{agentCount}</span>
        )}
      </button>
    </div>
  );
};

export default TabNavigation;