import { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  Button,
  Stack,
  Alert,
  CircularProgress,
  Divider,
} from '@mui/material';
import DownloadIcon from '@mui/icons-material/Download';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import { useApp } from '../context/AppContext';
import { quickbooksApi } from '../services/api';

export default function ExportPanel() {
  const { journalEntries, downloadCsv, startDate, endDate } = useApp();
  const [qbStatus, setQbStatus] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);

  useEffect(() => {
    loadQbStatus();
  }, []);

  const loadQbStatus = async () => {
    try {
      const status = await quickbooksApi.getStatus();
      setQbStatus(status);
    } catch (error) {
      console.error('Failed to load QB status:', error);
      setQbStatus({ connected: false });
    }
  };

  const handleUploadToQuickBooks = async () => {
    setUploading(true);
    setUploadResult(null);

    try {
      const result = await quickbooksApi.uploadJournalEntries(journalEntries);
      setUploadResult(result);
    } catch (error) {
      setUploadResult({
        success: false,
        error: error.response?.data?.error || 'Failed to upload to QuickBooks',
      });
    } finally {
      setUploading(false);
    }
  };

  const hasEntries = journalEntries.length > 0;
  const allBalanced = journalEntries.every((e) => e.is_balanced);
  const unbalancedCount = journalEntries.filter((e) => !e.is_balanced).length;

  return (
    <Paper sx={{ p: 3 }}>
      <Typography variant="h6" gutterBottom>
        Export
      </Typography>

      {!hasEntries ? (
        <Typography color="text.secondary">
          Generate a preview first to enable export.
        </Typography>
      ) : (
        <Stack spacing={2}>
          <Typography variant="body2">
            Ready to export {journalEntries.length} journal entries for {startDate} to {endDate}.
          </Typography>

          {!allBalanced && (
            <Alert severity="error">
              Warning: {unbalancedCount} entries are not balanced. Review before exporting.
            </Alert>
          )}

          {uploadResult && (
            <Alert
              severity={uploadResult.failed === 0 ? 'success' : 'warning'}
              onClose={() => setUploadResult(null)}
            >
              {uploadResult.failed === 0 ? (
                <Typography variant="body2">
                  Successfully uploaded {uploadResult.successful} journal entries to QuickBooks!
                </Typography>
              ) : (
                <Box>
                  <Typography variant="body2" gutterBottom>
                    Uploaded {uploadResult.successful} of {uploadResult.total} entries.
                    {uploadResult.failed > 0 && ` ${uploadResult.failed} failed.`}
                  </Typography>
                  {uploadResult.details
                    ?.filter((d) => !d.success)
                    .slice(0, 3)
                    .map((detail, idx) => (
                      <Typography key={idx} variant="caption" display="block">
                        • {detail.journal_number}: {detail.error}
                      </Typography>
                    ))}
                </Box>
              )}
            </Alert>
          )}

          {/* QuickBooks Upload Option */}
          {qbStatus?.connected && (
            <Box>
              <Button
                variant="contained"
                color="primary"
                startIcon={uploading ? <CircularProgress size={20} /> : <CloudUploadIcon />}
                onClick={handleUploadToQuickBooks}
                disabled={!allBalanced || uploading}
                size="large"
                fullWidth
              >
                {uploading ? 'Uploading...' : 'Upload to QuickBooks'}
              </Button>
              <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
                Connected to: {qbStatus.company_name}
              </Typography>
            </Box>
          )}

          {/* CSV Download Option */}
          <Box>
            {qbStatus?.connected && <Divider sx={{ my: 1 }}>OR</Divider>}
            <Button
              variant={qbStatus?.connected ? 'outlined' : 'contained'}
              color={qbStatus?.connected ? 'secondary' : 'success'}
              startIcon={<DownloadIcon />}
              onClick={downloadCsv}
              size="large"
              fullWidth
            >
              Download QuickBooks CSV
            </Button>
          </Box>

          {!qbStatus?.connected && (
            <Alert severity="info">
              <Typography variant="body2">
                Connect to QuickBooks in the Settings tab to upload journal entries directly.
              </Typography>
            </Alert>
          )}
        </Stack>
      )}
    </Paper>
  );
}
