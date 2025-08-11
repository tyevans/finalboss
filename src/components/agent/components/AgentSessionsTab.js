import React from 'react';
import { useNavigate } from 'react-router-dom';
import PropTypes from 'prop-types';

const AgentSessionsTab = ({ chatSessions }) => {
  const navigate = useNavigate();

  return (
    <div className="tab-content">
      <h3>Chat Sessions</h3>
      {chatSessions.length > 0 ? (
        <div className="sessions-list">
          {chatSessions.map(session => (
            <div key={session.id} className="session-item">
              <div className="session-info">
                <span className="session-id">{session.id}</span>
                <span className="session-date">
                  {new Date(session.created_at).toLocaleString()}
                </span>
              </div>
              <button
                className="btn btn--small"
                onClick={() => navigate(`/chat?sessionId=${session.id}`)}
              >
                View Session
              </button>
            </div>
          ))}
        </div>
      ) : (
        <p className="no-data">No chat sessions found</p>
      )}
    </div>
  );
};

AgentSessionsTab.propTypes = {
  chatSessions: PropTypes.array.isRequired
};

export default AgentSessionsTab;