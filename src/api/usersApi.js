import BaseApiClient from './baseApiClient';

/**
 * Users API Client
 * Handles user-related API operations
 */
class UsersApi extends BaseApiClient {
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
}

const usersApi = new UsersApi();
export default usersApi;