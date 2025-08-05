import BaseApiClient from './baseApiClient';

/**
 * Organizations API Client
 * Handles organization and organization member operations
 */
class OrganizationsApi extends BaseApiClient {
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
}

const organizationsApi = new OrganizationsApi();
export default organizationsApi;