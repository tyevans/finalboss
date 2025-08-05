import React from 'react';
import './ErrorMessage.css';

const ErrorMessage = ({ 
  message, 
  title = 'Error',
  type = 'error' // 'error', 'warning', 'info'
}) => {
  if (!message) return null;

  return (
    <div className={`error-message error-message--${type}`}>
      <div className="error-message__icon">
        {type === 'error' && '❌'}
        {type === 'warning' && '⚠️'}
        {type === 'info' && 'ℹ️'}
      </div>
      <div className="error-message__content">
        <div className="error-message__title">{title}</div>
        <div className="error-message__text">{message}</div>
      </div>
    </div>
  );
};

export default ErrorMessage;
