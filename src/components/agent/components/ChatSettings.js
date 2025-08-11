import React from 'react';

const ChatSettings = ({
  inferenceBackends,
  selectedBackend,
  temperature,
  maxTokens,
  streamMode,
  memoryContextEnabled,
  onBackendChange,
  onTemperatureChange,
  onMaxTokensChange,
  onStreamModeChange,
  onMemoryContextChange
}) => {
  return (
    <div className="chat-settings">
      <h3>Chat Settings</h3>
      <div className="settings-grid">
        <div className="setting-item">
          <label>Inference Backend:</label>
          <select
            value={selectedBackend}
            onChange={(e) => onBackendChange(e.target.value)}
          >
            {inferenceBackends.map(backend => (
              <option key={backend.id} value={backend.id}>
                {backend.name} ({backend.backend_type})
              </option>
            ))}
          </select>
        </div>
        <div className="setting-item">
          <label>Temperature:</label>
          <div className="range-input-group">
            <input
              type="range"
              min="0"
              max="2"
              step="0.1"
              value={temperature}
              onChange={(e) => onTemperatureChange(parseFloat(e.target.value))}
            />
            <span className="range-value">{temperature}</span>
          </div>
        </div>
        <div className="setting-item">
          <label>Max Tokens:</label>
          <input
            type="number"
            min="1"
            max="8192"
            value={maxTokens}
            onChange={(e) => onMaxTokensChange(parseInt(e.target.value))}
          />
        </div>
        <div className="setting-item">
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={streamMode}
              onChange={(e) => onStreamModeChange(e.target.checked)}
            />
            <span>Stream Response</span>
          </label>
        </div>
        <div className="setting-item">
          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={memoryContextEnabled}
              onChange={(e) => onMemoryContextChange(e.target.checked)}
            />
            <span>Enable Memory Context</span>
          </label>
        </div>
      </div>
    </div>
  );
};

export default ChatSettings;