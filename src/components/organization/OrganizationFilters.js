import React from 'react';

const OrganizationFilters = ({
  filterStatus,
  setFilterStatus,
  filterRole,
  setFilterRole,
  organizationStatuses,
  organizationRoles,
  onRefresh,
  loading
}) => {
  return (
    <div className="organization-filters">
      <div className="filter-section">
        <div className="filter-group">
          <label className="filter-label">Status</label>
          <select 
            value={filterStatus} 
            onChange={(e) => setFilterStatus(e.target.value)}
            className="filter-select"
          >
            <option value="">All Statuses</option>
            {organizationStatuses.map(status => (
              <option key={status} value={status}>
                {status.charAt(0).toUpperCase() + status.slice(1)}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-group">
          <label className="filter-label">Your Role</label>
          <select 
            value={filterRole} 
            onChange={(e) => setFilterRole(e.target.value)}
            className="filter-select"
          >
            <option value="">All Roles</option>
            {organizationRoles.map(role => (
              <option key={role} value={role}>
                {role.charAt(0).toUpperCase() + role.slice(1)}
              </option>
            ))}
          </select>
        </div>

        <div className="filter-actions">
          <button 
            onClick={onRefresh}
            disabled={loading}
            className="btn btn-secondary"
            title="Refresh organizations"
          >
            {loading ? (
              <div className="spinner-tiny"></div>
            ) : (
              <span className="btn-icon">🔄</span>
            )}
            {!loading && 'Refresh'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default OrganizationFilters;
