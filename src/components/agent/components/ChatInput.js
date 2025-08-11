import React from 'react';
import { Send } from 'lucide-react';

const ChatInput = ({ 
  currentMessage, 
  isLoading, 
  error,
  onMessageChange, 
  onSendMessage, 
  onKeyPress 
}) => {
  return (
    <div className="chat-input">
      <div className="input-container">
        <textarea
          value={currentMessage}
          onChange={(e) => onMessageChange(e.target.value)}
          onKeyPress={onKeyPress}
          placeholder="Type your message here... (Enter to send, Shift+Enter for new line)"
          disabled={isLoading}
          rows="1"
          className="message-input"
        />
        <button
          onClick={onSendMessage}
          disabled={isLoading || !currentMessage.trim()}
          className="send-button"
        >
          <Send className="send-icon" />
        </button>
      </div>
      {error && (
        <div className="input-error">
          {error}
        </div>
      )}
    </div>
  );
};

export default ChatInput;