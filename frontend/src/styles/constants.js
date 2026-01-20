/**
 * Common style constants for consistent styling across the application.
 */

// Paper/Card containers
export const PAPER_CONTAINER = {
  p: 3,
};

// Empty state messages
export const EMPTY_STATE = {
  py: 4,
  textAlign: 'center',
  color: 'text.secondary',
};

// Table totals row
export const TOTALS_ROW = {
  '& td': {
    fontWeight: 600,
    borderTop: 2,
  },
};

// Currency amount colors
export const CURRENCY_POSITIVE = {
  color: 'success.main',
  fontWeight: 500,
};

export const CURRENCY_NEGATIVE = {
  color: 'error.main',
  fontWeight: 500,
};

/**
 * Get currency color based on value
 * @param {number} amount - The currency amount
 * @returns {Object} - sx style object
 */
export const getCurrencyColor = (amount) => {
  return amount < 0 ? CURRENCY_NEGATIVE : CURRENCY_POSITIVE;
};

// Section spacing
export const SECTION_SPACING = {
  stack: { spacing: 3 },
  tabs: { mb: 2 },
  alert: { mt: 2 },
};

// File list item
export const FILE_LIST_ITEM = {
  display: 'block',
  fontSize: '0.75rem',
  color: 'text.secondary',
};
