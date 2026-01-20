import axios from 'axios';

// Create axios instance with base URL
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor (for future auth token injection)
api.interceptors.request.use(
  (config) => {
    // TODO: Add auth token when Supabase is set up
    // const token = getAccessToken();
    // if (token) {
    //   config.headers.Authorization = `Bearer ${token}`;
    // }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    // Handle common errors
    if (error.response) {
      // Server responded with error
      console.error('API Error:', error.response.data);
    } else if (error.request) {
      // Request made but no response
      console.error('Network Error:', error.message);
    }
    return Promise.reject(error);
  }
);

// =============================================================================
// Square API
// =============================================================================

export const squareApi = {
  /**
   * Fetch sales data from Square for a date range.
   * @param {string} startDate - Start date (YYYY-MM-DD)
   * @param {string} endDate - End date (YYYY-MM-DD)
   * @returns {Promise<{central: Array, inman: Array}>}
   */
  getSales: async (startDate, endDate) => {
    const response = await api.get('/square/sales', {
      params: { start_date: startDate, end_date: endDate },
    });
    return response.data;
  },

  /**
   * Get available Square locations.
   * @returns {Promise<Array>}
   */
  getLocations: async () => {
    const response = await api.get('/square/locations');
    return response.data;
  },

  /**
   * Upload Square CSV exports.
   * @param {FormData} formData - FormData with 'central' and/or 'inman' CSV files
   * @returns {Promise<Object>}
   */
  uploadCSV: async (formData) => {
    const response = await api.post('/square/upload-csv', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  /**
   * Get CSV upload status.
   * @returns {Promise<Object>}
   */
  getCSVStatus: async () => {
    const response = await api.get('/square/csv-status');
    return response.data;
  },

  /**
   * Delete uploaded CSV file for a location.
   * @param {string} location - 'central' or 'inman'
   * @returns {Promise<Object>}
   */
  deleteCSV: async (location) => {
    const response = await api.delete(`/square/delete-csv/${location}`);
    return response.data;
  },
};

// =============================================================================
// Google Sheets API
// =============================================================================

export const sheetsApi = {
  /**
   * Fetch cash variance data from Google Sheets.
   * @param {string} startDate - Start date (YYYY-MM-DD)
   * @param {string} endDate - End date (YYYY-MM-DD)
   * @param {string} location - 'central' or 'inman'
   * @returns {Promise<Array>}
   */
  getVariance: async (startDate, endDate, location) => {
    const response = await api.get('/sheets/variance', {
      params: { start_date: startDate, end_date: endDate, location },
    });
    return response.data;
  },

  /**
   * Fetch paid out items from Google Sheets.
   * @param {string} startDate - Start date (YYYY-MM-DD)
   * @param {string} endDate - End date (YYYY-MM-DD)
   * @param {string} location - 'central' or 'inman'
   * @returns {Promise<Array>}
   */
  getPaidOuts: async (startDate, endDate, location) => {
    const response = await api.get('/sheets/paidouts', {
      params: { start_date: startDate, end_date: endDate, location },
    });
    return response.data;
  },

  /**
   * Fetch all sheets data for both locations.
   * @param {string} startDate - Start date (YYYY-MM-DD)
   * @param {string} endDate - End date (YYYY-MM-DD)
   * @returns {Promise<{central: Object, inman: Object}>}
   */
  getAll: async (startDate, endDate) => {
    const response = await api.get('/sheets/all', {
      params: { start_date: startDate, end_date: endDate },
    });
    return response.data;
  },
};

// =============================================================================
// Transform API
// =============================================================================

export const transformApi = {
  /**
   * Generate journal entries preview.
   * @param {Object} data - { sales_data, variance_data, paid_outs, starting_journal_number }
   * @returns {Promise<{entries: Array, warnings: Array, unbalanced_days: Array}>}
   */
  preview: async (data) => {
    const response = await api.post('/transform/preview', data);
    return response.data;
  },

  /**
   * Validate journal entries balance.
   * @param {Array} entries - List of journal entries
   * @returns {Promise<{valid: boolean, unbalanced: Array}>}
   */
  validate: async (entries) => {
    const response = await api.post('/transform/validate', { entries });
    return response.data;
  },
};

// =============================================================================
// Export API
// =============================================================================

export const exportApi = {
  /**
   * Generate and download QuickBooks CSV.
   * @param {Array} entries - List of journal entries
   * @param {string} filename - Optional filename
   * @returns {Promise<Blob>}
   */
  downloadCsv: async (entries, filename) => {
    const response = await api.post(
      '/export/csv',
      { entries, filename },
      { responseType: 'blob' }
    );

    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', filename || 'sales_journal.csv');
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);

    return response.data;
  },
};

// =============================================================================
// Settings API
// =============================================================================

export const settingsApi = {
  /**
   * Get available QuickBooks accounts.
   * @returns {Promise<Array>}
   */
  getAccounts: async () => {
    const response = await api.get('/settings/accounts');
    return response.data;
  },

  /**
   * Get saved paid out mappings.
   * @returns {Promise<Array>}
   */
  getMappings: async () => {
    const response = await api.get('/settings/mappings');
    return response.data;
  },

  /**
   * Save a new paid out mapping.
   * @param {string} pattern - Description pattern to match
   * @param {string} account - QuickBooks account name
   * @returns {Promise<Object>}
   */
  saveMapping: async (pattern, account) => {
    const response = await api.post('/settings/mappings', { pattern, account });
    return response.data;
  },
};

// =============================================================================
// QuickBooks API
// =============================================================================

export const quickbooksApi = {
  /**
   * Initiate QuickBooks OAuth connection.
   * @returns {Promise<{auth_url: string, state: string}>}
   */
  connect: async () => {
    const response = await api.get('/quickbooks/auth/connect');
    return response.data;
  },

  /**
   * Get QuickBooks connection status.
   * @returns {Promise<{connected: boolean, company_name?: string, realm_id?: string}>}
   */
  getStatus: async () => {
    const response = await api.get('/quickbooks/status');
    return response.data;
  },

  /**
   * Disconnect QuickBooks integration.
   * @returns {Promise<{success: boolean}>}
   */
  disconnect: async () => {
    const response = await api.post('/quickbooks/disconnect');
    return response.data;
  },

  /**
   * Fetch QuickBooks Chart of Accounts.
   * @returns {Promise<{accounts: Array}>}
   */
  getChartOfAccounts: async () => {
    const response = await api.get('/quickbooks/chart-of-accounts');
    return response.data;
  },

  /**
   * Get account mapping.
   * @returns {Promise<{mapping: Object, auto_mapped: boolean}>}
   */
  getAccountMapping: async () => {
    const response = await api.get('/quickbooks/account-mapping');
    return response.data;
  },

  /**
   * Save account mapping.
   * @param {Object} mapping - Account name to QB account ID mapping
   * @returns {Promise<{success: boolean}>}
   */
  saveAccountMapping: async (mapping) => {
    const response = await api.post('/quickbooks/account-mapping', { mapping });
    return response.data;
  },

  /**
   * Upload journal entries to QuickBooks.
   * @param {Array} entries - Journal entries to upload
   * @returns {Promise<{total: number, successful: number, failed: number, details: Array}>}
   */
  uploadJournalEntries: async (entries) => {
    const response = await api.post('/quickbooks/upload-journal-entries', { entries });
    return response.data;
  },
};

// =============================================================================
// Deposits API
// =============================================================================

export const depositsApi = {
  /**
   * Parse Square transfer details CSV.
   * @param {File} file - Transfer details CSV file
   * @returns {Promise<{entries: Array, csv_content: string}>}
   */
  parse: async (file) => {
    const formData = new FormData();
    formData.append('file', file);

    const response = await api.post('/deposits/parse', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  /**
   * Download deposits CSV.
   * @param {string} csvContent - CSV content to download
   * @returns {Promise<void>}
   */
  downloadCsv: async (csvContent) => {
    const response = await api.post('/deposits/download', { csv_content: csvContent });

    // Create download link
    const url = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', `deposits_${new Date().toISOString().split('T')[0]}.csv`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};

export default api;
