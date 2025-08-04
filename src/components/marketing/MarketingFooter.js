import React from 'react';

const LinkGroup = ({ title, links }) => {
  return (
    <div className="link-group">
      <h4 className="text-lg font-semibold">{title}</h4>
      {links.map((link, index) => (
        <a key={index} href={link.href} className="transition-colors">{link.text}</a>
      ))}
    </div>
  );
};

const MarketingFooter = () => {
  const linkGroups = [
    {
      title: 'Community',
      links: [
        { href: '#docs', text: 'Documentation' },
        { href: '#github', text: 'GitHub' },
        { href: '#roadmap', text: 'Roadmap' }
      ]
    },
    {
      title: 'Connect',
      links: [
        { href: '#discord', text: 'Discord' },
        { href: '#twitter', text: 'Twitter' },
        { href: '#blog', text: 'Blog' }
      ]
    }
  ];

  return (
    <footer className="marketing-footer">
      <div className="container">
        <div className="footer-content">
          <div className="footer-brand">
            <h3 className="text-xl font-black">🤖 FINALBOSS</h3>
            <p className="text-base">Building the future of agent orchestration, together</p>
          </div>
          <div className="footer-links">
            {linkGroups.map((group, index) => (
              <LinkGroup
                key={index}
                title={group.title}
                links={group.links}
              />
            ))}
          </div>
        </div>
        <div className="footer-bottom">
          <p className="text-sm">&copy; 2025 FINALBOSS. Made with ❤️ for the AI community.</p>
        </div>
      </div>
    </footer>
  );
};

export default MarketingFooter;
