import { CATEGORY_COLORS } from '../constants/toolConstants';

/**
 * Format category or status string for display
 * @param {string} text - The text to format
 * @returns {string} Formatted text
 */
export const formatCategory = (text) => {
  return text.split('_').map(word => 
    word.charAt(0).toUpperCase() + word.slice(1)
  ).join(' ');
};

/**
 * Format tool type string for display
 * @param {string} type - The type to format
 * @returns {string} Formatted type
 */
export const formatType = (type) => {
  return type.split('_').map(word => 
    word.charAt(0).toUpperCase() + word.slice(1)
  ).join(' ');
};

/**
 * Format date string for display
 * @param {string} dateString - The date string to format
 * @returns {string} Formatted date
 */
export const formatDate = (dateString) => {
  return new Date(dateString).toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  });
};

/**
 * Get color for a tool category
 * @param {string} category - The category name
 * @returns {string} Color hex code
 */
export const getCategoryColor = (category) => {
  return CATEGORY_COLORS[category] || CATEGORY_COLORS.other;
};
