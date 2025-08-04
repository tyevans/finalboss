import React from 'react';

const MarketingNav = ({ onSignIn }) => {
  return (
    <nav className="marketing-nav">
      <div className="nav-brand">
        <h1 className="brand-title">🎼 FINALBOSS</h1>
        <span className="brand-tagline">Agent Orchestration</span>
      </div>
      <div className="nav-links">
        <a href="#how-it-works" className="nav-link">How it Works</a>
        <a href="#features" className="nav-link">Features</a>
        <a href="#community" className="nav-link">Community</a>
        <a href="#docs" className="nav-link">Docs</a>
      </div>
      <div className="nav-actions">
        <button className="btn btn-ghost demo-btn">
          Try Demo
        </button>
        <button className="btn btn-primary sign-in-btn" onClick={onSignIn}>
          Get Early Access
        </button>
      </div>
    </nav>
  );
};

export default MarketingNav;
