import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';

const ProjectCard = ({ currentOrganization, onNavigateToProjects }) => {
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({
    total: 0,
    active: 0,
    draft: 0,
    error: 0
  });

  useEffect(() => {
    if (currentOrganization) {
      loadProjects();
    }
  }, [currentOrganization]);

  const loadProjects = async () => {
    if (!currentOrganization) return;
    
    try {
      setLoading(true);
      const projectsData = await apiClient.getProjects(currentOrganization.id);
      const projectsArray = Array.isArray(projectsData) ? projectsData : [];
      setProjects(projectsArray);
      
      // Calculate stats
      const stats = {
        total: projectsArray.length,
        active: projectsArray.filter(p => p.status === 'active').length,
        draft: projectsArray.filter(p => p.status === 'draft').length,
        error: projectsArray.filter(p => p.status === 'error').length
      };
      setStats(stats);
    } catch (err) {
      console.error('Failed to load projects:', err);
      setProjects([]);
      setStats({ total: 0, active: 0, draft: 0, error: 0 });
    } finally {
      setLoading(false);
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'active': return 'status-active';
      case 'draft': return 'status-inactive';
      case 'initializing': return 'status-starting';
      case 'paused': return 'status-paused';
      case 'stopped': return 'status-stopped';
      case 'error': return 'status-error';
      case 'archived': return 'status-inactive';
      default: return 'status-inactive';
    }
  };

  return (
    <div className="card">
      <div className="card-header">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-primary rounded-lg">
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
            </svg>
          </div>
          <div>
            <h3 className="card-title">Projects</h3>
            <p className="card-subtitle">Manage your projects</p>
          </div>
        </div>
        <button
          onClick={onNavigateToProjects}
          className="text-primary hover:text-primary-300 text-sm font-medium transition-colors"
        >
          View All →
        </button>
      </div>

      <div className="card-body">
        {loading ? (
          <div className="loading-container">
            <div className="loading-spinner spinner-tiny"></div>
            <div className="loading-text text-sm">Loading projects...</div>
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
                <div className="stat-value">{stats.draft}</div>
                <div className="stat-label">Draft</div>
              </div>
              <div className="stat-card stat-error">
                <div className="stat-value">{stats.error}</div>
                <div className="stat-label">Error</div>
              </div>
            </div>

            {/* Recent Projects */}
            {projects.length === 0 ? (
              <div className="empty-state">
                <div className="empty-state-title">No projects yet</div>
                <button
                  onClick={onNavigateToProjects}
                  className="btn btn-primary btn-sm"
                >
                  Create your first project
                </button>
              </div>
            ) : (
              <div className="space-y-3">
                <div className="text-sm font-medium text-gray-300 mb-2">Recent Projects</div>
                {projects.slice(0, 3).map(project => (
                  <div key={project.id} className="list-item">
                    <div className="flex-1 min-w-0">
                      <div className="font-medium text-white truncate">
                        {project.name}
                      </div>
                      <div className="text-xs text-gray-400 flex items-center gap-2">
                        <span>{project.agent_count} agents</span>
                        <span>•</span>
                        <span>{project.resource_count} resources</span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className={`status-badge ${getStatusColor(project.status)}`}>
                        {project.status}
                      </span>
                    </div>
                  </div>
                ))}
                
                {projects.length > 3 && (
                  <button
                    onClick={onNavigateToProjects}
                    className="btn btn-secondary btn-sm w-full"
                  >
                    View {projects.length - 3} more projects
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

export default ProjectCard;
