import React, { useState, useEffect } from 'react';
import { apiClient } from '../../apiClient';
import './AgentQueryInterface.css';

const AgentQueryInterface = ({ agent, currentOrganization, onClose }) => {
  const [message, setMessage] = useState('');
  const [response, setResponse] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [inferenceBackends, setInferenceBackends] = useState([]);
  const [selectedBackend, setSelectedBackend] = useState('');
  const [queryHistory, setQueryHistory] = useState([]);
  const [queryStats, setQueryStats] = useState(null);
  const [maxTokens, setMaxTokens] = useState(1000);
  const [temperature, setTemperature] = useState(0.7);
  const [stream, setStream] = useState(false);

  useEffect(() => {
    if (currentOrganization) {
      loadInferenceBackends();
      loadQueryHistory();
      loadQueryStats();
    }
  }, [currentOrganization, agent]);

  const loadInferenceBackends = async () => {
    try {
      console.log('Loading inference backends for organization:', currentOrganization?.id);
      const response = await apiClient.getInferenceBackends({
        organization_id: currentOrganization.id
        // Removed status filter to see all backends
      });
      console.log('API response:', response);
      
      // Check if response is an array or has a data property
      const backends = Array.isArray(response) ? response : (response.data || []);
      console.log('Processed backends:', backends);
      setInferenceBackends(backends);
      
      // Set default backend if agent has one configured
      if (agent.inference_backend_id) {
        setSelectedBackend(agent.inference_backend_id);
      } else if (backends.length > 0) {
        setSelectedBackend(backends[0].id);
      }
    } catch (err) {
      console.error('Failed to load inference backends:', err);
      console.error('Error details:', err.response || err.message || err);
      setError('Failed to load inference backends: ' + (err.message || 'Unknown error'));
    }
  };

  const loadQueryHistory = async () => {
    try {
      const history = await apiClient.getAgentQueryHistory(agent.id, { limit: 10 });
      setQueryHistory(history);
    } catch (err) {
      console.error('Failed to load query history:', err);
    }
  };

  const loadQueryStats = async () => {
    try {
      const stats = await apiClient.getAgentQueryStats(agent.id);
      setQueryStats(stats);
    } catch (err) {
      console.error('Failed to load query stats:', err);
    }
  };

  const handleQuery = async () => {
    if (!message.trim()) {
      setError('Please enter a message');
      return;
    }

    if (!selectedBackend && !agent.inference_backend_id) {
      setError('Please select an inference backend');
      return;
    }

    setLoading(true);
    setError(null);
    setResponse('');

    try {
      const queryData = {
        message: message.trim(),
        inference_backend_id: selectedBackend || undefined,
        max_tokens: maxTokens || undefined,
        temperature: temperature || undefined,
        stream: stream,
        context: {
          ui_source: 'agent-query-interface',
          timestamp: new Date().toISOString()
        }
      };

      const result = stream 
        ? await apiClient.queryAgentStream(agent.id, queryData)
        : await apiClient.queryAgent(agent.id, queryData);

      setResponse(result.response);
      
      // Refresh history and stats
      loadQueryHistory();
      loadQueryStats();
      
    } catch (err) {
      setError(err.message || 'Failed to query agent');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
      handleQuery();
    }
  };

  const formatTimestamp = (timestamp) => {
    return new Date(timestamp).toLocaleString();
  };

  const getBackendName = (backendId) => {
    const backend = inferenceBackends.find(b => b.id === backendId);
    return backend ? backend.name : 'Unknown Backend';
  };

  return (
    <div className="agent-query-interface">
      <div className="query-header">
        <h3>Query Agent: {agent.name}</h3>
        <button className="close-btn" onClick={onClose}>×</button>
      </div>

      {queryStats && (
        <div className="query-stats">
          <div className="stat-item">
            <span className="stat-label">Total Queries:</span>
            <span className="stat-value">{queryStats.total_queries}</span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Success Rate:</span>
            <span className="stat-value">
              {queryStats.total_queries > 0 
                ? Math.round((queryStats.successful_queries / queryStats.total_queries) * 100)
                : 0}%
            </span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Avg Response Time:</span>
            <span className="stat-value">{Math.round(queryStats.average_processing_time_ms)}ms</span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Total Cost:</span>
            <span className="stat-value">${queryStats.total_cost.toFixed(4)}</span>
          </div>
        </div>
      )}

      <div className="query-configuration">
        <div className="config-row">
          <div className="config-item">
            <label>Inference Backend:</label>
            <select 
              value={selectedBackend} 
              onChange={(e) => setSelectedBackend(e.target.value)}
              disabled={loading}
            >
              {agent.inference_backend_id && (
                <option value="">Use Agent Default</option>
              )}
              {inferenceBackends.length === 0 && (
                <option value="" disabled>No backends available</option>
              )}
              {inferenceBackends.map(backend => (
                <option key={backend.id} value={backend.id}>
                  {backend.name} ({backend.backend_type})
                </option>
              ))}
            </select>
            {inferenceBackends.length === 0 && (
              <div style={{fontSize: '12px', color: '#666', marginTop: '4px'}}>
                Debug: {inferenceBackends.length} backends loaded for org {currentOrganization?.id}
              </div>
            )}
          </div>
          <div className="config-item">
            <label>Max Tokens:</label>
            <input
              type="number"
              value={maxTokens}
              onChange={(e) => setMaxTokens(parseInt(e.target.value))}
              min="1"
              max="8192"
              disabled={loading}
            />
          </div>
          <div className="config-item">
            <label>Temperature:</label>
            <input
              type="number"
              value={temperature}
              onChange={(e) => setTemperature(parseFloat(e.target.value))}
              min="0"
              max="2"
              step="0.1"
              disabled={loading}
            />
          </div>
          <div className="config-item">
            <label>
              <input
                type="checkbox"
                checked={stream}
                onChange={(e) => setStream(e.target.checked)}
                disabled={loading}
              />
              Stream Response
            </label>
          </div>
        </div>
      </div>

      <div className="query-input">
        <textarea
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="Enter your message here... (Ctrl+Enter to send)"
          disabled={loading}
          rows={4}
        />
        <button 
          onClick={handleQuery} 
          disabled={loading || !message.trim()}
          className="query-btn"
        >
          {loading ? 'Processing...' : 'Send Query'}
        </button>
      </div>

      {error && (
        <div className="error-message">
          <strong>Error:</strong> {error}
        </div>
      )}

      {response && (
        <div className="query-response">
          <h4>Response:</h4>
          <div className="response-content">
            {response}
          </div>
        </div>
      )}

      {queryHistory.length > 0 && (
        <div className="query-history">
          <h4>Recent Queries:</h4>
          <div className="history-list">
            {queryHistory.map((query, index) => (
              <div key={query.query_id} className="history-item">
                <div className="history-header">
                  <span className="history-backend">{getBackendName(query.inference_backend_id)}</span>
                  <span className="history-time">{formatTimestamp(query.created_at)}</span>
                  <span className={`history-status ${query.status}`}>{query.status}</span>
                </div>
                <div className="history-message">
                  <strong>Q:</strong> {query.message}
                </div>
                {query.response && (
                  <div className="history-response">
                    <strong>A:</strong> {query.response}
                  </div>
                )}
                <div className="history-meta">
                  {query.processing_time_ms && <span>{query.processing_time_ms}ms</span>}
                  {query.tokens_used && <span>{query.tokens_used} tokens</span>}
                  {query.cost && <span>${query.cost.toFixed(4)}</span>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default AgentQueryInterface;
