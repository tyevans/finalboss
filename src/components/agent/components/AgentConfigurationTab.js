import React from 'react';
import PropTypes from 'prop-types';

const AgentConfigurationTab = ({ agent }) => {
  return (
    <div className="tab-content">
      <div className="configuration-section">
        <h3>Agent Configuration</h3>
        <div className="config-editor">
          <pre className="config-display">
            {JSON.stringify(agent.config || {}, null, 2)}
          </pre>
        </div>
      </div>
    </div>
  );
};

AgentConfigurationTab.propTypes = {
  agent: PropTypes.object.isRequired
};

export default AgentConfigurationTab;