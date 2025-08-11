import React, { useState, useEffect } from 'react';
import './MCPServerFilters.css';

const MCPServerFilters = ({ filters, onFiltersChange, servers }) => {
  const [isExpanded, setIsExpanded] = useState(false);
  const [filterCounts, setFilterCounts] = useState({
    status: {},
    transport: {},
    enabled: { true: 0, false: 0 }
  });

  // Calculate how many servers match each filter option
  useEffect(() => {
    const serversArray = Array.isArray(servers) ? servers : [];
    
    const counts = {
      status: {},
      transport: {},
      enabled: { true: 0, false: 0 }
    };

    serversArray.forEach(server => {
      // Count statuses
      if (server.status) {
        counts.status[server.status] = (counts.status[server.status] || 0) + 1;
      }
      
      // Count transports
      if (server.transport) {
        counts.transport[server.transport] = (counts.transport[server.transport] || 0) + 1;
      }
      
      // Count enabled/disabled
      counts.enabled[server.is_enabled ? 'true' : 'false']++;
    });

    setFilterCounts(counts);
  }, [servers]);

  const handleFilterChange = (key, value) => {
    onFiltersChange(prev => ({
      ...prev,
      [key]: value
    }));
  };

  const clearFilters = () => {
    onFiltersChange({
      status: '',
      transport: '',
      enabled: '',
      search: ''
    });
  };

  const removeFilter = (key) => {
    handleFilterChange(key, '');
  };

  const getUniqueValues = (key) => {
    const serversArray = Array.isArray(servers) ? servers : [];
    const values = serversArray.map(server => server[key]).filter(Boolean);
    return [...new Set(values)];
  };

  const activeFiltersCount = Object.entries(filters).filter(([key, value]) => value !== '').length;
  const hasActiveFilters = activeFiltersCount > 0;

  // Get display names for filter values
  const getFilterDisplayName = (key, value) => {
    if (key === 'enabled') {
      return value === 'true' ? 'Enabled' : 'Disabled';
    }
    if (key === 'transport') {
      return value.toUpperCase();
    }
    if (key === 'status') {
      return value.charAt(0).toUpperCase() + value.slice(1);
    }
    return value;
  };

  const getStatusIcon = (status) => {
    const icons = {
      'connected': '🟢',
      'connecting': '🟡',
      'disconnected': '⚫',
      'error': '🔴',
      'configuring': '🔵',
      'disabled': '⚪'
    };
    return icons[status] || '⚫';
  };

  const getTransportIcon = (transport) => {
    const icons = {
      'http': '🌐',
      'websocket': '🔌',
      'stdio': '💻',
      'sse': '📡',
      'docker': '🐳'
    };
    return icons[transport] || '🔌';
  };

  return (
    <div className="mcp-filters-container">
      {/* Search Bar Section */}
      <div className="mcp-filters-search-section">
        <div className="mcp-search-wrapper">
          <svg className="mcp-search-icon" width="20" height="20" viewBox="0 0 20 20" fill="none">
            <path d="M9 17A8 8 0 109 1a8 8 0 000 16zM19 19l-4.35-4.35" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
          </svg>
          <input
            type="text"
            placeholder="Search by name, description, URL, or vendor..."
            value={filters.search}
            onChange={(e) => handleFilterChange('search', e.target.value)}
            className="mcp-search-input"
          />
          {filters.search && (
            <button 
              className="mcp-search-clear"
              onClick={() => handleFilterChange('search', '')}
              aria-label="Clear search"
            >
              ✕
            </button>
          )}
        </div>

        <button
          className={`mcp-filter-toggle ${isExpanded ? 'expanded' : ''} ${hasActiveFilters ? 'has-filters' : ''}`}
          onClick={() => setIsExpanded(!isExpanded)}
        >
          <svg width="20" height="20" viewBox="0 0 20 20" fill="none">
            <path d="M5 7h10M7 12h6M9 17h2" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
          </svg>
          <span>Filters</span>
          {activeFiltersCount > 0 && (
            <span className="mcp-filter-count">{activeFiltersCount}</span>
          )}
        </button>
      </div>

      {/* Active Filter Badges */}
      {hasActiveFilters && (
        <div className="mcp-active-filters">
          <span className="mcp-active-filters-label">Active filters:</span>
          <div className="mcp-filter-badges">
            {Object.entries(filters).map(([key, value]) => {
              if (!value || value === '') return null;
              
              return (
                <div key={key} className={`mcp-filter-badge mcp-filter-badge-${key}`}>
                  <span className="mcp-badge-label">
                    {key === 'search' && '🔍'}
                    {key === 'status' && getStatusIcon(value)}
                    {key === 'transport' && getTransportIcon(value)}
                    {key === 'enabled' && (value === 'true' ? '✓' : '✗')}
                    {' '}
                    {key === 'search' ? `"${value}"` : getFilterDisplayName(key, value)}
                  </span>
                  <button
                    className="mcp-badge-remove"
                    onClick={() => removeFilter(key)}
                    aria-label={`Remove ${key} filter`}
                  >
                    ✕
                  </button>
                </div>
              );
            })}
            <button 
              className="mcp-clear-all-filters"
              onClick={clearFilters}
            >
              Clear all
            </button>
          </div>
        </div>
      )}

      {/* Expandable Filter Options */}
      <div className={`mcp-filters-panel ${isExpanded ? 'expanded' : ''}`}>
        <div className="mcp-filters-grid">
          {/* Status Filter */}
          <div className="mcp-filter-section">
            <label className="mcp-filter-label">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                <circle cx="8" cy="8" r="6" stroke="currentColor" strokeWidth="1.5"/>
                <circle cx="8" cy="8" r="3" fill="currentColor"/>
              </svg>
              Status
            </label>
            <div className="mcp-filter-options">
              <button
                className={`mcp-filter-option ${filters.status === '' ? 'active' : ''}`}
                onClick={() => handleFilterChange('status', '')}
              >
                All
                <span className="mcp-filter-count-badge">
                  {Array.isArray(servers) ? servers.length : 0}
                </span>
              </button>
              {['connected', 'disconnected', 'error', 'connecting', 'configuring', 'disabled'].map(status => (
                <button
                  key={status}
                  className={`mcp-filter-option mcp-status-${status} ${filters.status === status ? 'active' : ''}`}
                  onClick={() => handleFilterChange('status', status)}
                  disabled={!filterCounts.status || !filterCounts.status[status]}
                >
                  <span className="mcp-status-indicator">{getStatusIcon(status)}</span>
                  {status.charAt(0).toUpperCase() + status.slice(1)}
                  {filterCounts.status && filterCounts.status[status] > 0 && (
                    <span className="mcp-filter-count-badge">
                      {filterCounts.status[status]}
                    </span>
                  )}
                </button>
              ))}
            </div>
          </div>

          {/* Transport Filter */}
          <div className="mcp-filter-section">
            <label className="mcp-filter-label">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                <path d="M2 8h12M8 2v12M4 4l8 8M12 4l-8 8" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
              </svg>
              Transport
            </label>
            <div className="mcp-filter-options">
              <button
                className={`mcp-filter-option ${filters.transport === '' ? 'active' : ''}`}
                onClick={() => handleFilterChange('transport', '')}
              >
                All Types
                <span className="mcp-filter-count-badge">
                  {Array.isArray(servers) ? servers.length : 0}
                </span>
              </button>
              {getUniqueValues('transport').map(transport => (
                <button
                  key={transport}
                  className={`mcp-filter-option ${filters.transport === transport ? 'active' : ''}`}
                  onClick={() => handleFilterChange('transport', transport)}
                >
                  <span className="mcp-transport-icon">{getTransportIcon(transport)}</span>
                  {transport.toUpperCase()}
                  {filterCounts.transport && filterCounts.transport[transport] > 0 && (
                    <span className="mcp-filter-count-badge">
                      {filterCounts.transport[transport]}
                    </span>
                  )}
                </button>
              ))}
            </div>
          </div>

          {/* Enabled/Disabled Filter */}
          <div className="mcp-filter-section">
            <label className="mcp-filter-label">
              <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
                <rect x="2" y="6" width="12" height="4" rx="2" stroke="currentColor" strokeWidth="1.5"/>
                <circle cx="10" cy="8" r="1.5" fill="currentColor"/>
              </svg>
              State
            </label>
            <div className="mcp-filter-options">
              <button
                className={`mcp-filter-option ${filters.enabled === '' ? 'active' : ''}`}
                onClick={() => handleFilterChange('enabled', '')}
              >
                All States
                <span className="mcp-filter-count-badge">
                  {Array.isArray(servers) ? servers.length : 0}
                </span>
              </button>
              <button
                className={`mcp-filter-option mcp-enabled ${filters.enabled === 'true' ? 'active' : ''}`}
                onClick={() => handleFilterChange('enabled', 'true')}
                disabled={!filterCounts.enabled || filterCounts.enabled.true === 0}
              >
                <span className="mcp-state-indicator">✓</span>
                Enabled
                {filterCounts.enabled && filterCounts.enabled.true > 0 && (
                  <span className="mcp-filter-count-badge">
                    {filterCounts.enabled.true}
                  </span>
                )}
              </button>
              <button
                className={`mcp-filter-option mcp-disabled ${filters.enabled === 'false' ? 'active' : ''}`}
                onClick={() => handleFilterChange('enabled', 'false')}
                disabled={!filterCounts.enabled || filterCounts.enabled.false === 0}
              >
                <span className="mcp-state-indicator">✗</span>
                Disabled
                {filterCounts.enabled && filterCounts.enabled.false > 0 && (
                  <span className="mcp-filter-count-badge">
                    {filterCounts.enabled.false}
                  </span>
                )}
              </button>
            </div>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="mcp-filter-actions">
          <button 
            className="mcp-filter-action-btn mcp-clear-btn"
            onClick={clearFilters}
            disabled={!hasActiveFilters}
          >
            <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
              <path d="M4 4l8 8M12 4l-8 8" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
            </svg>
            Clear All Filters
          </button>
          <div className="mcp-filter-summary">
            Showing <strong>{Array.isArray(servers) ? servers.filter(s => {
              let matches = true;
              if (filters.status && s.status !== filters.status) matches = false;
              if (filters.transport && s.transport !== filters.transport) matches = false;
              if (filters.enabled !== '' && s.is_enabled !== (filters.enabled === 'true')) matches = false;
              if (filters.search) {
                const searchLower = filters.search.toLowerCase();
                matches = matches && (
                  s.name?.toLowerCase().includes(searchLower) ||
                  s.description?.toLowerCase().includes(searchLower) ||
                  s.base_url?.toLowerCase().includes(searchLower) ||
                  s.vendor?.toLowerCase().includes(searchLower)
                );
              }
              return matches;
            }).length : 0}</strong> of <strong>{Array.isArray(servers) ? servers.length : 0}</strong> servers
          </div>
        </div>
      </div>
    </div>
  );
};

export default MCPServerFilters;