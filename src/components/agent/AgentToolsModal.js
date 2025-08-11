import React from 'react';
import AgentToolManager from './AgentToolManager';
import './AgentToolsModal.css';

const AgentToolsModal = ({ agent, currentOrganization, onClose, onUpdate }) => {
  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content agent-tools-modal-wrapper" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <button className="modal-close-btn" onClick={onClose}>
            ✕
          </button>
        </div>
        
        <div className="modal-body-full">
          <AgentToolManager 
            agent={agent}
            currentOrganization={currentOrganization}
            onUpdate={onUpdate}
          />
        </div>
      </div>
    </div>
  );
};

export default AgentToolsModal;