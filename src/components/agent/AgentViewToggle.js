import React from 'react';
import './AgentViewToggle.css';

const AgentViewToggle = ({ currentView, onViewChange, agentCount = 0 }) => {
  const views = [
    { 
      id: 'grid', 
      label: 'Grid', 
      icon: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
          <rect x="3" y="3" width="7" height="7"/>
          <rect x="14" y="3" width="7" height="7"/>
          <rect x="14" y="14" width="7" height="7"/>
          <rect x="3" y="14" width="7" height="7"/>
        </svg>
      )
    },
    { 
      id: 'list', 
      label: 'List', 
      icon: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
          <line x1="8" y1="6" x2="21" y2="6"/>
          <line x1="8" y1="12" x2="21" y2="12"/>
          <line x1="8" y1="18" x2="21" y2="18"/>
          <line x1="3" y1="6" x2="3.01" y2="6"/>
          <line x1="3" y1="12" x2="3.01" y2="12"/>
          <line x1="3" y1="18" x2="3.01" y2="18"/>
        </svg>
      )
    },
    { 
      id: 'compact', 
      label: 'Compact', 
      icon: (
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
          <rect x="3" y="3" width="18" height="4"/>
          <rect x="3" y="10" width="18" height="4"/>
          <rect x="3" y="17" width="18" height="4"/>
        </svg>
      )
    }
  ];

  return (
    <div className="agent-view-toggle">
      <div className="view-toggle-group">
        {views.map(view => (
          <button
            key={view.id}
            className={`view-toggle-btn ${currentView === view.id ? 'active' : ''}`}
            onClick={() => onViewChange(view.id)}
            title={`${view.label} View`}
          >
            {view.icon}
            <span className="view-label">{view.label}</span>
          </button>
        ))}
      </div>
      
      <div className="agent-count">
        <span className="count-label">Showing</span>
        <span className="count-value">{agentCount}</span>
        <span className="count-label">agent{agentCount !== 1 ? 's' : ''}</span>
      </div>
    </div>
  );
};

export default AgentViewToggle;