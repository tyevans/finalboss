import React from 'react';

const HeroSection = () => {
  return (
    <section className="hero-section section">
      <div className="container">
        <div className="hero-content">
          <h1 className="hero-title">
            The Ultimate
            <span className="highlight"> Agent Orchestration </span>
            Platform
          </h1>
          <p className="hero-description">
            Deploy, manage, and scale intelligent agents across your entire infrastructure. 
            FINALBOSS provides enterprise-grade orchestration, monitoring, and optimization 
            for autonomous AI systems.
          </p>
          <div className="hero-actions flex gap-4">
            <button className="btn btn-primary cta-primary">
              Get Early Access
            </button>
            <button className="btn btn-secondary cta-secondary">
              Watch Demo
            </button>
          </div>
        </div>
        <div className="hero-visual">
          <div className="agent-grid">
            <div className="agent-node active">🤖</div>
            <div className="agent-node">🔧</div>
            <div className="agent-node active">⚡</div>
            <div className="agent-node">🛡️</div>
            <div className="agent-node active">📊</div>
            <div className="agent-node">🎯</div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default HeroSection;
