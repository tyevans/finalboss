import React from 'react';

const QuickActionsCard = ({ onNavigateToOrganizations, onNavigateToAgents, onNavigateToProjects, onNavigateToTemplates }) => {
  // Following Bostock's principle: functional visual design with clear purpose hierarchy
  const actions = [
    {
      icon: '🚀',
      text: 'Deploy New Agent',
      description: 'Create and deploy a new AI agent',
      action: () => onNavigateToAgents && onNavigateToAgents(),
      primary: true
    },
    {
      icon: '📦',
      text: 'Create Project',
      description: 'Start a new project with agents and resources',
      action: () => onNavigateToProjects && onNavigateToProjects()
    },
    {
      icon: '📋',
      text: 'Create Template',
      description: 'Design a reusable project template',
      action: () => onNavigateToTemplates && onNavigateToTemplates()
    },
    {
      icon: '🏢',
      text: 'Manage Organizations',
      description: 'View and manage organization settings',
      action: () => onNavigateToOrganizations && onNavigateToOrganizations()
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
