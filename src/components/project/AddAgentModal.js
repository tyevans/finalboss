import React, { useState, useEffect } from 'react';
import { X, Search, UserPlus, Info } from 'lucide-react';
import apiClient from '../../api';
import './AddAgentModal.css';

const AddAgentModal = ({ isOpen, onClose, projectId, onAgentAdded }) => {
  const [agents, setAgents] = useState([]);
  const [filteredAgents, setFilteredAgents] = useState([]);
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [assignmentData, setAssignmentData] = useState({
    role: 'member',
    permissions: []
  });

  useEffect(() => {
    if (isOpen) {
      loadAvailableAgents();
    }
  }, [isOpen]);

  useEffect(() => {
    // Filter agents based on search term
    const filtered = agents.filter(agent => 
      agent.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      agent.description?.toLowerCase().includes(searchTerm.toLowerCase())
    );
    setFilteredAgents(filtered);
  }, [searchTerm, agents]);

  const loadAvailableAgents = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Get all agents
      const allAgents = await apiClient.agents.getAgents();
      
      // Get agents already assigned to this project
      const projectAgents = await apiClient.projects.getProjectAgents(projectId, {
        include_agent_details: true
      });
      
      // Filter out already assigned agents
      const assignedAgentIds = new Set(projectAgents.map(pa => pa.agent_id));
      const availableAgents = allAgents.filter(agent => !assignedAgentIds.has(agent.id));
      
      setAgents(availableAgents);
      setFilteredAgents(availableAgents);
    } catch (err) {
      setError(err.message || 'Failed to load agents');
    } finally {
      setLoading(false);
    }
  };

  const handleAssignAgent = async () => {
    if (!selectedAgent) return;

    try {
      setLoading(true);
      setError(null);

      // Assign agent to project
      await apiClient.projects.assignAgentToProject(projectId, {
        agent_id: selectedAgent.id,
        role: assignmentData.role,
        permissions: assignmentData.permissions,
        is_active: true
      });

      // Add agent to project world if it's initialized
      try {
        await apiClient.projects.addAgentToProjectWorld(projectId, selectedAgent.id);
      } catch (err) {
        console.warn('Failed to add agent to world (world might not be initialized):', err);
      }

      // Notify parent component
      if (onAgentAdded) {
        onAgentAdded(selectedAgent);
      }

      // Close modal
      onClose();
      
      // Reset state
      setSelectedAgent(null);
      setSearchTerm('');
      setAssignmentData({ role: 'member', permissions: [] });
    } catch (err) {
      setError(err.message || 'Failed to assign agent');
    } finally {
      setLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content add-agent-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2 className="modal-title">
            <UserPlus className="modal-icon" />
            Add Agent to Project
          </h2>
          <button onClick={onClose} className="modal-close-btn">
            <X className="icon" />
          </button>
        </div>

        <div className="modal-body">
          {error && (
            <div className="error-message">
              <Info className="error-icon" />
              {error}
            </div>
          )}

          <div className="search-section">
            <div className="search-input-wrapper">
              <Search className="search-icon" />
              <input
                type="text"
                placeholder="Search agents by name or description..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="search-input"
              />
            </div>
          </div>

          {loading ? (
            <div className="loading-state">
              <div className="loading-spinner"></div>
              <p>Loading available agents...</p>
            </div>
          ) : filteredAgents.length === 0 ? (
            <div className="empty-state">
              <UserPlus className="empty-icon" />
              <p>{agents.length === 0 ? 'No agents available' : 'No agents match your search'}</p>
              {agents.length === 0 && (
                <p className="empty-hint">Create agents first before assigning them to projects</p>
              )}
            </div>
          ) : (
            <div className="agents-grid">
              {filteredAgents.map((agent) => (
                <div
                  key={agent.id}
                  className={`agent-card ${selectedAgent?.id === agent.id ? 'selected' : ''}`}
                  onClick={() => setSelectedAgent(agent)}
                >
                  <div className="agent-card-header">
                    <div className="agent-avatar">
                      {agent.name.charAt(0).toUpperCase()}
                    </div>
                    <div className="agent-info">
                      <h4 className="agent-name">{agent.name}</h4>
                      <span className="agent-type">{agent.type || 'Generic'}</span>
                    </div>
                  </div>
                  {agent.description && (
                    <p className="agent-description">{agent.description}</p>
                  )}
                  <div className="agent-meta">
                    <span className="agent-status">
                      Status: <strong>{agent.status || 'ready'}</strong>
                    </span>
                    {agent.capabilities && agent.capabilities.length > 0 && (
                      <div className="agent-capabilities">
                        {agent.capabilities.slice(0, 3).map((cap, idx) => (
                          <span key={idx} className="capability-tag">{cap}</span>
                        ))}
                        {agent.capabilities.length > 3 && (
                          <span className="capability-more">+{agent.capabilities.length - 3}</span>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}

          {selectedAgent && (
            <div className="assignment-options">
              <h3>Assignment Options</h3>
              <div className="form-group">
                <label htmlFor="role">Role in Project</label>
                <select
                  id="role"
                  value={assignmentData.role}
                  onChange={(e) => setAssignmentData({ ...assignmentData, role: e.target.value })}
                  className="form-select"
                >
                  <option value="member">Member</option>
                  <option value="lead">Lead</option>
                  <option value="specialist">Specialist</option>
                  <option value="assistant">Assistant</option>
                </select>
              </div>
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-secondary">
            Cancel
          </button>
          <button
            onClick={handleAssignAgent}
            disabled={!selectedAgent || loading}
            className="btn btn-primary"
          >
            {loading ? 'Adding...' : 'Add Agent'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default AddAgentModal;