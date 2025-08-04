import React from 'react';
import { useAuth } from './AuthContext';
import './MarketingPage.css';
import {
  MarketingNav,
  HeroSection,
  FeaturesSection,
  StorySection,
  StatsSection,
  CTASection,
  MarketingFooter
} from './components/marketing';

const MarketingPage = () => {
  const { login } = useAuth();

  return (
    <div className="marketing-page">
      <div className="marketing-container">
        <MarketingNav onSignIn={login} />
        <main className="main-content">
          <HeroSection />
          <FeaturesSection />
          <StorySection />
          <StatsSection />
          <CTASection />
        </main>
        <MarketingFooter />
      </div>
    </div>
  );
};

export default MarketingPage;
