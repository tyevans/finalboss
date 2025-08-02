import React from 'react';
import { useAuth } from './AuthContext';
import MarketingPage from './MarketingPage';
import DashboardModern from './DashboardModern';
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

  return <DashboardModern />;
}

export default App;
