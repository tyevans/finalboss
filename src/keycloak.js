import Keycloak from 'keycloak-js';

// Keycloak configuration
const keycloakConfig = {
  url: 'http://localhost:8080',
  realm: 'finalboss', // You'll create this realm in Keycloak
  clientId: 'finalboss-client', // You'll create this client in Keycloak
};

// Initialize Keycloak instance only once
let keycloakInstance = null;

const getKeycloakInstance = () => {
  if (!keycloakInstance) {
    keycloakInstance = new Keycloak(keycloakConfig);
  }
  return keycloakInstance;
};

const keycloak = getKeycloakInstance();

export default keycloak;
