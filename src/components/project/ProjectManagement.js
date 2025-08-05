import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import apiClient from '../../api';
import ProjectManagementHeader from './ProjectManagementHeader';
import ProjectFilters from './ProjectFilters';
import ProjectGrid from './ProjectGrid';
import CreateProjectModal from './CreateProjectModal';
import ProjectDetailsModal from './ProjectDetailsModal';
import ProjectResourcesManagement from './ProjectResourcesManagement';
import ProjectAgentRoleManagement from './ProjectAgentRoleManagement';
import ProjectToolManagement from './ProjectToolManagement';
import './ProjectManagement.css';

const ProjectManagement = ({ currentOrganization }) => {
  const navigate = useNavigate();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [selectedProject, setSelectedProject] = useState(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [filterStatus, setFilterStatus] = useState('');
  const [filterType, setFilterType] = useState('');
  const [projectMetrics, setProjectMetrics] = useState({});
  const [projectHealth, setProjectHealth] = useState({});
  const [viewMode, setViewMode] = useState('grid'); // 'grid' or 'detailed'
  const [selectedProjectForDetails, setSelectedProjectForDetails] = useState(null);

  // Project Types and Statuses
  const projectTypes = [
    '2d_world',
    'chat_bot', 
    'event_processor',
    'web_app',
    'api_service',
    'data_pipeline',
    'game',
    'workflow',
    'custom'
  ];

  const projectStatuses = [
    'draft',
    'initializing',
    'active',
    'paused',
    'stopped',
    'error',
    'archived'
  ];

  useEffect(() => {
    if (currentOrganization) {
      loadProjects();
    }
  }, [currentOrganization, filterStatus, filterType]);

  const loadProjects = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const filters = {
        organization_id: currentOrganization.id,
        limit: 50
      };
      
      if (filterStatus) filters.status = filterStatus;
      if (filterType) filters.project_type = filterType;

      const projectsData = await apiClient.projects.getProjects(currentOrganization.id);
      const projectsArray = Array.isArray(projectsData) ? projectsData : [];
      
      // Apply filters
      let filteredProjects = projectsArray;
      
      if (filterStatus) {
        filteredProjects = filteredProjects.filter(project => project.status === filterStatus);
      }
      
      if (filterType) {
        filteredProjects = filteredProjects.filter(project => project.project_type === filterType);
      }
      
      setProjects(filteredProjects);

      // Load health for each project
      for (const project of filteredProjects) {
        try {
          const health = await apiClient.projects.getProjectHealth(project.id);
          setProjectHealth(prev => ({ ...prev, [project.id]: health }));
          
          // For now, set dummy metrics since the endpoint doesn't exist yet
          setProjectMetrics(prev => ({ 
            ...prev, 
            [project.id]: { 
              totalAgents: 0, 
              activeAgents: 0, 
              totalResources: 0, 
              totalQueries: 0 
            } 
          }));
        } catch (err) {
          console.warn(`Failed to load health for project ${project.id}:`, err);
        }
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProject = async (projectData) => {
    try {
      const newProject = await apiClient.projects.createProject(currentOrganization.id, {
        ...projectData,
        organization_id: currentOrganization.id
      });
      setProjects(prev => [newProject, ...prev]);
      setShowCreateForm(false);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleUpdateProjectStatus = async (projectId, status) => {
    try {
      const updatedProject = await apiClient.projects.updateProject(projectId, { status });
      setProjects(prev => prev.map(project => 
        project.id === projectId ? updatedProject : project
      ));
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDeleteProject = async (projectId) => {
    if (window.confirm('Are you sure you want to delete this project?')) {
      try {
        await apiClient.projects.deleteProject(projectId);
        setProjects(prev => prev.filter(project => project.id !== projectId));
        setSelectedProject(null);
      } catch (err) {
        setError(err.message);
      }
    }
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

  if (!currentOrganization) {
    return (
      <div className="main-content">
        <div className="container">
          <div className="empty-state">
            <div className="empty-state-icon">📦</div>
            <h3 className="empty-state-title">Select an Organization</h3>
            <p className="empty-state-description">Choose an organization to manage its projects.</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="main-content">
      <div className="container">
        <ProjectManagementHeader 
          currentOrganization={currentOrganization}
          onCreateProject={() => setShowCreateForm(true)}
        />

        <ProjectFilters
          filterStatus={filterStatus}
          setFilterStatus={setFilterStatus}
          filterType={filterType}
          setFilterType={setFilterType}
          projectStatuses={projectStatuses}
          projectTypes={projectTypes}
          onRefresh={loadProjects}
          loading={loading}
        />

        {error && (
          <div className="error-container">
            <h3 className="error-title">Error Loading Projects</h3>
            <p className="error-message">{error}</p>
            <button 
              onClick={() => {
                setError(null);
                loadProjects();
              }} 
              className="btn btn-primary"
            >
              Try Again
            </button>
          </div>
        )}

        {loading ? (
          <div className="loading-container">
            <div className="loading-spinner"></div>
            <p className="loading-text">Loading projects...</p>
          </div>
        ) : (
          <ProjectGrid
            projects={projects}
            projectHealth={projectHealth}
            projectMetrics={projectMetrics}
            onStatusChange={handleUpdateProjectStatus}
            onDelete={handleDeleteProject}
            onProjectClick={(project) => navigate(`/projects/${project.id}`)}
            onCreateFirst={() => setShowCreateForm(true)}
          />
        )}

        {/* Create Project Modal */}
        {showCreateForm && (
          <CreateProjectModal
            onClose={() => setShowCreateForm(false)}
            onCreate={handleCreateProject}
            currentOrganization={currentOrganization}
          />
        )}

        {/* Project Details Modal */}
        {selectedProject && (
          <ProjectDetailsModal
            project={selectedProject}
            health={projectHealth[selectedProject.id]}
            metrics={projectMetrics[selectedProject.id]}
            onClose={() => setSelectedProject(null)}
            onStart={(id) => handleUpdateProjectStatus(id, 'active')}
            onStop={(id) => handleUpdateProjectStatus(id, 'paused')}
            onUpdate={handleUpdateProjectStatus}
            onDelete={handleDeleteProject}
          />
        )}
      </div>
    </div>
  );
};

export default ProjectManagement;
