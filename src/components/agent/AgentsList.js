import React from 'react';
import './AgentsList.css';

const AgentsList = ({ 
  agents, 
  agentHealth,
  agentMetrics,
  onStatusChange,
  onDelete,
  onAgentClick,
  onManageTools,
  selectedAgents,
  onSelectAgent,
  onSelectAll,
  enableBulkActions = false
}) => {
  const getStatusIcon = (status) => {
    const icons = {
      'inactive': '⚫',
      'starting': '🟡',
      'active': '🟢',
      'busy': '🟠',
      'paused': '⏸️',
      'error': '🔴',
      'stopping': '🟡',
      'stopped': '⚫'
    };
    return icons[status] || '⚫';
  };

  const getTypeIcon = (type) => {
    const icons = {
      'conversational': '💬',
      'task_executor': '⚡',
      'monitor': '👁️',
      'orchestrator': '🎯',
      'analytics': '📊',
      'integration': '🔗',
      'custom': '✨'
    };
    return icons[type] || '🤖';
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const allSelected = agents.length > 0 && selectedAgents?.length === agents.length;
  const someSelected = selectedAgents?.length > 0 && selectedAgents?.length < agents.length;

  return (
    <div className="agents-list-container">
      <table className="agents-list-table">
        <thead>
          <tr>
            {enableBulkActions && (
              <th className="checkbox-column">
                <input
                  type="checkbox"
                  checked={allSelected}
                  ref={input => {
                    if (input) input.indeterminate = someSelected;
                  }}
                  onChange={(e) => onSelectAll(e.target.checked)}
                  aria-label="Select all agents"
                />
              </th>
            )}
            <th>Name</th>
            <th>Type</th>
            <th>Status</th>
            <th>Health</th>
            <th>Queries</th>
            <th>Tools</th>
            <th>Last Active</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {agents.map(agent => {
            const health = agentHealth?.[agent.id];
            const metrics = agentMetrics?.[agent.id];
            const isSelected = selectedAgents?.includes(agent.id);

            return (
              <tr 
                key={agent.id} 
                className={`agents-list-row ${isSelected ? 'selected' : ''}`}
              >
                {enableBulkActions && (
                  <td className="checkbox-column">
                    <input
                      type="checkbox"
                      checked={isSelected}
                      onChange={(e) => onSelectAgent(agent.id, e.target.checked)}
                      onClick={(e) => e.stopPropagation()}
                      aria-label={`Select ${agent.name}`}
                    />
                  </td>
                )}
                <td>
                  <button 
                    className="agent-name-link"
                    onClick={() => onAgentClick(agent)}
                  >
                    <span className="agent-icon">🤖</span>
                    <div className="agent-name-info">
                      <span className="agent-name">{agent.name}</span>
                      {agent.description && (
                        <span className="agent-description">{agent.description}</span>
                      )}
                    </div>
                  </button>
                </td>
                <td>
                  <span className="agent-type">
                    <span className="type-icon">{getTypeIcon(agent.agent_type)}</span>
                    {agent.agent_type?.replace('_', ' ')}
                  </span>
                </td>
                <td>
                  <span className={`agent-status status-${agent.status}`}>
                    <span className="status-icon">{getStatusIcon(agent.status)}</span>
                    {agent.status}
                  </span>
                </td>
                <td>
                  <div className="agent-health">
                    {health ? (
                      <>
                        <span className={`health-indicator health-${health.status?.toLowerCase()}`}>
                          {health.status || 'Unknown'}
                        </span>
                        {health.cpu_usage && (
                          <span className="health-metric">CPU: {health.cpu_usage}%</span>
                        )}
                      </>
                    ) : (
                      <span className="health-indicator health-unknown">N/A</span>
                    )}
                  </div>
                </td>
                <td>
                  <span className="query-count">
                    {metrics?.total_queries || 0}
                  </span>
                </td>
                <td>
                  <button
                    className="tools-count-btn"
                    onClick={() => onManageTools(agent)}
                    title="Manage agent tools"
                  >
                    🔧 {agent.tools?.length || 0}
                  </button>
                </td>
                <td>
                  <span className="last-active">
                    {formatDate(agent.last_activity_at || agent.updated_at)}
                  </span>
                </td>
                <td>
                  <div className="agent-actions">
                    {agent.status === 'active' ? (
                      <button
                        className="action-btn action-pause"
                        onClick={() => onStatusChange(agent.id, 'paused')}
                        title="Pause agent"
                      >
                        ⏸️
                      </button>
                    ) : (
                      <button
                        className="action-btn action-start"
                        onClick={() => onStatusChange(agent.id, 'active')}
                        title="Start agent"
                      >
                        ▶️
                      </button>
                    )}
                    <button
                      className="action-btn action-view"
                      onClick={() => onAgentClick(agent)}
                      title="View details"
                    >
                      👁️
                    </button>
                    <button
                      className="action-btn action-delete"
                      onClick={() => onDelete(agent.id)}
                      title="Delete agent"
                    >
                      🗑️
                    </button>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};

export default AgentsList;