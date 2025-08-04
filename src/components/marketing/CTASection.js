import React from 'react';

const CTASection = () => {
  return (
    <section className="cta-section section">
      <div className="container">
        <div className="cta-content">
          <div className="cta-header">
            <h2 className="text-4xl font-extrabold">
              Stop fighting infrastructure.<br />
              <span className="highlight">Start building the future.</span>
            </h2>
            <p className="text-xl">
              Join the developers who've already discovered that agent orchestration 
              doesn't have to be hard. Your AI symphony is waiting.
            </p>
          </div>
          
          <div className="cta-options">
            <div className="cta-primary-option">
              <h3>🚀 Ready to orchestrate?</h3>
              <p>Get early access and start building today</p>
              <button className="btn btn-primary cta-primary large">
                Request Early Access
              </button>
              <span className="cta-note">Free during early access • No credit card required</span>
            </div>
            
            <div className="cta-secondary-option">
              <h3>🤔 Want to learn more?</h3>
              <p>See FINALBOSS in action with our interactive demo</p>
              <button className="btn btn-secondary cta-secondary large">
                Try Interactive Demo
              </button>
              <span className="cta-note">5-minute demo • No signup required</span>
            </div>
          </div>

          <div className="cta-community">
            <p className="community-text">
              Or join our growing community of agent orchestration pioneers
            </p>
            <div className="community-links">
              <a href="#" className="community-link">
                <span className="link-icon">📚</span>
                <span className="link-text">Read the Docs</span>
              </a>
              <a href="#" className="community-link">
                <span className="link-icon">💬</span>
                <span className="link-text">Join Discord</span>
              </a>
              <a href="#" className="community-link">
                <span className="link-icon">⭐</span>
                <span className="link-text">Star on GitHub</span>
              </a>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default CTASection;
