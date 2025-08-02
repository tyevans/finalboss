import React from 'react';

const FeatureCard = ({ icon, title, description }) => {
  return (
    <div className="feature-card card">
      <div className="feature-icon">{icon}</div>
      <h3 className="text-xl font-bold">{title}</h3>
      <p className="text-base">{description}</p>
    </div>
  );
};

const FeaturesSection = () => {
  const features = [
    {
      icon: '🚀',
      title: 'Instant Deployment',
      description: 'Deploy agents across multiple environments with zero downtime orchestration.'
    },
    {
      icon: '📈',
      title: 'Real-time Analytics',
      description: 'Monitor performance, track metrics, and optimize agent behavior in real-time.'
    },
    {
      icon: '🛡️',
      title: 'Enterprise Security',
      description: 'Bank-grade security with role-based access control and audit trails.'
    },
    {
      icon: '🔗',
      title: 'Seamless Integration',
      description: 'Connect with your existing tools and workflows through powerful APIs.'
    },
    {
      icon: '⚡',
      title: 'Auto-scaling',
      description: 'Automatically scale agent capacity based on demand and workload patterns.'
    },
    {
      icon: '🎯',
      title: 'Smart Orchestration',
      description: 'AI-powered task distribution and resource optimization across your agent fleet.'
    }
  ];

  return (
    <section className="features-section section">
      <div className="container">
        <h2 className="section-title">Built for Enterprise Scale</h2>
        <div className="features-grid grid">
          {features.map((feature, index) => (
            <FeatureCard
              key={index}
              icon={feature.icon}
              title={feature.title}
              description={feature.description}
            />
          ))}
        </div>
      </div>
    </section>
  );
};

export default FeaturesSection;
