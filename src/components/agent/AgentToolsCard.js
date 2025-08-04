import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';
import './AgentToolsCard.css';

const AgentToolsCard = ({ agent, currentOrganization, showCompact = false }) => {
  const [assignedTools, setAssignedTools] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (agent && currentOrganization) {
      loadAssignedTools();
    }
  }, [agent, currentOrganization]);

  const loadAssignedTools = async () => {
    setLoading(true);
    setError(null);

    try {
      const assignments = await apiClient.getAgentTools(agent.id, { is_enabled: true });
      setAssignedTools(assignments);
    } catch (err) {
      console.error('Failed to load agent tools:', err);
      setError(err.message || 'Failed to load tools');
    } finally {
      setLoading(false);
    }
  };

  const formatCategory = (category) => {
    if (!category) return 'Unknown';
    return category.split('_').map(word => 
      word.charAt(0).toUpperCase() + word.slice(1)
    ).join(' ');
  };

  const formatType = (type) => {
    if (!type) return 'Unknown';
    return type.split('_').map(word => 
      word.charAt(0).toUpperCase() + word.slice(1)
    ).join(' ');
  };

  const getCategoryColor = (category) => {
    const colors = {
      communication: '#a855f7',
      data: '#22c55e',
      integration: '#3b82f6',
      automation: '#f59e0b',
      analysis: '#ec4899',
      media: '#0ea5e9',
      system: '#ef4444',
      development: '#10b981',
      business: '#8b5cf6',
      utility: '#9ca3af',
      other: '#6b7280'
    };
    return colors[category] || colors.other;
  };

  if (loading) {
    return (
      <div className="agent-tools-card loading">
        <div className="loading-spinner small"></div>
        <span>Loading tools...</span>
      </div>
    );
  }

  if (error) {
    return (
      <div className="agent-tools-card error">
        <span className="error-icon">⚠️</span>
        <span>Failed to load tools</span>
      </div>
    );
  }

  if (assignedTools.length === 0) {
    return (
      <div className="agent-tools-card empty">
        <span className="empty-icon">🔧</span>
        <span>No tools assigned</span>
      </div>
    );
  }

  if (showCompact) {
    return (
      <div className="agent-tools-card compact">
        <div className="tools-count">
          <span className="count-number">{assignedTools.length}</span>
          <span className="count-label">Tools</span>
        </div>
        <div className="tools-preview">
          {assignedTools.slice(0, 3).map((assignment, index) => (
            <div
              key={assignment.id}
              className="tool-indicator"
              style={{ backgroundColor: getCategoryColor(assignment.tool?.category) }}
              title={assignment.tool?.name || 'Unknown Tool'}
            />
          ))}
          {assignedTools.length > 3 && (
            <span className="more-tools">+{assignedTools.length - 3}</span>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="agent-tools-card">
      <div className="tools-header">
        <h4>Assigned Tools ({assignedTools.length})</h4>
      </div>
      
      <div className="tools-list">
        {assignedTools.map(assignment => (
          <div key={assignment.id} className="tool-item">
            <div className="tool-info">
              <div className="tool-name">{assignment.tool?.name || 'Unknown Tool'}</div>
              <div className="tool-meta">
                <span 
                  className="tool-category"
                  style={{ 
                    backgroundColor: `${getCategoryColor(assignment.tool?.category)}20`,
                    color: getCategoryColor(assignment.tool?.category),
                    borderColor: `${getCategoryColor(assignment.tool?.category)}40`
                  }}
                >
                  {formatCategory(assignment.tool?.category)}
                </span>
                <span className="tool-priority">P{assignment.priority}</span>
              </div>
            </div>
            
            <div className="tool-stats">
              <div className="tool-stat">
                <span className="stat-value">{assignment.total_uses}</span>
                <span className="stat-label">Uses</span>
              </div>
              <div className="tool-stat">
                <span className="stat-value">
                  {assignment.total_uses > 0 
                    ? `${(assignment.success_rate * 100).toFixed(0)}%`
                    : 'N/A'
                  }
                </span>
                <span className="stat-label">Success</span>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default AgentToolsCard;
