import React from 'react';

const ProblemSection = () => {
  return (
    <section className="problem-section section">
      <div className="container">
        <div className="problem-content">
          <div className="problem-intro">
            <h2 className="section-title">
              Every AI agent is brilliant.<br />
              <span className="highlight">Together, they're chaos.</span>
            </h2>
            <p className="section-description">
              You've built amazing AI agents. They work perfectly... in isolation. 
              But the moment you try to make them collaborate, everything breaks down.
            </p>
          </div>

          <div className="chaos-vs-harmony">
            <div className="scenario chaos-scenario">
              <div className="scenario-header">
                <h3>😵‍💫 The Current Reality</h3>
                <p>Agent integration nightmare</p>
              </div>
              <div className="pain-points">
                <div className="pain-point">
                  <span className="pain-icon">💥</span>
                  <div className="pain-text">
                    <strong>Integration Hell</strong>
                    <p>Every agent speaks a different protocol</p>
                  </div>
                </div>
                <div className="pain-point">
                  <span className="pain-icon">🔥</span>
                  <div className="pain-text">
                    <strong>State Management Chaos</strong>
                    <p>Who knows what? When? Race conditions everywhere</p>
                  </div>
                </div>
                <div className="pain-point">
                  <span className="pain-icon">⏰</span>
                  <div className="pain-text">
                    <strong>Endless Infrastructure Work</strong>
                    <p>More time managing connections than building features</p>
                  </div>
                </div>
                <div className="pain-point">
                  <span className="pain-icon">🤯</span>
                  <div className="pain-text">
                    <strong>Debugging Nightmares</strong>
                    <p>Failures cascade, blame spreads, clarity disappears</p>
                  </div>
                </div>
              </div>
            </div>

            <div className="scenario harmony-scenario">
              <div className="scenario-header">
                <h3>🎼 With FINALBOSS</h3>
                <p>Orchestrated harmony</p>
              </div>
              <div className="benefits">
                <div className="benefit">
                  <span className="benefit-icon">✨</span>
                  <div className="benefit-text">
                    <strong>Universal Translation</strong>
                    <p>All agents speak the same language</p>
                  </div>
                </div>
                <div className="benefit">
                  <span className="benefit-icon">🎯</span>
                  <div className="benefit-text">
                    <strong>Smart Coordination</strong>
                    <p>Agents know what others are doing, when they're doing it</p>
                  </div>
                </div>
                <div className="benefit">
                  <span className="benefit-icon">🚀</span>
                  <div className="benefit-text">
                    <strong>Focus on Building</strong>
                    <p>Infrastructure that just works, so you can create</p>
                  </div>
                </div>
                <div className="benefit">
                  <span className="benefit-icon">🔍</span>
                  <div className="benefit-text">
                    <strong>Crystal Clear Insights</strong>
                    <p>See everything, understand everything, fix anything</p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="transformation-cta">
            <p className="transformation-text">
              "We went from 3 weeks of integration work per agent to <strong>3 minutes</strong>. 
              Now we're building features, not fighting infrastructure."
            </p>
            <div className="testimonial-attribution">
              <span className="testimonial-author">— Early Access Developer</span>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};

export default ProblemSection;
