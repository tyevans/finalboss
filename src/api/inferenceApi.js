import BaseApiClient from './baseApiClient';

/**
 * Inference API Client
 * Handles inference backends, configurations, and agent queries
 */
class InferenceApi extends BaseApiClient {
  // Inference Backends API
  async getInferenceBackends(filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.organization_id) params.append('organization_id', filters.organization_id);
    if (filters.backend_type) params.append('backend_type', filters.backend_type);
    if (filters.is_active !== undefined) params.append('is_active', filters.is_active);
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

  async testInferenceBackend(backendId, testData) {
    const response = await this.post(`/inference-backends/${backendId}/test`, testData);
    return response.json();
  }

  // Inference Backend Configuration API
  // Note: These use the nested route structure under inference-backends
  async getBackendConfig(backendId) {
    const response = await this.get(`/inference-backends/${backendId}/config`);
    return response.json();
  }

  async createBackendConfig(backendId, configData) {
    const response = await this.post(`/inference-backends/${backendId}/config`, configData);
    return response.json();
  }

  async updateBackendConfig(backendId, configData) {
    const response = await this.put(`/inference-backends/${backendId}/config`, configData);
    return response.json();
  }

  async deleteBackendConfig(backendId) {
    const response = await this.delete(`/inference-backends/${backendId}/config`);
    return response.status === 204;
  }

  // Note: testBackendConfig endpoint is not yet implemented on the backend
  // async testBackendConfig(backendId, testData) {
  //   const response = await this.post(`/inference-backends/${backendId}/config/test`, testData);
  //   return response.json();
  // }

  // Agent Query API - using the nested route structure under agents
  async getAgentQueries(filters = {}) {
    if (!filters.agent_id) {
      throw new Error('agent_id is required for getAgentQueries');
    }
    
    const params = new URLSearchParams();
    if (filters.limit) params.append('limit', filters.limit);
    if (filters.offset) params.append('offset', filters.offset);
    if (filters.status) params.append('status', filters.status);

    const endpoint = `/agents/${filters.agent_id}/query-history${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getAgentQuery(queryId) {
    const response = await this.get(`/agent-queries/${queryId}`);
    return response.json();
  }

  async createAgentQuery(queryData) {
    if (!queryData.agent_id) {
      throw new Error('agent_id is required for createAgentQuery');
    }
    
    const agentId = queryData.agent_id;
    // Remove agent_id from the body since it's in the URL
    const { agent_id, ...requestData } = queryData;
    
    const response = await this.post(`/agents/${agentId}/query`, requestData);
    return response.json();
  }

  async updateAgentQuery(queryId, queryData) {
    const response = await this.put(`/agent-queries/${queryId}`, queryData);
    return response.json();
  }

  async deleteAgentQuery(queryId) {
    const response = await this.delete(`/agent-queries/${queryId}`);
    return response.status === 204;
  }

  async getQueryStats(queryId) {
    const response = await this.get(`/agent-queries/${queryId}/stats`);
    return response.json();
  }
}

const inferenceApi = new InferenceApi();
export default inferenceApi;