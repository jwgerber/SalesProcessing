import { useEffect, useState } from 'react';
import { ThemeProvider } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import {
  Container,
  Box,
  Typography,
  Stack,
  AppBar,
  Toolbar,
  Snackbar,
  Alert,
  Tabs,
  Tab,
} from '@mui/material';
import PointOfSaleIcon from '@mui/icons-material/PointOfSale';

import theme from './theme';
import { AppProvider, useApp } from './context/AppContext';
import DateRangePicker from './components/DateRangePicker';
import CSVUploader from './components/CSVUploader';
import DepositTracker from './components/DepositTracker';
import SalesDataTable from './components/SalesDataTable';
import VarianceDisplay from './components/VarianceDisplay';
import PaidOutEditor from './components/PaidOutEditor';
import JournalPreview from './components/JournalPreview';
import ExportPanel from './components/ExportPanel';
import QuickBooksConnect from './components/QuickBooksConnect';
import AccountMappingPanel from './components/AccountMappingPanel';

function AppContent() {
  const { snackbar, hideMessage, loadSettings, setStartDate, setEndDate } = useApp();
  const [activeTab, setActiveTab] = useState(0);

  // Load settings on mount
  useEffect(() => {
    loadSettings();
  }, [loadSettings]);

  // Handle date range detection from CSV upload
  const handleDateRangeDetected = (dateRange) => {
    setStartDate(dateRange.start);
    setEndDate(dateRange.end);
  };

  const handleTabChange = (event, newValue) => {
    setActiveTab(newValue);
  };

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default' }}>
      {/* Header */}
      <AppBar position="static" elevation={0}>
        <Toolbar>
          <PointOfSaleIcon sx={{ mr: 2 }} />
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            Sales Processing
          </Typography>
          <Typography variant="caption" color="inherit" sx={{ opacity: 0.8 }}>
            Square → QuickBooks
          </Typography>
        </Toolbar>
      </AppBar>

      {/* Main Content */}
      <Container maxWidth="lg" sx={{ py: 3 }}>
        <Box sx={{ borderBottom: 1, borderColor: 'divider', mb: 3 }}>
          <Tabs value={activeTab} onChange={handleTabChange}>
            <Tab label="Sales Processing" />
            <Tab label="Deposit Tracking" />
            <Tab label="Settings" />
          </Tabs>
        </Box>

        {/* Tab 1: Sales Processing */}
        {activeTab === 0 && (
          <Stack spacing={3}>
            {/* Step 1: Date Range */}
            <DateRangePicker />

            {/* Step 2: Upload Square CSV */}
            <CSVUploader onDateRangeDetected={handleDateRangeDetected} />

            {/* Step 3: Sales Data */}
            <SalesDataTable />

            {/* Step 4: Variance and Paid Outs */}
            <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '1fr 1fr' }, gap: 3 }}>
              <VarianceDisplay />
              <PaidOutEditor />
            </Box>

            {/* Step 5: Preview */}
            <JournalPreview />

            {/* Step 6: Export */}
            <ExportPanel />
          </Stack>
        )}

        {/* Tab 2: Deposit Tracking */}
        {activeTab === 1 && (
          <Stack spacing={3}>
            <DepositTracker />
          </Stack>
        )}

        {/* Tab 3: Settings */}
        {activeTab === 2 && (
          <Stack spacing={3}>
            <QuickBooksConnect />
            <AccountMappingPanel />
          </Stack>
        )}
      </Container>

      {/* Snackbar for notifications */}
      <Snackbar
        open={snackbar.open}
        autoHideDuration={4000}
        onClose={hideMessage}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'center' }}
      >
        <Alert
          onClose={hideMessage}
          severity={snackbar.severity}
          variant="filled"
          sx={{ width: '100%' }}
        >
          {snackbar.message}
        </Alert>
      </Snackbar>
    </Box>
  );
}

function App() {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      <AppProvider>
        <AppContent />
      </AppProvider>
    </ThemeProvider>
  );
}

export default App;
