import React from 'react';
import BackendCard from './BackendCard';

const BackendGrid = ({ 
  backends, 
  backendHealth, 
  backendMetrics, 
  onUpdate, 
  onDelete, 
  onBackendClick, 
  onConfigure,
  onCreateFirst 
}) => {
  if (backends.length === 0) {
    return (
      <div className="content-section">
        <div className="empty-state">
          <div className="empty-state-icon">🧠</div>
          <h3 className="empty-state-title">No Inference Backends Found</h3>
          <p className="empty-state-description">
            Add your first inference backend to start processing AI workloads.
          </p>
          <button 
            className="btn btn-primary"
            onClick={onCreateFirst}
          >
            Add First Backend
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="content-section">
      <div className="grid grid-cols-1 gap-6">
        {backends.map(backend => (
          <BackendCard
            key={backend.id}
            backend={backend}
            health={backendHealth[backend.id]}
            metrics={backendMetrics[backend.id]}
            onUpdate={onUpdate}
            onDelete={onDelete}
            onConfigure={onConfigure}
            onClick={() => onBackendClick(backend)}
          />
        ))}
      </div>
    </div>
  );
};

export default BackendGrid;
