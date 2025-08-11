import React from 'react';
import PropTypes from 'prop-types';

const AgentQueriesTab = ({ recentQueries }) => {
  return (
    <div className="tab-content">
      <h3>Recent Queries</h3>
      {recentQueries.length > 0 ? (
        <div className="queries-list">
          {recentQueries.map(query => (
            <div key={query.id} className="query-item">
              <div className="query-header">
                <span className="query-date">
                  {new Date(query.created_at).toLocaleString()}
                </span>
                <span className={`query-status query-status--${query.status}`}>
                  {query.status}
                </span>
              </div>
              <div className="query-content">
                <p className="query-text">{query.query}</p>
                {query.response && (
                  <p className="query-response">{query.response}</p>
                )}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="no-data">No queries found</p>
      )}
    </div>
  );
};

AgentQueriesTab.propTypes = {
  recentQueries: PropTypes.array.isRequired
};

export default AgentQueriesTab;