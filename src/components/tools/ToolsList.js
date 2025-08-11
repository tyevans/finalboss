import React, { useState } from 'react';
import { formatCategory, formatType, formatDate, getCategoryColor } from '../../utils/toolUtils';
import './ToolsList.css';

const ToolsList = ({ 
  tools, 
  onViewTool, 
  onEditTool, 
  onDeleteTool,
  selectedTools = [],
  onSelectTool,
  onSelectAll,
  enableBulkActions = false 
}) => {
  const [sortField, setSortField] = useState('name');
  const [sortDirection, setSortDirection] = useState('asc');

  const handleSort = (field) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      setSortField(field);
      setSortDirection('asc');
    }
  };

  const sortedTools = [...tools].sort((a, b) => {
    let aVal = a[sortField];
    let bVal = b[sortField];
    
    if (sortField === 'created_at' || sortField === 'last_used_at') {
      aVal = aVal ? new Date(aVal).getTime() : 0;
      bVal = bVal ? new Date(bVal).getTime() : 0;
    }
    
    if (aVal < bVal) return sortDirection === 'asc' ? -1 : 1;
    if (aVal > bVal) return sortDirection === 'asc' ? 1 : -1;
    return 0;
  });

  const allSelected = tools.length > 0 && selectedTools.length === tools.length;
  const someSelected = selectedTools.length > 0 && selectedTools.length < tools.length;

  return (
    <div className="tools-list">
      <table className="tools-table">
        <thead>
          <tr>
            {enableBulkActions && (
              <th className="checkbox-column">
                <input
                  type="checkbox"
                  checked={allSelected}
                  indeterminate={someSelected}
                  onChange={(e) => onSelectAll && onSelectAll(e.target.checked)}
                  className="bulk-checkbox"
                />
              </th>
            )}
            <th 
              className="sortable" 
              onClick={() => handleSort('name')}
            >
              <div className="th-content">
                <span>Tool Name</span>
                {sortField === 'name' && (
                  <span className="sort-indicator">
                    {sortDirection === 'asc' ? '↑' : '↓'}
                  </span>
                )}
              </div>
            </th>
            <th 
              className="sortable" 
              onClick={() => handleSort('category')}
            >
              <div className="th-content">
                <span>Category</span>
                {sortField === 'category' && (
                  <span className="sort-indicator">
                    {sortDirection === 'asc' ? '↑' : '↓'}
                  </span>
                )}
              </div>
            </th>
            <th 
              className="sortable" 
              onClick={() => handleSort('tool_type')}
            >
              <div className="th-content">
                <span>Type</span>
                {sortField === 'tool_type' && (
                  <span className="sort-indicator">
                    {sortDirection === 'asc' ? '↑' : '↓'}
                  </span>
                )}
              </div>
            </th>
            <th 
              className="sortable" 
              onClick={() => handleSort('status')}
            >
              <div className="th-content">
                <span>Status</span>
                {sortField === 'status' && (
                  <span className="sort-indicator">
                    {sortDirection === 'asc' ? '↑' : '↓'}
                  </span>
                )}
              </div>
            </th>
            <th 
              className="sortable" 
              onClick={() => handleSort('total_uses')}
            >
              <div className="th-content">
                <span>Uses</span>
                {sortField === 'total_uses' && (
                  <span className="sort-indicator">
                    {sortDirection === 'asc' ? '↑' : '↓'}
                  </span>
                )}
              </div>
            </th>
            <th 
              className="sortable" 
              onClick={() => handleSort('success_rate')}
            >
              <div className="th-content">
                <span>Success</span>
                {sortField === 'success_rate' && (
                  <span className="sort-indicator">
                    {sortDirection === 'asc' ? '↑' : '↓'}
                  </span>
                )}
              </div>
            </th>
            <th 
              className="sortable" 
              onClick={() => handleSort('last_used_at')}
            >
              <div className="th-content">
                <span>Last Used</span>
                {sortField === 'last_used_at' && (
                  <span className="sort-indicator">
                    {sortDirection === 'asc' ? '↑' : '↓'}
                  </span>
                )}
              </div>
            </th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {sortedTools.map(tool => (
            <tr 
              key={tool.id}
              className={selectedTools.includes(tool.id) ? 'selected' : ''}
            >
              {enableBulkActions && (
                <td className="checkbox-column">
                  <input
                    type="checkbox"
                    checked={selectedTools.includes(tool.id)}
                    onChange={(e) => onSelectTool && onSelectTool(tool.id, e.target.checked)}
                    className="row-checkbox"
                  />
                </td>
              )}
              <td className="tool-name-cell">
                <div className="tool-name-content">
                  <span className="tool-name">{tool.name}</span>
                  <span className="tool-slug">{tool.slug}</span>
                  {tool.description && (
                    <span className="tool-description-preview" title={tool.description}>
                      {tool.description}
                    </span>
                  )}
                </div>
              </td>
              <td>
                <span 
                  className="tool-category-badge"
                  style={{ 
                    backgroundColor: `${getCategoryColor(tool.category)}20`,
                    color: getCategoryColor(tool.category),
                    borderColor: `${getCategoryColor(tool.category)}40`
                  }}
                >
                  {formatCategory(tool.category)}
                </span>
              </td>
              <td>
                <span className="tool-type-badge">
                  {formatType(tool.tool_type)}
                </span>
              </td>
              <td>
                <span className={`status-badge status-${tool.status}`}>
                  {tool.status}
                </span>
              </td>
              <td className="numeric-cell">
                {tool.total_uses || 0}
              </td>
              <td className="numeric-cell">
                {tool.total_uses > 0 
                  ? `${(tool.success_rate * 100).toFixed(1)}%`
                  : '-'
                }
              </td>
              <td className="date-cell">
                {tool.last_used_at ? formatDate(tool.last_used_at) : 'Never'}
              </td>
              <td className="actions-cell">
                <div className="action-buttons">
                  <button
                    className="action-btn view-btn"
                    onClick={() => onViewTool && onViewTool(tool)}
                    title="View Details"
                  >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/>
                      <circle cx="12" cy="12" r="3"/>
                    </svg>
                  </button>
                  <button
                    className="action-btn edit-btn"
                    onClick={() => onEditTool && onEditTool(tool)}
                    title="Edit Tool"
                  >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                      <path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/>
                      <path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/>
                    </svg>
                  </button>
                  <button
                    className="action-btn delete-btn"
                    onClick={() => onDeleteTool && onDeleteTool(tool.id)}
                    title="Delete Tool"
                  >
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                      <polyline points="3 6 5 6 21 6"/>
                      <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>
                    </svg>
                  </button>
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      
      {tools.length === 0 && (
        <div className="empty-table">
          <p>No tools found</p>
        </div>
      )}
    </div>
  );
};

export default ToolsList;