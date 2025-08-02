import React from 'react';
import TemplateCard from './TemplateCard';

const TemplateGrid = ({ 
  templates, 
  templateUsage, 
  onTemplateClick, 
  onToggleActive, 
  onDelete, 
  onCreateFirst,
  currentUser 
}) => {
  // Ensure templates is always an array
  const templatesArray = Array.isArray(templates) ? templates : [];
  
  if (templatesArray.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state-icon">📋</div>
        <h3 className="empty-state-title">No Templates Found</h3>
        <p className="empty-state-description">
          Create your first project template to help standardize and accelerate project creation.
        </p>
        <button 
          className="btn btn-primary"
          onClick={onCreateFirst}
        >
          Create First Template
        </button>
      </div>
    );
  }

  return (
    <div className="card-grid card-grid-3">
      {templatesArray.map(template => (
        <TemplateCard
          key={template.id}
          template={template}
          usage={templateUsage[template.id]}
          onToggleActive={onToggleActive}
          onDelete={onDelete}
          onClick={() => onTemplateClick(template)}
          currentUser={currentUser}
        />
      ))}
    </div>
  );
};

export default TemplateGrid;
