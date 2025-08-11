import React from 'react';
import { History, Plus } from 'lucide-react';
import ConversationCard from './ConversationCard';
import PaginationControls from './PaginationControls';
import EmptyState from './EmptyState';

const RecentConversations = ({
  filteredSessions,
  agents,
  searchQuery,
  currentPage,
  totalPages,
  totalSessions,
  hasNextPage,
  loadingMore,
  onSessionSelect,
  onPageChange,
  onLoadMore,
  onTabChange
}) => {
  if (filteredSessions.length === 0) {
    return (
      <div className="recent-conversations-section">
        <EmptyState
          icon={History}
          title={searchQuery ? 'No conversations found' : 'No recent conversations'}
          description={
            searchQuery
              ? 'Try adjusting your search terms'
              : 'Start a conversation with an agent to see it here'
          }
          actionLabel={!searchQuery ? 'Start Your First Chat' : null}
          onAction={!searchQuery ? () => onTabChange('agents') : null}
        />
      </div>
    );
  }

  return (
    <div className="recent-conversations-section">
      <div className="conversations-grid">
        {filteredSessions.map(session => {
          const agent = agents.find(a => a.id === session.agent_id);
          return (
            <ConversationCard
              key={session.id}
              session={session}
              agent={agent}
              onSelect={onSessionSelect}
            />
          );
        })}
      </div>
      
      {!searchQuery && filteredSessions.length > 0 && (
        <PaginationControls
          currentPage={currentPage}
          totalPages={totalPages}
          totalItems={totalSessions}
          itemsPerPage={6}
          hasNextPage={hasNextPage}
          loadingMore={loadingMore}
          onPageChange={onPageChange}
          onLoadMore={onLoadMore}
        />
      )}
    </div>
  );
};

export default RecentConversations;