import React from 'react';

const StatItem = ({ number, label, description }) => {
  return (
    <div className="stat-item stat-card">
      <div className="stat-number stat-value">{number}</div>
      <div className="stat-label">{label}</div>
      <div className="stat-description">{description}</div>
    </div>
  );
};

const StatsSection = () => {
  const stats = [
    { 
      number: '94%', 
      label: 'Integration Time Saved',
      description: 'Weeks become minutes with FINALBOSS'
    },
    { 
      number: '99.9%', 
      label: 'Orchestration Uptime',
      description: 'Rock solid reliability for your agent symphony'
    },
    { 
      number: '200ms', 
      label: 'Avg Response Time',
      description: 'Lightning fast agent coordination'
    },
    { 
      number: '∞', 
      label: 'Scaling Ceiling',
      description: 'From 2 agents to 2000, seamlessly'
    }
  ];

  return (
    <section className="stats-section section">
      <div className="container">
        <div className="stats-header">
          <h2 className="section-title">
            The numbers speak for themselves
          </h2>
          <p className="section-description">
            Early access developers are seeing incredible results with FINALBOSS orchestration.
          </p>
        </div>
        <div className="stats-container stats-grid">
          {stats.map((stat, index) => (
            <StatItem
              key={index}
              number={stat.number}
              label={stat.label}
              description={stat.description}
            />
          ))}
        </div>
        <div className="stats-testimonial">
          <blockquote className="testimonial-quote">
            "We used to spend 3 weeks integrating each new agent. With FINALBOSS, 
            it's literally 3 minutes. Our team can finally focus on building features instead of fighting infrastructure."
          </blockquote>
          <div className="testimonial-attribution">
            <span className="testimonial-author">Sarah Chen</span>
            <span className="testimonial-role">Lead AI Engineer, TechCorp</span>
          </div>
        </div>
      </div>
    </section>
  );
};

export default StatsSection;
