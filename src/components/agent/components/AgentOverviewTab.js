import React from 'react';
import PropTypes from 'prop-types';

const AgentOverviewTab = ({
  agent,
  metrics,
  editMode,
  formData,
  onFormChange,
  onShowToolsModal
}) => {
  return (
    <div className="tab-content" role="tabpanel" id="tab-panel-overview" aria-labelledby="tab-overview">
      <div className="overview-grid">
        {/* Description */}
        <div className="overview-card">
          <h3>Description</h3>
          {editMode ? (
            <textarea
              value={formData.description}
              onChange={(e) => onFormChange('description', e.target.value)}
              className="agent-details-textarea"
              rows={4}
            />
          ) : (
            <p>{agent.description || 'No description provided'}</p>
          )}
        </div>

        {/* Metrics */}
        <div className="overview-card">
          <h3>Metrics</h3>
          <div className="metrics-grid">
            <div className="metric-item">
              <div className="metric-value">{agent.total_requests || 0}</div>
              <div className="metric-label">Total Requests</div>
            </div>
            <div className="metric-item">
              <div className="metric-value">
                {agent.total_requests > 0 
                  ? `${((agent.successful_requests / agent.total_requests) * 100).toFixed(1)}%`
                  : 'N/A'
                }
              </div>
              <div className="metric-label">Success Rate</div>
            </div>
            <div className="metric-item">
              <div className="metric-value">
                {metrics?.uptime_percentage ? `${metrics.uptime_percentage.toFixed(1)}%` : 'N/A'}
              </div>
              <div className="metric-label">Uptime</div>
            </div>
            <div className="metric-item">
              <div className="metric-value">
                {metrics?.avg_response_time ? `${metrics.avg_response_time}ms` : 'N/A'}
              </div>
              <div className="metric-label">Avg Response Time</div>
            </div>
          </div>
        </div>

        {/* Tools */}
        <div className="overview-card">
          <h3>Assigned Tools</h3>
          <div className="tools-list">
            {agent.tools && agent.tools.length > 0 ? (
              agent.tools.map(tool => (
                <div key={tool.id} className="tool-item">
                  <span className="tool-name">{tool.name}</span>
                  <span className="tool-type">{tool.tool_type}</span>
                </div>
              ))
            ) : (
              <p className="no-data">No tools assigned</p>
            )}
          </div>
          <button
            className="btn btn--secondary btn--small"
            onClick={onShowToolsModal}
          >
            Manage Tools
          </button>
        </div>

        {/* Metadata */}
        <div className="overview-card">
          <h3>Metadata</h3>
          <div className="metadata-list">
            <div className="metadata-item">
              <span className="metadata-label">ID:</span>
              <span className="metadata-value">{agent.id}</span>
            </div>
            <div className="metadata-item">
              <span className="metadata-label">Slug:</span>
              <span className="metadata-value">{agent.slug}</span>
            </div>
            <div className="metadata-item">
              <span className="metadata-label">Created:</span>
              <span className="metadata-value">
                {new Date(agent.created_at).toLocaleString()}
              </span>
            </div>
            <div className="metadata-item">
              <span className="metadata-label">Updated:</span>
              <span className="metadata-value">
                {new Date(agent.updated_at).toLocaleString()}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

AgentOverviewTab.propTypes = {
  agent: PropTypes.object.isRequired,
  metrics: PropTypes.object,
  editMode: PropTypes.bool.isRequired,
  formData: PropTypes.object.isRequired,
  onFormChange: PropTypes.func.isRequired,
  onShowToolsModal: PropTypes.func.isRequired
};

export default AgentOverviewTab;