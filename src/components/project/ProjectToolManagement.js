import React, { useState, useEffect } from 'react';
import { 
  Wrench, Plus, Link, Unlink, Settings, Code, 
  Database, Globe, Search, Filter, Eye, EyeOff,
  Calendar, User, Activity, AlertCircle, CheckCircle,
  ExternalLink, Edit3, Trash2, Play, Pause
} from 'lucide-react';
import './ProjectToolManagement.css';

const ProjectToolManagement = ({ project, currentOrganization }) => {
  const [projectTools, setProjectTools] = useState([]);
  const [availableTools, setAvailableTools] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showLinkForm, setShowLinkForm] = useState(false);
  const [selectedTool, setSelectedTool] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterCategory, setFilterCategory] = useState('');
  const [filterStatus, setFilterStatus] = useState('');

  // Tool categories and their icons
  const toolCategories = [
    { value: 'web_search', label: 'Web Search', icon: Search },
    { value: 'database', label: 'Database', icon: Database },
    { value: 'api', label: 'API', icon: Globe },
    { value: 'code', label: 'Code Tools', icon: Code },
    { value: 'mcp', label: 'MCP Tools', icon: Link },
    { value: 'custom', label: 'Custom', icon: Wrench }
  ];

  const toolStatuses = [
    { value: 'active', label: 'Active', color: 'var(--color-success)', icon: CheckCircle },
    { value: 'inactive', label: 'Inactive', color: 'var(--color-neutral)', icon: Pause },
    { value: 'error', label: 'Error', color: 'var(--color-error)', icon: AlertCircle }
  ];

  useEffect(() => {
    if (project?.id) {
      loadProjectTools();
      loadAvailableTools();
    }
  }, [project]);

  const loadProjectTools = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Mock data for now - replace with actual API call
      const mockProjectTools = [
        {
          id: '1',
          tool_id: 'tool-1',
          tool_name: 'Web Search',
          tool_description: 'Search the web for information and resources',
          category: 'web_search',
          status: 'active',
          linked_at: new Date().toISOString(),
          linked_by: 'John Doe',
          last_used: new Date(Date.now() - 30 * 60 * 1000).toISOString(),
          usage_count: 245,
          success_rate: 0.94,
          configuration: {
            api_key: '••••••••',
            max_results: 10,
            safe_search: true
          }
        },
        {
          id: '2',
          tool_id: 'tool-2',
          tool_name: 'Database Query',
          tool_description: 'Execute SQL queries on project databases',
          category: 'database',
          status: 'active',
          linked_at: new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString(),
          linked_by: 'Jane Smith',
          last_used: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
          usage_count: 89,
          success_rate: 0.98,
          configuration: {
            host: 'localhost',
            port: 5432,
            database: 'project_db'
          }
        },
        {
          id: '3',
          tool_id: 'tool-3',
          tool_name: 'File System',
          tool_description: 'Access and manage project files',
          category: 'mcp',
          status: 'error',
          linked_at: new Date(Date.now() - 48 * 60 * 60 * 1000).toISOString(),
          linked_by: 'John Doe',
          last_used: new Date(Date.now() - 12 * 60 * 60 * 1000).toISOString(),
          usage_count: 156,
          success_rate: 0.87,
          configuration: {
            root_path: '/project/files',
            permissions: 'read-write'
          }
        }
      ];
      
      setProjectTools(mockProjectTools);
    } catch (err) {
      setError(err.message || 'Failed to load project tools');
    } finally {
      setLoading(false);
    }
  };

  const loadAvailableTools = async () => {
    try {
      // Mock data for available tools
      const mockAvailableTools = [
        {
          id: 'tool-4',
          name: 'Email Sender',
          description: 'Send emails and notifications',
          category: 'api',
          created_at: new Date().toISOString()
        },
        {
          id: 'tool-5',
          name: 'Code Analyzer',
          description: 'Analyze and review code quality',
          category: 'code',
          created_at: new Date().toISOString()
        }
      ];
      
      setAvailableTools(mockAvailableTools);
    } catch (err) {
      console.error('Failed to load available tools:', err);
    }
  };

  const handleLinkTool = async (toolId, configuration = {}) => {
    try {
      const tool = availableTools.find(t => t.id === toolId);
      if (!tool) return;

      const newLink = {
        id: Date.now().toString(),
        tool_id: toolId,
        tool_name: tool.name,
        tool_description: tool.description,
        category: tool.category,
        status: 'active',
        linked_at: new Date().toISOString(),
        linked_by: 'Current User',
        last_used: null,
        usage_count: 0,
        success_rate: 0,
        configuration: configuration
      };
      
      setProjectTools(prev => [newLink, ...prev]);
      setAvailableTools(prev => prev.filter(t => t.id !== toolId));
      setShowLinkForm(false);
    } catch (err) {
      setError(err.message || 'Failed to link tool');
    }
  };

  const handleUnlinkTool = async (linkId) => {
    if (window.confirm('Are you sure you want to unlink this tool from the project?')) {
      try {
        const link = projectTools.find(t => t.id === linkId);
        if (link) {
          // Add back to available tools
          const tool = {
            id: link.tool_id,
            name: link.tool_name,
            description: link.tool_description,
            category: link.category,
            created_at: new Date().toISOString()
          };
          setAvailableTools(prev => [tool, ...prev]);
        }
        
        setProjectTools(prev => prev.filter(t => t.id !== linkId));
      } catch (err) {
        setError(err.message || 'Failed to unlink tool');
      }
    }
  };

  const handleUpdateStatus = async (linkId, newStatus) => {
    try {
      setProjectTools(prev => prev.map(tool => 
        tool.id === linkId 
          ? { ...tool, status: newStatus }
          : tool
      ));
    } catch (err) {
      setError(err.message || 'Failed to update tool status');
    }
  };

  const getCategoryInfo = (categoryValue) => {
    return toolCategories.find(c => c.value === categoryValue) || toolCategories[5]; // Default to custom
  };

  const getStatusInfo = (statusValue) => {
    return toolStatuses.find(s => s.value === statusValue) || toolStatuses[1]; // Default to inactive
  };

  const formatDate = (dateString) => {
    if (!dateString) return 'Never';
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const formatTimeAgo = (dateString) => {
    if (!dateString) return 'Never';
    
    const now = new Date();
    const date = new Date(dateString);
    const diffMs = now - date;
    const diffMinutes = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMs / 3600000);
    const diffDays = Math.floor(diffMs / 86400000);

    if (diffMinutes < 1) return 'Just now';
    if (diffMinutes < 60) return `${diffMinutes}m ago`;
    if (diffHours < 24) return `${diffHours}h ago`;
    if (diffDays < 7) return `${diffDays}d ago`;
    return formatDate(dateString);
  };

  const filteredTools = projectTools.filter(tool => {
    const matchesSearch = !searchQuery || 
      tool.tool_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      tool.tool_description?.toLowerCase().includes(searchQuery.toLowerCase());
    
    const matchesCategory = !filterCategory || tool.category === filterCategory;
    const matchesStatus = !filterStatus || tool.status === filterStatus;
    
    return matchesSearch && matchesCategory && matchesStatus;
  });

  return (
    <div className="project-tool-management">
      <div className="tool-header">
        <div className="tool-header-info">
          <h2 className="tool-title">
            <Wrench className="title-icon" />
            Project Tools
          </h2>
          <p className="tool-description">
            Manage tools and integrations available to agents in this project
          </p>
        </div>
        <div className="tool-header-actions">
          <button
            onClick={() => setShowLinkForm(true)}
            className="btn btn-primary"
            disabled={availableTools.length === 0}
          >
            <Link className="btn-icon" />
            Link Tool
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="tool-filters">
        <div className="search-input-wrapper">
          <Search className="search-icon" />
          <input
            type="text"
            placeholder="Search tools..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="search-input"
          />
        </div>
        <div className="filter-controls">
          <select
            value={filterCategory}
            onChange={(e) => setFilterCategory(e.target.value)}
            className="filter-select"
          >
            <option value="">All Categories</option>
            {toolCategories.map(category => (
              <option key={category.value} value={category.value}>
                {category.label}
              </option>
            ))}
          </select>
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="filter-select"
          >
            <option value="">All Status</option>
            {toolStatuses.map(status => (
              <option key={status.value} value={status.value}>
                {status.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Tools List */}
      {loading ? (
        <div className="loading-section">
          <div className="loading-spinner"></div>
          <p className="loading-text">Loading project tools...</p>
        </div>
      ) : error ? (
        <div className="error-container">
          <div className="error-state-icon">⚠️</div>
          <h3 className="error-title">Failed to Load Tools</h3>
          <p className="error-message">{error}</p>
          <button onClick={loadProjectTools} className="btn btn-primary">
            Try Again
          </button>
        </div>
      ) : filteredTools.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-icon">
            <Wrench />
          </div>
          <h3 className="empty-state-title">
            {searchQuery || filterCategory || filterStatus ? 'No tools found' : 'No tools linked'}
          </h3>
          <p className="empty-state-description">
            {searchQuery || filterCategory || filterStatus 
              ? 'Try adjusting your search terms or filters'
              : 'Link your first tool to get started'
            }
          </p>
          {!searchQuery && !filterCategory && !filterStatus && availableTools.length > 0 && (
            <button
              onClick={() => setShowLinkForm(true)}
              className="btn btn-primary"
            >
              <Link className="btn-icon" />
              Link First Tool
            </button>
          )}
        </div>
      ) : (
        <div className="tools-list">
          {filteredTools.map(tool => {
            const categoryInfo = getCategoryInfo(tool.category);
            const statusInfo = getStatusInfo(tool.status);
            const CategoryIcon = categoryInfo.icon;
            const StatusIcon = statusInfo.icon;
            
            return (
              <div key={tool.id} className="tool-card">
                <div className="tool-header-section">
                  <div className="tool-info">
                    <div className="tool-icon">
                      <CategoryIcon className="category-icon" />
                    </div>
                    <div className="tool-details">
                      <h3 className="tool-name">{tool.tool_name}</h3>
                      <p className="tool-desc">{tool.tool_description}</p>
                      <div className="tool-meta">
                        <span className="tool-category">{categoryInfo.label}</span>
                        <span className="separator">•</span>
                        <span 
                          className="tool-status"
                          style={{ color: statusInfo.color }}
                        >
                          <StatusIcon className="status-icon" />
                          {statusInfo.label}
                        </span>
                      </div>
                    </div>
                  </div>
                  <div className="tool-actions">
                    <button
                      onClick={() => setSelectedTool(tool)}
                      className="btn btn-secondary btn-sm"
                      title="Configure"
                    >
                      <Settings className="btn-icon" />
                    </button>
                    <button
                      onClick={() => handleUnlinkTool(tool.id)}
                      className="btn btn-warning btn-sm"
                      title="Unlink"
                    >
                      <Unlink className="btn-icon" />
                    </button>
                  </div>
                </div>

                <div className="tool-stats">
                  <div className="stat-item">
                    <Activity className="stat-icon" />
                    <div className="stat-content">
                      <div className="stat-value">{tool.usage_count}</div>
                      <div className="stat-label">Uses</div>
                    </div>
                  </div>
                  <div className="stat-item">
                    <CheckCircle className="stat-icon" />
                    <div className="stat-content">
                      <div className="stat-value">{(tool.success_rate * 100).toFixed(0)}%</div>
                      <div className="stat-label">Success</div>
                    </div>
                  </div>
                  <div className="stat-item">
                    <Calendar className="stat-icon" />
                    <div className="stat-content">
                      <div className="stat-value">{formatTimeAgo(tool.last_used)}</div>
                      <div className="stat-label">Last Used</div>
                    </div>
                  </div>
                </div>

                <div className="tool-footer">
                  <div className="tool-timestamps">
                    <div className="timestamp">
                      <span>Linked {formatDate(tool.linked_at)}</span>
                      <span>by {tool.linked_by}</span>
                    </div>
                  </div>
                  
                  <div className="tool-status-actions">
                    <select
                      value={tool.status}
                      onChange={(e) => handleUpdateStatus(tool.id, e.target.value)}
                      className="status-select"
                    >
                      {toolStatuses.map(status => (
                        <option key={status.value} value={status.value}>
                          {status.label}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Link Tool Modal */}
      {showLinkForm && (
        <LinkToolModal
          availableTools={availableTools}
          toolCategories={toolCategories}
          onClose={() => setShowLinkForm(false)}
          onLink={handleLinkTool}
        />
      )}

      {/* Tool Configuration Modal */}
      {selectedTool && (
        <ToolConfigModal
          tool={selectedTool}
          onClose={() => setSelectedTool(null)}
          onUpdate={(config) => {
            // Update tool configuration
            setProjectTools(prev => prev.map(t => 
              t.id === selectedTool.id 
                ? { ...t, configuration: config }
                : t
            ));
            setSelectedTool(null);
          }}
        />
      )}
    </div>
  );
};

// Link Tool Modal Component
const LinkToolModal = ({ availableTools, toolCategories, onClose, onLink }) => {
  const [selectedTool, setSelectedTool] = useState('');
  const [configuration, setConfiguration] = useState({});

  const handleSubmit = (e) => {
    e.preventDefault();
    if (selectedTool) {
      onLink(selectedTool, configuration);
    }
  };

  const selectedToolData = availableTools.find(t => t.id === selectedTool);

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <div className="modal-header">
          <h3 className="modal-title">Link Tool to Project</h3>
          <button onClick={onClose} className="modal-close">×</button>
        </div>
        
        <form onSubmit={handleSubmit} className="modal-body">
          <div className="form-group">
            <label className="form-label">Select Tool</label>
            <select
              value={selectedTool}
              onChange={(e) => setSelectedTool(e.target.value)}
              className="form-select"
              required
            >
              <option value="">Choose a tool...</option>
              {availableTools.map(tool => {
                const categoryInfo = toolCategories.find(c => c.value === tool.category);
                return (
                  <option key={tool.id} value={tool.id}>
                    {tool.name} ({categoryInfo?.label || tool.category})
                  </option>
                );
              })}
            </select>
          </div>
          
          {selectedToolData && (
            <div className="tool-preview">
              <h4>Tool Information</h4>
              <p>{selectedToolData.description}</p>
              <div className="config-section">
                <h5>Basic Configuration</h5>
                <div className="form-group">
                  <label className="form-label">Tool Alias (optional)</label>
                  <input
                    type="text"
                    placeholder={selectedToolData.name}
                    onChange={(e) => setConfiguration(prev => ({ ...prev, alias: e.target.value }))}
                    className="form-input"
                  />
                </div>
              </div>
            </div>
          )}
        </form>
        
        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-secondary">
            Cancel
          </button>
          <button 
            onClick={handleSubmit} 
            className="btn btn-primary"
            disabled={!selectedTool}
          >
            <Link className="btn-icon" />
            Link Tool
          </button>
        </div>
      </div>
    </div>
  );
};

// Tool Configuration Modal Component
const ToolConfigModal = ({ tool, onClose, onUpdate }) => {
  const [config, setConfig] = useState(tool.configuration || {});

  const handleSubmit = (e) => {
    e.preventDefault();
    onUpdate(config);
  };

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <div className="modal-header">
          <h3 className="modal-title">Configure {tool.tool_name}</h3>
          <button onClick={onClose} className="modal-close">×</button>
        </div>
        
        <form onSubmit={handleSubmit} className="modal-body">
          <div className="config-preview">
            <h4>Current Configuration</h4>
            <div className="config-items">
              {Object.entries(config).map(([key, value]) => (
                <div key={key} className="config-item">
                  <label className="config-label">{key.replace(/_/g, ' ')}</label>
                  <input
                    type={key.includes('password') || key.includes('key') ? 'password' : 'text'}
                    value={value}
                    onChange={(e) => setConfig(prev => ({ ...prev, [key]: e.target.value }))}
                    className="config-input"
                  />
                </div>
              ))}
            </div>
          </div>
        </form>
        
        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-secondary">
            Cancel
          </button>
          <button onClick={handleSubmit} className="btn btn-primary">
            <Settings className="btn-icon" />
            Update Configuration
          </button>
        </div>
      </div>
    </div>
  );
};

export default ProjectToolManagement;