import React from 'react';

const StatItem = ({ number, label }) => {
  return (
    <div className="stat-item stat-card">
      <div className="stat-number stat-value">{number}</div>
      <div className="stat-label">{label}</div>
    </div>
  );
};

const StatsSection = () => {
  const stats = [
    { number: '99.9%', label: 'Uptime SLA' },
    { number: '10K+', label: 'Agents Deployed' },
    { number: '24/7', label: 'Monitoring' },
    { number: '∞', label: 'Scalability' }
  ];

  return (
    <section className="stats-section section">
      <div className="container">
        <div className="stats-container stats-grid">
          {stats.map((stat, index) => (
            <StatItem
              key={index}
              number={stat.number}
              label={stat.label}
            />
          ))}
        </div>
      </div>
    </section>
  );
};

export default StatsSection;
