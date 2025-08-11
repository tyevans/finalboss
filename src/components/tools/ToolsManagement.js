import React, { useState, useEffect, useMemo, useCallback } from 'react';
import apiClient from '../../api';
import { LoadingState, EmptyState, ErrorMessage } from '../common';
import ToolsHeader from './ToolsHeader';
import ToolsFilters from './ToolsFilters';
import ToolsGrid from './ToolsGrid';
import ToolsList from './ToolsList';
import ToolCardCompact from './ToolCardCompact';
import ToolsViewToggle from './ToolsViewToggle';
import ToolsPagination from './ToolsPagination';
import ToolsBulkActions from './ToolsBulkActions';
import './ToolsManagement.css';

const ToolsManagement = ({ currentOrganization }) => {
  const [tools, setTools] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterCategory, setFilterCategory] = useState('');
  const [filterType, setFilterType] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [viewMode, setViewMode] = useState('list'); // 'grid', 'list', 'compact'
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage, setItemsPerPage] = useState(25);
  const [selectedTools, setSelectedTools] = useState([]);
  const [totalTools, setTotalTools] = useState(0);

  const loadTools = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const filters = {
        limit: itemsPerPage,
        offset: (currentPage - 1) * itemsPerPage,
        organization_id: currentOrganization.id,
        include_global: true // Include both organization tools and global tools
      };
      
      if (searchTerm) filters.search = searchTerm;
      if (filterCategory) filters.category = filterCategory;
      if (filterType) filters.tool_type = filterType;
      if (filterStatus) filters.status = filterStatus;

      const response = await apiClient.tools.getTools(filters);
      
      // Handle both array response and paginated response
      if (Array.isArray(response)) {
        setTools(response);
        setTotalTools(response.length);
      } else {
        setTools(response.items || response.data || []);
        setTotalTools(response.total || response.count || 0);
      }
    } catch (err) {
      console.error('Failed to load tools:', err);
      setError(err.message || 'Failed to load tools');
    } finally {
      setLoading(false);
    }
  }, [currentOrganization, searchTerm, filterCategory, filterType, filterStatus, currentPage, itemsPerPage]);

  useEffect(() => {
    if (currentOrganization) {
      loadTools();
    }
  }, [currentOrganization, loadTools]);

  useEffect(() => {
    // Reset to first page when filters change
    setCurrentPage(1);
  }, [searchTerm, filterCategory, filterType, filterStatus]);

  // Clear selection when page changes
  useEffect(() => {
    setSelectedTools([]);
  }, [currentPage]);

  const handleDeleteTool = async (toolId) => {
    if (!window.confirm('Are you sure you want to delete this tool?')) {
      return;
    }

    try {
      await apiClient.tools.deleteTool(toolId);
      setTools(prev => prev.filter(tool => tool.id !== toolId));
      setTotalTools(prev => prev - 1);
      setSelectedTools(prev => prev.filter(id => id !== toolId));
    } catch (err) {
      console.error('Failed to delete tool:', err);
      setError(err.message || 'Failed to delete tool');
    }
  };

  const handleCreateTool = () => {
    setShowCreateForm(true);
  };

  const handleViewTool = (tool) => {
    // TODO: Implement view tool functionality
    console.log('View tool:', tool);
  };

  const handleEditTool = (tool) => {
    // TODO: Implement edit tool functionality
    console.log('Edit tool:', tool);
  };

  const handleSelectTool = useCallback((toolId, selected) => {
    setSelectedTools(prev => {
      if (selected) {
        return [...prev, toolId];
      } else {
        return prev.filter(id => id !== toolId);
      }
    });
  }, []);

  const handleSelectAll = useCallback((selected) => {
    if (selected) {
      setSelectedTools(tools.map(tool => tool.id));
    } else {
      setSelectedTools([]);
    }
  }, [tools]);

  const handleBulkDelete = async () => {
    if (!window.confirm(`Are you sure you want to delete ${selectedTools.length} tools?`)) {
      return;
    }

    try {
      await Promise.all(selectedTools.map(id => apiClient.tools.deleteTool(id)));
      setTools(prev => prev.filter(tool => !selectedTools.includes(tool.id)));
      setTotalTools(prev => prev - selectedTools.length);
      setSelectedTools([]);
    } catch (err) {
      console.error('Failed to delete tools:', err);
      setError(err.message || 'Failed to delete tools');
    }
  };

  const handleBulkExport = () => {
    // TODO: Implement bulk export
    console.log('Export tools:', selectedTools);
  };

  const handleBulkStatusChange = async (status) => {
    try {
      await Promise.all(
        selectedTools.map(id => 
          apiClient.tools.updateTool(id, { status })
        )
      );
      setTools(prev => 
        prev.map(tool => 
          selectedTools.includes(tool.id) 
            ? { ...tool, status }
            : tool
        )
      );
      setSelectedTools([]);
    } catch (err) {
      console.error('Failed to update tool status:', err);
      setError(err.message || 'Failed to update tool status');
    }
  };

  const handlePageChange = (page) => {
    setCurrentPage(page);
  };

  const handleItemsPerPageChange = (items) => {
    setItemsPerPage(items);
    setCurrentPage(1);
  };

  const totalPages = Math.ceil(totalTools / itemsPerPage);

  if (!currentOrganization) {
    return (
      <div className="main-content">
        <div className="container">
          <EmptyState
            icon="🔧"
            title="Select an Organization"
            description="Choose an organization to manage its tools."
          />
        </div>
      </div>
    );
  }

  return (
    <div className="main-content">
      <div className="container">
        <ToolsHeader 
          currentOrganization={currentOrganization}
          onCreateTool={handleCreateTool}
        />

        <ToolsFilters
          searchTerm={searchTerm}
          setSearchTerm={setSearchTerm}
          filterCategory={filterCategory}
          setFilterCategory={setFilterCategory}
          filterType={filterType}
          setFilterType={setFilterType}
          filterStatus={filterStatus}
          setFilterStatus={setFilterStatus}
          onRefresh={loadTools}
          loading={loading}
        />

        <ErrorMessage message={error} />

        {loading ? (
          <LoadingState message="Loading tools..." />
        ) : tools.length === 0 ? (
          <EmptyState
            icon="🔧"
            title="No Tools Found"
            description={
              searchTerm || filterCategory || filterType || filterStatus
                ? 'No tools match your current filters.'
                : 'Create your first tool to get started.'
            }
            actionButton={
              <button 
                className="btn btn-primary"
                onClick={handleCreateTool}
              >
                Create First Tool
              </button>
            }
          />
        ) : (
          <>
            <ToolsViewToggle
              currentView={viewMode}
              onViewChange={setViewMode}
              toolCount={totalTools}
            />
            
            <ToolsBulkActions
              selectedCount={selectedTools.length}
              onBulkDelete={handleBulkDelete}
              onBulkExport={handleBulkExport}
              onBulkStatusChange={handleBulkStatusChange}
              onClearSelection={() => setSelectedTools([])}
            />
            
            {viewMode === 'list' && (
              <ToolsList
                tools={tools}
                onViewTool={handleViewTool}
                onEditTool={handleEditTool}
                onDeleteTool={handleDeleteTool}
                selectedTools={selectedTools}
                onSelectTool={handleSelectTool}
                onSelectAll={handleSelectAll}
                enableBulkActions={true}
              />
            )}
            
            {viewMode === 'grid' && (
              <ToolsGrid
                tools={tools}
                onViewTool={handleViewTool}
                onEditTool={handleEditTool}
                onDeleteTool={handleDeleteTool}
              />
            )}
            
            {viewMode === 'compact' && (
              <div className="tools-compact-grid">
                {tools.map(tool => (
                  <ToolCardCompact
                    key={tool.id}
                    tool={tool}
                    onView={handleViewTool}
                    onEdit={handleEditTool}
                    onDelete={handleDeleteTool}
                    selected={selectedTools.includes(tool.id)}
                    onSelect={handleSelectTool}
                  />
                ))}
              </div>
            )}
            
            {totalPages > 1 && (
              <ToolsPagination
                currentPage={currentPage}
                totalPages={totalPages}
                totalItems={totalTools}
                itemsPerPage={itemsPerPage}
                onPageChange={handlePageChange}
                onItemsPerPageChange={handleItemsPerPageChange}
              />
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default ToolsManagement;
