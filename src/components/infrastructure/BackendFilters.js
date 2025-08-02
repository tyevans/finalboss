import React from 'react';

const BackendFilters = ({ 
  filterStatus, 
  setFilterStatus, 
  filterType, 
  setFilterType, 
  backendStatuses, 
  backendTypes, 
  onRefresh, 
  loading 
}) => {
  return (
    <div className="content-section backend-filters">
      <div className="flex items-center gap-6">
        <div className="form-group">
          <label className="form-label">Status:</label>
          <select 
            value={filterStatus} 
            onChange={(e) => setFilterStatus(e.target.value)}
            className="form-select"
          >
            <option value="">All Statuses</option>
            {backendStatuses.map(status => (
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
            {backendTypes.map(type => (
              <option key={type} value={type}>
                {type.charAt(0).toUpperCase() + type.slice(1)}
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

export default BackendFilters;
