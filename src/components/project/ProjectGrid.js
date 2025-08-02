import React from 'react';
import ProjectCard from './ProjectCard';

const ProjectGrid = ({ 
  projects, 
  projectHealth, 
  projectMetrics, 
  onStatusChange, 
  onDelete, 
  onProjectClick,
  onCreateFirst 
}) => {
  // Ensure projects is always an array
  const projectsArray = Array.isArray(projects) ? projects : [];
  
  if (projectsArray.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">📦</div>
        <h3 className="empty-state-title">No Projects Found</h3>
        <p className="empty-state-description">Create your first project to get started with building applications.</p>
        <button 
          className="btn btn-primary"
          onClick={onCreateFirst}
        >
          Create First Project
        </button>
      </div>
    );
  }

  return (
    <div className="card-grid card-grid-3">
      {projectsArray.map(project => (
        <ProjectCard
          key={project.id}
          project={project}
          health={projectHealth[project.id]}
          metrics={projectMetrics[project.id]}
          onStatusChange={onStatusChange}
          onDelete={onDelete}
          onClick={() => onProjectClick(project)}
        />
      ))}
    </div>
  );
};

export default ProjectGrid;
