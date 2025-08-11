import React, { useState, useEffect } from 'react';
import apiClient from '../../api';

const ToolDiscoveryModal = ({ server, onClose }) => {
  const [tools, setTools] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedTool, setSelectedTool] = useState(null);

  useEffect(() => {
    loadTools();
  }, [server.id]);

  const loadTools = async () => {
    try {
      setLoading(true);
      setError(null);
      const toolsData = await apiClient.mcp.listMCPServerTools(server.id);
      setTools(toolsData);
    } catch (err) {
      setError('Failed to load tools from server');
      console.error('Error loading MCP tools:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleRefreshTools = async () => {
    try {
      setLoading(true);
      await apiClient.mcp.discoverMCPTools(server.id);
      await loadTools();
    } catch (err) {
      setError('Failed to refresh tools');
      console.error('Error refreshing tools:', err);
    }
  };

  const filteredTools = tools.filter(tool =>
    tool.mcp_tool_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    (tool.mcp_description || '').toLowerCase().includes(searchTerm.toLowerCase())
  );

  const formatDate = (dateString) => {
    return dateString 
      ? new Date(dateString).toLocaleDateString()
      : 'Unknown';
  };

  const renderToolSchema = (schema) => {
    if (!schema || typeof schema !== 'object') return 'No schema available';

    return (
      <pre className="tool-schema">
        {JSON.stringify(schema, null, 2)}
      </pre>
    );
  };

  if (loading && tools.length === 0) {
    return (
      <div className="modal-overlay" onClick={onClose}>
        <div className="modal-content" onClick={(e) => e.stopPropagation()}>
          <div className="modal-header">
            <h2>Tools from {server.name}</h2>
            <button className="modal-close" onClick={onClose}>&times;</button>
          </div>
          <div className="modal-body">
            <div className="loading-state">
              <div className="loading-spinner"></div>
              <p>Loading tools...</p>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content large" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>Tools from {server.name}</h2>
            <p className="modal-subtitle">{tools.length} tools discovered</p>
          </div>
          <button className="modal-close" onClick={onClose}>&times;</button>
        </div>

        <div className="modal-body">
          <div className="tools-discovery-content">
            <div className="discovery-header">
              <div className="search-and-controls">
                <input
                  type="text"
                  placeholder="Search tools..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="search-input"
                />
                <button
                  className={`btn btn-outline ${loading ? 'loading' : ''}`}
                  onClick={handleRefreshTools}
                  disabled={loading}
                  title="Refresh tool discovery"
                >
                  {loading ? '🔄' : '🔄'} Refresh
                </button>
              </div>

              {error && (
                <div className="error-message">
                  {error}
                </div>
              )}
            </div>

            <div className="tools-grid">
              {filteredTools.length === 0 ? (
                <div className="empty-state">
                  <p>
                    {searchTerm 
                      ? `No tools match "${searchTerm}"` 
                      : 'No tools discovered from this server'
                    }
                  </p>
                </div>
              ) : (
                filteredTools.map(tool => (
                  <div key={tool.id} className="tool-discovery-card">
                    <div className="tool-header">
                      <h3 className="tool-name">{tool.mcp_tool_name}</h3>
                      <div className="tool-badges">
                        <span className={`availability-badge ${tool.is_available ? 'available' : 'unavailable'}`}>
                          {tool.is_available ? '✅ Available' : '❌ Unavailable'}
                        </span>
                        {tool.mcp_tool_version && (
                          <span className="version-badge">v{tool.mcp_tool_version}</span>
                        )}
                      </div>
                    </div>

                    {tool.mcp_description && (
                      <p className="tool-description">{tool.mcp_description}</p>
                    )}

                    <div className="tool-metadata">
                      <div className="metadata-item">
                        <span className="label">Discovered:</span>
                        <span className="value">{formatDate(tool.discovered_at)}</span>
                      </div>
                      <div className="metadata-item">
                        <span className="label">Last Verified:</span>
                        <span className="value">{formatDate(tool.last_verified_at)}</span>
                      </div>
                      <div className="metadata-item">
                        <span className="label">Executions:</span>
                        <span className="value">{tool.mcp_execution_count}</span>
                      </div>
                      <div className="metadata-item">
                        <span className="label">Success Rate:</span>
                        <span className="value">{tool.mcp_success_rate.toFixed(1)}%</span>
                      </div>
                    </div>

                    <div className="tool-actions">
                      <button
                        className="btn btn-outline btn-sm"
                        onClick={() => setSelectedTool(selectedTool === tool.id ? null : tool.id)}
                      >
                        {selectedTool === tool.id ? 'Hide Schema' : 'View Schema'}
                      </button>
                    </div>

                    {selectedTool === tool.id && (
                      <div className="tool-schema-section">
                        <h4>Input Schema</h4>
                        {renderToolSchema(tool.mcp_input_schema)}
                        
                        {tool.mcp_metadata && (
                          <>
                            <h4>Additional Metadata</h4>
                            <pre className="tool-metadata-display">
                              {JSON.stringify(tool.mcp_metadata, null, 2)}
                            </pre>
                          </>
                        )}
                      </div>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        <div className="modal-footer">
          <button 
            type="button" 
            className="btn btn-secondary"
            onClick={onClose}
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

export default ToolDiscoveryModal;