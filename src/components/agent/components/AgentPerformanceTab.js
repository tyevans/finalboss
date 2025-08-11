import React from 'react';
import PropTypes from 'prop-types';

const AgentPerformanceTab = ({ performanceData }) => {
  return (
    <div className="tab-content">
      <h3>Performance Analytics</h3>
      {performanceData ? (
        <div className="performance-grid">
          <div className="performance-card">
            <h4>Response Times</h4>
            <div className="performance-metrics">
              <div className="metric">
                <span className="metric-label">Min:</span>
                <span className="metric-value">{performanceData.min_response_time}ms</span>
              </div>
              <div className="metric">
                <span className="metric-label">Max:</span>
                <span className="metric-value">{performanceData.max_response_time}ms</span>
              </div>
              <div className="metric">
                <span className="metric-label">Avg:</span>
                <span className="metric-value">{performanceData.avg_response_time}ms</span>
              </div>
            </div>
          </div>
          <div className="performance-card">
            <h4>Request Statistics</h4>
            <div className="performance-metrics">
              <div className="metric">
                <span className="metric-label">Total:</span>
                <span className="metric-value">{performanceData.total_requests}</span>
              </div>
              <div className="metric">
                <span className="metric-label">Successful:</span>
                <span className="metric-value">{performanceData.successful_requests}</span>
              </div>
              <div className="metric">
                <span className="metric-label">Failed:</span>
                <span className="metric-value">{performanceData.failed_requests}</span>
              </div>
            </div>
          </div>
        </div>
      ) : (
        <p className="no-data">No performance data available</p>
      )}
    </div>
  );
};

AgentPerformanceTab.propTypes = {
  performanceData: PropTypes.object
};

export default AgentPerformanceTab;