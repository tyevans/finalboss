import React from 'react';
import { Bot, Brain, Settings, Download, RotateCcw, Eye, EyeOff } from 'lucide-react';

const ChatHeader = ({ 
  session, 
  agent, 
  streamMode,
  wsConnectionStatus,
  showMemory,
  showSettings,
  incognitoMode,
  onToggleMemory,
  onToggleSettings,
  onToggleIncognito,
  onExportConversation,
  onClearConversation,
  onClose,
  formatLastActivity
}) => {
  return (
    <div className="chat-header">
      <div className="chat-header-info">
        <h1 className="chat-title">
          <Bot className="title-icon" />
          {session.title || `Chat with ${agent.name}`}
        </h1>
        <div className="session-info">
          <span className="agent-name">with {agent.name}</span>
          <span className="session-id">Session: {session.id.slice(0, 8)}...</span>
          {incognitoMode && (
            <span className="incognito-badge" style={{ color: 'var(--color-warning)', fontWeight: 'bold' }}>
              🕵️ Incognito Mode
            </span>
          )}
        </div>
        <div className="chat-stats">
          <span>{session.message_count} messages</span>
          <span>{session.total_tokens_used} tokens</span>
          <span>${session.total_cost.toFixed(4)}</span>
          <span>{formatLastActivity(session.last_message_at)}</span>
          {streamMode && (
            <span className={`ws-status ws-${wsConnectionStatus}`}>
              {wsConnectionStatus === 'connected' && '🟢 Streaming'}
              {wsConnectionStatus === 'connecting' && '🟡 Connecting'}
              {wsConnectionStatus === 'disconnected' && '🔴 Disconnected'}
              {wsConnectionStatus === 'error' && '🔴 Error'}
            </span>
          )}
        </div>
      </div>
      <div className="chat-header-actions">
        <button
          className={`btn ${incognitoMode ? 'btn-primary' : 'btn-secondary'}`}
          onClick={onToggleIncognito}
          title={incognitoMode ? "Incognito Mode ON - Chat will be deleted on close" : "Toggle Incognito Mode"}
        >
          {incognitoMode ? <EyeOff className="btn-icon" /> : <Eye className="btn-icon" />}
        </button>
        <button
          className="btn btn-secondary"
          onClick={onToggleMemory}
          title="View Memory"
        >
          <Brain className="btn-icon" />
        </button>
        <button
          className="btn btn-secondary"
          onClick={onToggleSettings}
          title="Settings"
        >
          <Settings className="btn-icon" />
        </button>
        <button
          className="btn btn-secondary"
          onClick={onExportConversation}
          title="Export Conversation"
        >
          <Download className="btn-icon" />
        </button>
        <button
          className="btn btn-warning"
          onClick={onClearConversation}
          title="Clear Conversation"
        >
          <RotateCcw className="btn-icon" />
        </button>
        <button className="btn btn-secondary" onClick={onClose}>
          ✕
        </button>
      </div>
    </div>
  );
};

export default ChatHeader;