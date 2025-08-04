import React from 'react';

const FeatureCard = ({ icon, title, description, metaphor }) => {
  return (
    <div className="feature-card card">
      <div className="feature-icon">{icon}</div>
      <h3 className="text-xl font-bold">{title}</h3>
      <p className="feature-metaphor">{metaphor}</p>
      <p className="text-base">{description}</p>
    </div>
  );
};

const FeaturesSection = () => {
  const features = [
    {
      icon: '�',
      title: 'Universal Conductor',
      metaphor: 'Like having a world-class conductor for your AI orchestra',
      description: 'Every agent knows their part, when to play, and how to harmonize with others. No more timing issues or conflicting instructions.'
    },
    {
      icon: '🌉',
      title: 'Smart Translation Layer',
      metaphor: 'Like having a universal translator at the UN',
      description: 'REST, GraphQL, WebSockets, gRPC? Your agents speak different languages, but FINALBOSS makes them understand each other perfectly.'
    },
    {
      icon: '�',
      title: 'Intelligent Routing',
      metaphor: 'Like having the best GPS for your data flows',
      description: 'Requests find the right agent automatically. Load balancing, failover, and retry logic that actually works – without you thinking about it.'
    },
    {
      icon: '📡',
      title: 'Real-time Visibility',
      metaphor: 'Like having mission control for your agents',
      description: 'See exactly what\'s happening, where bottlenecks form, and why things break. Debugging becomes discovery, not detective work.'
    },
    {
      icon: '🛡️',
      title: 'Built-in Resilience',
      metaphor: 'Like having a safety net that never breaks',
      description: 'Circuit breakers, graceful degradation, and automatic recovery. Your system stays up even when individual agents go down.'
    },
    {
      icon: '⚡',
      title: 'Lightning Setup',
      metaphor: 'Like plug-and-play for enterprise software',
      description: 'Connect your first agent in minutes, not months. Our CLI, SDKs, and visual tools make integration feel like magic.'
    }
  ];

  return (
    <section className="features-section section">
      <div className="container">
        <div className="features-header">
          <h2 className="section-title">
            We conduct the symphony,<br />
            <span className="highlight">you write the music</span>
          </h2>
          <p className="section-description">
            Stop fighting infrastructure. Start building the AI-powered experiences your users actually want.
          </p>
        </div>
        <div className="features-grid grid">
          {features.map((feature, index) => (
            <FeatureCard
              key={index}
              icon={feature.icon}
              title={feature.title}
              metaphor={feature.metaphor}
              description={feature.description}
            />
          ))}
        </div>
      </div>
    </section>
  );
};

export default FeaturesSection;
