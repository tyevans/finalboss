// Legacy apiClient.js - redirects to new modular API structure
// This file maintains backward compatibility while the codebase transitions
// to the new modular API client structure in /src/api/

import apiClientInstance from './api/index.js';
import { ApiClient } from './api/index.js';

// Export the unified API client as both default and named export for compatibility
export default apiClientInstance;
export const apiClient = apiClientInstance;

// Also export the class for direct instantiation if needed
export { ApiClient };