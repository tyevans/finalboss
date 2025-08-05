import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';
import { LoadingState, EmptyState, ErrorMessage } from '../common';
import ToolsHeader from './ToolsHeader';
import ToolsFilters from './ToolsFilters';
import ToolsGrid from './ToolsGrid';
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

  useEffect(() => {
    if (currentOrganization) {
      loadTools();
    }
  }, [currentOrganization, searchTerm, filterCategory, filterType, filterStatus]);

  const loadTools = async () => {
    setLoading(true);
    setError(null);

    try {
      const filters = {
        limit: 100
      };

      // Don't pass organization_id - let backend handle implicit filtering
      // Backend will automatically include:
      // 1. Tools from user's organizations 
      // 2. Global/public tools (is_public = true)
      
      if (searchTerm) filters.search = searchTerm;
      if (filterCategory) filters.category = filterCategory;
      if (filterType) filters.tool_type = filterType;
      if (filterStatus) filters.status = filterStatus;

      const toolsData = await apiClient.getTools(filters);
      setTools(toolsData);
    } catch (err) {
      console.error('Failed to load tools:', err);
      setError(err.message || 'Failed to load tools');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteTool = async (toolId) => {
    if (!window.confirm('Are you sure you want to delete this tool?')) {
      return;
    }

    try {
      await apiClient.deleteTool(toolId);
      setTools(prev => prev.filter(tool => tool.id !== toolId));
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
          <ToolsGrid
            tools={tools}
            onViewTool={handleViewTool}
            onEditTool={handleEditTool}
            onDeleteTool={handleDeleteTool}
          />
        )}
      </div>
    </div>
  );
};

export default ToolsManagement;
