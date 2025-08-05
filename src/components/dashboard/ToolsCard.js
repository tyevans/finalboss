import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import apiClient from '../../api';
import './ToolsCard.css';

const ToolsCard = ({ currentOrganization }) => {
  const navigate = useNavigate();
  const [tools, setTools] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [toolStats, setToolStats] = useState({
    total: 0,
    active: 0,
    categories: {}
  });

  useEffect(() => {
    if (currentOrganization) {
      loadTools();
    }
  }, [currentOrganization]);

  const loadTools = async () => {
    setLoading(true);
    setError(null);

    try {
      const filters = {
        organization_id: currentOrganization.id,
        include_global: true, // Include both organization tools and global tools
        limit: 20
      };

      const toolsData = await apiClient.tools.getTools(filters);
      setTools(toolsData);

      // Calculate stats
      const stats = {
        total: toolsData.length,
        active: toolsData.filter(tool => tool.status === 'active').length,
        categories: {}
      };

      // Count tools by category
      toolsData.forEach(tool => {
        stats.categories[tool.category] = (stats.categories[tool.category] || 0) + 1;
      });

      setToolStats(stats);
    } catch (err) {
      console.error('Failed to load tools:', err);
      setError(err.message || 'Failed to load tools');
    } finally {
      setLoading(false);
    }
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

  const formatCategory = (category) => {
    return category.split('_').map(word => 
      word.charAt(0).toUpperCase() + word.slice(1)
    ).join(' ');
  };

  const topCategories = Object.entries(toolStats.categories)
    .sort(([,a], [,b]) => b - a)
    .slice(0, 3);

  return (
    <div className="card">
      <div className="card-header">
        <h3 className="card-title">Tools Inventory</h3>
        <button 
          className="btn btn-primary btn-sm"
          onClick={() => navigate('/tools')}
        >
          + Manage Tools
        </button>
      </div>
      
      <div className="card-body">
        {loading ? (
          <div className="flex flex-col items-center gap-4 py-6">
            <div className="loading-spinner"></div>
            <p className="text-gray-400 text-sm">Loading tools...</p>
          </div>
        ) : !currentOrganization ? (
          <div className="empty-state py-6">
            <p className="text-gray-400">Select an organization to view tools</p>
          </div>
        ) : error ? (
          <div className="error-state py-6">
            <p className="text-red-400">Failed to load tools</p>
            <button 
              className="btn btn-secondary btn-sm mt-2"
              onClick={loadTools}
            >
              Retry
            </button>
          </div>
        ) : tools.length === 0 ? (
          <div className="empty-state py-6">
            <div className="empty-state-icon">🔧</div>
            <p className="empty-state-title">No tools available yet</p>
            <p className="empty-state-description">Create your first tool to get started</p>
            <button 
              className="btn btn-primary"
              onClick={() => navigate('/tools')}
            >
              Create First Tool
            </button>
          </div>
        ) : (
          <div className="tools-summary">
            {/* Stats Overview */}
            <div className="tools-stats">
              <div className="stat-item">
                <div className="stat-value">{toolStats.total}</div>
                <div className="stat-label">Total Tools</div>
              </div>
              <div className="stat-item">
                <div className="stat-value">{toolStats.active}</div>
                <div className="stat-label">Active</div>
              </div>
              <div className="stat-item">
                <div className="stat-value">{Object.keys(toolStats.categories).length}</div>
                <div className="stat-label">Categories</div>
              </div>
            </div>

            {/* Top Categories */}
            {topCategories.length > 0 && (
              <div className="top-categories">
                <h4 className="section-subtitle">Top Categories</h4>
                <div className="categories-list">
                  {topCategories.map(([category, count]) => (
                    <div key={category} className="category-item">
                      <div 
                        className="category-indicator"
                        style={{ backgroundColor: getCategoryColor(category) }}
                      />
                      <span className="category-name">{formatCategory(category)}</span>
                      <span className="category-count">{count}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Recent Tools */}
            <div className="recent-tools">
              <h4 className="section-subtitle">Recent Tools</h4>
              <div className="tools-list">
                {tools.slice(0, 4).map(tool => (
                  <div key={tool.id} className="tool-item">
                    <div className="tool-info">
                      <div className="tool-name">{tool.name}</div>
                      <div className="tool-meta">
                        <span 
                          className="tool-category-badge"
                          style={{ 
                            backgroundColor: `${getCategoryColor(tool.category)}20`,
                            color: getCategoryColor(tool.category)
                          }}
                        >
                          {formatCategory(tool.category)}
                        </span>
                        <span className={`tool-status ${tool.status}`}>
                          {formatCategory(tool.status)}
                        </span>
                      </div>
                    </div>
                    <div className="tool-stats">
                      <span className="tool-uses">{tool.total_uses} uses</span>
                    </div>
                  </div>
                ))}
              </div>
              
              {tools.length > 4 && (
                <div className="text-center mt-4">
                  <button 
                    className="btn btn-secondary"
                    onClick={() => navigate('/tools')}
                  >
                    View All Tools ({tools.length})
                  </button>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default ToolsCard;
