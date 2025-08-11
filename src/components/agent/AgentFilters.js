import React, { useState } from 'react';
import './AgentFilters.css';

const AgentFilters = ({
  searchTerm,
  setSearchTerm,
  filterStatus,
  setFilterStatus,
  filterType,
  setFilterType,
  agentStatuses,
  agentTypes,
  onRefresh,
  loading
}) => {
  const [isExpanded, setIsExpanded] = useState(false);

  const handleClearFilters = () => {
    setSearchTerm('');
    setFilterStatus('');
    setFilterType('');
  };

  const removeFilter = (filterType) => {
    switch(filterType) {
      case 'search':
        setSearchTerm('');
        break;
      case 'status':
        setFilterStatus('');
        break;
      case 'type':
        setFilterType('');
        break;
      default:
        break;
    }
  };

  const activeFilters = [
    searchTerm && { type: 'search', value: searchTerm },
    filterStatus && { type: 'status', value: filterStatus },
    filterType && { type: 'type', value: filterType }
  ].filter(Boolean);

  const hasActiveFilters = activeFilters.length > 0;

  const getStatusIcon = (status) => {
    const icons = {
      'inactive': '⚫',
      'starting': '🟡',
      'active': '🟢',
      'busy': '🟠',
      'paused': '⏸️',
      'error': '🔴',
      'stopping': '🟡',
      'stopped': '⚫'
    };
    return icons[status] || '⚫';
  };

  const getTypeIcon = (type) => {
    const icons = {
      'conversational': '💬',
      'task_executor': '⚡',
      'monitor': '👁️',
      'orchestrator': '🎯',
      'analytics': '📊',
      'integration': '🔗',
      'custom': '✨'
    };
    return icons[type] || '🤖';
  };

  const formatStatus = (status) => {
    return status.charAt(0).toUpperCase() + status.slice(1);
  };

  const formatType = (type) => {
    return type.charAt(0).toUpperCase() + type.slice(1).replace('_', ' ');
  };

  return (
    <div className="agent-filters-container">
      {/* Search Bar Section */}
      <div className="agent-filters-search-section">
        <div className="agent-search-wrapper">
          <svg className="agent-search-icon" width="20" height="20" viewBox="0 0 20 20" fill="none">
            <path d="M9 17A8 8 0 109 1a8 8 0 000 16zM19 19l-4.35-4.35" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
          <input
            type="text"
            placeholder="Search by name, description, or type..."
            value={searchTerm || ''}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="agent-search-input"
          />
          {searchTerm && (
            <button 
              className="agent-search-clear"
              onClick={() => setSearchTerm('')}
              aria-label="Clear search"
            >
              ✕
            </button>
          )}
        </div>

        <div className="agent-filter-actions">
          <button
            className={`agent-filter-toggle ${isExpanded ? 'expanded' : ''} ${hasActiveFilters ? 'has-filters' : ''}`}
            onClick={() => setIsExpanded(!isExpanded)}
          >
            <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
              <path d="M5 7h10M7 12h6M9 17h2" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
            </svg>
            <span>Filters</span>
            {activeFilters.length > 0 && (
              <span className="agent-filter-count">{activeFilters.length}</span>
            )}
          </button>

          <button
            className="agent-refresh-btn"
            onClick={onRefresh}
            disabled={loading}
            title="Refresh agents"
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
        <div className="agent-active-filters">
          <span className="agent-active-filters-label">Active filters:</span>
          <div className="agent-filter-badges">
            {activeFilters.map((filter, index) => (
              <div key={index} className={`agent-filter-badge agent-filter-badge-${filter.type}`}>
                <span className="agent-badge-label">
                  {filter.type === 'search' && '🔍'}
                  {filter.type === 'status' && getStatusIcon(filter.value)}
                  {filter.type === 'type' && getTypeIcon(filter.value)}
                  {' '}
                  {filter.type === 'search' 
                    ? `"${filter.value}"` 
                    : filter.type === 'type' 
                      ? formatType(filter.value)
                      : formatStatus(filter.value)}
                </span>
                <button
                  className="agent-badge-remove"
                  onClick={() => removeFilter(filter.type)}
                  aria-label={`Remove ${filter.type} filter`}
                >
                  ✕
                </button>
              </div>
            ))}
            <button 
              className="agent-clear-all-filters"
              onClick={handleClearFilters}
            >
              Clear all
            </button>
          </div>
        </div>
      )}

      {/* Expandable Filter Options */}
      <div className={`agent-filters-panel ${isExpanded ? 'expanded' : ''}`}>
        <div className="agent-filters-grid">
          {/* Status Filter */}
          <div className="agent-filter-section">
            <label className="agent-filter-label">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                <circle cx="8" cy="8" r="6" stroke="currentColor" strokeWidth="1.5"/>
                <circle cx="8" cy="8" r="3" fill="currentColor"/>
              </svg>
              Status
            </label>
            <div className="agent-filter-options">
              <button
                className={`agent-filter-option ${filterStatus === '' ? 'active' : ''}`}
                onClick={() => setFilterStatus('')}
              >
                All Statuses
              </button>
              {agentStatuses.map(status => (
                <button
                  key={status}
                  className={`agent-filter-option agent-status-${status} ${filterStatus === status ? 'active' : ''}`}
                  onClick={() => setFilterStatus(status)}
                >
                  <span className="agent-status-icon">{getStatusIcon(status)}</span>
                  {formatStatus(status)}
                </button>
              ))}
            </div>
          </div>

          {/* Type Filter */}
          <div className="agent-filter-section">
            <label className="agent-filter-label">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                <path d="M8 2L2 6v4c0 3.3 2.4 6.4 6 7 3.6-.6 6-3.7 6-7V6L8 2z" stroke="currentColor" strokeWidth="1.5"/>
              </svg>
              Type
            </label>
            <div className="agent-filter-options">
              <button
                className={`agent-filter-option ${filterType === '' ? 'active' : ''}`}
                onClick={() => setFilterType('')}
              >
                All Types
              </button>
              {agentTypes.map(type => (
                <button
                  key={type}
                  className={`agent-filter-option agent-type-${type} ${filterType === type ? 'active' : ''}`}
                  onClick={() => setFilterType(type)}
                >
                  <span className="agent-type-icon">{getTypeIcon(type)}</span>
                  {formatType(type)}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Filter Summary */}
        <div className="agent-filter-summary">
          <button 
            className="agent-filter-action-btn agent-clear-btn"
            onClick={handleClearFilters}
            disabled={!hasActiveFilters}
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
            </svg>
            Clear All Filters
          </button>
          <div className="agent-filter-stats">
            {hasActiveFilters ? 'Filters applied' : 'No filters applied'}
          </div>
        </div>
      </div>
    </div>
  );
};

export default AgentFilters;