import React from 'react';
import { Routes, Route, Navigate, useLocation } from 'react-router-dom';
import { useAuth } from './AuthContext';
import MarketingPage from './MarketingPage';
import DashboardModern from './DashboardModern';

/**
 * Application Routes Component
 * 
 * Implements a clean routing architecture following our design principles:
 * 
 * Donald Knuth - "Premature optimization is the root of all evil":
 * - Simple, straightforward routing structure
 * - Authentication checks only where necessary
 * - Clear separation of public and private routes
 * 
 * Martin Fowler - "Refactoring":
 * - Routes are organized by feature areas
 * - Easy to extend with new protected routes
 * - Clear authentication boundaries
 * 
 * Robert C. Martin - "Clean Code":
 * - Self-documenting route structure
 * - Consistent naming conventions
 * - Single responsibility for route handling
 */

const ProtectedRoute = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="loading-container">
        <div className="loading-spinner"></div>
        <p>Initializing authentication...</p>
      </div>
    );
  }

  return isAuthenticated 
    ? children 
    : <Navigate to="/" replace state={{ from: location }} />;
};

const PublicRoute = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="loading-container">
        <div className="loading-spinner"></div>
        <p>Initializing authentication...</p>
      </div>
    );
  }

  return !isAuthenticated 
    ? children 
    : <Navigate to={location.state?.from?.pathname || "/dashboard"} replace />;
};

const AuthenticatedRedirect = () => {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="loading-container">
        <div className="loading-spinner"></div>
        <p>Initializing authentication...</p>
      </div>
    );
  }

  return <Navigate to={isAuthenticated ? (location.state?.from?.pathname || "/dashboard") : "/"} replace />;
};

const AppRoutes = () => {
  return (
    <Routes>
      {/* Public Routes */}
      <Route 
        path="/" 
        element={
          <PublicRoute>
            <MarketingPage />
          </PublicRoute>
        } 
      />
      
      {/* Protected Routes - All dashboard sections */}
      <Route 
        path="/dashboard" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      <Route 
        path="/organizations" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      <Route 
        path="/projects" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      <Route 
        path="/projects/:projectId" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      <Route 
        path="/agents" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      <Route 
        path="/agents/:agentId" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      {/* Redirect legacy ECS-specific routes to unified endpoints */}
      <Route 
        path="/agents-ecs" 
        element={<Navigate to="/agents" replace />} 
      />
      
      <Route 
        path="/chat" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      <Route 
        path="/chat-ecs" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      <Route 
        path="/tools" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      <Route 
        path="/mcp-servers" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      <Route 
        path="/backends" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      <Route 
        path="/users" 
        element={
          <ProtectedRoute>
            <DashboardModern />
          </ProtectedRoute>
        } 
      />
      
      {/* Catch all route - redirect authenticated users to dashboard, others to home */}
      <Route 
        path="*" 
        element={<AuthenticatedRedirect />} 
      />
    </Routes>
  );
};

export default AppRoutes;
