import React, { useState, useEffect } from 'react';
import apiClient from '../../api';
import './AgentToolsModal.css';

const AgentToolsModal = ({ agent, currentOrganization, onClose, onUpdate }) => {
  const [availableTools, setAvailableTools] = useState([]);
  const [assignedTools, setAssignedTools] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedTool, setSelectedTool] = useState('');
  const [assigning, setAssigning] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterCategory, setFilterCategory] = useState('');
  const [filterType, setFilterType] = useState('');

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

  useEffect(() => {
    if (agent && currentOrganization) {
      loadData();
    }
  }, [agent, currentOrganization]);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    
    try {
      await Promise.all([
        loadAvailableTools(),
        loadAssignedTools()
      ]);
    } catch (err) {
      console.error('Failed to load agent tools data:', err);
      setError(err.message || 'Failed to load tools data');
    } finally {
      setLoading(false);
    }
  };

  const loadAvailableTools = async () => {
    try {
      const filters = {
        organization_id: currentOrganization.id,
        include_global: true, // Include both organization tools and global tools
        is_enabled: true,
        status: 'active',
        limit: 1000
      };

      if (searchTerm) filters.search = searchTerm;
      if (filterCategory) filters.category = filterCategory;
      if (filterType) filters.tool_type = filterType;

      const tools = await apiClient.getTools(filters);
      setAvailableTools(Array.isArray(tools) ? tools : []);
    } catch (err) {
      console.error('Failed to load available tools:', err);
      setAvailableTools([]);
      throw err;
    }
  };

  const loadAssignedTools = async () => {
    try {
      const assignments = await apiClient.getAgentTools(agent.id);
      setAssignedTools(Array.isArray(assignments) ? assignments : []);
    } catch (err) {
      console.error('Failed to load assigned tools:', err);
      setAssignedTools([]);
      throw err;
    }
  };

  const handleAssignTool = async (toolId) => {
    if (!toolId) return;

    setAssigning(true);
    setError(null);

    try {
      const assignmentData = {
        tool_id: toolId,
        is_enabled: true,
        priority: 1
      };

      await apiClient.linkToolToAgent(agent.id, assignmentData);
      await loadAssignedTools();
      setSelectedTool('');
      
      if (onUpdate) {
        onUpdate();
      }
    } catch (err) {
      console.error('Failed to assign tool:', err);
      setError(err.message || 'Failed to assign tool');
    } finally {
      setAssigning(false);
    }
  };

  const handleToggleAssignment = async (assignmentId, isEnabled) => {
    setError(null);

    try {
      await apiClient.updateAgentTool(agent.id, assignmentId, { is_enabled: isEnabled });
      await loadAssignedTools();
      
      if (onUpdate) {
        onUpdate();
      }
    } catch (err) {
      console.error('Failed to toggle tool assignment:', err);
      setError(err.message || 'Failed to update tool assignment');
    }
  };

  const handleRemoveAssignment = async (assignmentId) => {
    if (!window.confirm('Are you sure you want to remove this tool assignment?')) {
      return;
    }

    setError(null);

    try {
      await apiClient.unlinkToolFromAgent(agent.id, assignmentId);
      await loadAssignedTools();
      
      if (onUpdate) {
        onUpdate();
      }
    } catch (err) {
      console.error('Failed to remove tool assignment:', err);
      setError(err.message || 'Failed to remove tool assignment');
    }
  };

  const handleUpdatePriority = async (assignmentId, priority) => {
    setError(null);

    try {
      await apiClient.updateAgentTool(agent.id, assignmentId, { priority: parseInt(priority) });
      await loadAssignedTools();
      
      if (onUpdate) {
        onUpdate();
      }
    } catch (err) {
      console.error('Failed to update tool priority:', err);
      setError(err.message || 'Failed to update tool priority');
    }
  };

  const getToolById = (toolId) => {
    return availableTools.find(tool => tool.id === toolId);
  };

  const getToolInfo = (assignment) => {
    // First try to get tool info from the assignment itself (if included by backend)
    if (assignment.tool) {
      return assignment.tool;
    }
    // Fallback to looking up in available tools
    return getToolById(assignment.tool_id);
  };

  const isToolAssigned = (toolId) => {
    return assignedTools.some(assignment => assignment.tool_id === toolId);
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

  // Filter available tools to exclude already assigned ones
  const unassignedTools = availableTools.filter(tool => !isToolAssigned(tool.id));

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content agent-tools-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="modal-header-info">
            <h3 className="modal-title">Tool Management</h3>
            <p className="modal-subtitle">for {agent.name}</p>
          </div>
          <button className="modal-close-btn" onClick={onClose}>
            ✕
          </button>
        </div>

        {error && (
          <div className="error-message">
            {error}
          </div>
        )}

        <div className="modal-body">
          {loading ? (
            <div className="loading-state">
              <div className="loading-spinner"></div>
              <p>Loading tools...</p>
            </div>
          ) : (
            <div className="agent-tools-content">
              {/* Assign New Tool Section */}
              <div className="tools-section">
                <h4>Assign New Tool</h4>
                
                {/* Search and Filters */}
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
                    
                    <button
                      className="btn btn-secondary"
                      onClick={loadAvailableTools}
                      disabled={loading}
                    >
                      🔄
                    </button>
                  </div>
                </div>

                {/* Tool Assignment */}
                <div className="tool-assignment">
                  <select
                    value={selectedTool}
                    onChange={(e) => setSelectedTool(e.target.value)}
                    className="form-select"
                    disabled={assigning || unassignedTools.length === 0}
                  >
                    <option value="">
                      {unassignedTools.length === 0 ? 'No available tools' : 'Select a tool to assign...'}
                    </option>
                    {unassignedTools.map(tool => (
                      <option key={tool.id} value={tool.id}>
                        {tool.name} ({formatCategory(tool.category)})
                      </option>
                    ))}
                  </select>
                  
                  <button
                    className="btn btn-primary"
                    onClick={() => handleAssignTool(selectedTool)}
                    disabled={!selectedTool || assigning}
                  >
                    {assigning ? 'Assigning...' : 'Assign Tool'}
                  </button>
                </div>
              </div>

              {/* Currently Assigned Tools */}
              <div className="tools-section">
                <h4>Assigned Tools ({Array.isArray(assignedTools) ? assignedTools.length : 0})</h4>
                
                {!Array.isArray(assignedTools) || assignedTools.length === 0 ? (
                  <div className="empty-state">
                    <p>No tools assigned to this agent yet.</p>
                  </div>
                ) : (
                  <div className="assigned-tools-list">
                    {Array.isArray(assignedTools) && assignedTools.map(assignment => {
                      const tool = getToolInfo(assignment);
                      
                      return (
                        <div key={assignment.id} className="assigned-tool-item">
                          <div className="tool-info">
                            <div className="tool-main-info">
                              <h5 className="tool-name">{tool?.name || 'Unknown Tool'}</h5>
                              <div className="tool-meta">
                                <span className={`tool-category ${tool?.category}`}>
                                  {tool ? formatCategory(tool.category) : 'Unknown'}
                                </span>
                                <span className={`tool-type ${tool?.tool_type}`}>
                                  {tool ? formatType(tool.tool_type) : 'Unknown'}
                                </span>
                                <span className={`tool-status ${assignment.is_enabled ? 'enabled' : 'disabled'}`}>
                                  {assignment.is_enabled ? 'Enabled' : 'Disabled'}
                                </span>
                              </div>
                            </div>
                            
                            {tool?.description && (
                              <p className="tool-description">{tool.description}</p>
                            )}
                            
                            <div className="tool-stats">
                              <div className="tool-stat">
                                <span className="stat-label">Priority:</span>
                                <span className="stat-value">{assignment.priority}</span>
                              </div>
                              <div className="tool-stat">
                                <span className="stat-label">Uses:</span>
                                <span className="stat-value">{assignment.total_uses}</span>
                              </div>
                              <div className="tool-stat">
                                <span className="stat-label">Success Rate:</span>
                                <span className="stat-value">
                                  {assignment.total_uses > 0 
                                    ? `${(assignment.success_rate * 100).toFixed(1)}%`
                                    : 'N/A'
                                  }
                                </span>
                              </div>
                              <div className="tool-stat">
                                <span className="stat-label">Assigned:</span>
                                <span className="stat-value">{formatDate(assignment.assigned_at)}</span>
                              </div>
                            </div>
                          </div>
                          
                          <div className="tool-actions">
                            <div className="tool-controls">
                              <label className="form-label">Priority:</label>
                              <select
                                value={assignment.priority}
                                onChange={(e) => handleUpdatePriority(assignment.id, e.target.value)}
                                className="form-select priority-select"
                              >
                                {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(priority => (
                                  <option key={priority} value={priority}>{priority}</option>
                                ))}
                              </select>
                            </div>
                            
                            <div className="tool-buttons">
                              <button
                                className={`btn btn-sm ${assignment.is_enabled ? 'btn-warning' : 'btn-success'}`}
                                onClick={() => handleToggleAssignment(assignment.id, !assignment.is_enabled)}
                                title={assignment.is_enabled ? 'Disable tool' : 'Enable tool'}
                              >
                                {assignment.is_enabled ? '⏸️' : '▶️'}
                              </button>
                              
                              <button
                                className="btn btn-danger btn-sm"
                                onClick={() => handleRemoveAssignment(assignment.id)}
                                title="Remove tool assignment"
                              >
                                🗑️
                              </button>
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button className="btn btn-secondary" onClick={onClose}>
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

export default AgentToolsModal;
