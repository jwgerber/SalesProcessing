/**
 * Format a number as US currency.
 * @param {number} amount - The amount to format
 * @returns {string} Formatted currency string
 */
export function formatCurrency(amount) {
  if (amount === null || amount === undefined) {
    return '$0.00';
  }

  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
  }).format(amount);
}

/**
 * Format a date string for display.
 * @param {string} dateStr - ISO date string (YYYY-MM-DD)
 * @returns {string} Formatted date like "Mon 1/5"
 */
export function formatDateShort(dateStr) {
  if (!dateStr) return '';

  const date = new Date(dateStr + 'T00:00:00');
  const days = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
  const dayName = days[date.getDay()];
  const month = date.getMonth() + 1;
  const day = date.getDate();

  return `${dayName} ${month}/${day}`;
}

/**
 * Format a date string as full date.
 * @param {string} dateStr - ISO date string (YYYY-MM-DD)
 * @returns {string} Formatted date like "January 5, 2026"
 */
export function formatDateFull(dateStr) {
  if (!dateStr) return '';

  const date = new Date(dateStr + 'T00:00:00');
  return date.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'long',
    day: 'numeric',
  });
}

/**
 * Get the day name from a date string.
 * @param {string} dateStr - ISO date string (YYYY-MM-DD)
 * @returns {string} Day name like "Monday"
 */
export function getDayName(dateStr) {
  if (!dateStr) return '';

  const date = new Date(dateStr + 'T00:00:00');
  return date.toLocaleDateString('en-US', { weekday: 'long' });
}

/**
 * Get the start and end dates of the current week (Mon-Sun).
 * @returns {{ start: string, end: string }} ISO date strings
 */
export function getCurrentWeek() {
  const now = new Date();
  const dayOfWeek = now.getDay();
  const diffToMonday = dayOfWeek === 0 ? -6 : 1 - dayOfWeek;

  const monday = new Date(now);
  monday.setDate(now.getDate() + diffToMonday);

  const sunday = new Date(monday);
  sunday.setDate(monday.getDate() + 6);

  return {
    start: formatDateISO(monday),
    end: formatDateISO(sunday),
  };
}

/**
 * Get the start and end dates of the previous week (Mon-Sun).
 * @returns {{ start: string, end: string }} ISO date strings
 */
export function getLastWeek() {
  const now = new Date();
  const dayOfWeek = now.getDay();
  const diffToMonday = dayOfWeek === 0 ? -6 : 1 - dayOfWeek;

  const thisMonday = new Date(now);
  thisMonday.setDate(now.getDate() + diffToMonday);

  const lastMonday = new Date(thisMonday);
  lastMonday.setDate(thisMonday.getDate() - 7);

  const lastSunday = new Date(lastMonday);
  lastSunday.setDate(lastMonday.getDate() + 6);

  return {
    start: formatDateISO(lastMonday),
    end: formatDateISO(lastSunday),
  };
}

/**
 * Format a Date object as ISO date string (YYYY-MM-DD).
 * @param {Date} date - Date object
 * @returns {string} ISO date string
 */
export function formatDateISO(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, '0');
  const day = String(date.getDate()).padStart(2, '0');
  return `${year}-${month}-${day}`;
}

/**
 * Format a variance amount with sign.
 * @param {number} variance - Variance amount
 * @returns {string} Formatted variance like "+$2.50" or "-$1.25"
 */
export function formatVariance(variance) {
  if (variance === null || variance === undefined) {
    return '$0.00';
  }

  const formatted = formatCurrency(Math.abs(variance));
  if (variance > 0) {
    return `+${formatted}`;
  } else if (variance < 0) {
    return `-${formatted.replace('-', '')}`;
  }
  return formatted;
}

/**
 * Get CSS class for variance display.
 * @param {number} variance - Variance amount
 * @returns {string} CSS class name
 */
export function getVarianceColor(variance) {
  if (variance > 0.01) {
    return 'success'; // Over - green
  } else if (variance < -0.01) {
    return 'error'; // Under - red
  }
  return 'default';
}

/**
 * Sum an array of numbers.
 * @param {number[]} numbers - Array of numbers
 * @returns {number} Sum
 */
export function sum(numbers) {
  return numbers.reduce((acc, n) => acc + (n || 0), 0);
}

/**
 * Calculate totals for sales data.
 * @param {Array} salesArray - Array of sales data objects
 * @returns {Object} Totals object
 */
export function calculateSalesTotals(salesArray) {
  return {
    net_sales: sum(salesArray.map((s) => s.net_sales)),
    tax_collected: sum(salesArray.map((s) => s.tax_collected)),
    tips: sum(salesArray.map((s) => s.tips)),
    gift_card_sales: sum(salesArray.map((s) => s.gift_card_sales)),
    gift_card_redemptions: sum(salesArray.map((s) => s.gift_card_redemptions)),
    cash_payments: sum(salesArray.map((s) => s.cash_payments)),
    card_payments: sum(salesArray.map((s) => s.card_payments)),
    square_fees: sum(salesArray.map((s) => s.square_fees)),
    total_collected: sum(salesArray.map((s) => s.total_collected)),
  };
}
