import BaseApiClient from './baseApiClient';
import keycloak from '../keycloak';

/**
 * Chat API Client
 * Handles agent chat sessions, messages, and MCP servers
 */
class ChatApi extends BaseApiClient {
  // Agent Chat Sessions API
  async getChatSessions(filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.agent_id) params.append('agent_id', filters.agent_id);
    if (filters.organization_id) params.append('organization_id', filters.organization_id);
    if (filters.status) params.append('status', filters.status);
    if (filters.search) params.append('search', filters.search);
    
    // Handle pagination - support both old (skip/limit) and new (page/per_page) formats
    if (filters.page) params.append('page', filters.page);
    if (filters.per_page) params.append('per_page', filters.per_page);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/chat/sessions${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getChatSession(sessionId, options = {}) {
    const params = new URLSearchParams();
    
    if (options.include_messages) params.append('include_messages', options.include_messages);
    if (options.message_limit) params.append('message_limit', options.message_limit);

    const endpoint = `/chat/sessions/${sessionId}${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async createChatSession(sessionData) {
    const response = await this.post('/chat/sessions', sessionData);
    return response.json();
  }

  async updateChatSession(sessionId, sessionData) {
    const response = await this.put(`/chat/sessions/${sessionId}`, sessionData);
    return response.json();
  }

  async deleteChatSession(sessionId) {
    const response = await this.delete(`/chat/sessions/${sessionId}`);
    return response.status === 204;
  }

  async getChatMessages(sessionId, filters = {}) {
    const params = new URLSearchParams();
    
    // Handle pagination - backend expects page/per_page
    if (filters.page) params.append('page', filters.page);
    if (filters.per_page) params.append('per_page', filters.per_page);
    // Map limit to per_page for backward compatibility
    if (filters.limit && !filters.per_page) params.append('per_page', filters.limit);
    if (filters.message_type) params.append('message_type', filters.message_type);

    const endpoint = `/chat/sessions/${sessionId}/messages${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async createChatMessage(sessionId, messageData) {
    const response = await this.post(`/chat/sessions/${sessionId}/messages`, messageData);
    return response.json();
  }

  async getChatMessage(sessionId, messageId) {
    const response = await this.get(`/chat/sessions/${sessionId}/messages/${messageId}`);
    return response.json();
  }

  async updateChatMessage(sessionId, messageId, messageData) {
    const response = await this.put(`/chat/sessions/${sessionId}/messages/${messageId}`, messageData);
    return response.json();
  }

  async deleteChatMessage(sessionId, messageId) {
    const response = await this.delete(`/chat/sessions/${sessionId}/messages/${messageId}`);
    return response.status === 204;
  }

  // MCP Servers API
  async getMCPServers(filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.server_type) params.append('server_type', filters.server_type);
    if (filters.is_active !== undefined) params.append('is_active', filters.is_active);
    if (filters.organization_id) params.append('organization_id', filters.organization_id);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/mcp-servers${params.toString() ? `?${params.toString()}` : ''}`;
    const response = await this.get(endpoint);
    return response.json();
  }

  async getMCPServer(serverId) {
    const response = await this.get(`/mcp-servers/${serverId}`);
    return response.json();
  }

  async createMCPServer(serverData) {
    const response = await this.post('/mcp-servers', serverData);
    return response.json();
  }

  async updateMCPServer(serverId, serverData) {
    const response = await this.put(`/mcp-servers/${serverId}`, serverData);
    return response.json();
  }

  async deleteMCPServer(serverId) {
    const response = await this.delete(`/mcp-servers/${serverId}`);
    return response.status === 204;
  }

  async testMCPServer(serverId) {
    const response = await this.post(`/mcp-servers/${serverId}/test`);
    return response.json();
  }

  async getMCPServerHealth(serverId) {
    const response = await this.get(`/mcp-servers/${serverId}/health`);
    return response.json();
  }

  async restartMCPServer(serverId) {
    const response = await this.post(`/mcp-servers/${serverId}/restart`);
    return response.json();
  }

  // WebSocket methods for real-time chat
  createWebSocket(sessionId) {
    const wsUrl = this.baseURL
      .replace('http://', 'ws://')
      .replace('https://', 'wss://')
      .replace('/api', '');
    
    // Include authentication token as query parameter
    const token = keycloak.token;
    const wsUrlWithAuth = token 
      ? `${wsUrl}/api/chat/sessions/${sessionId}/ws?token=${encodeURIComponent(token)}`
      : `${wsUrl}/api/chat/sessions/${sessionId}/ws`;
    
    const ws = new WebSocket(wsUrlWithAuth);
    return ws;
  }

  sendStreamingMessage(websocket, messageData) {
    if (websocket && websocket.readyState === WebSocket.OPEN) {
      websocket.send(JSON.stringify({
        type: 'chat_message',
        data: messageData
      }));
    } else {
      throw new Error('WebSocket is not connected');
    }
  }
}

const chatApi = new ChatApi();
export default chatApi;