import React, { createContext, useContext, useState, useEffect } from 'react';
import keycloak from './keycloak';

const AuthContext = createContext();

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export const AuthProvider = ({ children }) => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [user, setUser] = useState(null);
  const [keycloakInitialized, setKeycloakInitialized] = useState(false);

  useEffect(() => {
    const initKeycloak = async () => {
      // Prevent multiple initializations
      if (keycloakInitialized || keycloak.authenticated !== undefined) {
        console.log('Keycloak already initialized, using existing state...');
        setIsAuthenticated(keycloak.authenticated || false);
        if (keycloak.authenticated && keycloak.tokenParsed) {
          const realmRoles = keycloak.realmAccess?.roles || [];
          const clientRoles = keycloak.resourceAccess?.[keycloak.clientId]?.roles || [];
          const allRoles = [...new Set([...realmRoles, ...clientRoles])];
          
          setUser({
            id: keycloak.subject,
            username: keycloak.tokenParsed?.preferred_username,
            email: keycloak.tokenParsed?.email,
            firstName: keycloak.tokenParsed?.given_name,
            lastName: keycloak.tokenParsed?.family_name,
            roles: allRoles,
            realmRoles,
            clientRoles,
          });
        }
        setIsLoading(false);
        return;
      }

      try {
        setIsLoading(true);
        setKeycloakInitialized(true);
        
        const authenticated = await keycloak.init({
          onLoad: 'check-sso',
          silentCheckSsoRedirectUri: window.location.origin + '/silent-check-sso.html',
          pkceMethod: 'S256',
        });

        setIsAuthenticated(authenticated);
        
        if (authenticated) {
          // Combine realm roles and client roles
          const realmRoles = keycloak.realmAccess?.roles || [];
          const clientRoles = keycloak.resourceAccess?.[keycloak.clientId]?.roles || [];
          const allRoles = [...new Set([...realmRoles, ...clientRoles])]; // Remove duplicates
          
          console.log('Realm roles:', realmRoles);
          console.log('Client roles:', clientRoles);
          console.log('All roles:', allRoles);
          console.log('Token parsed:', keycloak.tokenParsed);
          
          setUser({
            id: keycloak.subject,
            username: keycloak.tokenParsed?.preferred_username,
            email: keycloak.tokenParsed?.email,
            firstName: keycloak.tokenParsed?.given_name,
            lastName: keycloak.tokenParsed?.family_name,
            roles: allRoles,
            realmRoles,
            clientRoles,
          });
        }
      } catch (error) {
        console.error('Failed to initialize Keycloak:', error);
        // If it's already initialized, try to get the current state
        if (error.message.includes('can only be initialized once')) {
          setIsAuthenticated(keycloak.authenticated || false);
          if (keycloak.authenticated) {
            // Set user data from existing token
            const realmRoles = keycloak.realmAccess?.roles || [];
            const clientRoles = keycloak.resourceAccess?.[keycloak.clientId]?.roles || [];
            const allRoles = [...new Set([...realmRoles, ...clientRoles])];
            
            setUser({
              id: keycloak.subject,
              username: keycloak.tokenParsed?.preferred_username,
              email: keycloak.tokenParsed?.email,
              firstName: keycloak.tokenParsed?.given_name,
              lastName: keycloak.tokenParsed?.family_name,
              roles: allRoles,
              realmRoles,
              clientRoles,
            });
          }
        }
      } finally {
        setIsLoading(false);
      }
    };

    initKeycloak();

    // Token refresh
    keycloak.onTokenExpired = () => {
      keycloak.updateToken(30).then((refreshed) => {
        if (refreshed) {
          console.log('Token was successfully refreshed');
        } else {
          console.log('Token is still valid');
        }
      }).catch(() => {
        console.log('Failed to refresh token');
        logout();
      });
    };
  }, [keycloakInitialized]);

  const login = (redirectPath) => {
    // If a redirectPath is provided, use it for post-login redirect
    if (redirectPath && typeof redirectPath === 'string') {
      keycloak.login({ redirectUri: window.location.origin + redirectPath });
    } else {
      keycloak.login();
    }
  };

  const logout = () => {
    keycloak.logout({ redirectUri: window.location.origin });
  };

  const hasRole = (role) => {
    return user?.roles?.includes(role) || false;
  };

  const getToken = () => {
    return keycloak.token;
  };

  const debugTokenRoles = () => {
    console.log('=== TOKEN DEBUG ===');
    console.log('Raw token:', keycloak.token);
    console.log('Parsed token:', keycloak.tokenParsed);
    console.log('Realm access:', keycloak.realmAccess);
    console.log('Resource access:', keycloak.resourceAccess);
    console.log('Current user roles:', user?.roles);
    console.log('==================');
  };

  const value = {
    isAuthenticated,
    isLoading,
    user,
    login,
    logout,
    hasRole,
    getToken,
    debugTokenRoles,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
};
