import React from 'react';

const ProjectFilters = ({ 
  filterStatus, 
  setFilterStatus, 
  filterType, 
  setFilterType, 
  projectStatuses, 
  projectTypes, 
  onRefresh, 
  loading 
}) => {
  return (
    <div className="content-section project-filters">
      <div className="flex items-center gap-6">
        <div className="form-group">
          <label className="form-label">Status:</label>
          <select 
            value={filterStatus} 
            onChange={(e) => setFilterStatus(e.target.value)}
            className="form-select"
          >
            <option value="">All Statuses</option>
            {projectStatuses.map(status => (
              <option key={status} value={status}>
                {status.charAt(0).toUpperCase() + status.slice(1)}
              </option>
            ))}
          </select>
        </div>
        <div className="form-group">
          <label className="form-label">Type:</label>
          <select 
            value={filterType} 
            onChange={(e) => setFilterType(e.target.value)}
            className="form-select"
          >
            <option value="">All Types</option>
            {projectTypes.map(type => (
              <option key={type} value={type}>
                {type.charAt(0).toUpperCase() + type.slice(1).replace('_', ' ')}
              </option>
            ))}
          </select>
        </div>
        <button 
          className="btn btn-secondary"
          onClick={onRefresh}
          disabled={loading}
        >
          <span className="icon">🔄</span>
          Refresh
        </button>
      </div>
    </div>
  );
};

export default ProjectFilters;
