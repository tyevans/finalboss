import React, { useState, useEffect } from 'react';
import { 
  Users, Plus, Crown, Shield, User, Eye, Settings, 
  Trash2, Edit3, Search, Filter, UserPlus, UserMinus,
  Calendar, Activity, Star, AlertCircle
} from 'lucide-react';
import './ProjectAgentRoleManagement.css';

const ProjectAgentRoleManagement = ({ project, currentOrganization }) => {
  const [projectAgents, setProjectAgents] = useState([]);
  const [availableAgents, setAvailableAgents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showAssignForm, setShowAssignForm] = useState(false);
  const [selectedAgent, setSelectedAgent] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterRole, setFilterRole] = useState('');
  const [filterStatus, setFilterStatus] = useState('');

  // Agent roles and permissions
  const agentRoles = [
    { 
      value: 'owner', 
      label: 'Owner', 
      icon: Crown, 
      color: 'var(--color-accent-orange)',
      description: 'Full project control and management'
    },
    { 
      value: 'admin', 
      label: 'Admin', 
      icon: Shield, 
      color: 'var(--color-error)',
      description: 'Manage agents, resources, and settings'
    },
    { 
      value: 'member', 
      label: 'Member', 
      icon: User, 
      color: 'var(--color-primary-500)',
      description: 'Access resources and execute tasks'
    },
    { 
      value: 'viewer', 
      label: 'Viewer', 
      icon: Eye, 
      color: 'var(--color-neutral)',
      description: 'Read-only access to project resources'
    }
  ];

  const statusOptions = [
    { value: 'active', label: 'Active', color: 'var(--color-success)' },
    { value: 'inactive', label: 'Inactive', color: 'var(--color-neutral)' },
    { value: 'suspended', label: 'Suspended', color: 'var(--color-warning)' }
  ];

  useEffect(() => {
    if (project?.id) {
      loadProjectAgents();
      loadAvailableAgents();
    }
  }, [project]);

  const loadProjectAgents = async () => {
    try {
      setLoading(true);
      setError(null);
      
      // Mock data for now - replace with actual API call
      const mockProjectAgents = [
        {
          id: '1',
          agent_id: 'agent-1',
          agent_name: 'Customer Support Bot',
          agent_type: 'conversational',
          role: 'member',
          status: 'active',
          assigned_at: new Date().toISOString(),
          assigned_by: 'John Doe',
          last_activity: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
          queries_count: 150,
          success_rate: 0.92
        },
        {
          id: '2',
          agent_id: 'agent-2',
          agent_name: 'Data Analyst',
          agent_type: 'analytical',
          role: 'admin',
          status: 'active',
          assigned_at: new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString(),
          assigned_by: 'Jane Smith',
          last_activity: new Date(Date.now() - 30 * 60 * 1000).toISOString(),
          queries_count: 75,
          success_rate: 0.98
        }
      ];
      
      setProjectAgents(mockProjectAgents);
    } catch (err) {
      setError(err.message || 'Failed to load project agents');
    } finally {
      setLoading(false);
    }
  };

  const loadAvailableAgents = async () => {
    try {
      // Mock data for available agents
      const mockAvailableAgents = [
        {
          id: 'agent-3',
          name: 'Technical Writer',
          agent_type: 'creative',
          status: 'active',
          created_at: new Date().toISOString()
        },
        {
          id: 'agent-4',
          name: 'Code Reviewer',
          agent_type: 'technical',
          status: 'active',
          created_at: new Date().toISOString()
        }
      ];
      
      setAvailableAgents(mockAvailableAgents);
    } catch (err) {
      console.error('Failed to load available agents:', err);
    }
  };

  const handleAssignAgent = async (agentId, role) => {
    try {
      const agent = availableAgents.find(a => a.id === agentId);
      if (!agent) return;

      const newAssignment = {
        id: Date.now().toString(),
        agent_id: agentId,
        agent_name: agent.name,
        agent_type: agent.agent_type,
        role: role,
        status: 'active',
        assigned_at: new Date().toISOString(),
        assigned_by: 'Current User',
        last_activity: null,
        queries_count: 0,
        success_rate: 0
      };
      
      setProjectAgents(prev => [newAssignment, ...prev]);
      setAvailableAgents(prev => prev.filter(a => a.id !== agentId));
      setShowAssignForm(false);
    } catch (err) {
      setError(err.message || 'Failed to assign agent');
    }
  };

  const handleUpdateRole = async (assignmentId, newRole) => {
    try {
      setProjectAgents(prev => prev.map(assignment => 
        assignment.id === assignmentId 
          ? { ...assignment, role: newRole }
          : assignment
      ));
    } catch (err) {
      setError(err.message || 'Failed to update role');
    }
  };

  const handleUpdateStatus = async (assignmentId, newStatus) => {
    try {
      setProjectAgents(prev => prev.map(assignment => 
        assignment.id === assignmentId 
          ? { ...assignment, status: newStatus }
          : assignment
      ));
    } catch (err) {
      setError(err.message || 'Failed to update status');
    }
  };

  const handleRemoveAgent = async (assignmentId) => {
    if (window.confirm('Are you sure you want to remove this agent from the project?')) {
      try {
        const assignment = projectAgents.find(a => a.id === assignmentId);
        if (assignment) {
          // Add back to available agents
          const agent = {
            id: assignment.agent_id,
            name: assignment.agent_name,
            agent_type: assignment.agent_type,
            status: 'active',
            created_at: new Date().toISOString()
          };
          setAvailableAgents(prev => [agent, ...prev]);
        }
        
        setProjectAgents(prev => prev.filter(a => a.id !== assignmentId));
      } catch (err) {
        setError(err.message || 'Failed to remove agent');
      }
    }
  };

  const getRoleInfo = (roleValue) => {
    return agentRoles.find(r => r.value === roleValue) || agentRoles[2]; // Default to member
  };

  const getStatusInfo = (statusValue) => {
    return statusOptions.find(s => s.value === statusValue) || statusOptions[1]; // Default to inactive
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

  const filteredAgents = projectAgents.filter(agent => {
    const matchesSearch = !searchQuery || 
      agent.agent_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      agent.agent_type.toLowerCase().includes(searchQuery.toLowerCase());
    
    const matchesRole = !filterRole || agent.role === filterRole;
    const matchesStatus = !filterStatus || agent.status === filterStatus;
    
    return matchesSearch && matchesRole && matchesStatus;
  });

  return (
    <div className="project-agent-role-management">
      <div className="agent-role-header">
        <div className="agent-role-header-info">
          <h2 className="agent-role-title">
            <Users className="title-icon" />
            Agent Roles
          </h2>
          <p className="agent-role-description">
            Manage agent assignments and permissions for this project
          </p>
        </div>
        <div className="agent-role-header-actions">
          <button
            onClick={() => setShowAssignForm(true)}
            className="btn btn-primary"
            disabled={availableAgents.length === 0}
          >
            <UserPlus className="btn-icon" />
            Assign Agent
          </button>
        </div>
      </div>

      {/* Filters */}
      <div className="agent-role-filters">
        <div className="search-input-wrapper">
          <Search className="search-icon" />
          <input
            type="text"
            placeholder="Search agents..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="search-input"
          />
        </div>
        <div className="filter-controls">
          <select
            value={filterRole}
            onChange={(e) => setFilterRole(e.target.value)}
            className="filter-select"
          >
            <option value="">All Roles</option>
            {agentRoles.map(role => (
              <option key={role.value} value={role.value}>
                {role.label}
              </option>
            ))}
          </select>
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="filter-select"
          >
            <option value="">All Status</option>
            {statusOptions.map(status => (
              <option key={status.value} value={status.value}>
                {status.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Agent List */}
      {loading ? (
        <div className="loading-section">
          <div className="loading-spinner"></div>
          <p className="loading-text">Loading agent assignments...</p>
        </div>
      ) : error ? (
        <div className="error-container">
          <div className="error-state-icon">⚠️</div>
          <h3 className="error-title">Failed to Load Agents</h3>
          <p className="error-message">{error}</p>
          <button onClick={loadProjectAgents} className="btn btn-primary">
            Try Again
          </button>
        </div>
      ) : filteredAgents.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-icon">
            <Users />
          </div>
          <h3 className="empty-state-title">
            {searchQuery || filterRole || filterStatus ? 'No agents found' : 'No agents assigned'}
          </h3>
          <p className="empty-state-description">
            {searchQuery || filterRole || filterStatus 
              ? 'Try adjusting your search terms or filters'
              : 'Assign your first agent to get started'
            }
          </p>
          {!searchQuery && !filterRole && !filterStatus && availableAgents.length > 0 && (
            <button
              onClick={() => setShowAssignForm(true)}
              className="btn btn-primary"
            >
              <UserPlus className="btn-icon" />
              Assign First Agent
            </button>
          )}
        </div>
      ) : (
        <div className="agent-assignments-list">
          {filteredAgents.map(assignment => {
            const roleInfo = getRoleInfo(assignment.role);
            const statusInfo = getStatusInfo(assignment.status);
            const RoleIcon = roleInfo.icon;
            
            return (
              <div key={assignment.id} className="agent-assignment-card">
                <div className="assignment-header">
                  <div className="agent-info">
                    <div className="agent-avatar">
                      <RoleIcon 
                        className="role-icon"
                        style={{ color: roleInfo.color }}
                      />
                    </div>
                    <div className="agent-details">
                      <h3 className="agent-name">{assignment.agent_name}</h3>
                      <div className="agent-meta">
                        <span className="agent-type">{assignment.agent_type}</span>
                        <span className="separator">•</span>
                        <span 
                          className="agent-status"
                          style={{ color: statusInfo.color }}
                        >
                          {statusInfo.label}
                        </span>
                      </div>
                    </div>
                  </div>
                  <div className="assignment-role">
                    <div 
                      className="role-badge"
                      style={{ 
                        backgroundColor: `${roleInfo.color}20`,
                        borderColor: `${roleInfo.color}40`,
                        color: roleInfo.color
                      }}
                    >
                      <RoleIcon className="role-badge-icon" />
                      {roleInfo.label}
                    </div>
                  </div>
                </div>

                <div className="assignment-stats">
                  <div className="stat-item">
                    <Activity className="stat-icon" />
                    <div className="stat-content">
                      <div className="stat-value">{assignment.queries_count}</div>
                      <div className="stat-label">Queries</div>
                    </div>
                  </div>
                  <div className="stat-item">
                    <Star className="stat-icon" />
                    <div className="stat-content">
                      <div className="stat-value">{(assignment.success_rate * 100).toFixed(0)}%</div>
                      <div className="stat-label">Success</div>
                    </div>
                  </div>
                  <div className="stat-item">
                    <Calendar className="stat-icon" />
                    <div className="stat-content">
                      <div className="stat-value">{formatTimeAgo(assignment.last_activity)}</div>
                      <div className="stat-label">Last Active</div>
                    </div>
                  </div>
                </div>

                <div className="assignment-footer">
                  <div className="assignment-timestamps">
                    <div className="timestamp">
                      <span>Assigned {formatDate(assignment.assigned_at)}</span>
                      <span>by {assignment.assigned_by}</span>
                    </div>
                  </div>
                  
                  <div className="assignment-actions">
                    <select
                      value={assignment.role}
                      onChange={(e) => handleUpdateRole(assignment.id, e.target.value)}
                      className="role-select"
                    >
                      {agentRoles.map(role => (
                        <option key={role.value} value={role.value}>
                          {role.label}
                        </option>
                      ))}
                    </select>
                    <select
                      value={assignment.status}
                      onChange={(e) => handleUpdateStatus(assignment.id, e.target.value)}
                      className="status-select"
                    >
                      {statusOptions.map(status => (
                        <option key={status.value} value={status.value}>
                          {status.label}
                        </option>
                      ))}
                    </select>
                    <button
                      onClick={() => handleRemoveAgent(assignment.id)}
                      className="btn btn-warning btn-sm"
                      title="Remove from project"
                    >
                      <UserMinus className="btn-icon" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Assign Agent Modal */}
      {showAssignForm && (
        <AssignAgentModal
          availableAgents={availableAgents}
          agentRoles={agentRoles}
          onClose={() => setShowAssignForm(false)}
          onAssign={handleAssignAgent}
        />
      )}
    </div>
  );
};

// Assign Agent Modal Component
const AssignAgentModal = ({ availableAgents, agentRoles, onClose, onAssign }) => {
  const [selectedAgent, setSelectedAgent] = useState('');
  const [selectedRole, setSelectedRole] = useState('member');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (selectedAgent) {
      onAssign(selectedAgent, selectedRole);
    }
  };

  return (
    <div className="modal-overlay">
      <div className="modal-content">
        <div className="modal-header">
          <h3 className="modal-title">Assign Agent to Project</h3>
          <button onClick={onClose} className="modal-close">×</button>
        </div>
        
        <form onSubmit={handleSubmit} className="modal-body">
          <div className="form-group">
            <label className="form-label">Select Agent</label>
            <select
              value={selectedAgent}
              onChange={(e) => setSelectedAgent(e.target.value)}
              className="form-select"
              required
            >
              <option value="">Choose an agent...</option>
              {availableAgents.map(agent => (
                <option key={agent.id} value={agent.id}>
                  {agent.name} ({agent.agent_type})
                </option>
              ))}
            </select>
          </div>
          
          <div className="form-group">
            <label className="form-label">Assign Role</label>
            <div className="roles-grid">
              {agentRoles.map(role => {
                const RoleIcon = role.icon;
                return (
                  <label
                    key={role.value}
                    className={`role-option ${selectedRole === role.value ? 'selected' : ''}`}
                  >
                    <input
                      type="radio"
                      name="role"
                      value={role.value}
                      checked={selectedRole === role.value}
                      onChange={(e) => setSelectedRole(e.target.value)}
                      className="role-radio"
                    />
                    <div className="role-option-content">
                      <div className="role-option-header">
                        <RoleIcon 
                          className="role-option-icon"
                          style={{ color: role.color }}
                        />
                        <span className="role-option-name">{role.label}</span>
                      </div>
                      <p className="role-option-description">{role.description}</p>
                    </div>
                  </label>
                );
              })}
            </div>
          </div>
        </form>
        
        <div className="modal-footer">
          <button onClick={onClose} className="btn btn-secondary">
            Cancel
          </button>
          <button 
            onClick={handleSubmit} 
            className="btn btn-primary"
            disabled={!selectedAgent}
          >
            <UserPlus className="btn-icon" />
            Assign Agent
          </button>
        </div>
      </div>
    </div>
  );
};

export default ProjectAgentRoleManagement;