import React, { useState, useEffect } from 'react';
import { useAuth } from '../../AuthContext';
import apiClient from '../../api';
import CreateMCPServerModal from './CreateMCPServerModal';
import MCPServerCard from './MCPServerCard';
import MCPServerFilters from './MCPServerFilters';
import { LoadingState, ErrorMessage, EmptyState } from '../common';
import './MCPServerManagement.css';

const MCPServerManagement = ({ organizationId }) => {
  const { user } = useAuth();
  const [servers, setServers] = useState([]);
  const [filteredServers, setFilteredServers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [filters, setFilters] = useState({
    status: '',
    transport: '',
    enabled: '',
    search: ''
  });

  useEffect(() => {
    if (organizationId) {
      loadMCPServers();
    }
  }, [organizationId]);

  useEffect(() => {
    applyFilters();
  }, [servers, filters]);

  const loadMCPServers = async () => {
    try {
      setLoading(true);
      setError(null);
      
      if (!organizationId) {
        setError('No organization selected');
        return;
      }
      
      console.log('Loading MCP servers for organization:', organizationId);
      const data = await apiClient.mcp.getMCPServersForOrganization(organizationId);
      console.log('MCP servers loaded:', data);
      console.log('Data type:', typeof data, 'Is array:', Array.isArray(data));
      
      // Ensure we set an array
      const serversArray = Array.isArray(data) ? data : [];
      setServers(serversArray);
    } catch (err) {
      const errorMsg = err.response?.data?.detail || err.message || 'Failed to load MCP servers';
      setError(`Failed to load MCP servers: ${errorMsg}`);
      console.error('Error loading MCP servers:', err);
      console.error('Error details:', {
        status: err.response?.status,
        statusText: err.response?.statusText,
        data: err.response?.data
      });
    } finally {
      setLoading(false);
    }
  };

  const applyFilters = () => {
    // Ensure servers is an array before filtering
    const serversArray = Array.isArray(servers) ? servers : [];
    let filtered = serversArray;

    if (filters.status) {
      filtered = filtered.filter(server => server.status === filters.status);
    }

    if (filters.transport) {
      filtered = filtered.filter(server => server.transport === filters.transport);
    }

    if (filters.enabled !== '') {
      const isEnabled = filters.enabled === 'true';
      filtered = filtered.filter(server => server.is_enabled === isEnabled);
    }

    if (filters.search) {
      const searchLower = filters.search.toLowerCase();
      filtered = filtered.filter(server =>
        server.name.toLowerCase().includes(searchLower) ||
        server.description?.toLowerCase().includes(searchLower) ||
        server.base_url.toLowerCase().includes(searchLower) ||
        server.vendor?.toLowerCase().includes(searchLower)
      );
    }

    setFilteredServers(filtered);
  };

  const handleServerCreated = (newServer) => {
    setServers(prev => {
      const prevArray = Array.isArray(prev) ? prev : [];
      return [...prevArray, newServer];
    });
    setShowCreateModal(false);
  };

  const handleServerUpdated = (updatedServer) => {
    setServers(prev => {
      const prevArray = Array.isArray(prev) ? prev : [];
      return prevArray.map(server => 
        server.id === updatedServer.id ? updatedServer : server
      );
    });
  };

  const handleServerDeleted = (serverId) => {
    setServers(prev => {
      const prevArray = Array.isArray(prev) ? prev : [];
      return prevArray.filter(server => server.id !== serverId);
    });
  };

  const handleConnectionTest = async (serverId) => {
    try {
      const result = await apiClient.mcp.testMCPServerConnection(serverId);
      
      if (result.success) {
        // Refresh the server to get updated status
        const updatedServer = await apiClient.mcp.getMCPServer(serverId);
        handleServerUpdated(updatedServer);
      }
      
      return result;
    } catch (err) {
      console.error('Connection test failed:', err);
      throw err;
    }
  };

  const handleToolDiscovery = async (serverId) => {
    try {
      const discoveredTools = await apiClient.mcp.discoverMCPTools(serverId);
      
      // Refresh the server to get updated tool count
      const updatedServer = await apiClient.mcp.getMCPServer(serverId);
      handleServerUpdated(updatedServer);
      
      return discoveredTools;
    } catch (err) {
      console.error('Tool discovery failed:', err);
      throw err;
    }
  };

  const getServerStats = () => {
    // Ensure servers is an array before processing
    const serversArray = Array.isArray(servers) ? servers : [];
    
    const totalServers = serversArray.length;
    const connectedServers = serversArray.filter(s => s.status === 'connected').length;
    const enabledServers = serversArray.filter(s => s.is_enabled).length;
    const totalTools = serversArray.reduce((sum, s) => sum + (s.discovered_tool_count || 0), 0);

    return {
      totalServers,
      connectedServers,
      enabledServers,
      totalTools
    };
  };

  if (loading) {
    return <LoadingState message="Loading MCP servers..." />;
  }

  if (error) {
    return (
      <div className="mcp-server-management">
        <div className="mcp-management-header">
          <div className="mcp-header-content">
            <h2>MCP Server Management</h2>
            <p>Manage Model Context Protocol (MCP) servers and discover tools</p>
          </div>
        </div>
        <ErrorMessage 
          message={error} 
          onRetry={loadMCPServers}
        />
        <div className="debug-info">
          <details>
            <summary>Debug Information</summary>
            <pre>
              Organization ID: {organizationId || 'Not provided'}
              User: {user?.email || 'Not authenticated'}
            </pre>
          </details>
        </div>
      </div>
    );
  }

  const stats = getServerStats();

  return (
    <div className="mcp-server-management">
      <div className="mcp-management-header">
        <div className="mcp-header-content">
          <h2>MCP Server Management</h2>
          <p>Manage Model Context Protocol (MCP) servers and discover tools</p>
        </div>
        <button 
          className="btn btn-primary"
          onClick={() => setShowCreateModal(true)}
        >
          Add MCP Server
        </button>
      </div>

      <div className="mcp-stats-overview">
        <div className="stat-card">
          <div className="stat-value">{stats.totalServers}</div>
          <div className="stat-label">Total Servers</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.connectedServers}</div>
          <div className="stat-label">Connected</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.enabledServers}</div>
          <div className="stat-label">Enabled</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{stats.totalTools}</div>
          <div className="stat-label">Tools Discovered</div>
        </div>
      </div>

      <MCPServerFilters 
        filters={filters}
        onFiltersChange={setFilters}
        servers={servers}
      />

      {filteredServers.length === 0 ? (
        <EmptyState
          icon="🔌"
          title="No MCP servers found"
          description={
            (Array.isArray(servers) ? servers : []).length === 0 
              ? "Add your first MCP server to start discovering tools"
              : "No servers match your current filters"
          }
          action={
            (Array.isArray(servers) ? servers : []).length === 0 ? {
              label: "Add MCP Server",
              onClick: () => setShowCreateModal(true)
            } : {
              label: "Clear Filters",
              onClick: () => setFilters({
                status: '',
                transport: '',
                enabled: '',
                search: ''
              })
            }
          }
        />
      ) : (
        <div className="mcp-servers-grid">
          {filteredServers.map((server, index) => (
            <MCPServerCard
              key={server.id || `server-${index}`}
              server={server}
              onUpdate={handleServerUpdated}
              onDelete={handleServerDeleted}
              onTestConnection={handleConnectionTest}
              onDiscoverTools={handleToolDiscovery}
            />
          ))}
        </div>
      )}

      {showCreateModal && (
        <CreateMCPServerModal
          organizationId={organizationId}
          onClose={() => setShowCreateModal(false)}
          onServerCreated={handleServerCreated}
        />
      )}
    </div>
  );
};

export default MCPServerManagement;