import React from 'react';
import ToolCard from './ToolCard';
import './ToolsGrid.css';

const ToolsGrid = ({ tools, onViewTool, onEditTool, onDeleteTool }) => {
  if (!tools || tools.length === 0) {
    return null;
  }

  return (
    <div className="tools-grid">
      {tools.map(tool => (
        <ToolCard
          key={tool.id}
          tool={tool}
          onView={onViewTool}
          onEdit={onEditTool}
          onDelete={onDeleteTool}
        />
      ))}
    </div>
  );
};

export default ToolsGrid;
