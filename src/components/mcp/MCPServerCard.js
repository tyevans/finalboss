import React, { useState } from 'react';
import apiClient from '../../api';
import MCPServerDetailsModal from './MCPServerDetailsModal';
import ToolDiscoveryModal from './ToolDiscoveryModal';

const MCPServerCard = ({ 
  server, 
  onUpdate, 
  onDelete, 
  onTestConnection, 
  onDiscoverTools 
}) => {
  const [showDetails, setShowDetails] = useState(false);
  const [showToolDiscovery, setShowToolDiscovery] = useState(false);
  const [testing, setTesting] = useState(false);
  const [discovering, setDiscovering] = useState(false);
  const [testResult, setTestResult] = useState(null);

  const getStatusColor = (status) => {
    const colors = {
      'connected': 'var(--color-success)',
      'connecting': 'var(--color-warning)', 
      'disconnected': 'var(--text-muted)',
      'error': 'var(--color-error)',
      'configuring': 'var(--color-info)',
      'disabled': 'var(--text-muted)'
    };
    return colors[status] || colors.disconnected;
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

  const handleTestConnection = async () => {
    setTesting(true);
    setTestResult(null);
    
    try {
      const result = await onTestConnection(server.id);
      setTestResult(result);
      
      if (result.success) {
        // Show success briefly
        setTimeout(() => setTestResult(null), 3000);
      }
    } catch (error) {
      setTestResult({
        success: false,
        message: error.response?.data?.detail || 'Connection test failed'
      });
    } finally {
      setTesting(false);
    }
  };

  const handleDiscoverTools = async () => {
    setDiscovering(true);
    
    try {
      const tools = await onDiscoverTools(server.id);
      setShowToolDiscovery(true);
    } catch (error) {
      console.error('Tool discovery failed:', error);
      // Could show error toast here
    } finally {
      setDiscovering(false);
    }
  };

  const handleToggleEnabled = async () => {
    try {
      const updatedServer = await apiClient.mcp.updateMCPServer(server.id, {
        is_enabled: !server.is_enabled
      });
      onUpdate(updatedServer);
    } catch (error) {
      console.error('Failed to update server status:', error);
    }
  };

  const handleDelete = async () => {
    if (window.confirm(`Are you sure you want to delete the MCP server "${server.name}"? This action cannot be undone.`)) {
      try {
        await apiClient.mcp.deleteMCPServer(server.id);
        onDelete(server.id);
      } catch (error) {
        console.error('Failed to delete server:', error);
      }
    }
  };

  const formatLastConnected = (dateString) => {
    if (!dateString) return 'Never';
    
    const date = new Date(dateString);
    const now = new Date();
    const diffMinutes = Math.floor((now - date) / (1000 * 60));
    
    if (diffMinutes < 1) return 'Just now';
    if (diffMinutes < 60) return `${diffMinutes}m ago`;
    if (diffMinutes < 1440) return `${Math.floor(diffMinutes / 60)}h ago`;
    return `${Math.floor(diffMinutes / 1440)}d ago`;
  };

  const getDockerImage = (server) => {
    // Try root level transport_config first, then server_metadata
    const transportConfig = server.transport_config || server.server_metadata?.transport_config;
    
    if (transportConfig?.image) {
      return transportConfig.image;
    }
    return 'Not configured';
  };

  const getDockerCommand = (server) => {
    // Try root level transport_config first, then server_metadata
    const transportConfig = server.transport_config || server.server_metadata?.transport_config;
    
    if (transportConfig?.command) {
      return transportConfig.command;
    }
    return null;
  };

  return (
    <div className={`mcp-server-card ${!server.is_enabled ? 'disabled' : ''}`}>
      <div className="mcp-card-header">
        <div className="mcp-server-info">
          <div className="mcp-server-name">
            <span className="transport-icon">{getTransportIcon(server.transport)}</span>
            <h3>{server.name}</h3>
            <div 
              className="status-indicator"
              style={{ backgroundColor: getStatusColor(server.status) }}
              title={`Status: ${server.status}`}
            />
          </div>
          {server.description && (
            <p className="mcp-server-description">{server.description}</p>
          )}
        </div>
        
        <div className="mcp-card-actions">
          <button
            className="btn btn-icon"
            onClick={() => setShowDetails(true)}
            title="View details"
          >
            ℹ️
          </button>
          <button
            className={`btn btn-icon ${server.is_enabled ? 'enabled' : 'disabled'}`}
            onClick={handleToggleEnabled}
            title={server.is_enabled ? 'Disable server' : 'Enable server'}
          >
            {server.is_enabled ? '✅' : '⏸️'}
          </button>
          <button
            className="btn btn-icon btn-danger"
            onClick={handleDelete}
            title="Delete server"
          >
            🗑️
          </button>
        </div>
      </div>

      <div className="mcp-server-details">
        {server.transport === 'docker' ? (
          // Docker-specific details
          <>
            <div key="image" className="detail-item">
              <span className="label">Docker Image:</span>
              <span className="value">{getDockerImage(server)}</span>
            </div>
            
            <div key="transport" className="detail-item">
              <span className="label">Transport:</span>
              <span className="value">{server.transport}</span>
            </div>
            
            {getDockerCommand(server) && (
              <div key="command" className="detail-item">
                <span className="label">Command:</span>
                <span className="value">{getDockerCommand(server)}</span>
              </div>
            )}
            
            {server.vendor && (
              <div key="vendor" className="detail-item">
                <span className="label">Vendor:</span>
                <span className="value">{server.vendor}</span>
              </div>
            )}
          </>
        ) : (
          // Network transport details (HTTP, WebSocket, SSE)
          <>
            <div key="url" className="detail-item">
              <span className="label">URL:</span>
              <span className="value">{server.base_url}</span>
            </div>
            
            <div key="transport" className="detail-item">
              <span className="label">Transport:</span>
              <span className="value">{server.transport}</span>
            </div>
            
            {server.vendor && (
              <div key="vendor" className="detail-item">
                <span className="label">Vendor:</span>
                <span className="value">{server.vendor}</span>
              </div>
            )}
          </>
        )}
        
        <div key="tools" className="detail-item">
          <span className="label">Tools:</span>
          <span className="value">{server.discovered_tool_count}</span>
        </div>
        
        <div key="last-connected" className="detail-item">
          <span className="label">Last Connected:</span>
          <span className="value">{formatLastConnected(server.last_connected_at)}</span>
        </div>
      </div>

      {server.status === 'connected' && server.is_enabled && (
        <div className="mcp-server-stats">
          <div key="success-rate" className="stat">
            <span className="stat-value">{server.success_rate ? server.success_rate.toFixed(1) : 0}%</span>
            <span className="stat-label">Success Rate</span>
          </div>
          <div key="total-requests" className="stat">
            <span className="stat-value">{server.total_requests}</span>
            <span className="stat-label">Requests</span>
          </div>
        </div>
      )}

      {testResult && (
        <div className={`connection-test-result ${testResult.success ? 'success' : 'error'}`}>
          <div className="test-result-content">
            <span className="test-result-icon">
              {testResult.success ? '✅' : '❌'}
            </span>
            <span className="test-result-message">{testResult.message}</span>
            {testResult.success && testResult.response_time_ms && (
              <span className="test-result-time">
                ({testResult.response_time_ms}ms)
              </span>
            )}
          </div>
        </div>
      )}

      <div className="mcp-card-footer">
        <button
          className={`btn btn-secondary ${testing ? 'loading' : ''}`}
          onClick={handleTestConnection}
          disabled={testing || !server.is_enabled}
        >
          {testing ? 'Testing...' : 'Test Connection'}
        </button>
        
        <button
          className={`btn btn-primary ${discovering ? 'loading' : ''}`}
          onClick={handleDiscoverTools}
          disabled={discovering || !server.is_enabled || server.status !== 'connected'}
        >
          {discovering ? 'Discovering...' : 'Discover Tools'}
        </button>
      </div>

      {showDetails && (
        <MCPServerDetailsModal
          server={server}
          onClose={() => setShowDetails(false)}
          onUpdate={onUpdate}
        />
      )}

      {showToolDiscovery && (
        <ToolDiscoveryModal
          server={server}
          onClose={() => setShowToolDiscovery(false)}
        />
      )}
    </div>
  );
};

export default MCPServerCard;