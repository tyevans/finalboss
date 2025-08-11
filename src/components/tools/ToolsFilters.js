import React, { useState, useEffect } from 'react';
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
  const [isExpanded, setIsExpanded] = useState(false);

  const handleClearFilters = () => {
    setSearchTerm('');
    setFilterCategory('');
    setFilterType('');
    setFilterStatus('');
  };

  const removeFilter = (filterType) => {
    switch(filterType) {
      case 'search':
        setSearchTerm('');
        break;
      case 'category':
        setFilterCategory('');
        break;
      case 'type':
        setFilterType('');
        break;
      case 'status':
        setFilterStatus('');
        break;
      default:
        break;
    }
  };

  const activeFilters = [
    searchTerm && { type: 'search', value: searchTerm },
    filterCategory && { type: 'category', value: filterCategory },
    filterType && { type: 'type', value: filterType },
    filterStatus && { type: 'status', value: filterStatus }
  ].filter(Boolean);

  const hasActiveFilters = activeFilters.length > 0;

  const getCategoryIcon = (category) => {
    const icons = {
      'communication': '💬',
      'data': '📊',
      'integration': '🔗',
      'automation': '🤖',
      'analysis': '📈',
      'media': '🎨',
      'system': '⚙️',
      'development': '💻',
      'business': '💼',
      'utility': '🔧',
      'other': '📦'
    };
    return icons[category] || '📦';
  };

  const getTypeIcon = (type) => {
    const icons = {
      'built_in': '🏠',
      'mcp': '🔌',
      'openapi': '🌐',
      'custom': '✨'
    };
    return icons[type] || '📦';
  };

  const getStatusIcon = (status) => {
    const icons = {
      'active': '🟢',
      'deprecated': '🟡',
      'disabled': '🔴',
      'archived': '📁'
    };
    return icons[status] || '⚫';
  };

  return (
    <div className="tools-filters-container">
      {/* Search Bar Section */}
      <div className="tools-filters-search-section">
        <div className="tools-search-wrapper">
          <svg className="tools-search-icon" width="20" height="20" viewBox="0 0 20 20" fill="none">
            <path d="M9 17A8 8 0 109 1a8 8 0 000 16zM19 19l-4.35-4.35" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
          <input
            type="text"
            placeholder="Search by name, description, or category..."
            value={searchTerm || ''}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="tools-search-input"
          />
          {searchTerm && (
            <button 
              className="tools-search-clear"
              onClick={() => setSearchTerm('')}
              aria-label="Clear search"
            >
              ✕
            </button>
          )}
        </div>

        <div className="tools-filter-actions">
          <button
            className={`tools-filter-toggle ${isExpanded ? 'expanded' : ''} ${hasActiveFilters ? 'has-filters' : ''}`}
            onClick={() => setIsExpanded(!isExpanded)}
          >
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
              <path d="M5 7h10M7 12h6M9 17h2" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
            </svg>
            <span>Filters</span>
            {activeFilters.length > 0 && (
              <span className="tools-filter-count">{activeFilters.length}</span>
            )}
          </button>

          <button
            className="tools-refresh-btn"
            onClick={onRefresh}
            disabled={loading}
            title="Refresh tools"
          >
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none" className={loading ? 'spinning' : ''}>
              <path d="M4 10a6 6 0 0112 0M16 10a6 6 0 01-12 0" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
              <path d="M4 10l-2-2m0 0l-2 2m2-2v4M16 10l2-2m0 0l2 2m-2-2v4" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
            </svg>
          </button>
        </div>
      </div>

      {/* Active Filter Badges */}
      {hasActiveFilters && (
        <div className="tools-active-filters">
          <span className="tools-active-filters-label">Active filters:</span>
          <div className="tools-filter-badges">
            {activeFilters.map((filter, index) => (
              <div key={index} className={`tools-filter-badge tools-filter-badge-${filter.type}`}>
                <span className="tools-badge-label">
                  {filter.type === 'search' && '🔍'}
                  {filter.type === 'category' && getCategoryIcon(filter.value)}
                  {filter.type === 'type' && getTypeIcon(filter.value)}
                  {filter.type === 'status' && getStatusIcon(filter.value)}
                  {' '}
                  {filter.type === 'search' 
                    ? `"${filter.value}"` 
                    : filter.type === 'type' 
                      ? formatType(filter.value)
                      : formatCategory(filter.value)}
                </span>
                <button
                  className="tools-badge-remove"
                  onClick={() => removeFilter(filter.type)}
                  aria-label={`Remove ${filter.type} filter`}
                >
                  ✕
                </button>
              </div>
            ))}
            <button 
              className="tools-clear-all-filters"
              onClick={handleClearFilters}
            >
              Clear all
            </button>
          </div>
        </div>
      )}

      {/* Expandable Filter Options */}
      <div className={`tools-filters-panel ${isExpanded ? 'expanded' : ''}`}>
        <div className="tools-filters-grid">
          {/* Category Filter */}
          <div className="tools-filter-section">
            <label className="tools-filter-label">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                <rect x="2" y="2" width="5" height="5" rx="1" stroke="currentColor" strokeWidth="1.5"/>
                <rect x="9" y="2" width="5" height="5" rx="1" stroke="currentColor" strokeWidth="1.5"/>
                <rect x="2" y="9" width="5" height="5" rx="1" stroke="currentColor" strokeWidth="1.5"/>
                <rect x="9" y="9" width="5" height="5" rx="1" stroke="currentColor" strokeWidth="1.5"/>
              </svg>
              Category
            </label>
            <div className="tools-filter-options">
              <button
                className={`tools-filter-option ${filterCategory === '' ? 'active' : ''}`}
                onClick={() => setFilterCategory('')}
              >
                All Categories
              </button>
              {TOOL_CATEGORIES.map(category => (
                <button
                  key={category}
                  className={`tools-filter-option tools-category-${category} ${filterCategory === category ? 'active' : ''}`}
                  onClick={() => setFilterCategory(category)}
                  disabled={false}
                >
                  <span className="tools-category-icon">{getCategoryIcon(category)}</span>
                  {formatCategory(category)}
                </button>
              ))}
            </div>
          </div>

          {/* Type Filter */}
          <div className="tools-filter-section">
            <label className="tools-filter-label">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                <path d="M8 2L2 6v4c0 3.3 2.4 6.4 6 7 3.6-.6 6-3.7 6-7V6L8 2z" stroke="currentColor" strokeWidth="1.5"/>
              </svg>
              Type
            </label>
            <div className="tools-filter-options">
              <button
                className={`tools-filter-option ${filterType === '' ? 'active' : ''}`}
                onClick={() => setFilterType('')}
              >
                All Types
              </button>
              {TOOL_TYPES.map(type => (
                <button
                  key={type}
                  className={`tools-filter-option tools-type-${type} ${filterType === type ? 'active' : ''}`}
                  onClick={() => setFilterType(type)}
                  disabled={false}
                >
                  <span className="tools-type-icon">{getTypeIcon(type)}</span>
                  {formatType(type)}
                </button>
              ))}
            </div>
          </div>

          {/* Status Filter */}
          <div className="tools-filter-section">
            <label className="tools-filter-label">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                <circle cx="8" cy="8" r="6" stroke="currentColor" strokeWidth="1.5"/>
                <circle cx="8" cy="8" r="3" fill="currentColor"/>
              </svg>
              Status
            </label>
            <div className="tools-filter-options">
              <button
                className={`tools-filter-option ${filterStatus === '' ? 'active' : ''}`}
                onClick={() => setFilterStatus('')}
              >
                All Statuses
              </button>
              {TOOL_STATUSES.map(status => (
                <button
                  key={status}
                  className={`tools-filter-option tools-status-${status} ${filterStatus === status ? 'active' : ''}`}
                  onClick={() => setFilterStatus(status)}
                  disabled={false}
                >
                  <span className="tools-status-icon">{getStatusIcon(status)}</span>
                  {formatCategory(status)}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Filter Summary */}
        <div className="tools-filter-summary">
          <button 
            className="tools-filter-action-btn tools-clear-btn"
            onClick={handleClearFilters}
            disabled={!hasActiveFilters}
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
            </svg>
            Clear All Filters
          </button>
          <div className="tools-filter-stats">
            {hasActiveFilters ? 'Filters applied' : 'No filters applied'}
          </div>
        </div>
      </div>
    </div>
  );
};

export default ToolsFilters;