import React from 'react';
import PropTypes from 'prop-types';

const AgentDetailsTabs = ({ activeTab, onTabChange }) => {
  const tabs = [
    { id: 'overview', label: 'Overview' },
    { id: 'configuration', label: 'Configuration' },
    { id: 'sessions', label: 'Chat Sessions' },
    { id: 'queries', label: 'Recent Queries' },
    { id: 'performance', label: 'Performance' },
    { id: 'logs', label: 'Logs' }
  ];

  return (
    <div className="agent-details-tabs" role="tablist" aria-label="Agent details tabs">
      {tabs.map(tab => (
        <button
          key={tab.id}
          className={`tab-button ${activeTab === tab.id ? 'tab-button--active' : ''}`}
          onClick={() => onTabChange(tab.id)}
          role="tab"
          aria-selected={activeTab === tab.id}
          aria-controls={`tab-panel-${tab.id}`}
        >
          {tab.label}
        </button>
      ))}
    </div>
  );
};

AgentDetailsTabs.propTypes = {
  activeTab: PropTypes.string.isRequired,
  onTabChange: PropTypes.func.isRequired
};

export default AgentDetailsTabs;