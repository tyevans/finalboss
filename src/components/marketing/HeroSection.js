import React, { useState, useEffect } from 'react';

const HeroSection = () => {
  const [orchestrationState, setOrchestrationState] = useState('chaos');

  useEffect(() => {
    const interval = setInterval(() => {
      setOrchestrationState(prev => prev === 'chaos' ? 'harmony' : 'chaos');
    }, 3000);
    return () => clearInterval(interval);
  }, []);

  return (
    <section className="hero-section section">
      <div className="container">
        <div className="hero-content">
          <div className="hero-badge">
            <span className="badge-text">🎼 The Orchestration Layer</span>
          </div>
          <h1 className="hero-title">
            Stop fighting
            <span className="highlight"> AI chaos</span>.
            <br />Start building 
            <span className="highlight"> amazing things</span>.
          </h1>
          <p className="hero-description">
            Every AI agent is brilliant. Together, they're chaos. FINALBOSS is the orchestration 
            layer that makes your agents work in harmony – so you can focus on building, not managing infrastructure.
          </p>
          <div className="hero-actions flex gap-4">
            <button className="btn btn-primary cta-primary">
              Start Orchestrating
            </button>
            <button className="btn btn-secondary cta-secondary">
              See the Demo
            </button>
          </div>
          <div className="hero-social-proof">
            <p className="proof-text">Trusted by scrappy teams building the future</p>
            <div className="proof-badges">
              <span className="proof-badge">🔥 Early Access</span>
              <span className="proof-badge">🌱 100% Open Source</span>
              <span className="proof-badge">⚡ Zero Lock-in</span>
            </div>
          </div>
        </div>
        <div className="hero-visual">
          <div className="orchestration-demo">
            <div className="demo-label">
              {orchestrationState === 'chaos' ? '😵‍💫 Without Orchestration' : '🎼 With FINALBOSS'}
            </div>
            <div className={`agent-network ${orchestrationState}`}>
              <div className="agent-node conductor">🎼</div>
              <div className="connection-lines">
                <div className="connection"></div>
                <div className="connection"></div>
                <div className="connection"></div>
                <div className="connection"></div>
              </div>
              <div className="agent-node">🤖</div>
              <div className="agent-node">�</div>
              <div className="agent-node">⚡</div>
              <div className="agent-node">📊</div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default HeroSection;
