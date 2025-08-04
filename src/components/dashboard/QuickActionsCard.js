import React from 'react';
import { useNavigate } from 'react-router-dom';

const QuickActionsCard = ({ currentOrganization }) => {
  const navigate = useNavigate();
  
  // Following Bostock's principle: functional visual design with clear purpose hierarchy
  const actions = [
    {
      icon: '🚀',
      text: 'Deploy New Agent',
      description: 'Create and deploy a new AI agent',
      action: () => navigate('/agents'),
      primary: true
    },
    {
      icon: '📦',
      text: 'Create Project',
      description: 'Start a new project with agents and resources',
      action: () => navigate('/projects')
    },
    {
      icon: '�',
      text: 'Manage Tools',
      description: 'Configure and manage agent tools',
      action: () => navigate('/tools')
    },
    {
      icon: '🏢',
      text: 'Manage Organizations',
      description: 'View and manage organization settings',
      action: () => navigate('/organizations')
    }
  ];

  return (
    <div className="card glass-container">
      <div className="card-header">
        <h3 className="card-title">Quick Actions</h3>
        <p className="card-subtitle">Jump to commonly used features</p>
      </div>
      <div className="card-body">
        {/* Tufte's principle: high information density with clear visual hierarchy */}
        <div className="quick-actions">
          {actions.map((action, index) => (
            <button 
              key={index}
              className={`quick-action-btn ${action.primary ? 'primary' : 'secondary'}`}
              onClick={action.action}
              title={action.description}
              aria-label={`${action.text}: ${action.description}`}
            >
              <div className="quick-action-icon">{action.icon}</div>
              <div className="quick-action-content">
                <div className="quick-action-text">{action.text}</div>
                <div className="quick-action-description">{action.description}</div>
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};

export default QuickActionsCard;
