import BaseApiClient from './baseApiClient';
import keycloak from '../keycloak';

/**
 * ECS API Client
 * Handles all ECS-related agent operations
 */
class EcsApiClient extends BaseApiClient {
  constructor() {
    super();
  }

  // Agent management
  async createAgent(agentData, organizationId) {
    const response = await this.post('/agents/', {
      ...agentData,
      organization_id: organizationId,
    });
    return response.json();
  }

  async getAgent(agentId) {
    const response = await this.get(`/agents/${agentId}`);
    return response.json();
  }

  async updateAgent(agentId, updateData) {
    const response = await this.patch(`/agents/${agentId}`, updateData);
    return response.json();
  }

  async deleteAgent(agentId) {
    const response = await this.delete(`/agents/${agentId}`);
    return response.json();
  }

  async listAgents(organizationId) {
    const response = await this.get(`/agents/organization/${organizationId}`);
    return response.json();
  }

  async getAgentStatus(agentId) {
    const response = await this.get(`/agents/${agentId}/status`);
    return response.json();
  }

  async assignTool(agentId, toolId, configuration = null) {
    const response = await this.post(`/agents/${agentId}/tools/${toolId}`, {
      configuration,
    });
    return response.json();
  }

  async queryAgent(agentId, query, context = null, enableTasks = false) {
    const response = await this.post(`/agents/${agentId}/query`, {
      query,
      context,
      enable_tasks: enableTasks,
    });
    return response.json();
  }

  // Create event source for streaming
  createEventSource(agentId) {
    const token = keycloak.token;
    return new EventSource(
      `${this.baseURL}/agents/${agentId}/stream`,
      {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      }
    );
  }

  // Create WebSocket for real-time events
  createWebSocket(agentId) {
    const token = keycloak.token;
    const wsUrl = this.baseURL.replace('http://', 'ws://').replace('https://', 'wss://');
    const ws = new WebSocket(`${wsUrl}/agents/${agentId}/events`);
    
    ws.onopen = () => {
      // Send auth token after connection
      ws.send(JSON.stringify({ type: 'auth', token }));
    };
    
    return ws;
  }

  // Chat management
  async createChatSession(agentId, title = null) {
    const response = await this.post(`/agents/${agentId}/chat/sessions`, {
      title,
    });
    return response.json();
  }

  async sendChatMessage(sessionId, content) {
    const response = await this.post(`/chat/sessions/${sessionId}/messages`, {
      content,
    });
    return response.json();
  }

  async getChatMessages(sessionId, limit = 50, offset = 0) {
    const response = await this.get(`/chat/sessions/${sessionId}/messages`, {
      params: { limit, offset },
    });
    return response.json();
  }

  async clearChatSession(sessionId) {
    const response = await this.post(`/chat/sessions/${sessionId}/clear`);
    return response.json();
  }

  // Create WebSocket for chat session
  createChatWebSocket(sessionId) {
    const wsUrl = this.baseURL.replace('http://', 'ws://').replace('https://', 'wss://');
    return new WebSocket(`${wsUrl}/chat/sessions/${sessionId}/ws`);
  }

  async getActiveChatSessions() {
    const response = await this.get('/chat/active-sessions');
    return response.json();
  }

  // Task management
  async createTask(agentId, taskData) {
    const response = await this.post(`/v1/tasks/agents/${agentId}/tasks`, taskData);
    return response.json();
  }

  async createBatchTasks(agentId, tasks, executionStrategy = 'sequential') {
    const response = await this.post(`/v1/tasks/agents/${agentId}/tasks/batch`, {
      tasks,
      execution_strategy: executionStrategy,
    });
    return response.json();
  }

  async delegateTasks(agentId, tasks, executionStrategy = 'sequential') {
    const response = await this.post('/v1/tasks/delegate', {
      agent_id: agentId,
      tasks,
      execution_strategy: executionStrategy,
    });
    return response.json();
  }

  async listTasks(agentId, status = null, includeSubtasks = true) {
    const params = { include_subtasks: includeSubtasks };
    if (status) params.status = status;
    
    const response = await this.get(`/v1/tasks/agents/${agentId}/tasks`, { params });
    return response.json();
  }

  async getTask(taskId) {
    const response = await this.get(`/v1/tasks/tasks/${taskId}`);
    return response.json();
  }

  async getTaskTree(taskId) {
    const response = await this.get(`/v1/tasks/tasks/${taskId}/tree`);
    return response.json();
  }

  async updateTaskStatus(taskId, status, outputResult = null, errorMessage = null) {
    const response = await this.patch(`/v1/tasks/tasks/${taskId}/status`, {
      status,
      output_result: outputResult,
      error_message: errorMessage,
    });
    return response.json();
  }

  async assignTask(taskId, agentId) {
    const response = await this.post(`/v1/tasks/tasks/${taskId}/assign/${agentId}`);
    return response.json();
  }

  async getTaskEvents(taskId, limit = 100) {
    const response = await this.get(`/v1/tasks/tasks/${taskId}/events`, {
      params: { limit },
    });
    return response.json();
  }

  async getAgentTaskEvents(agentId, since = null, limit = 100) {
    const params = { limit };
    if (since) params.since = since;
    
    const response = await this.get(`/v1/tasks/agents/${agentId}/events`, { params });
    return response.json();
  }

  async getTaskStatus(agentId, includeSubtasks = true) {
    const response = await this.get(`/v1/tasks/agents/${agentId}/status`, {
      params: { include_subtasks: includeSubtasks },
    });
    return response.json();
  }

  // Create event source for task streaming
  createTaskEventSource(agentId) {
    const token = keycloak.token;
    return new EventSource(
      `${this.baseURL}/v1/tasks/agents/${agentId}/events/stream`,
      {
        headers: {
          'Authorization': `Bearer ${token}`,
        },
      }
    );
  }

  // Create WebSocket for task events
  createTaskWebSocket(agentId) {
    const wsUrl = this.baseURL.replace('http://', 'ws://').replace('https://', 'wss://');
    return new WebSocket(`${wsUrl}/v1/tasks/agents/${agentId}/events/ws`);
  }

  // World management removed - simulations should only run within project orchestrators or ECS chat sessions
}

// Create singleton instance
const ecsApiClient = new EcsApiClient();

// Export with the expected interface
const ecsApi = {
  agents: {
    create: (agentData, organizationId) => ecsApiClient.createAgent(agentData, organizationId),
    get: (agentId) => ecsApiClient.getAgent(agentId),
    update: (agentId, updateData) => ecsApiClient.updateAgent(agentId, updateData),
    delete: (agentId) => ecsApiClient.deleteAgent(agentId),
    list: (organizationId) => ecsApiClient.listAgents(organizationId),
    getStatus: (agentId) => ecsApiClient.getAgentStatus(agentId),
    assignTool: (agentId, toolId, configuration) => ecsApiClient.assignTool(agentId, toolId, configuration),
    query: (agentId, query, context, enableTasks) => ecsApiClient.queryAgent(agentId, query, context, enableTasks),
    createEventSource: (agentId) => ecsApiClient.createEventSource(agentId),
    createWebSocket: (agentId) => ecsApiClient.createWebSocket(agentId),
  },
  chat: {
    createSession: (agentId, title) => ecsApiClient.createChatSession(agentId, title),
    sendMessage: (sessionId, content) => ecsApiClient.sendChatMessage(sessionId, content),
    getMessages: (sessionId, limit, offset) => ecsApiClient.getChatMessages(sessionId, limit, offset),
    clearSession: (sessionId) => ecsApiClient.clearChatSession(sessionId),
    createChatWebSocket: (sessionId) => ecsApiClient.createChatWebSocket(sessionId),
    getActiveSessions: () => ecsApiClient.getActiveChatSessions(),
  },
  tasks: {
    create: (agentId, taskData) => ecsApiClient.createTask(agentId, taskData),
    createBatch: (agentId, tasks, executionStrategy) => ecsApiClient.createBatchTasks(agentId, tasks, executionStrategy),
    delegate: (agentId, tasks, executionStrategy) => ecsApiClient.delegateTasks(agentId, tasks, executionStrategy),
    list: (agentId, status, includeSubtasks) => ecsApiClient.listTasks(agentId, status, includeSubtasks),
    get: (taskId) => ecsApiClient.getTask(taskId),
    getTree: (taskId) => ecsApiClient.getTaskTree(taskId),
    updateStatus: (taskId, status, outputResult, errorMessage) => ecsApiClient.updateTaskStatus(taskId, status, outputResult, errorMessage),
    assign: (taskId, agentId) => ecsApiClient.assignTask(taskId, agentId),
    getEvents: (taskId, limit) => ecsApiClient.getTaskEvents(taskId, limit),
    getAgentEvents: (agentId, since, limit) => ecsApiClient.getAgentTaskEvents(agentId, since, limit),
    getStatus: (agentId, includeSubtasks) => ecsApiClient.getTaskStatus(agentId, includeSubtasks),
    createEventSource: (agentId) => ecsApiClient.createTaskEventSource(agentId),
    createWebSocket: (agentId) => ecsApiClient.createTaskWebSocket(agentId),
  },
  // World management removed - simulations should only run within project orchestrators or ECS chat sessions
};

export default ecsApi;