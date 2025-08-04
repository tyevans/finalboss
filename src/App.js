import React from 'react';
import AppRoutes from './Routes';
import './App.css';

/**
 * Main Application Component
 * 
 * Simplified to focus solely on rendering routes while maintaining
 * our design system principles:
 * 
 * Dieter Rams - "Less But Better":
 * - Reduced to essential routing functionality
 * - Authentication logic moved to route guards
 * - Clear separation of concerns
 */
function App() {
  return <AppRoutes />;
}

export default App;
