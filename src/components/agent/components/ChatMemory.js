import React from 'react';

const ChatMemory = ({ session, sessionMemory, messages }) => {
  return (
    <div className="chat-memory">
      <h3>Session Memory</h3>
      <div className="memory-sections">
        <div className="memory-section">
          <h4>Recent Session Messages ({sessionMemory.length})</h4>
          <div className="memory-items">
            {sessionMemory.slice(-5).map((msg, index) => (
              <div key={index} className="memory-item">
                <div className="memory-summary">
                  {msg.content?.substring(0, 100)}...
                </div>
                <div className="memory-meta">
                  {msg.role} • {new Date(msg.timestamp).toLocaleDateString()}
                </div>
              </div>
            ))}
            {sessionMemory.length === 0 && (
              <div className="memory-empty">
                No memory items yet. Start chatting to build context.
              </div>
            )}
          </div>
        </div>
        <div className="memory-section">
          <h4>Session Info</h4>
          <div className="memory-items">
            <div className="memory-item">
              <div className="memory-info-row">
                <span className="memory-label">Session ID:</span>
                <span className="memory-value">{session.id}</span>
              </div>
              <div className="memory-info-row">
                <span className="memory-label">Messages:</span>
                <span className="memory-value">{messages.length}</span>
              </div>
              <div className="memory-info-row">
                <span className="memory-label">Memory Enabled:</span>
                <span className="memory-value">
                  {session.memory_enabled ? 'Yes' : 'No'}
                </span>
              </div>
              <div className="memory-info-row">
                <span className="memory-label">Created:</span>
                <span className="memory-value">
                  {new Date(session.created_at).toLocaleString()}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatMemory;