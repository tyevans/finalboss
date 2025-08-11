const MCP_ENDPOINTS = {
  servers: '/mcp-servers',
  server: (id) => `/mcp-servers/${id}`,
  test: (id) => `/mcp-servers/${id}/test`,
  discover: (id) => `/mcp-servers/${id}/discover-tools`,
  tools: (id) => `/mcp-servers/${id}/tools`,
  status: (id) => `/mcp-servers/${id}/status`
};

export const mcpApi = {
  // Set the base client - this will be set by the main API client
  _client: null,
  
  setClient(client) {
    this._client = client;
  },

  // MCP Server Management
  async createMCPServer(serverData) {
    const response = await this._client.post(MCP_ENDPOINTS.servers, serverData);
    return await response.json();
  },

  async listMCPServers(params = {}) {
    const queryParams = new URLSearchParams(params);
    const endpoint = queryParams.toString() 
      ? `${MCP_ENDPOINTS.servers}?${queryParams.toString()}`
      : MCP_ENDPOINTS.servers;
    const response = await this._client.get(endpoint);
    return await response.json();
  },

  async getMCPServer(serverId) {
    const response = await this._client.get(MCP_ENDPOINTS.server(serverId));
    return await response.json();
  },

  async updateMCPServer(serverId, updateData) {
    const response = await this._client.put(MCP_ENDPOINTS.server(serverId), updateData);
    return await response.json();
  },

  async deleteMCPServer(serverId) {
    await this._client.delete(MCP_ENDPOINTS.server(serverId));
  },

  // MCP Server Operations
  async testMCPServerConnection(serverId) {
    const response = await this._client.post(MCP_ENDPOINTS.test(serverId));
    return await response.json();
  },

  async discoverMCPTools(serverId) {
    const response = await this._client.post(MCP_ENDPOINTS.discover(serverId));
    return await response.json();
  },

  async listMCPServerTools(serverId, params = {}) {
    const queryParams = new URLSearchParams(params);
    const endpoint = queryParams.toString() 
      ? `${MCP_ENDPOINTS.tools(serverId)}?${queryParams.toString()}`
      : MCP_ENDPOINTS.tools(serverId);
    const response = await this._client.get(endpoint);
    return await response.json();
  },

  async updateMCPServerStatus(serverId, status) {
    const response = await this._client.patch(MCP_ENDPOINTS.status(serverId), { status });
    return await response.json();
  },

  // Utility methods
  async getMCPServersForOrganization(organizationId, filters = {}) {
    const params = { organization_id: organizationId, ...filters };
    return this.listMCPServers(params);
  },

  async getAvailableMCPTools(organizationId) {
    const servers = await this.getMCPServersForOrganization(organizationId, { 
      status: 'connected',
      is_enabled: true 
    });
    
    const allTools = [];
    for (const server of servers) {
      try {
        const tools = await this.listMCPServerTools(server.id, { is_available: true });
        allTools.push(...tools.map(tool => ({ ...tool, server_name: server.name })));
      } catch (error) {
        console.warn(`Failed to fetch tools for server ${server.name}:`, error);
      }
    }
    
    return allTools;
  }
};