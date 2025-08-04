import keycloak from './keycloak';

// HTTP client with automatic token injection
class ApiClient {
  constructor(baseURL = 'http://localhost:3001/api') {
    this.baseURL = baseURL;
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    
    // Get the current token
    const token = keycloak.token;
    
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    // Add authorization header if token exists
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    try {
      const response = await fetch(url, config);
      
      // Handle 401 errors by refreshing token
      if (response.status === 401 && keycloak.authenticated) {
        try {
          await keycloak.updateToken(30);
          // Retry with new token
          config.headers.Authorization = `Bearer ${keycloak.token}`;
          return await fetch(url, config);
        } catch (refreshError) {
          // Token refresh failed, redirect to login
          keycloak.login();
          throw new Error('Authentication failed');
        }
      }

      return response;
    } catch (error) {
      console.error('API request failed:', error);
      throw error;
    }
  }

  async get(endpoint, options = {}) {
    return this.request(endpoint, { ...options, method: 'GET' });
  }

  async post(endpoint, data, options = {}) {
    return this.request(endpoint, {
      ...options,
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async put(endpoint, data, options = {}) {
    return this.request(endpoint, {
      ...options,
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async delete(endpoint, options = {}) {
    return this.request(endpoint, { ...options, method: 'DELETE' });
  }

  // Health check endpoint
  async healthCheck() {
    // Health endpoint is at root level, not under /api
    const url = `${this.baseURL.replace('/api', '')}/health`;
    const response = await fetch(url);
    return response.json();
  }

  // User info endpoint
  async getUserInfo() {
    const response = await this.get('/user/me');
    return response.json();
  }

  // Users API
  async getCurrentUser() {
    const response = await this.get('/users/me');
    return response.json();
  }

  async updateCurrentUser(userData) {
    const response = await this.put('/users/me', userData);
    return response.json();
  }

  async getUserOrganizations(userId = 'me') {
    const endpoint = userId === 'me' ? '/users/me/organizations' : `/users/${userId}/organizations`;
    const response = await this.get(endpoint);
    return response.json();
  }

  // Organizations API
  async getOrganizations() {
    try {
      const response = await this.get('/organizations');
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      
      // Ensure we always return an array
      return Array.isArray(data) ? data : [];
    } catch (error) {
      console.error('Failed to fetch organizations:', error);
      // Return empty array on error
      return [];
    }
  }

  async getOrganization(organizationId) {
    const response = await this.get(`/organizations/${organizationId}`);
    return response.json();
  }

  async createOrganization(organizationData) {
    const response = await this.post('/organizations', organizationData);
    return response.json();
  }

  async updateOrganization(organizationId, organizationData) {
    const response = await this.put(`/organizations/${organizationId}`, organizationData);
    return response.json();
  }

  async deleteOrganization(organizationId) {
    const response = await this.delete(`/organizations/${organizationId}`);
    return response.status === 204;
  }

  // Organization Members API
  async getOrganizationMembers(organizationId) {
    try {
      const response = await this.get(`/organizations/${organizationId}/members`);
      
      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }
      
      const data = await response.json();
      
      // Ensure we always return an array
      return Array.isArray(data) ? data : [];
    } catch (error) {
      console.error('Failed to fetch organization members:', error);
      // Return empty array on error
      return [];
    }
  }

  async addOrganizationMember(organizationId, userId, role = 'member') {
    const response = await this.post(`/organizations/${organizationId}/members/${userId}?role=${role}`);
    return response.json();
  }

  async updateOrganizationMemberRole(organizationId, userId, role) {
    const response = await this.put(`/organizations/${organizationId}/members/${userId}`, { role });
    return response.json();
  }

  async removeOrganizationMember(organizationId, userId) {
    const response = await this.delete(`/organizations/${organizationId}/members/${userId}`);
    return response.status === 204;
  }

  async inviteToOrganization(organizationId, email, role = 'member') {
    const response = await this.post(`/organizations/${organizationId}/invite`, { email, role });
    return response.json();
  }

  // Agents API
  async getAgents(filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.organization_id) params.append('organization_id', filters.organization_id);
    if (filters.agent_type) params.append('agent_type', filters.agent_type);
    if (filters.status) params.append('status', filters.status);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/agents${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getAgent(agentId) {
    const response = await this.get(`/agents/${agentId}`);
    return response.json();
  }

  async createAgent(agentData) {
    const response = await this.post('/agents', agentData);
    return response.json();
  }

  async updateAgent(agentId, agentData) {
    const response = await this.put(`/agents/${agentId}`, agentData);
    return response.json();
  }

  async deleteAgent(agentId) {
    const response = await this.delete(`/agents/${agentId}`);
    return response.status === 204;
  }

  async getAgentHealth(agentId) {
    const response = await this.get(`/agents/${agentId}/health`);
    return response.json();
  }

  async getAgentMetrics(agentId) {
    const response = await this.get(`/agents/${agentId}/metrics`);
    return response.json();
  }

  async deployAgent(agentId, deploymentData) {
    const response = await this.post(`/agents/${agentId}/deploy`, deploymentData);
    return response.json();
  }

  async updateAgentStatus(agentId, statusData) {
    const response = await this.request(`/agents/${agentId}/status`, {
      method: 'PATCH',
      body: JSON.stringify(statusData),
    });
    return response.json();
  }

  // Inference Backends API
  async getInferenceBackends(filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.organization_id) params.append('organization_id', filters.organization_id);
    if (filters.backend_type) params.append('backend_type', filters.backend_type);
    if (filters.status) params.append('status', filters.status);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/inference-backends${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getInferenceBackend(backendId) {
    const response = await this.get(`/inference-backends/${backendId}`);
    return response.json();
  }

  async createInferenceBackend(backendData) {
    const response = await this.post('/inference-backends', backendData);
    return response.json();
  }

  async updateInferenceBackend(backendId, backendData) {
    const response = await this.put(`/inference-backends/${backendId}`, backendData);
    return response.json();
  }

  async deleteInferenceBackend(backendId) {
    const response = await this.delete(`/inference-backends/${backendId}`);
    return response.status === 204;
  }

  async getBackendHealth(backendId) {
    const response = await this.get(`/inference-backends/${backendId}/health`);
    return response.json();
  }

  async getBackendMetrics(backendId) {
    const response = await this.get(`/inference-backends/${backendId}/metrics`);
    return response.json();
  }

  // Users search and management
  async searchUsers(searchQuery, filters = {}) {
    const params = new URLSearchParams();
    params.append('search', searchQuery);
    
    if (filters.organization_id) params.append('organization_id', filters.organization_id);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const response = await this.post(`/users/search?${params.toString()}`);
    return response.json();
  }

  async getUsers(filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);
    if (filters.search) params.append('search', filters.search);
    if (filters.organization_id) params.append('organization_id', filters.organization_id);

    const endpoint = `/users${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getUser(userId) {
    const response = await this.get(`/users/${userId}`);
    return response.json();
  }

  async createUser(userData) {
    const response = await this.post('/users', userData);
    return response.json();
  }

  async updateUser(userId, userData) {
    const response = await this.put(`/users/${userId}`, userData);
    return response.json();
  }

  async deleteUser(userId) {
    const response = await this.delete(`/users/${userId}`);
    return response.status === 204;
  }

  // Projects API
  async getProjects(organizationId, filters = {}) {
    const params = new URLSearchParams();
    params.append('organization_id', organizationId);
    
    if (filters.status_filter) params.append('status_filter', filters.status_filter);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/projects?${params.toString()}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getProject(projectId, options = {}) {
    const params = new URLSearchParams();
    
    if (options.include_agents) params.append('include_agents', options.include_agents);
    if (options.include_resources) params.append('include_resources', options.include_resources);

    const endpoint = `/projects/${projectId}${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async createProject(organizationId, projectData) {
    const params = new URLSearchParams();
    params.append('organization_id', organizationId);
    
    const response = await this.post(`/projects?${params.toString()}`, projectData);
    return response.json();
  }

  async updateProject(projectId, projectData) {
    const response = await this.put(`/projects/${projectId}`, projectData);
    return response.json();
  }

  async deleteProject(projectId) {
    const response = await this.delete(`/projects/${projectId}`);
    return response.status === 204;
  }

  async startProject(projectId) {
    const response = await this.post(`/projects/${projectId}/start`);
    return response.json();
  }

  async stopProject(projectId) {
    const response = await this.post(`/projects/${projectId}/stop`);
    return response.json();
  }

  async getProjectHealth(projectId) {
    const response = await this.get(`/projects/${projectId}/health`);
    return response.json();
  }

  // Project Templates API
  async getProjectTemplates(filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.template_type) params.append('template_type', filters.template_type);
    if (filters.category) params.append('category', filters.category);
    if (filters.is_public !== undefined) params.append('is_public', filters.is_public);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/project-templates${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getProjectTemplate(templateId) {
    const response = await this.get(`/project-templates/${templateId}`);
    return response.json();
  }

  async createProjectTemplate(templateData) {
    console.log('API: Creating template with data:', templateData);
    
    try {
      const response = await this.post('/project-templates', templateData);
      console.log('API: Response status:', response.status);
      
      if (!response.ok) {
        let errorMessage = `HTTP error! status: ${response.status}`;
        try {
          const errorData = await response.json();
          console.log('API: Error response data:', errorData);
          errorMessage = errorData.detail || errorMessage;
        } catch (parseError) {
          console.log('API: Could not parse error response');
        }
        throw new Error(errorMessage);
      }
      
      const result = await response.json();
      console.log('API: Success response data:', result);
      return result;
    } catch (error) {
      console.error('API: createProjectTemplate failed:', error);
      throw error;
    }
  }

  async updateProjectTemplate(templateId, templateData) {
    const response = await this.put(`/project-templates/${templateId}`, templateData);
    return response.json();
  }

  async deleteProjectTemplate(templateId) {
    const response = await this.delete(`/project-templates/${templateId}`);
    return response.status === 204;
  }

  async getProjectTemplateBySlug(slug) {
    const response = await this.get(`/project-templates/slug/${slug}`);
    return response.json();
  }

  async getTemplateUsage(templateId) {
    const response = await this.get(`/project-templates/${templateId}/usage`);
    return response.json();
  }

  async getTemplateTypes() {
    const response = await this.get('/project-templates/types');
    return response.json();
  }

  // Project Agents API
  async getProjectAgents(projectId, filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.include_agent_details !== undefined) params.append('include_agent_details', filters.include_agent_details);
    if (filters.is_active !== undefined) params.append('is_active', filters.is_active);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/projects/${projectId}/agents/${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getProjectAgent(projectId, agentAssignmentId) {
    const response = await this.get(`/projects/${projectId}/agents/${agentAssignmentId}`);
    return response.json();
  }

  async assignAgentToProject(projectId, agentData) {
    const response = await this.post(`/projects/${projectId}/agents/`, agentData);
    return response.json();
  }

  async updateProjectAgent(projectId, agentAssignmentId, updateData) {
    const response = await this.put(`/projects/${projectId}/agents/${agentAssignmentId}`, updateData);
    return response.json();
  }

  async removeAgentFromProject(projectId, agentAssignmentId) {
    const response = await this.delete(`/projects/${projectId}/agents/${agentAssignmentId}`);
    return response.status === 204;
  }

  async activateProjectAgent(projectId, agentAssignmentId) {
    const response = await this.post(`/projects/${projectId}/agents/${agentAssignmentId}/activate`);
    return response.json();
  }

  async deactivateProjectAgent(projectId, agentAssignmentId) {
    const response = await this.post(`/projects/${projectId}/agents/${agentAssignmentId}/deactivate`);
    return response.json();
  }

  async getProjectAgentStats(projectId, agentAssignmentId) {
    const response = await this.get(`/projects/${projectId}/agents/${agentAssignmentId}/stats`);
    return response.json();
  }

  // Project Resources API
  async getProjectResources(projectId, filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.resource_type) params.append('resource_type', filters.resource_type);
    if (filters.status_filter) params.append('status_filter', filters.status_filter);
    if (filters.is_active !== undefined) params.append('is_active', filters.is_active);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/projects/${projectId}/resources/${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getProjectResource(projectId, resourceId) {
    const response = await this.get(`/projects/${projectId}/resources/${resourceId}`);
    return response.json();
  }

  async createProjectResource(projectId, resourceData) {
    const response = await this.post(`/projects/${projectId}/resources/`, resourceData);
    return response.json();
  }

  async updateProjectResource(projectId, resourceId, updateData) {
    const response = await this.put(`/projects/${projectId}/resources/${resourceId}`, updateData);
    return response.json();
  }

  async deleteProjectResource(projectId, resourceId) {
    const response = await this.delete(`/projects/${projectId}/resources/${resourceId}`);
    return response.status === 204;
  }

  async performResourceHealthCheck(projectId, resourceId) {
    const response = await this.post(`/projects/${projectId}/resources/${resourceId}/health-check`);
    return response.json();
  }

  async getResourceStats(projectId, resourceId) {
    const response = await this.get(`/projects/${projectId}/resources/${resourceId}/stats`);
    return response.json();
  }

  async getResourceTypes(projectId) {
    const response = await this.get(`/projects/${projectId}/resources/types`);
    return response.json();
  }

  // Inference Backend Configuration API (Unified endpoints)
  async getBackendConfig(backendId) {
    const response = await this.get(`/inference-backends/${backendId}/config`);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Configuration not found' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async createBackendConfig(backendId, configData) {
    const response = await this.post(`/inference-backends/${backendId}/config`, configData);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to create configuration' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async updateBackendConfig(backendId, configData) {
    const response = await this.put(`/inference-backends/${backendId}/config`, configData);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to update configuration' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async deleteBackendConfig(backendId) {
    const response = await this.delete(`/inference-backends/${backendId}/config`);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to delete configuration' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.status === 204;
  }

  // Legacy/specific backend config methods (all use unified endpoint)
  async createDummyConfig(backendId, configData) {
    return this.createBackendConfig(backendId, configData);
  }

  async getDummyConfig(backendId) {
    return this.getBackendConfig(backendId);
  }

  async updateDummyConfig(backendId, configData) {
    return this.updateBackendConfig(backendId, configData);
  }

  // Specific backend config methods
  async getOllamaConfig(backendId) {
    return this.getBackendConfig(backendId);
  }

  async updateOllamaConfig(backendId, configData) {
    return this.updateBackendConfig(backendId, configData);
  }

  async getOpenAIConfig(backendId) {
    return this.getBackendConfig(backendId);
  }

  async updateOpenAIConfig(backendId, configData) {
    return this.updateBackendConfig(backendId, configData);
  }

  async getDeepSeekConfig(backendId) {
    return this.getBackendConfig(backendId);
  }

  async updateDeepSeekConfig(backendId, configData) {
    return this.updateBackendConfig(backendId, configData);
  }

  async getGeminiConfig(backendId) {
    return this.getBackendConfig(backendId);
  }

  async updateGeminiConfig(backendId, configData) {
    return this.updateBackendConfig(backendId, configData);
  }

  async getGrokConfig(backendId) {
    return this.getBackendConfig(backendId);
  }

  async updateGrokConfig(backendId, configData) {
    return this.updateBackendConfig(backendId, configData);
  }

  async getAnthropicConfig(backendId) {
    return this.getBackendConfig(backendId);
  }

  async updateAnthropicConfig(backendId, configData) {
    return this.updateBackendConfig(backendId, configData);
  }

  // Agent Query API
  async queryAgent(agentId, queryData) {
    const response = await this.post(`/agents/${agentId}/query`, queryData);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to query agent' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async queryAgentStream(agentId, queryData) {
    const response = await this.post(`/agents/${agentId}/query-stream`, queryData);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to query agent' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async getAgentQueryHistory(agentId, filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.limit) params.append('limit', filters.limit);
    if (filters.offset) params.append('offset', filters.offset);

    const endpoint = `/agents/${agentId}/query-history${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to get query history' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async getAgentQueryStats(agentId) {
    const response = await this.get(`/agents/${agentId}/query-stats`);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to get query stats' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  // Tools API
  async getTools(filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.organization_id) params.append('organization_id', filters.organization_id);
    if (filters.tool_type) params.append('tool_type', filters.tool_type);
    if (filters.category) params.append('category', filters.category);
    if (filters.status) params.append('status', filters.status);
    if (filters.is_enabled !== undefined) params.append('is_enabled', filters.is_enabled);
    if (filters.is_public !== undefined) params.append('is_public', filters.is_public);
    if (filters.search) params.append('search', filters.search);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/tools${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to get tools' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async getTool(toolId) {
    const response = await this.get(`/tools/${toolId}`);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Tool not found' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async createTool(toolData) {
    const response = await this.post('/tools', toolData);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to create tool' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async updateTool(toolId, toolData) {
    const response = await this.put(`/tools/${toolId}`, toolData);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to update tool' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async deleteTool(toolId) {
    const response = await this.delete(`/tools/${toolId}`);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to delete tool' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.status === 204;
  }

  // Agent Tools API
  async getAgentToolAssignments(filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.agent_id) params.append('agent_id', filters.agent_id);
    if (filters.tool_id) params.append('tool_id', filters.tool_id);
    if (filters.organization_id) params.append('organization_id', filters.organization_id);
    if (filters.is_enabled !== undefined) params.append('is_enabled', filters.is_enabled);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/agent-tools${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to get agent tool assignments' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async getAgentToolAssignment(assignmentId) {
    const response = await this.get(`/agent-tools/${assignmentId}`);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Assignment not found' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async assignToolToAgent(assignmentData) {
    const response = await this.post('/agent-tools', assignmentData);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to assign tool to agent' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async updateAgentToolAssignment(assignmentId, assignmentData) {
    const response = await this.put(`/agent-tools/${assignmentId}`, assignmentData);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to update agent tool assignment' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async removeToolFromAgent(assignmentId) {
    const response = await this.delete(`/agent-tools/${assignmentId}`);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to remove tool from agent' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.status === 204;
  }

  async getAgentTools(agentId, filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.is_enabled !== undefined) params.append('is_enabled', filters.is_enabled);

    const endpoint = `/agent-tools/agents/${agentId}/tools${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to get agent tools' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }

  async getToolAgents(toolId, filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.organization_id) params.append('organization_id', filters.organization_id);
    if (filters.is_enabled !== undefined) params.append('is_enabled', filters.is_enabled);

    const endpoint = `/agent-tools/tools/${toolId}/agents${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    if (!response.ok) {
      const errorData = await response.json().catch(() => ({ detail: 'Failed to get tool agents' }));
      const error = new Error(errorData.detail || `HTTP ${response.status}`);
      error.status = response.status;
      throw error;
    }
    return response.json();
  }
}

// Export a singleton instance
export const apiClient = new ApiClient();

// Export helper functions for common patterns
export const withAuth = (apiCall) => {
  return async (...args) => {
    if (!keycloak.authenticated) {
      keycloak.login();
      return;
    }
    return apiCall(...args);
  };
};

export default ApiClient;
