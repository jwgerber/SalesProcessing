import { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  Button,
  Stack,
  Alert,
  Chip,
  CircularProgress,
} from '@mui/material';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import CloudIcon from '@mui/icons-material/Cloud';
import LinkOffIcon from '@mui/icons-material/LinkOff';
import SectionHeader from './common/SectionHeader';
import { quickbooksApi } from '../services/api';
import { PAPER_CONTAINER } from '../styles/constants';

export default function QuickBooksConnect() {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [message, setMessage] = useState(null);

  useEffect(() => {
    loadStatus();

    // Listen for OAuth callback messages
    const handleMessage = (event) => {
      if (event.data.type === 'quickbooks_connected') {
        if (event.data.success) {
          setMessage({ type: 'success', text: 'QuickBooks connected successfully!' });
          loadStatus();
        } else {
          setMessage({
            type: 'error',
            text: event.data.error || 'Failed to connect to QuickBooks',
          });
        }
      }
    };

    window.addEventListener('message', handleMessage);
    return () => window.removeEventListener('message', handleMessage);
  }, []);

  const loadStatus = async () => {
    setLoading(true);
    try {
      const result = await quickbooksApi.getStatus();
      setStatus(result);
    } catch (error) {
      console.error('Failed to load QuickBooks status:', error);
      setStatus({ connected: false });
    } finally {
      setLoading(false);
    }
  };

  const handleConnect = async () => {
    setMessage(null);
    try {
      const result = await quickbooksApi.connect();

      // Open OAuth window
      const width = 600;
      const height = 700;
      const left = window.screenX + (window.outerWidth - width) / 2;
      const top = window.screenY + (window.outerHeight - height) / 2;

      window.open(
        result.auth_url,
        'QuickBooks OAuth',
        `width=${width},height=${height},left=${left},top=${top}`
      );
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.response?.data?.error || 'Failed to initiate connection',
      });
    }
  };

  const handleDisconnect = async () => {
    setMessage(null);
    try {
      await quickbooksApi.disconnect();
      setMessage({ type: 'success', text: 'QuickBooks disconnected' });
      loadStatus();
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.response?.data?.error || 'Failed to disconnect',
      });
    }
  };

  if (loading) {
    return (
      <Paper sx={PAPER_CONTAINER}>
        <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
          <CircularProgress />
        </Box>
      </Paper>
    );
  }

  return (
    <Paper sx={PAPER_CONTAINER}>
      <Stack spacing={2}>
        <SectionHeader
          title="QuickBooks Integration"
          badgeLabel={status?.connected ? 'Connected' : undefined}
          badgeColor="success"
          badgeIcon={status?.connected ? <CheckCircleIcon /> : undefined}
        />

        {message && (
          <Alert severity={message.type} onClose={() => setMessage(null)}>
            {message.text}
          </Alert>
        )}

        {status?.connected ? (
          <Box>
            <Stack direction="row" spacing={2} alignItems="center" sx={{ mb: 2 }}>
              <CloudIcon color="success" />
              <Box>
                <Typography variant="body1">
                  Connected to: <strong>{status.company_name}</strong>
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  Environment: {status.environment}
                </Typography>
              </Box>
            </Stack>

            <Alert severity="info" sx={{ mb: 2 }}>
              <Typography variant="body2">
                Journal entries can now be uploaded directly to QuickBooks from the Export panel.
              </Typography>
            </Alert>

            <Button
              variant="outlined"
              color="error"
              startIcon={<LinkOffIcon />}
              onClick={handleDisconnect}
            >
              Disconnect
            </Button>
          </Box>
        ) : (
          <Box>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              Connect to QuickBooks Online to upload journal entries directly instead of
              downloading CSV files.
            </Typography>

            <Alert severity="info" sx={{ mb: 2 }}>
              <Typography variant="caption">
                <strong>First time setup:</strong>
                <br />
                1. Click "Connect to QuickBooks" below
                <br />
                2. Sign in to your QuickBooks account
                <br />
                3. Grant access to Sales Processing
                <br />
                4. You'll be redirected back automatically
              </Typography>
            </Alert>

            <Button
              variant="contained"
              startIcon={<CloudIcon />}
              onClick={handleConnect}
            >
              Connect to QuickBooks
            </Button>
          </Box>
        )}
      </Stack>
    </Paper>
  );
}
