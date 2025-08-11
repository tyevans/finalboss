import BaseApiClient from './baseApiClient';

/**
 * Projects API Client
 * Handles project-related operations including CRUD, agents, resources, and project types
 */
class ProjectsApi extends BaseApiClient {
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

  // Project Types API 
  async getProjectTypes() {
    const response = await this.get('/projects/types');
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

  // Project Resources API (partial - continuing in next section)
  async getProjectResources(projectId, filters = {}) {
    const params = new URLSearchParams();
    
    if (filters.resource_type) params.append('resource_type', filters.resource_type);
    if (filters.visibility) params.append('visibility', filters.visibility);
    if (filters.skip) params.append('skip', filters.skip);
    if (filters.limit) params.append('limit', filters.limit);

    const endpoint = `/projects/${projectId}/resources${params.toString() ? `?${params.toString()}` : ''}`;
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

  async updateProjectResource(projectId, resourceId, resourceData) {
    const response = await this.put(`/projects/${projectId}/resources/${resourceId}`, resourceData);
    return response.json();
  }

  async deleteProjectResource(projectId, resourceId) {
    const response = await this.delete(`/projects/${projectId}/resources/${resourceId}`);
    return response.status === 204;
  }

  // Project World Management API
  async initializeProjectWorld(projectId, autoStart = false) {
    const response = await this.post(`/projects/${projectId}/world/initialize?auto_start=${autoStart}`);
    return response.json();
  }

  async startProjectWorld(projectId) {
    const response = await this.post(`/projects/${projectId}/world/start`);
    return response.json();
  }

  async stopProjectWorld(projectId) {
    const response = await this.post(`/projects/${projectId}/world/stop`);
    return response.json();
  }

  async pauseProjectWorld(projectId) {
    const response = await this.post(`/projects/${projectId}/world/pause`);
    return response.json();
  }

  async resumeProjectWorld(projectId) {
    const response = await this.post(`/projects/${projectId}/world/resume`);
    return response.json();
  }

  async getProjectWorldState(projectId) {
    const response = await this.get(`/projects/${projectId}/world/state`);
    return response.json();
  }

  async getProjectWorldMetrics(projectId) {
    const response = await this.get(`/projects/${projectId}/world/metrics`);
    return response.json();
  }

  async getProjectFilesystemResources(projectId) {
    const response = await this.get(`/projects/${projectId}/world/filesystem-resources`);
    return response.json();
  }

  async addAgentToProjectWorld(projectId, agentId) {
    const response = await this.post(`/projects/${projectId}/world/agents/${agentId}`);
    return response.json();
  }

  async createTaskInProjectWorld(projectId, taskId) {
    const response = await this.post(`/projects/${projectId}/world/tasks/${taskId}`);
    return response.json();
  }

  async syncProjectWorld(projectId) {
    const response = await this.post(`/projects/${projectId}/world/sync`);
    return response.json();
  }

  async cleanupProjectWorld(projectId) {
    const response = await this.delete(`/projects/${projectId}/world/`);
    return response.json();
  }

  // WebSocket connection for real-time world events
  connectToProjectWorld(projectId, handlers = {}) {
    const wsUrl = `${this.baseURL.replace('http', 'ws')}/ws/projects/${projectId}/world`;
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      console.log(`Connected to project world: ${projectId}`);
      if (handlers.onOpen) handlers.onOpen();
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        
        // Route messages based on type
        switch (data.type) {
          case 'world_state':
            if (handlers.onWorldState) handlers.onWorldState(data.data);
            break;
          case 'world_update':
            if (handlers.onWorldUpdate) handlers.onWorldUpdate(data.data);
            break;
          case 'world_event':
            if (handlers.onWorldEvent) handlers.onWorldEvent(data.event_type, data.data);
            break;
          case 'metrics':
            if (handlers.onMetrics) handlers.onMetrics(data.data);
            break;
          case 'control_response':
            if (handlers.onControlResponse) handlers.onControlResponse(data.command, data.success);
            break;
          case 'error':
            if (handlers.onError) handlers.onError(data.message);
            break;
          default:
            console.warn('Unknown message type:', data.type);
        }
      } catch (err) {
        console.error('Failed to parse WebSocket message:', err);
      }
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      if (handlers.onError) handlers.onError(error);
    };

    ws.onclose = () => {
      console.log(`Disconnected from project world: ${projectId}`);
      if (handlers.onClose) handlers.onClose();
    };

    // Return control methods
    return {
      send: (type, data = {}) => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type, ...data }));
        }
      },
      requestState: () => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'request_state' }));
        }
      },
      requestMetrics: () => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'request_metrics' }));
        }
      },
      sendControl: (command) => {
        if (ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: 'control', command }));
        }
      },
      close: () => ws.close(),
      getReadyState: () => ws.readyState
    };
  }
}

const projectsApi = new ProjectsApi();
export default projectsApi;