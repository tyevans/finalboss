import React, { useState, useEffect, useMemo } from 'react';
import apiClient from '../../api';
import './AgentToolManager.css';

const AgentToolManager = ({ agent, currentOrganization, onUpdate }) => {
  const [availableTools, setAvailableTools] = useState([]);
  const [assignedTools, setAssignedTools] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [selectedSource, setSelectedSource] = useState('all');
  const [selectedStatus, setSelectedStatus] = useState('all');
  const [mcpServers, setMCPServers] = useState([]);
  const [selectedItems, setSelectedItems] = useState(new Set());
  const [actionInProgress, setActionInProgress] = useState(false);

  const toolCategories = [
    { value: 'all', label: 'All Categories' },
    { value: 'communication', label: 'Communication' },
    { value: 'data', label: 'Data & Analytics' },
    { value: 'integration', label: 'Integration' },
    { value: 'automation', label: 'Automation' },
    { value: 'development', label: 'Development' },
    { value: 'system', label: 'System' },
  ];

  useEffect(() => {
    if (agent && currentOrganization) {
      console.log('Loading tools for agent:', agent.id, 'org:', currentOrganization.id);
      loadData();
    }
  }, [agent, currentOrganization]);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    
    try {
      await Promise.all([
        loadAvailableTools(),
        loadAssignedTools(),
        loadMCPServers()
      ]);
    } catch (err) {
      console.error('Failed to load tools data:', err);
      setError(err.message || 'Failed to load tools data');
    } finally {
      setLoading(false);
    }
  };

  const loadMCPServers = async () => {
    try {
      const servers = await apiClient.mcp.getMCPServersForOrganization(currentOrganization.id);
      setMCPServers(servers || []);
    } catch (err) {
      console.warn('Failed to load MCP servers:', err);
      setMCPServers([]);
    }
  };

  const loadAvailableTools = async () => {
    try {
      const filters = {
        organization_id: currentOrganization.id,
        include_global: true,
        is_enabled: true,
        status: 'active',
        limit: 1000
      };

      const [regularTools, mcpTools] = await Promise.all([
        apiClient.tools.getTools(filters),
        loadMCPTools()
      ]);

      let allTools = [
        ...(Array.isArray(regularTools) ? regularTools : []),
        ...(Array.isArray(mcpTools) ? mcpTools : [])
      ];

      setAvailableTools(allTools);
    } catch (err) {
      console.error('Failed to load available tools:', err);
      setAvailableTools([]);
      throw err;
    }
  };

  const loadMCPTools = async () => {
    try {
      const mcpTools = await apiClient.mcp.getAvailableMCPTools(currentOrganization.id);
      
      return mcpTools.map(mcpTool => ({
        id: mcpTool.tool_id,
        name: mcpTool.tool?.name || mcpTool.mcp_tool_name,
        description: mcpTool.mcp_description || mcpTool.tool?.description || '',
        category: mcpTool.tool?.category || 'integration',
        tool_type: 'mcp',
        is_active: mcpTool.is_available,
        source: 'mcp',
        mcp_info: {
          server_name: mcpTool.server_name,
          mcp_tool_name: mcpTool.mcp_tool_name,
          mcp_server_id: mcpTool.mcp_server_id,
        }
      }));
    } catch (err) {
      console.warn('Failed to load MCP tools:', err);
      return [];
    }
  };

  const loadAssignedTools = async () => {
    try {
      const assignments = await apiClient.tools.getAgentTools(agent.id);
      setAssignedTools(Array.isArray(assignments) ? assignments : []);
    } catch (err) {
      console.error('Failed to load assigned tools:', err);
      setAssignedTools([]);
      throw err;
    }
  };

  const handleAssignTools = async () => {
    if (selectedItems.size === 0) return;
    
    setActionInProgress(true);
    setError(null);

    try {
      const toolIds = Array.from(selectedItems);
      const promises = toolIds.map(toolId => {
        const assignmentData = {
          tool_id: toolId,
          is_enabled: true,
          priority: 1
        };
        return apiClient.tools.linkToolToAgent(agent.id, assignmentData);
      });

      await Promise.all(promises);
      await loadAssignedTools();
      setSelectedItems(new Set());
      
      if (onUpdate) {
        onUpdate();
      }
    } catch (err) {
      console.error('Failed to assign tools:', err);
      setError(err.message || 'Failed to assign tools');
    } finally {
      setActionInProgress(false);
    }
  };

  const handleUnassignTools = async () => {
    if (selectedItems.size === 0) return;
    
    setActionInProgress(true);
    setError(null);

    try {
      const assignmentIds = Array.from(selectedItems);
      const promises = assignmentIds.map(assignmentId => 
        apiClient.tools.unlinkToolFromAgent(agent.id, assignmentId)
      );

      await Promise.all(promises);
      await loadAssignedTools();
      setSelectedItems(new Set());
      
      if (onUpdate) {
        onUpdate();
      }
    } catch (err) {
      console.error('Failed to unassign tools:', err);
      setError(err.message || 'Failed to unassign tools');
    } finally {
      setActionInProgress(false);
    }
  };

  const toggleItemSelection = (id) => {
    const newSelection = new Set(selectedItems);
    if (newSelection.has(id)) {
      newSelection.delete(id);
    } else {
      newSelection.add(id);
    }
    setSelectedItems(newSelection);
  };

  const selectAll = () => {
    const allVisibleIds = filteredTools.map(tool => 
      isToolAssigned(tool.id) ? assignedTools.find(a => a.tool_id === tool.id)?.id : tool.id
    );
    setSelectedItems(new Set(allVisibleIds));
  };

  const clearSelection = () => {
    setSelectedItems(new Set());
  };

  // Check if a tool is assigned
  const isToolAssigned = (toolId) => {
    return assignedTools.some(assignment => assignment.tool_id === toolId);
  };

  // Get assignment info for a tool
  const getToolAssignment = (toolId) => {
    return assignedTools.find(assignment => assignment.tool_id === toolId);
  };

  // Combine available and assigned tools for unified display
  const allTools = useMemo(() => {
    const toolsMap = new Map();
    
    // Add all available tools
    availableTools.forEach(tool => {
      toolsMap.set(tool.id, { ...tool, isAssigned: false });
    });
    
    // Mark assigned tools
    assignedTools.forEach(assignment => {
      if (toolsMap.has(assignment.tool_id)) {
        toolsMap.set(assignment.tool_id, {
          ...toolsMap.get(assignment.tool_id),
          isAssigned: true,
          assignmentId: assignment.id,
          assignmentData: assignment
        });
      } else if (assignment.tool) {
        // Tool not in available list but is assigned
        toolsMap.set(assignment.tool_id, {
          ...assignment.tool,
          isAssigned: true,
          assignmentId: assignment.id,
          assignmentData: assignment
        });
      }
    });
    
    return Array.from(toolsMap.values());
  }, [availableTools, assignedTools]);

  // Filter tools based on search and filters
  const filteredTools = useMemo(() => {
    return allTools.filter(tool => {
      // Search filter
      if (searchTerm) {
        const search = searchTerm.toLowerCase();
        if (!tool.name?.toLowerCase().includes(search) && 
            !tool.description?.toLowerCase().includes(search)) {
          return false;
        }
      }
      
      // Category filter
      if (selectedCategory !== 'all' && tool.category !== selectedCategory) {
        return false;
      }
      
      // Source filter
      if (selectedSource !== 'all') {
        if (selectedSource === 'builtin' && tool.tool_type === 'mcp') return false;
        if (selectedSource === 'mcp' && tool.tool_type !== 'mcp') return false;
        if (selectedSource.startsWith('mcp-') && tool.mcp_info?.mcp_server_id !== selectedSource.slice(4)) {
          return false;
        }
      }
      
      // Status filter
      if (selectedStatus !== 'all') {
        if (selectedStatus === 'assigned' && !tool.isAssigned) return false;
        if (selectedStatus === 'available' && tool.isAssigned) return false;
      }
      
      return true;
    });
  }, [allTools, searchTerm, selectedCategory, selectedSource, selectedStatus]);

  // Calculate stats
  const stats = useMemo(() => {
    const assigned = filteredTools.filter(t => t.isAssigned).length;
    const selected = selectedItems.size;
    return {
      total: filteredTools.length,
      assigned,
      available: filteredTools.length - assigned,
      selected
    };
  }, [filteredTools, selectedItems]);

  if (loading) {
    return (
      <div className="tool-manager-loading">
        <div className="loading-spinner"></div>
        <p>Loading tools...</p>
      </div>
    );
  }

  return (
    <div className="agent-tool-manager">
      {error && (
        <div className="error-banner">
          <span>{error}</span>
          <button onClick={() => setError(null)}>✕</button>
        </div>
      )}

      <div className="tool-manager-header">
        <h2>Tool Configuration</h2>
        <p className="header-subtitle">
          Manage tools for {agent.name}
        </p>
      </div>

      <div className="tool-manager-body">
        <div className="tool-manager-controls">
          <div className="search-container">
            <span className="search-icon">🔍</span>
            <input
              type="text"
              placeholder="Search tools by name or description..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="search-input"
            />
          </div>
          
          <div className="filter-group">
            <select
              value={selectedCategory}
              onChange={(e) => setSelectedCategory(e.target.value)}
              className="filter-select"
            >
              {toolCategories.map(cat => (
                <option key={cat.value} value={cat.value}>{cat.label}</option>
              ))}
            </select>

            <select
              value={selectedSource}
              onChange={(e) => setSelectedSource(e.target.value)}
              className="filter-select"
            >
              <option value="all">All Sources</option>
              <option value="builtin">Built-in</option>
              <option value="mcp">MCP Tools</option>
              {mcpServers.map(server => (
                <option key={server.id} value={`mcp-${server.id}`}>
                  {server.name}
                </option>
              ))}
            </select>

            <select
              value={selectedStatus}
              onChange={(e) => setSelectedStatus(e.target.value)}
              className="filter-select"
            >
              <option value="all">All Status</option>
              <option value="assigned">Assigned</option>
              <option value="available">Available</option>
            </select>
          </div>
        </div>

        <div className="tool-stats-bar">
          <div className="stats-info">
            <div className="stat-item">
              <span>Total:</span>
              <span className="stat-value">{stats.total}</span>
            </div>
            <div className="stat-item">
              <span>Assigned:</span>
              <span className="stat-value">{stats.assigned}</span>
            </div>
            <div className="stat-item">
              <span>Available:</span>
              <span className="stat-value">{stats.available}</span>
            </div>
            {stats.selected > 0 && (
              <div className="stat-item">
                <span>Selected:</span>
                <span className="stat-value">{stats.selected}</span>
              </div>
            )}
          </div>
          
          <div className="bulk-actions">
            <button 
              className="btn-select-all"
              onClick={selectAll}
            >
              Select All
            </button>
            {selectedItems.size > 0 && (
              <button 
                className="btn-clear"
                onClick={clearSelection}
              >
                Clear Selection
              </button>
            )}
          </div>
        </div>

        <div className="tools-container">
          {filteredTools.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon">🔧</div>
              <h3 className="empty-state-title">No Tools Found</h3>
              <p className="empty-state-message">
                {searchTerm || selectedCategory !== 'all' || selectedSource !== 'all' || selectedStatus !== 'all'
                  ? 'No tools match your current filters. Try adjusting your search criteria.'
                  : 'No tools are available for this organization.'}
              </p>
            </div>
          ) : (
            <div className="tools-grid">
              {filteredTools.map(tool => {
                const isSelected = tool.isAssigned 
                  ? selectedItems.has(tool.assignmentId)
                  : selectedItems.has(tool.id);
                
                return (
                  <div 
                    key={tool.id}
                    className={`tool-card ${isSelected ? 'selected' : ''} ${tool.isAssigned ? 'assigned' : ''}`}
                  >
                    {tool.isAssigned && (
                      <span className="assigned-badge">Assigned</span>
                    )}
                    
                    <div className="tool-card-header">
                      <input
                        type="checkbox"
                        checked={isSelected}
                        onChange={() => toggleItemSelection(
                          tool.isAssigned ? tool.assignmentId : tool.id
                        )}
                        className="tool-checkbox"
                        onClick={(e) => e.stopPropagation()}
                      />
                      <div className="tool-info">
                        <span className="tool-name">{tool.name}</span>
                        {tool.mcp_info && (
                          <span className="tool-source">
                            {tool.mcp_info.server_name}
                          </span>
                        )}
                      </div>
                    </div>
                    
                    {tool.description && (
                      <p className="tool-description">{tool.description}</p>
                    )}
                    
                    <div className="tool-footer">
                      <span className="tool-category">{tool.category}</span>
                      <div className="tool-status">
                        <span className={`status-indicator ${tool.is_active ? '' : 'inactive'}`}></span>
                        <span className="status-text">
                          {tool.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      <div className="tool-manager-actions">
        <div className="action-info">
          {stats.selected > 0 ? (
            <>
              <strong>{stats.selected}</strong> tool{stats.selected !== 1 ? 's' : ''} selected
            </>
          ) : (
            'Select tools to manage assignments'
          )}
        </div>
        
        <div className="action-buttons">
          {stats.selected > 0 && (
            <>
              {filteredTools.some(t => t.isAssigned && selectedItems.has(t.assignmentId)) ? (
                <button 
                  className="btn btn-danger"
                  onClick={() => {
                    if (window.confirm(`Remove ${stats.selected} tool assignment${stats.selected !== 1 ? 's' : ''}?`)) {
                      handleUnassignTools();
                    }
                  }}
                  disabled={actionInProgress}
                >
                  {actionInProgress ? 'Removing...' : 'Remove Selected'}
                </button>
              ) : (
                <button 
                  className="btn btn-primary"
                  onClick={handleAssignTools}
                  disabled={actionInProgress}
                >
                  {actionInProgress ? 'Assigning...' : 'Assign Selected'}
                </button>
              )}
            </>
          )}
          <button 
            className="btn btn-secondary"
            onClick={loadData}
            disabled={loading || actionInProgress}
          >
            Refresh
          </button>
        </div>
      </div>
    </div>
  );
};

export default AgentToolManager;