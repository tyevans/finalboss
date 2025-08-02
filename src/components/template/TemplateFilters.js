import React from 'react';

const TemplateFilters = ({ 
  filterType, 
  setFilterType, 
  filterCategory, 
  setFilterCategory, 
  filterPublic, 
  setFilterPublic,
  templateTypes, 
  templateCategories, 
  onRefresh, 
  loading 
}) => {
  return (
    <div className="content-section template-filters">
      <div className="flex items-center gap-6">
        <div className="form-group">
          <label className="form-label">Type:</label>
          <select 
            value={filterType} 
            onChange={(e) => setFilterType(e.target.value)}
            className="form-select"
          >
            <option value="">All Types</option>
            {templateTypes.map(type => (
              <option key={type.value} value={type.value}>
                {type.name}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label className="form-label">Category:</label>
          <select 
            value={filterCategory} 
            onChange={(e) => setFilterCategory(e.target.value)}
            className="form-select"
          >
            <option value="">All Categories</option>
            {templateCategories.map(category => (
              <option key={category} value={category}>
                {category}
              </option>
            ))}
          </select>
        </div>

        <div className="form-group">
          <label className="form-label">Visibility:</label>
          <select 
            value={filterPublic} 
            onChange={(e) => setFilterPublic(e.target.value)}
            className="form-select"
          >
            <option value="">All Templates</option>
            <option value="true">Public</option>
            <option value="false">Private</option>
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

export default TemplateFilters;
