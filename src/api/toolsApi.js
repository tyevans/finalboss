import BaseApiClient from './baseApiClient';

/**
 * Tools API Client
 * Handles tools, agent tools, project tools, MCP servers, and tool execution
 * 
 * Note: When filtering by organization_id, global tools (without organization_id) 
 * are included by default unless include_global is explicitly set to false.
 */
class ToolsApi extends BaseApiClient {
  // Tools API
  async getTools(filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.organization_id) params.append('organization_id', filters.organization_id);
    if (filters.tool_type) params.append('tool_type', filters.tool_type);
    if (filters.category) params.append('category', filters.category);
    if (filters.is_active !== undefined) params.append('is_active', filters.is_active);
    if (filters.is_enabled !== undefined) params.append('is_enabled', filters.is_enabled);
    if (filters.status) params.append('status', filters.status);
    if (filters.search) params.append('search', filters.search);
    // Include global tools by default when filtering by organization
    if (filters.include_global !== undefined) params.append('include_global', filters.include_global);
    else if (filters.organization_id) params.append('include_global', 'true');
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/tools/${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getTool(toolId) {
    const response = await this.get(`/tools/${toolId}`);
    return response.json();
  }

  async createTool(toolData) {
    const response = await this.post('/tools/', toolData);
    return response.json();
  }

  async updateTool(toolId, toolData) {
    const response = await this.put(`/tools/${toolId}`, toolData);
    return response.json();
  }

  async deleteTool(toolId) {
    const response = await this.delete(`/tools/${toolId}`);
    return response.status === 204;
  }

  async testTool(toolId, testInput) {
    const response = await this.post(`/tools/${toolId}/test`, testInput);
    return response.json();
  }

  // Agent Tools API
  async getAgentTools(agentId, filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.is_enabled !== undefined) params.append('is_enabled', filters.is_enabled);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/agents/${agentId}/tools/${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getAgentTool(agentId, toolLinkId) {
    const response = await this.get(`/agents/${agentId}/tools/${toolLinkId}`);
    return response.json();
  }

  async linkToolToAgent(agentId, toolLinkData) {
    // Use the agent-tools router endpoint with agent_id in the body
    const data = {
      ...toolLinkData,
      agent_id: agentId
    };
    const response = await this.post(`/agent-tools/`, data);
    return response.json();
  }

  async updateAgentTool(agentId, toolLinkId, updateData) {
    // Use the agent-tools router endpoint with assignment ID
    const response = await this.put(`/agent-tools/${toolLinkId}`, updateData);
    return response.json();
  }

  async unlinkToolFromAgent(agentId, toolLinkId) {
    // Use the agent-tools router endpoint with assignment ID
    const response = await this.delete(`/agent-tools/${toolLinkId}`);
    return response.status === 204;
  }

  // Project Tools API
  async getProjectTools(projectId, filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.tool_id) params.append('tool_id', filters.tool_id);
    if (filters.is_enabled !== undefined) params.append('is_enabled', filters.is_enabled);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/projects/${projectId}/tools/${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getProjectTool(projectId, toolLinkId) {
    const response = await this.get(`/projects/${projectId}/tools/${toolLinkId}`);
    return response.json();
  }

  async linkToolToProject(projectId, toolLinkData) {
    const response = await this.post(`/projects/${projectId}/tools/`, toolLinkData);
    return response.json();
  }

  async updateProjectTool(projectId, toolLinkId, updateData) {
    const response = await this.put(`/projects/${projectId}/tools/${toolLinkId}`, updateData);
    return response.json();
  }

  async unlinkToolFromProject(projectId, toolLinkId) {
    const response = await this.delete(`/projects/${projectId}/tools/${toolLinkId}`);
    return response.status === 204;
  }

  // Tool Execution API
  async executeTool(toolId, executionData) {
    const response = await this.post(`/tools/${toolId}/execute`, executionData);
    return response.json();
  }

  async getToolExecutionStatus(executionId) {
    const response = await this.get(`/tool-execution/${executionId}/status`);
    return response.json();
  }

  async getToolExecutionResult(executionId) {
    const response = await this.get(`/tool-execution/${executionId}/result`);
    return response.json();
  }
}

const toolsApi = new ToolsApi();
export default toolsApi;