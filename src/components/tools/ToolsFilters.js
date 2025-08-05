import React from 'react';
import { TOOL_CATEGORIES, TOOL_TYPES, TOOL_STATUSES } from '../../constants/toolConstants';
import { formatCategory, formatType } from '../../utils/toolUtils';
import './ToolsFilters.css';

const ToolsFilters = ({
  searchTerm,
  setSearchTerm,
  filterCategory,
  setFilterCategory,
  filterType,
  setFilterType,
  filterStatus,
  setFilterStatus,
  onRefresh,
  loading
}) => {
  const handleClearFilters = () => {
    setSearchTerm('');
    setFilterCategory('');
    setFilterType('');
    setFilterStatus('');
  };

  return (
    <div className="tools-filters">
      <div className="filter-row">
        <input
          type="text"
          placeholder="Search tools..."
          value={searchTerm || ''}
          onChange={(e) => setSearchTerm(e.target.value)}
          className="form-input search-input"
        />
        
        <select
          value={filterCategory || ''}
          onChange={(e) => setFilterCategory(e.target.value)}
          className="form-select"
        >
          <option value="">All Categories</option>
          {TOOL_CATEGORIES.map(category => (
            <option key={category} value={category}>
              {formatCategory(category)}
            </option>
          ))}
        </select>
        
        <select
          value={filterType || ''}
          onChange={(e) => setFilterType(e.target.value)}
          className="form-select"
        >
          <option value="">All Types</option>
          {TOOL_TYPES.map(type => (
            <option key={type} value={type}>
              {formatType(type)}
            </option>
          ))}
        </select>
        
        <select
          value={filterStatus || ''}
          onChange={(e) => setFilterStatus(e.target.value)}
          className="form-select"
        >
          <option value="">All Statuses</option>
          {TOOL_STATUSES.map(status => (
            <option key={status} value={status}>
              {formatCategory(status)}
            </option>
          ))}
        </select>
        
        <button
          className="btn btn-secondary"
          onClick={onRefresh}
          disabled={loading}
          title="Refresh"
        >
          🔄
        </button>
        
        <button
          className="btn btn-secondary"
          onClick={handleClearFilters}
          disabled={loading}
          title="Clear Filters"
        >
          🗑️
        </button>
      </div>
    </div>
  );
};

export default ToolsFilters;
