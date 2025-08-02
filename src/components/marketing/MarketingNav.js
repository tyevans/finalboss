import React from 'react';

const MarketingNav = ({ onSignIn }) => {
  return (
    <nav className="marketing-nav">
      <div className="nav-brand">
        <h1 className="brand-title">🤖 FINALBOSS</h1>
      </div>
      <div className="nav-actions">
        <button className="btn btn-ghost sign-in-btn" onClick={onSignIn}>
          Sign In
        </button>
      </div>
    </nav>
  );
};

export default MarketingNav;
