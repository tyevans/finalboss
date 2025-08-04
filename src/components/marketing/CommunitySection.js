import React from 'react';

const CommunitySection = () => {
  const communityFeatures = [
    {
      icon: '🌱',
      title: '100% Open Source',
      description: 'Every line of code is open. Fork it, contribute to it, make it yours.',
      action: 'View on GitHub'
    },
    {
      icon: '🤝',
      title: 'Built by Developers',
      description: 'We are developers building for developers. Every feature comes from real pain points.',
      action: 'Join Discord'
    },
    {
      icon: '🚀',
      title: 'Early Access',
      description: 'Get in early, shape the product, and be part of the agent orchestration revolution.',
      action: 'Request Access'
    },
    {
      icon: '📚',
      title: 'Learn Together',
      description: 'Comprehensive docs, tutorials, and examples. Plus a community that actually helps.',
      action: 'Read Docs'
    }
  ];

  return (
    <section className="community-section section">
      <div className="container">
        <div className="community-header">
          <h2 className="section-title">
            Built by scrappy teams,<br />
            <span className="highlight">for scrappy teams</span>
          </h2>
          <p className="section-description">
            We're not a big tech company. We're developers who got tired of integration hell 
            and decided to build something better. Together.
          </p>
        </div>

        <div className="community-grid">
          {communityFeatures.map((feature, index) => (
            <div key={index} className="community-card card">
              <div className="card-icon">{feature.icon}</div>
              <h3 className="card-title">{feature.title}</h3>
              <p className="card-description">{feature.description}</p>
              <button className="btn btn-secondary community-action">
                {feature.action}
              </button>
            </div>
          ))}
        </div>

        <div className="community-stats">
          <div className="community-stat">
            <span className="stat-icon">👥</span>
            <div className="stat-info">
              <span className="stat-number">500+</span>
              <span className="stat-label">Early Adopters</span>
            </div>
          </div>
          <div className="community-stat">
            <span className="stat-icon">💬</span>
            <div className="stat-info">
              <span className="stat-number">24/7</span>
              <span className="stat-label">Community Support</span>
            </div>
          </div>
          <div className="community-stat">
            <span className="stat-icon">🔥</span>
            <div className="stat-info">
              <span className="stat-number">Weekly</span>
              <span className="stat-label">Feature Releases</span>
            </div>
          </div>
        </div>

        <div className="community-testimonials">
          <div className="testimonial-grid">
            <div className="testimonial-card">
              <p className="testimonial-text">
                "Finally, an orchestration platform that doesn't feel like enterprise bloatware. 
                Clean APIs, great docs, and a community that actually responds."
              </p>
              <div className="testimonial-author">
                <span className="author-name">Alex Rodriguez</span>
                <span className="author-role">Indie Developer</span>
              </div>
            </div>
            <div className="testimonial-card">
              <p className="testimonial-text">
                "We've been looking for something like this for months. The fact that it's 
                open source means we can actually trust it with our production workloads."
              </p>
              <div className="testimonial-author">
                <span className="author-name">Jordan Kim</span>
                <span className="author-role">Startup CTO</span>
              </div>
            </div>
          </div>
        </div>

        <div className="community-cta">
          <h3 className="cta-title">Ready to join the revolution?</h3>
          <p className="cta-description">
            Be part of the community that's defining the future of agent orchestration.
          </p>
          <div className="cta-actions">
            <button className="btn btn-primary">
              Get Early Access
            </button>
            <button className="btn btn-secondary">
              Star on GitHub
            </button>
          </div>
        </div>
      </div>
    </section>
  );
};

export default CommunitySection;
