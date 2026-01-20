import {
  Box,
  Paper,
  Typography,
  Button,
  Stack,
} from '@mui/material';
import DownloadIcon from '@mui/icons-material/Download';
import { useApp } from '../context/AppContext';

export default function ExportPanel() {
  const { journalEntries, downloadCsv, startDate, endDate } = useApp();

  const hasEntries = journalEntries.length > 0;

  // Check if all entries are balanced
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
            <Typography variant="body2" color="error">
              Warning: {unbalancedCount} entries are not balanced. Review before importing to QuickBooks.
            </Typography>
          )}

          <Button
            variant="contained"
            color="success"
            startIcon={<DownloadIcon />}
            onClick={downloadCsv}
            size="large"
          >
            Download QuickBooks CSV
          </Button>
        </Stack>
      )}
    </Paper>
  );
}
