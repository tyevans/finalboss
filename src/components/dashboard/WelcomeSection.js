import React from 'react';

const WelcomeSection = ({ user, currentOrganization }) => {
  return (
    <section className="content-section" style={{ marginTop: 'var(--space-6)' }}>
      <div className="card card-lg">
        <div className="card-header">
          <div>
            <h2 className="card-title">Welcome back, {user?.firstName || user?.username}!</h2>
            <p className="card-subtitle">
              {currentOrganization 
                ? `Managing agents and resources for ${currentOrganization.name}.`
                : 'Select an organization to start managing your intelligent agents.'
              }
            </p>
          </div>
        </div>
      </div>
    </section>
  );
};

export default WelcomeSection;
