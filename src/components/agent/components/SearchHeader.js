import React from 'react';
import { Search } from 'lucide-react';

const SearchHeader = ({ searchQuery, onSearchChange }) => {
  return (
    <div className="search-header">
      <div className="search-container">
        <div className="search-input-wrapper">
          <Search className="search-icon" />
          <input
            type="text"
            placeholder="Search conversations and agents..."
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            className="search-input"
          />
        </div>
      </div>
    </div>
  );
};

export default SearchHeader;