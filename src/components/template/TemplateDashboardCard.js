import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';

const TemplateDashboardCard = ({ onNavigateToTemplates }) => {
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    total: 0,
    public: 0,
    active: 0,
    types: 0
  });

  useEffect(() => {
    loadTemplates();
  }, []);

  const loadTemplates = async () => {
    try {
      setLoading(true);
      const templatesData = await apiClient.getProjectTemplates({ limit: 100 });
      const templatesArray = Array.isArray(templatesData) ? templatesData : [];
      setTemplates(templatesArray);
      
      // Calculate stats
      const uniqueTypes = new Set(templatesArray.map(t => t.template_type));
      const stats = {
        total: templatesArray.length,
        public: templatesArray.filter(t => t.is_public).length,
        active: templatesArray.filter(t => t.is_active).length,
        types: uniqueTypes.size
      };
      setStats(stats);
    } catch (err) {
      console.error('Failed to load templates:', err);
      setTemplates([]);
    } finally {
      setLoading(false);
    }
  };

  const getTypeIcon = (type) => {
    switch (type) {
      case '2d_world': return '🌍';
      case 'chat_bot': return '🤖';
      case 'event_processor': return '⚡';
      case 'web_app': return '🌐';
      case 'api_service': return '🔌';
      case 'data_pipeline': return '📊';
      case 'game': return '🎮';
      case 'workflow': return '🔄';
      case 'custom': return '⚙️';
      default: return '📋';
    }
  };

  return (
    <div className="card">
      <div className="card-header">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-primary rounded-lg">
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <div>
            <h3 className="card-title">Templates</h3>
            <p className="card-subtitle">Project templates library</p>
          </div>
        </div>
        <button
          onClick={onNavigateToTemplates}
          className="text-primary hover:text-primary-300 text-sm font-medium transition-colors"
        >
          View All →
        </button>
      </div>

      <div className="card-body">
        {loading ? (
          <div className="loading-container">
            <div className="loading-spinner spinner-tiny"></div>
            <div className="loading-text text-sm">Loading templates...</div>
          </div>
        ) : (
          <div className="space-y-4">
            {/* Stats Grid */}
            <div className="stats-grid">
              <div className="stat-card">
                <div className="stat-value">{stats.total}</div>
                <div className="stat-label">Total</div>
              </div>
              <div className="stat-card stat-active">
                <div className="stat-value">{stats.active}</div>
                <div className="stat-label">Active</div>
              </div>
              <div className="stat-card">
                <div className="stat-value">{stats.public}</div>
                <div className="stat-label">Public</div>
              </div>
              <div className="stat-card">
                <div className="stat-value">{stats.types}</div>
                <div className="stat-label">Types</div>
              </div>
            </div>

            {/* Recent Templates */}
            {templates.length === 0 ? (
              <div className="empty-state">
                <div className="empty-state-title">No templates yet</div>
                <button
                  onClick={onNavigateToTemplates}
                  className="btn btn-primary btn-sm"
                >
                  Create your first template
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="text-sm font-medium text-gray-300 mb-2">Recent Templates</div>
                {templates.slice(0, 3).map(template => (
                  <div key={template.id} className="list-item">
                    <div className="flex items-center gap-3 flex-1 min-w-0">
                      <span className="template-type-icon">
                        {getTypeIcon(template.template_type || 'custom')}
                      </span>
                      <div className="flex-1 min-w-0">
                        <div className="font-medium text-white truncate">
                          {template.name}
                        </div>
                        <div className="text-xs text-gray-400 flex items-center gap-2">
                          <span>{template.template_type ? template.template_type.replace('_', ' ') : 'Template'}</span>
                          <span>•</span>
                          <span>v{template.version || '1.0.0'}</span>
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`status-badge ${template.is_active ? 'status-active' : 'status-warning'}`}>
                        {template.is_active ? 'Active' : 'Inactive'}
                      </span>
                      {template.is_public && (
                        <span className="visibility-badge" title="Public Template">🌐</span>
                      )}
                    </div>
                  </div>
                ))}
                
                {templates.length > 3 && (
                  <button
                    onClick={onNavigateToTemplates}
                    className="btn btn-secondary btn-sm w-full"
                  >
                    View {templates.length - 3} more templates
                  </button>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default TemplateDashboardCard;
