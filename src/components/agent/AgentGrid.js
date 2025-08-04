import React from 'react';
import AgentCard from './AgentCard';

const AgentGrid = ({ 
  agents, 
  agentHealth, 
  agentMetrics, 
  onStatusChange, 
  onDelete, 
  onAgentClick,
  onCreateFirst,
  onManageTools 
}) => {
  // Ensure agents is always an array
  const agentsArray = Array.isArray(agents) ? agents : [];
  
  if (agentsArray.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">🤖</div>
        <h3 className="empty-state-title">No Agents Found</h3>
        <p className="empty-state-description">Create your first agent to get started with automation.</p>
        <button 
          className="btn btn-primary"
          onClick={onCreateFirst}
        >
          Create First Agent
        </button>
      </div>
    );
  }

  return (
    <div className="card-grid card-grid-3">
      {agentsArray.map(agent => (
        <AgentCard
          key={agent.id}
          agent={agent}
          health={agentHealth[agent.id]}
          metrics={agentMetrics[agent.id]}
          onStatusChange={onStatusChange}
          onDelete={onDelete}
          onClick={() => onAgentClick(agent)}
          onManageTools={onManageTools}
        />
      ))}
    </div>
  );
};

export default AgentGrid;
