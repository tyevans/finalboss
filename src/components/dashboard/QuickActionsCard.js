import React from 'react';

const QuickActionsCard = ({ onNavigateToOrganizations, onNavigateToAgents }) => {
  const actions = [
    {
      icon: '🚀',
      text: 'Deploy New Agent',
      description: 'Create and deploy a new AI agent',
      action: () => onNavigateToAgents && onNavigateToAgents(),
      primary: true
    },
    {
      icon: '🏢',
      text: 'Manage Organizations',
      description: 'View and manage organization settings',
      action: () => onNavigateToOrganizations && onNavigateToOrganizations()
    },
    {
      icon: '⚙️',
      text: 'System Settings',
      description: 'Configure system preferences',
      action: () => console.log('System settings clicked')
    },
    {
      icon: '📋',
      text: 'Task Queue',
      description: 'Monitor running tasks and jobs',
      action: () => console.log('Task queue clicked')
    }
  ];

  return (
    <div className="card">
      <div className="card-header">
        <h3 className="card-title">Quick Actions</h3>
      </div>
      <div className="card-body">
        <div className="quick-actions">
          {actions.map((action, index) => (
            <button 
              key={index}
              className={`quick-action-btn ${action.primary ? 'card-primary' : ''}`}
              onClick={action.action}
              title={action.description}
            >
              <div className="quick-action-icon">{action.icon}</div>
              <div className="quick-action-text">{action.text}</div>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
};

export default QuickActionsCard;
