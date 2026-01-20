import { useState } from 'react';
import {
  Paper,
  Typography,
  Button,
  Stack,
  Alert,
  LinearProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
} from '@mui/material';
import DownloadIcon from '@mui/icons-material/Download';
import { formatCurrency } from '../utils/formatters';
import SectionHeader from './common/SectionHeader';
import DragDropZone from './common/DragDropZone';
import { PAPER_CONTAINER, getCurrencyColor } from '../styles/constants';

export default function DepositTracker() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState(null);
  const [depositEntries, setDepositEntries] = useState([]);
  const [csvContent, setCsvContent] = useState('');
  const [summary, setSummary] = useState(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleFileChange = (event) => {
    const file = event.target.files[0];

    if (!file) {
      setMessage({ type: 'error', text: 'Please select a CSV file' });
      return;
    }

    if (!file.name.endsWith('.csv')) {
      setMessage({ type: 'error', text: 'Please select a CSV file' });
      return;
    }

    setSelectedFile(file);
    setMessage(null);
    // Reset previous results
    setDepositEntries([]);
    setCsvContent('');
    setSummary(null);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    const file = e.dataTransfer.files[0];

    if (!file) {
      setMessage({ type: 'error', text: 'Please drop a CSV file' });
      return;
    }

    if (!file.name.endsWith('.csv')) {
      setMessage({ type: 'error', text: 'Please drop a CSV file' });
      return;
    }

    setSelectedFile(file);
    setMessage(null);
    // Reset previous results
    setDepositEntries([]);
    setCsvContent('');
    setSummary(null);
  };

  const handleUpload = async () => {
    if (!selectedFile) {
      setMessage({ type: 'error', text: 'Please select a CSV file' });
      return;
    }

    setUploading(true);
    setMessage(null);

    try {
      const formData = new FormData();
      formData.append('file', selectedFile);

      const response = await fetch('http://localhost:5001/api/deposits/parse', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorText = await response.text();
        console.error('Server error:', errorText);
        try {
          const error = JSON.parse(errorText);
          throw new Error(error.error || 'Failed to parse deposits');
        } catch (e) {
          throw new Error(`Server error: ${response.status}`);
        }
      }

      const result = await response.json();

      setDepositEntries(result.entries);
      setCsvContent(result.csv_content);
      setSummary({
        entryCount: result.entry_count,
        depositCount: result.deposit_count,
      });

      setMessage({
        type: 'success',
        text: `Parsed ${result.deposit_count} deposits (${result.entry_count} entries)`,
      });
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.message || 'Failed to parse deposits',
      });
    } finally {
      setUploading(false);
    }
  };

  const handleDownload = async () => {
    if (!csvContent) {
      setMessage({ type: 'error', text: 'No data to download' });
      return;
    }

    try {
      const response = await fetch('http://localhost:5001/api/deposits/download', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ csv_content: csvContent }),
      });

      if (!response.ok) {
        throw new Error('Failed to download CSV');
      }

      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `deposits_${new Date().toISOString().split('T')[0]}.csv`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      setMessage({ type: 'success', text: 'CSV downloaded successfully' });
    } catch (error) {
      setMessage({ type: 'error', text: 'Failed to download CSV' });
    }
  };

  // Group entries by deposit number for display
  const groupedEntries = depositEntries.reduce((acc, entry) => {
    if (!acc[entry.deposit_no]) {
      acc[entry.deposit_no] = [];
    }
    acc[entry.deposit_no].push(entry);
    return acc;
  }, {});

  return (
    <Paper sx={PAPER_CONTAINER}>
      <Stack spacing={2}>
        <SectionHeader
          title="Deposit Tracking"
          badgeLabel={summary ? `${summary.depositCount} Deposits` : null}
          badgeColor="primary"
        />

        <Typography variant="body2" color="text.secondary">
          Upload Square transfer details CSV to generate QuickBooks deposit format
        </Typography>

        {message && (
          <Alert severity={message.type} onClose={() => setMessage(null)}>
            {message.text}
          </Alert>
        )}

        <DragDropZone
          isDragging={isDragging}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onChange={handleFileChange}
          inputId="deposit-upload"
          accept=".csv"
          multiple={false}
          label="Drop Transfer Details CSV here"
          selectedLabel={selectedFile ? selectedFile.name : null}
        />

        <Stack direction="row" spacing={2}>
          <Button
            variant="contained"
            onClick={handleUpload}
            disabled={uploading || !selectedFile}
            fullWidth
          >
            {uploading ? 'Processing...' : 'Parse Deposits'}
          </Button>

          <Button
            variant="contained"
            color="success"
            onClick={handleDownload}
            disabled={!csvContent}
            startIcon={<DownloadIcon />}
            fullWidth
          >
            Download QuickBooks CSV
          </Button>
        </Stack>

        {uploading && <LinearProgress />}

        {depositEntries.length > 0 && (
          <>
            <Typography variant="subtitle2" sx={{ mt: 2 }}>
              Preview ({Object.keys(groupedEntries).length} deposits)
            </Typography>

            <TableContainer sx={{ maxHeight: 400 }}>
              <Table size="small" stickyHeader>
                <TableHead>
                  <TableRow>
                    <TableCell>Deposit No</TableCell>
                    <TableCell>Date</TableCell>
                    <TableCell>Account</TableCell>
                    <TableCell>Line Account</TableCell>
                    <TableCell align="right">Amount</TableCell>
                    <TableCell>Class</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {depositEntries.map((entry, index) => (
                    <TableRow
                      key={index}
                      sx={{
                        borderTop:
                          index > 0 &&
                          entry.deposit_no !== depositEntries[index - 1].deposit_no
                            ? 2
                            : 0,
                        borderTopColor: 'divider',
                      }}
                    >
                      <TableCell>
                        {index === 0 ||
                        entry.deposit_no !== depositEntries[index - 1].deposit_no
                          ? entry.deposit_no
                          : ''}
                      </TableCell>
                      <TableCell>
                        {index === 0 ||
                        entry.deposit_no !== depositEntries[index - 1].deposit_no
                          ? entry.date
                          : ''}
                      </TableCell>
                      <TableCell>
                        {index === 0 ||
                        entry.deposit_no !== depositEntries[index - 1].deposit_no
                          ? entry.deposit_to_account
                          : ''}
                      </TableCell>
                      <TableCell sx={{ fontSize: '0.85rem' }}>
                        {entry.line_account}
                      </TableCell>
                      <TableCell
                        align="right"
                        sx={getCurrencyColor(entry.line_amount)}
                      >
                        {formatCurrency(entry.line_amount)}
                      </TableCell>
                      <TableCell>{entry.line_class}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </>
        )}

        <Alert severity="info" sx={{ mt: 2 }}>
          <Typography variant="caption">
            Export from Square: Deposits → Transfer details → Export CSV
          </Typography>
        </Alert>
      </Stack>
    </Paper>
  );
}
