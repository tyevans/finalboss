import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';
import './ToolsManagement.css';

const ToolsManagement = ({ currentOrganization }) => {
  const [tools, setTools] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterCategory, setFilterCategory] = useState('');
  const [filterType, setFilterType] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [showCreateForm, setShowCreateForm] = useState(false);

  // Tool categories from the schema
  const toolCategories = [
    'communication',
    'data',
    'integration',
    'automation',
    'analysis',
    'media',
    'system',
    'development',
    'business',
    'utility',
    'other'
  ];

  // Tool types from the schema
  const toolTypes = [
    'built_in',
    'mcp',
    'openapi',
    'custom'
  ];

  // Tool statuses from the schema
  const toolStatuses = [
    'active',
    'deprecated',
    'disabled',
    'archived'
  ];

  useEffect(() => {
    if (currentOrganization) {
      loadTools();
    }
  }, [currentOrganization, searchTerm, filterCategory, filterType, filterStatus]);

  const loadTools = async () => {
    setLoading(true);
    setError(null);

    try {
      const filters = {
        organization_id: currentOrganization.id,
        limit: 100
      };

      if (searchTerm) filters.search = searchTerm;
      if (filterCategory) filters.category = filterCategory;
      if (filterType) filters.tool_type = filterType;
      if (filterStatus) filters.status = filterStatus;

      const toolsData = await apiClient.getTools(filters);
      setTools(toolsData);
    } catch (err) {
      console.error('Failed to load tools:', err);
      setError(err.message || 'Failed to load tools');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteTool = async (toolId) => {
    if (!window.confirm('Are you sure you want to delete this tool?')) {
      return;
    }

    try {
      await apiClient.deleteTool(toolId);
      setTools(prev => prev.filter(tool => tool.id !== toolId));
    } catch (err) {
      console.error('Failed to delete tool:', err);
      setError(err.message || 'Failed to delete tool');
    }
  };

  const formatCategory = (category) => {
    return category.split('_').map(word => 
      word.charAt(0).toUpperCase() + word.slice(1)
    ).join(' ');
  };

  const formatType = (type) => {
    return type.split('_').map(word => 
      word.charAt(0).toUpperCase() + word.slice(1)
    ).join(' ');
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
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

  if (!currentOrganization) {
    return (
      <div className="main-content">
        <div className="container">
          <div className="empty-state">
            <div className="empty-state-icon">🔧</div>
            <h3 className="empty-state-title">Select an Organization</h3>
            <p className="empty-state-description">Choose an organization to manage its tools.</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="main-content">
      <div className="container">
        {/* Header */}
        <div className="section-header">
          <div className="header-left">
            <div>
              <h2 className="section-title">Tools Management</h2>
              <p className="section-subtitle">for {currentOrganization.name}</p>
            </div>
          </div>
          <div className="header-right">
            <button 
              className="btn btn-primary"
              onClick={() => setShowCreateForm(true)}
            >
              <span className="icon">🔧</span>
              Create Tool
            </button>
          </div>
        </div>

        {/* Filters */}
        <div className="tools-filters">
          <div className="filter-row">
            <input
              type="text"
              placeholder="Search tools..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="form-input search-input"
            />
            
            <select
              value={filterCategory}
              onChange={(e) => setFilterCategory(e.target.value)}
              className="form-select"
            >
              <option value="">All Categories</option>
              {toolCategories.map(category => (
                <option key={category} value={category}>
                  {formatCategory(category)}
                </option>
              ))}
            </select>
            
            <select
              value={filterType}
              onChange={(e) => setFilterType(e.target.value)}
              className="form-select"
            >
              <option value="">All Types</option>
              {toolTypes.map(type => (
                <option key={type} value={type}>
                  {formatType(type)}
                </option>
              ))}
            </select>
            
            <select
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
              className="form-select"
            >
              <option value="">All Statuses</option>
              {toolStatuses.map(status => (
                <option key={status} value={status}>
                  {formatCategory(status)}
                </option>
              ))}
            </select>
            
            <button
              className="btn btn-secondary"
              onClick={loadTools}
              disabled={loading}
            >
              🔄
            </button>
          </div>
        </div>

        {/* Error Display */}
        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        {/* Tools Content */}
        {loading ? (
          <div className="loading-container">
            <div className="loading-spinner"></div>
            <p className="loading-text">Loading tools...</p>
          </div>
        ) : tools.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-icon">🔧</div>
            <h3 className="empty-state-title">No Tools Found</h3>
            <p className="empty-state-description">
              {searchTerm || filterCategory || filterType || filterStatus
                ? 'No tools match your current filters.'
                : 'Create your first tool to get started.'
              }
            </p>
            <button 
              className="btn btn-primary"
              onClick={() => setShowCreateForm(true)}
            >
              Create First Tool
            </button>
          </div>
        ) : (
          <div className="tools-grid">
            {tools.map(tool => (
              <div key={tool.id} className="tool-card">
                <div className="tool-header">
                  <div className="tool-header-info">
                    <h3 className="tool-name">{tool.name}</h3>
                    <p className="tool-slug">{tool.slug}</p>
                  </div>
                  <div className="tool-header-status">
                    <span className={`tool-status tool-status-${tool.status}`}>
                      {formatCategory(tool.status)}
                    </span>
                  </div>
                </div>

                <div className="tool-body">
                  <div className="tool-meta">
                    <span 
                      className="tool-category"
                      style={{ 
                        backgroundColor: `${getCategoryColor(tool.category)}20`,
                        color: getCategoryColor(tool.category),
                        borderColor: `${getCategoryColor(tool.category)}40`
                      }}
                    >
                      {formatCategory(tool.category)}
                    </span>
                    <span className="tool-type">
                      {formatType(tool.tool_type)}
                    </span>
                    <span className="tool-version">v{tool.version}</span>
                  </div>

                  {tool.description && (
                    <p className="tool-description">{tool.description}</p>
                  )}

                  <div className="tool-stats">
                    <div className="tool-stat">
                      <span className="stat-value">{tool.total_uses}</span>
                      <span className="stat-label">Uses</span>
                    </div>
                    <div className="tool-stat">
                      <span className="stat-value">
                        {tool.total_uses > 0 
                          ? `${(tool.success_rate * 100).toFixed(1)}%`
                          : 'N/A'
                        }
                      </span>
                      <span className="stat-label">Success Rate</span>
                    </div>
                    <div className="tool-stat">
                      <span className="stat-value">
                        {tool.average_execution_time_ms 
                          ? `${tool.average_execution_time_ms}ms`
                          : 'N/A'
                        }
                      </span>
                      <span className="stat-label">Avg Time</span>
                    </div>
                  </div>

                  <div className="tool-dates">
                    <div className="tool-date">
                      <span className="date-label">Created:</span>
                      <span className="date-value">{formatDate(tool.created_at)}</span>
                    </div>
                    <div className="tool-date">
                      <span className="date-label">Last Used:</span>
                      <span className="date-value">
                        {tool.last_used_at ? formatDate(tool.last_used_at) : 'Never'}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="tool-footer">
                  <div className="tool-actions">
                    <button
                      className="btn btn-secondary btn-sm"
                      title="View Details"
                    >
                      👁️
                    </button>
                    <button
                      className="btn btn-secondary btn-sm"
                      title="Edit Tool"
                    >
                      ✏️
                    </button>
                    <button
                      className="btn btn-danger btn-sm"
                      onClick={() => handleDeleteTool(tool.id)}
                      title="Delete Tool"
                    >
                      🗑️
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

export default ToolsManagement;
