import BaseApiClient from './baseApiClient';

/**
 * Agents API Client
 * Handles agent-related operations including CRUD, health, metrics, and deployment
 */
class AgentsApi extends BaseApiClient {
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

  // Agent Query APIs
  async queryAgent(agentId, queryData) {
    const response = await this.post(`/agents/${agentId}/query`, queryData);
    return response.json();
  }

  async getAgentQueryHistory(agentId, filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);
    if (filters.status) params.append('status', filters.status);

    const endpoint = `/agents/${agentId}/query-history${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getAgentQueryStats(agentId) {
    const response = await this.get(`/agents/${agentId}/query-stats`);
    return response.json();
  }
}

const agentsApi = new AgentsApi();
export default agentsApi;