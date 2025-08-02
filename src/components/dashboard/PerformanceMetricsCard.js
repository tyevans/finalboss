import React, { useState, useEffect } from 'react';

const PerformanceMetricsCard = () => {
  const [metrics, setMetrics] = useState({
    cpu: { value: 65, label: 'CPU Usage', status: 'normal' },
    memory: { value: 42, label: 'Memory', status: 'normal' },
    network: { value: 78, label: 'Network I/O', status: 'warning' },
    agentLoad: { value: 34, label: 'Agent Load', status: 'normal' }
  });

  const getMetricColor = (value, status) => {
    if (status === 'error' || value >= 90) return 'var(--color-accent-red)';
    if (status === 'warning' || value >= 75) return 'var(--color-accent-orange)';
    return 'var(--gradient-primary)';
  };

  const getMetricStatusClass = (value, status) => {
    if (status === 'error' || value >= 90) return 'error';
    if (status === 'warning' || value >= 75) return 'warning';
    return 'success';
  };

  return (
    <div className="card glass-container">
      <div className="card-header">
        <h3 className="card-title">Performance Metrics</h3>
        <button className="btn btn-sm">
          Details
        </button>
      </div>
      <div className="card-body">
        {/* Following Tufte's principle: maximize data-ink ratio with clear hierarchy */}
        <div className="metrics-grid">
          {Object.entries(metrics).map(([key, metric]) => (
            <div key={key} className="metric-item">
              <div className="flex justify-between items-center mb-2">
                <div className="metric-label">{metric.label}</div>
                <div className={`metric-value text-lg font-bold ${
                  getMetricStatusClass(metric.value, metric.status) === 'error' ? 'text-danger' :
                  getMetricStatusClass(metric.value, metric.status) === 'warning' ? 'text-warning' :
                  'text-white'
                }`}>
                  {metric.value}%
                </div>
              </div>
              <div className="metric-bar">
                <div 
                  className={`metric-fill metric-fill-${getMetricStatusClass(metric.value, metric.status)}`}
                  style={{ width: `${metric.value}%` }}
                ></div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default PerformanceMetricsCard;
