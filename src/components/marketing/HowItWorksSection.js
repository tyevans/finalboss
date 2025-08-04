import React, { useState } from 'react';

const HowItWorksSection = () => {
  const [activeStep, setActiveStep] = useState(1);

  const steps = [
    {
      number: '01',
      title: 'Connect',
      subtitle: 'Your agents, any protocol',
      description: 'Point us to your agents – REST APIs, GraphQL, WebSockets, or custom protocols. Our CLI and SDKs make this stupidly simple.',
      details: [
        'Auto-discovery of API schemas',
        'Universal protocol translation',
        'Zero-code integration for standard APIs',
        'Custom adapters for unique systems'
      ],
      icon: '🔌',
      code: `# Connect your first agent in 30 seconds
finalboss connect my-agent \\
  --url https://api.myservice.com \\
  --type rest \\
  --auto-discover`
    },
    {
      number: '02',
      title: 'Orchestrate',
      subtitle: 'Define the harmony',
      description: 'Tell us how your agents should work together. Use our visual flow builder or write simple YAML configs.',
      details: [
        'Visual workflow designer',
        'Conditional logic and branching',
        'Real-time collaboration features',
        'Version control and rollbacks'
      ],
      icon: '🎼',
      code: `# Define agent workflows in simple YAML
workflow: customer-onboarding
steps:
  - agent: identity-verification
    on_success: credit-check
  - agent: credit-check
    on_success: account-creation
    on_failure: manual-review`
    },
    {
      number: '03',
      title: 'Scale',
      subtitle: 'Rock solid, infinitely flexible',
      description: 'Your orchestrated agents automatically scale, heal, and evolve. Monitor everything from our beautiful dashboards.',
      details: [
        'Auto-scaling based on demand',
        'Circuit breakers and failover',
        'Real-time monitoring and alerts',
        'Performance optimization suggestions'
      ],
      icon: '🚀',
      code: `# Monitor your agent symphony
finalboss dashboard
# ✅ 1.2M requests today
# ⚡ 99.9% uptime
# 🎯 0.3s avg response time
# 🔥 15 agents orchestrated`
    }
  ];

  return (
    <section className="how-it-works-section section">
      <div className="container">
        <div className="section-header">
          <h2 className="section-title">
            From chaos to harmony in <span className="highlight">3 simple steps</span>
          </h2>
          <p className="section-description">
            We've made agent orchestration so simple, you'll wonder why it was ever hard.
          </p>
        </div>

        <div className="steps-container">
          <div className="steps-navigation">
            {steps.map((step, index) => (
              <button
                key={index}
                className={`step-nav ${activeStep === index + 1 ? 'active' : ''}`}
                onClick={() => setActiveStep(index + 1)}
              >
                <span className="step-number">{step.number}</span>
                <span className="step-title">{step.title}</span>
              </button>
            ))}
          </div>

          <div className="step-content">
            {steps.map((step, index) => (
              <div
                key={index}
                className={`step-panel ${activeStep === index + 1 ? 'active' : ''}`}
              >
                <div className="step-info">
                  <div className="step-header">
                    <span className="step-icon">{step.icon}</span>
                    <div>
                      <h3 className="step-title-large">{step.title}</h3>
                      <p className="step-subtitle">{step.subtitle}</p>
                    </div>
                  </div>
                  <p className="step-description">{step.description}</p>
                  <ul className="step-details">
                    {step.details.map((detail, idx) => (
                      <li key={idx}>{detail}</li>
                    ))}
                  </ul>
                </div>
                <div className="step-demo">
                  <div className="code-demo">
                    <div className="code-header">
                      <span className="code-title">Terminal</span>
                      <div className="code-controls">
                        <span className="code-dot red"></span>
                        <span className="code-dot yellow"></span>
                        <span className="code-dot green"></span>
                      </div>
                    </div>
                    <pre className="code-content">
                      <code>{step.code}</code>
                    </pre>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="process-cta">
          <p className="cta-text">
            Ready to turn your AI chaos into orchestrated harmony?
          </p>
          <button className="btn btn-primary cta-primary">
            Start Your Symphony
          </button>
        </div>
      </div>
    </section>
  );
};

export default HowItWorksSection;
