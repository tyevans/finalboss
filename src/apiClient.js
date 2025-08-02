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
    const response = await this.get('/health');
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
