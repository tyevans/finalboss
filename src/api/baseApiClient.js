import keycloak from '../keycloak';

/**
 * Base API Client with authentication handling
 * Provides common HTTP methods and token management
 */
class BaseApiClient {
  constructor(baseURL = 'http://localhost:3001/api') {
    this.baseURL = baseURL;
  }

  async request(endpoint, options = {}) {
    const url = `${this.baseURL}${endpoint}`;
    
    // Get the current token
    const token = keycloak.token;
    
    const config = {
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      ...options,
    };

    // Add authorization header if token exists
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    try {
      const response = await fetch(url, config);
      
      // Handle 401 errors by refreshing token
      if (response.status === 401 && keycloak.authenticated) {
        try {
          await keycloak.updateToken(30);
          // Retry with new token
          config.headers.Authorization = `Bearer ${keycloak.token}`;
          return await fetch(url, config);
        } catch (refreshError) {
          // Token refresh failed, redirect to login
          keycloak.login();
          throw new Error('Authentication failed');
        }
      }

      return response;
    } catch (error) {
      console.error('API request failed:', error);
      throw error;
    }
  }

  async get(endpoint, options = {}) {
    return this.request(endpoint, { ...options, method: 'GET' });
  }

  async post(endpoint, data, options = {}) {
    return this.request(endpoint, {
      ...options,
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async put(endpoint, data, options = {}) {
    return this.request(endpoint, {
      ...options,
      method: 'PUT',
      body: JSON.stringify(data),
    });
  }

  async delete(endpoint, options = {}) {
    return this.request(endpoint, { ...options, method: 'DELETE' });
  }

  async patch(endpoint, data, options = {}) {
    return this.request(endpoint, {
      ...options,
      method: 'PATCH',
      body: JSON.stringify(data),
    });
  }

  // Health check endpoint
  async healthCheck() {
    // Health endpoint is at root level, not under /api
    const url = `${this.baseURL.replace('/api', '')}/health`;
    const response = await fetch(url);
    return response.json();
  }

  // User info endpoint
  async getUserInfo() {
    const response = await this.get('/user/me');
    return response.json();
  }
}

export default BaseApiClient;