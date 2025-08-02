import React from 'react';
import { useAuth } from './AuthContext';
import MarketingPage from './MarketingPage';
import Dashboard from './Dashboard';
import './App.css';

function App() {
  const { isAuthenticated, isLoading, user } = useAuth();

  if (isLoading) {
    return (
      <div className="loading-container">
        <div className="loading-spinner"></div>
        <p>Initializing authentication...</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <MarketingPage />;
  }

  return <Dashboard />;
}

export default App;
