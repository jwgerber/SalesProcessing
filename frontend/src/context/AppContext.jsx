import { createContext, useContext, useState, useCallback } from 'react';
import { squareApi, sheetsApi, transformApi, exportApi, settingsApi } from '../services/api';

const AppContext = createContext();

export function AppProvider({ children }) {
  // ==========================================================================
  // Date Range State
  // ==========================================================================
  const [startDate, setStartDate] = useState(null);
  const [endDate, setEndDate] = useState(null);

  // ==========================================================================
  // Data State
  // ==========================================================================
  const [salesData, setSalesData] = useState({ central: [], inman: [] });
  const [varianceData, setVarianceData] = useState({ central: [], inman: [] });
  const [paidOuts, setPaidOuts] = useState({ central: [], inman: [] });
  const [journalEntries, setJournalEntries] = useState([]);
  const [accounts, setAccounts] = useState([]);
  const [mappings, setMappings] = useState([]);

  // ==========================================================================
  // UI State
  // ==========================================================================
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [warnings, setWarnings] = useState([]);
  const [startingJournalNumber, setStartingJournalNumber] = useState(46027);

  // Snackbar for notifications
  const [snackbar, setSnackbar] = useState({
    open: false,
    message: '',
    severity: 'info',
  });

  // ==========================================================================
  // Helper Functions
  // ==========================================================================

  const showMessage = useCallback((message, severity = 'info') => {
    setSnackbar({ open: true, message, severity });
  }, []);

  const hideMessage = useCallback(() => {
    setSnackbar((prev) => ({ ...prev, open: false }));
  }, []);

  const clearError = useCallback(() => {
    setError(null);
  }, []);

  // ==========================================================================
  // Data Loading Functions
  // ==========================================================================

  /**
   * Fetch sales data from Square API.
   */
  const fetchSalesData = useCallback(async () => {
    if (!startDate || !endDate) {
      showMessage('Please select a date range', 'warning');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const data = await squareApi.getSales(startDate, endDate);
      setSalesData(data);
      showMessage('Sales data loaded successfully', 'success');
    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Failed to fetch sales data';
      setError(errorMsg);
      showMessage(errorMsg, 'error');
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, showMessage]);

  /**
   * Fetch variance and paid out data from Google Sheets.
   */
  const fetchSheetsData = useCallback(async () => {
    if (!startDate || !endDate) {
      showMessage('Please select a date range', 'warning');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const data = await sheetsApi.getAll(startDate, endDate);

      setVarianceData({
        central: data.central?.variance || [],
        inman: data.inman?.variance || [],
      });

      // Apply saved mappings to paid outs
      const centralPaidOuts = applyMappings(data.central?.paidouts || []);
      const inmanPaidOuts = applyMappings(data.inman?.paidouts || []);

      setPaidOuts({
        central: centralPaidOuts,
        inman: inmanPaidOuts,
      });

      showMessage('Sheets data loaded successfully', 'success');
    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Failed to fetch sheets data';
      setError(errorMsg);
      showMessage(errorMsg, 'error');
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, showMessage, mappings]);

  /**
   * Apply saved mappings to paid out items.
   */
  const applyMappings = (items) => {
    return items.map((item) => {
      // Check if we have a mapping for this description
      const match = mappings.find((m) =>
        item.description.toLowerCase().includes(m.pattern.toLowerCase())
      );

      return {
        ...item,
        account_category: match ? match.account : item.account_category || 'Food',
      };
    });
  };

  /**
   * Fetch all data (sales + sheets).
   */
  const fetchAllData = useCallback(async () => {
    if (!startDate || !endDate) {
      showMessage('Please select a date range', 'warning');
      return;
    }

    setLoading(true);
    setError(null);
    setWarnings([]);

    try {
      // Fetch in parallel
      const [salesResult, sheetsResult] = await Promise.all([
        squareApi.getSales(startDate, endDate),
        sheetsApi.getAll(startDate, endDate),
      ]);

      setSalesData(salesResult);

      setVarianceData({
        central: sheetsResult.central?.variance || [],
        inman: sheetsResult.inman?.variance || [],
      });

      const centralPaidOuts = applyMappings(sheetsResult.central?.paidouts || []);
      const inmanPaidOuts = applyMappings(sheetsResult.inman?.paidouts || []);

      setPaidOuts({
        central: centralPaidOuts,
        inman: inmanPaidOuts,
      });

      showMessage('All data loaded successfully', 'success');
    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Failed to fetch data';
      setError(errorMsg);
      showMessage(errorMsg, 'error');
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, showMessage, mappings]);

  /**
   * Load settings (accounts and mappings).
   */
  const loadSettings = useCallback(async () => {
    try {
      const [accountsData, mappingsData] = await Promise.all([
        settingsApi.getAccounts(),
        settingsApi.getMappings(),
      ]);

      setAccounts(accountsData);
      setMappings(mappingsData);
    } catch (err) {
      console.error('Failed to load settings:', err);
    }
  }, []);

  // ==========================================================================
  // Transformation Functions
  // ==========================================================================

  /**
   * Generate journal entries preview.
   */
  const generatePreview = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const result = await transformApi.preview({
        sales_data: salesData,
        variance_data: varianceData,
        paid_outs: paidOuts,
        starting_journal_number: startingJournalNumber,
      });

      setJournalEntries(result.entries || []);
      setWarnings(result.warnings || []);

      if (result.warnings?.length > 0) {
        showMessage(`Preview generated with ${result.warnings.length} warning(s)`, 'warning');
      } else {
        showMessage('Journal entries generated successfully', 'success');
      }
    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Failed to generate preview';
      setError(errorMsg);
      showMessage(errorMsg, 'error');
    } finally {
      setLoading(false);
    }
  }, [salesData, varianceData, paidOuts, startingJournalNumber, showMessage]);

  /**
   * Download CSV export.
   */
  const downloadCsv = useCallback(async () => {
    if (journalEntries.length === 0) {
      showMessage('No journal entries to export', 'warning');
      return;
    }

    try {
      const filename = `sales_journal_${startDate}_to_${endDate}.csv`;
      await exportApi.downloadCsv(journalEntries, filename);
      showMessage('CSV downloaded successfully', 'success');
    } catch (err) {
      const errorMsg = 'Failed to download CSV';
      showMessage(errorMsg, 'error');
    }
  }, [journalEntries, startDate, endDate, showMessage]);

  // ==========================================================================
  // Paid Out Management
  // ==========================================================================

  /**
   * Update a paid out item's category.
   */
  const updatePaidOutCategory = useCallback((location, index, category) => {
    setPaidOuts((prev) => {
      const updated = { ...prev };
      if (updated[location] && updated[location][index]) {
        updated[location] = [...updated[location]];
        updated[location][index] = {
          ...updated[location][index],
          account_category: category,
        };
      }
      return updated;
    });
  }, []);

  /**
   * Update a paid out item's description.
   */
  const updatePaidOutDescription = useCallback((location, index, description) => {
    setPaidOuts((prev) => {
      const updated = { ...prev };
      if (updated[location] && updated[location][index]) {
        updated[location] = [...updated[location]];
        updated[location][index] = {
          ...updated[location][index],
          description: description,
        };
      }
      return updated;
    });
  }, []);

  /**
   * Save a new mapping for future use.
   */
  const saveMappingForPaidOut = useCallback(async (description, account) => {
    try {
      await settingsApi.saveMapping(description.toLowerCase(), account);
      setMappings((prev) => [...prev, { pattern: description.toLowerCase(), account }]);
      showMessage('Mapping saved for future use', 'success');
    } catch (err) {
      showMessage('Failed to save mapping', 'error');
    }
  }, [showMessage]);

  // ==========================================================================
  // Context Value
  // ==========================================================================

  const value = {
    // Date range
    startDate,
    setStartDate,
    endDate,
    setEndDate,

    // Data
    salesData,
    varianceData,
    paidOuts,
    journalEntries,
    accounts,
    mappings,

    // UI state
    loading,
    error,
    warnings,
    snackbar,
    startingJournalNumber,
    setStartingJournalNumber,

    // Actions
    showMessage,
    hideMessage,
    clearError,
    fetchSalesData,
    fetchSheetsData,
    fetchAllData,
    loadSettings,
    generatePreview,
    downloadCsv,
    updatePaidOutCategory,
    updatePaidOutDescription,
    saveMappingForPaidOut,
  };

  return <AppContext.Provider value={value}>{children}</AppContext.Provider>;
}

export function useApp() {
  const context = useContext(AppContext);
  if (!context) {
    throw new Error('useApp must be used within an AppProvider');
  }
  return context;
}

export default AppContext;
