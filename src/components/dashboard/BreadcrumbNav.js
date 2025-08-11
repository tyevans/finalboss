import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ChevronRight, Home } from 'lucide-react';
import './BreadcrumbNav.css';

const BreadcrumbNav = ({ activeTab, currentOrganization, navigationPath = [] }) => {
  const navigate = useNavigate();
  // Generate breadcrumb based on current context
  const generateBreadcrumb = () => {
    const breadcrumbs = [];
    
    // Always start with organization context
    if (currentOrganization) {
      breadcrumbs.push({
        id: 'org',
        label: currentOrganization.name,
        icon: 'organization',
        clickable: false
      });
    }

    // Add current section
    const sectionLabels = {
      overview: 'Dashboard',
      projects: 'Projects',
      agents: 'Agents',
      backends: 'Inference Backends',
      users: 'Team Members',
      organizations: 'Organizations',
      settings: 'Settings'
    };

    if (activeTab && sectionLabels[activeTab]) {
      breadcrumbs.push({
        id: activeTab,
        label: sectionLabels[activeTab],
        icon: activeTab,
        clickable: true
      });
    }

    // Add any additional path segments
    navigationPath.forEach(pathItem => {
      breadcrumbs.push({
        id: pathItem.id,
        label: pathItem.label,
        clickable: pathItem.clickable !== false
      });
    });

    return breadcrumbs;
  };

  const breadcrumbs = generateBreadcrumb();

  if (breadcrumbs.length <= 1) return null;

  return (
    <nav className="breadcrumb-nav" aria-label="Breadcrumb">
      <ol className="breadcrumb-list">
        {breadcrumbs.map((crumb, index) => (
          <li key={crumb.id} className="breadcrumb-item">
            {index > 0 && (
              <ChevronRight className="breadcrumb-separator" size={14} />
            )}
            {crumb.clickable ? (
              <button
                className="breadcrumb-link"
                onClick={() => {
                  const routeMap = {
                    'overview': '/dashboard',
                    'organizations': '/organizations',
                    'projects': '/projects',
                    'agents': '/agents',
                    'tools': '/tools',
                    'backends': '/backends',
                    'users': '/users'
                  };
                  navigate(routeMap[crumb.id] || '/dashboard');
                }}
                type="button"
              >
                {index === 0 && <Home size={14} className="breadcrumb-icon" />}
                {crumb.label}
              </button>
            ) : (
              <span className="breadcrumb-current">
                {index === 0 && <Home size={14} className="breadcrumb-icon" />}
                {crumb.label}
              </span>
            )}
          </li>
        ))}
      </ol>
    </nav>
  );
};

export default BreadcrumbNav;
