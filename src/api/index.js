import BaseApiClient from './baseApiClient';
import usersApi from './usersApi';
import organizationsApi from './organizationsApi';
import agentsApi from './agentsApi';
import projectsApi from './projectsApi';
import toolsApi from './toolsApi';
import inferenceApi from './inferenceApi';
import chatApi from './chatApi';
import { mcpApi } from './mcpApi';

/**
 * Unified API Client
 * Combines all domain-specific API clients into a single interface
 * 
 * PREFERRED USAGE:
 * - Use domain-specific clients: apiClient.users.getCurrentUser()
 * - Or direct methods: apiClient.getCurrentUser() (legacy compatibility)
 * 
 * NEW MODULAR STRUCTURE:
 * - apiClient.users.*     - User operations
 * - apiClient.organizations.* - Organization operations  
 * - apiClient.agents.*    - Agent operations
 * - apiClient.projects.*  - Project operations
 * - apiClient.tools.*     - Tool operations
 * - apiClient.inference.* - Inference backend operations
 * - apiClient.chat.*      - Chat and MCP server operations
 */
class ApiClient extends BaseApiClient {
  constructor(baseURL = 'http://localhost:3001/api') {
    super(baseURL);
    
    // Initialize domain-specific API clients
    this.users = usersApi;
    this.organizations = organizationsApi;
    this.agents = agentsApi;
    this.projects = projectsApi;
    this.tools = toolsApi;
    this.inference = inferenceApi;
    this.chat = chatApi;
    this.mcp = mcpApi;
    
    // Set the base client for MCP API
    this.mcp.setClient(this);
  }

  // LEGACY COMPATIBILITY METHODS - DEPRECATED
  // Use domain-specific clients instead for better code organization

  // Most frequently used legacy methods
  async getCurrentUser() { return this.users.getCurrentUser(); }
  async getUserOrganizations(userId = 'me') { return this.users.getUserOrganizations(userId); }
  
  async getOrganizations() { return this.organizations.getOrganizations(); }
  async getOrganization(organizationId) { return this.organizations.getOrganization(organizationId); }
  async getOrganizationMembers(organizationId) { return this.organizations.getOrganizationMembers(organizationId); }
  
  async getAgents(filters = {}) { return this.agents.getAgents(filters); }
  async getAgent(agentId) { return this.agents.getAgent(agentId); }
  async createAgent(agentData) { return this.agents.createAgent(agentData); }
  async updateAgent(agentId, agentData) { return this.agents.updateAgent(agentId, agentData); }
  async deleteAgent(agentId) { return this.agents.deleteAgent(agentId); }
  
  async getProjects(organizationId, filters = {}) { return this.projects.getProjects(organizationId, filters); }
  async getProject(projectId, options = {}) { return this.projects.getProject(projectId, options); }
  async createProject(organizationId, projectData) { return this.projects.createProject(organizationId, projectData); }
  async updateProject(projectId, projectData) { return this.projects.updateProject(projectId, projectData); }
  async deleteProject(projectId) { return this.projects.deleteProject(projectId); }
  async getProjectHealth(projectId) { return this.projects.getProjectHealth(projectId); }
  
  async getTools(filters = {}) { return this.tools.getTools(filters); }
  async getTool(toolId) { return this.tools.getTool(toolId); }
  
  // Agent Tools API
  async getAgentTools(agentId, filters = {}) { return this.tools.getAgentTools(agentId, filters); }
  async getAgentTool(agentId, toolLinkId) { return this.tools.getAgentTool(agentId, toolLinkId); }
  async linkToolToAgent(agentId, toolLinkData) { return this.tools.linkToolToAgent(agentId, toolLinkData); }
  async updateAgentTool(agentId, toolLinkId, updateData) { return this.tools.updateAgentTool(agentId, toolLinkId, updateData); }
  async unlinkToolFromAgent(agentId, toolLinkId) { return this.tools.unlinkToolFromAgent(agentId, toolLinkId); }
  
  async getInferenceBackends(filters = {}) { return this.inference.getInferenceBackends(filters); }
  async getInferenceBackend(backendId) { return this.inference.getInferenceBackend(backendId); }
  async createInferenceBackend(backendData) { return this.inference.createInferenceBackend(backendData); }
  async updateInferenceBackend(backendId, backendData) { return this.inference.updateInferenceBackend(backendId, backendData); }
  async deleteInferenceBackend(backendId) { return this.inference.deleteInferenceBackend(backendId); }
  
  async getBackendConfigs(organizationId, filters = {}) { return this.inference.getBackendConfigs(organizationId, filters); }
  async getBackendConfig(configId) { return this.inference.getBackendConfig(configId); }
  async createBackendConfig(configData) { return this.inference.createBackendConfig(configData); }
  
  async getChatSessions(filters = {}) { return this.chat.getChatSessions(filters); }
  async createChatSession(sessionData) { return this.chat.createChatSession(sessionData); }
  async createChatMessage(sessionId, messageData) { return this.chat.createChatMessage(sessionId, messageData); }
  
  async getMCPServers(filters = {}) { return this.chat.getMCPServers(filters); }

  // For methods not listed here, use the domain-specific clients:
  // apiClient.users.*, apiClient.organizations.*, etc.
}

// Create and export the singleton instance
const apiClient = new ApiClient();

export default apiClient;
export { ApiClient };