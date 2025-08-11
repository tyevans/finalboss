import React, { useState } from 'react';
import apiClient from '../../api';

const CreateMCPServerModal = ({ organizationId, onClose, onServerCreated }) => {
  const [formData, setFormData] = useState({
    name: '',
    slug: '',
    description: '',
    base_url: '',
    transport: 'http',
    auth_type: 'none',
    auth_config: {},
    timeout_seconds: 30,
    max_retries: 3,
    retry_delay_seconds: 5,
    health_check_interval_seconds: 300,
    supports_tools: true,
    supports_resources: false,
    supports_prompts: false,
    auto_discover_tools: true,
    is_enabled: true,
    vendor: ''
  });

  const [authDetails, setAuthDetails] = useState({
    api_key: '',
    bearer_token: '',
    username: '',
    password: '',
    custom_headers: {}
  });

  const [transportConfig, setTransportConfig] = useState({
    // HTTP/WebSocket/SSE
    port: '8080',
    path: '/mcp',
    use_tls: false,
    
    // Docker
    image: '',
    environment_vars: {},
    command: ''
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState(null);

  const handleInputChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));

    // Auto-generate slug from name
    if (name === 'name') {
      const slug = value.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
      setFormData(prev => ({ ...prev, slug }));
    }
  };

  const handleAuthChange = (e) => {
    const { name, value } = e.target;
    setAuthDetails(prev => ({
      ...prev,
      [name]: value
    }));
  };

  const handleTransportConfigChange = (e) => {
    const { name, value, type, checked } = e.target;
    setTransportConfig(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const buildAuthConfig = () => {
    const authType = formData.auth_type;
    
    if (authType === 'none') return {};
    
    const config = {};
    
    switch (authType) {
      case 'api_key':
        config.api_key = authDetails.api_key;
        break;
      case 'bearer_token':
        config.token = authDetails.bearer_token;
        break;
      case 'basic':
        config.username = authDetails.username;
        config.password = authDetails.password;
        break;
      case 'oauth2':
        // OAuth2 would require more complex setup
        config.client_id = authDetails.client_id || '';
        config.client_secret = authDetails.client_secret || '';
        break;
      case 'custom':
        config.headers = authDetails.custom_headers;
        break;
    }
    
    return config;
  };

  const validateForm = () => {
    if (!formData.name.trim()) return 'Server name is required';
    if (!formData.slug.trim()) return 'Server slug is required';
    
    // Transport-specific validation
    if (formData.transport === 'docker') {
      if (!transportConfig.image.trim()) return 'Docker image is required for Docker transport';
    } else {
      if (!formData.base_url.trim()) return 'Base URL is required';
      
      // URL validation for network transports
      try {
        new URL(formData.base_url);
      } catch {
        return 'Please enter a valid URL';
      }
    }
    
    // Auth validation
    if (formData.auth_type === 'api_key' && !authDetails.api_key.trim()) {
      return 'API key is required for API key authentication';
    }
    
    if (formData.auth_type === 'bearer_token' && !authDetails.bearer_token.trim()) {
      return 'Bearer token is required for bearer token authentication';
    }
    
    if (formData.auth_type === 'basic') {
      if (!authDetails.username.trim()) return 'Username is required for basic authentication';
      if (!authDetails.password.trim()) return 'Password is required for basic authentication';
    }
    
    return null;
  };

  const handleTestConnection = async () => {
    const validationError = validateForm();
    if (validationError) {
      setError(validationError);
      return;
    }

    setTesting(true);
    setTestResult(null);
    
    try {
      // Create a temporary server config for testing
      const tempServerData = {
        ...formData,
        organization_id: organizationId,
        auth_config: buildAuthConfig(),
        transport_config: transportConfig
      };
      
      // Create the server temporarily
      const tempServer = await apiClient.mcp.createMCPServer(tempServerData);
      
      try {
        // Test the connection
        const result = await apiClient.mcp.testMCPServerConnection(tempServer.id);
        setTestResult(result);
        
        // Delete the temporary server
        await apiClient.mcp.deleteMCPServer(tempServer.id);
      } catch (testError) {
        // Delete the temporary server even if test fails
        await apiClient.mcp.deleteMCPServer(tempServer.id);
        throw testError;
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

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    const validationError = validateForm();
    if (validationError) {
      setError(validationError);
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const serverData = {
        ...formData,
        organization_id: organizationId,
        auth_config: buildAuthConfig(),
        transport_config: transportConfig
      };

      const newServer = await apiClient.mcp.createMCPServer(serverData);
      onServerCreated(newServer);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create MCP server');
    } finally {
      setLoading(false);
    }
  };

  const renderAuthFields = () => {
    switch (formData.auth_type) {
      case 'api_key':
        return (
          <div className="form-group">
            <label>API Key *</label>
            <input
              type="password"
              name="api_key"
              value={authDetails.api_key}
              onChange={handleAuthChange}
              placeholder="Enter your API key"
              required
            />
          </div>
        );
      
      case 'bearer_token':
        return (
          <div className="form-group">
            <label>Bearer Token *</label>
            <input
              type="password"
              name="bearer_token"
              value={authDetails.bearer_token}
              onChange={handleAuthChange}
              placeholder="Enter your bearer token"
              required
            />
          </div>
        );
      
      case 'basic':
        return (
          <>
            <div className="form-group">
              <label>Username *</label>
              <input
                type="text"
                name="username"
                value={authDetails.username}
                onChange={handleAuthChange}
                placeholder="Enter username"
                required
              />
            </div>
            <div className="form-group">
              <label>Password *</label>
              <input
                type="password"
                name="password"
                value={authDetails.password}
                onChange={handleAuthChange}
                placeholder="Enter password"
                required
              />
            </div>
          </>
        );
      
      default:
        return null;
    }
  };

  const renderTransportSpecificFields = () => {
    const transport = formData.transport;

    switch (transport) {
      case 'http':
      case 'websocket':
      case 'sse':
        return (
          <div className="transport-config">
            <h4>Network Configuration</h4>
            <div className="form-row">
              <div className="form-group">
                <label>Port</label>
                <input
                  type="number"
                  name="port"
                  value={transportConfig.port}
                  onChange={handleTransportConfigChange}
                  placeholder="8080"
                />
              </div>
              
              <div className="form-group">
                <label>Path</label>
                <input
                  type="text"
                  name="path"
                  value={transportConfig.path}
                  onChange={handleTransportConfigChange}
                  placeholder="/mcp"
                />
              </div>
            </div>
            
            <div className="form-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="use_tls"
                  checked={transportConfig.use_tls}
                  onChange={handleTransportConfigChange}
                />
                Use TLS/SSL
              </label>
            </div>
          </div>
        );

      case 'docker':
        return (
          <div className="transport-config">
            <h4>Docker Configuration</h4>
            <div className="form-group">
              <label>Docker Image *</label>
              <input
                type="text"
                name="image"
                value={transportConfig.image}
                onChange={handleTransportConfigChange}
                placeholder="registry.com/mcp-server:latest"
                required
              />
              <small>Full Docker image name with registry and tag</small>
            </div>
            
            <div className="form-group">
              <label>Command (Optional)</label>
              <input
                type="text"
                name="command"
                value={transportConfig.command}
                onChange={handleTransportConfigChange}
                placeholder="npm start"
              />
              <small>Override the default container command if needed</small>
            </div>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content large" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <h2>Add MCP Server</h2>
          <button className="modal-close" onClick={onClose}>&times;</button>
        </div>

        <form onSubmit={handleSubmit} className="modal-body">
          <div className="form-section">
            <h3>Basic Information</h3>
            
            <div className="form-row">
              <div className="form-group">
                <label>Server Name *</label>
                <input
                  type="text"
                  name="name"
                  value={formData.name}
                  onChange={handleInputChange}
                  placeholder="e.g., GitHub Tools Server"
                  required
                />
              </div>
              
              <div className="form-group">
                <label>Slug *</label>
                <input
                  type="text"
                  name="slug"
                  value={formData.slug}
                  onChange={handleInputChange}
                  placeholder="github-tools-server"
                  required
                />
                <small>URL-friendly identifier (auto-generated from name)</small>
              </div>
            </div>

            <div className="form-group">
              <label>Description</label>
              <textarea
                name="description"
                value={formData.description}
                onChange={handleInputChange}
                placeholder="Brief description of what this server provides"
                rows={3}
              />
            </div>

            <div className="form-group">
              <label>Vendor</label>
              <input
                type="text"
                name="vendor"
                value={formData.vendor}
                onChange={handleInputChange}
                placeholder="e.g., GitHub, OpenAI, Anthropic"
              />
            </div>
          </div>

          <div className="form-section">
            <h3>Connection Settings</h3>
            
            <div className="form-row">
              {formData.transport !== 'docker' && (
                <div className="form-group">
                  <label>Base URL *</label>
                  <input
                    type="url"
                    name="base_url"
                    value={formData.base_url}
                    onChange={handleInputChange}
                    placeholder="https://api.example.com/mcp"
                    required
                  />
                </div>
              )}
              
              <div className="form-group">
                <label>Transport</label>
                <select
                  name="transport"
                  value={formData.transport}
                  onChange={handleInputChange}
                >
                  <option value="http">HTTP</option>
                  <option value="websocket">WebSocket</option>
                  <option value="docker">Docker</option>
                  <option value="sse">Server-Sent Events</option>
                </select>
              </div>
            </div>

            <div className="form-row">
              <div className="form-group">
                <label>Timeout (seconds)</label>
                <input
                  type="number"
                  name="timeout_seconds"
                  value={formData.timeout_seconds}
                  onChange={handleInputChange}
                  min="1"
                  max="300"
                />
              </div>
              
              <div className="form-group">
                <label>Max Retries</label>
                <input
                  type="number"
                  name="max_retries"
                  value={formData.max_retries}
                  onChange={handleInputChange}
                  min="0"
                  max="10"
                />
              </div>
            </div>

            {renderTransportSpecificFields()}
          </div>

          <div className="form-section">
            <h3>Authentication</h3>
            
            <div className="form-group">
              <label>Authentication Type</label>
              <select
                name="auth_type"
                value={formData.auth_type}
                onChange={handleInputChange}
              >
                <option value="none">No Authentication</option>
                <option value="api_key">API Key</option>
                <option value="bearer_token">Bearer Token</option>
                <option value="basic">Basic Authentication</option>
                <option value="oauth2">OAuth2</option>
                <option value="custom">Custom</option>
              </select>
            </div>

            {renderAuthFields()}
          </div>

          <div className="form-section">
            <h3>Capabilities</h3>
            
            <div className="checkbox-group">
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="supports_tools"
                  checked={formData.supports_tools}
                  onChange={handleInputChange}
                />
                Supports Tools
              </label>
              
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="supports_resources"
                  checked={formData.supports_resources}
                  onChange={handleInputChange}
                />
                Supports Resources
              </label>
              
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="supports_prompts"
                  checked={formData.supports_prompts}
                  onChange={handleInputChange}
                />
                Supports Prompts
              </label>
              
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="auto_discover_tools"
                  checked={formData.auto_discover_tools}
                  onChange={handleInputChange}
                />
                Auto-discover Tools
              </label>
              
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  name="is_enabled"
                  checked={formData.is_enabled}
                  onChange={handleInputChange}
                />
                Enable Server
              </label>
            </div>
          </div>

          {testResult && (
            <div className={`test-result ${testResult.success ? 'success' : 'error'}`}>
              <div className="test-result-header">
                <span className="test-result-icon">
                  {testResult.success ? '✅' : '❌'}
                </span>
                <span className="test-result-message">{testResult.message}</span>
              </div>
              
              {testResult.success && testResult.server_info && (
                <div className="test-result-details">
                  <small>
                    Response time: {testResult.response_time_ms}ms | 
                    Transport: {testResult.server_info.transport} |
                    Supports tools: {testResult.server_info.supports_tools ? 'Yes' : 'No'}
                  </small>
                </div>
              )}
            </div>
          )}

          {error && (
            <div className="error-message">
              {error}
            </div>
          )}
        </form>

        <div className="modal-footer">
          <button 
            type="button" 
            className="btn btn-secondary"
            onClick={onClose}
            disabled={loading || testing}
          >
            Cancel
          </button>
          
          <button 
            type="button"
            className={`btn btn-outline ${testing ? 'loading' : ''}`}
            onClick={handleTestConnection}
            disabled={loading || testing}
          >
            {testing ? 'Testing...' : 'Test Connection'}
          </button>
          
          <button 
            type="submit"
            className={`btn btn-primary ${loading ? 'loading' : ''}`}
            onClick={handleSubmit}
            disabled={loading || testing}
          >
            {loading ? 'Creating...' : 'Create Server'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default CreateMCPServerModal;