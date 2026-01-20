import { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  Stack,
  Chip,
  Alert,
  LinearProgress,
} from '@mui/material';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import { squareApi } from '../services/api';
import SectionHeader from './common/SectionHeader';
import DragDropZone from './common/DragDropZone';
import { PAPER_CONTAINER, FILE_LIST_ITEM } from '../styles/constants';

export default function CSVUploader({ onDateRangeDetected }) {
  const [selectedFiles, setSelectedFiles] = useState([]);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState(null);
  const [csvStatus, setCsvStatus] = useState(null);
  const [isDragging, setIsDragging] = useState(false);

  // Load CSV status on mount
  useEffect(() => {
    loadStatus();
  }, []);

  const loadStatus = async () => {
    try {
      const status = await squareApi.getCSVStatus();
      setCsvStatus(status);
    } catch (error) {
      console.error('Failed to load CSV status:', error);
    }
  };

  const handleFileChange = async (event) => {
    const files = Array.from(event.target.files).filter(f => f.name.endsWith('.csv'));

    if (files.length === 0) {
      setMessage({ type: 'error', text: 'Please select CSV files' });
      return;
    }

    setSelectedFiles(files);
    setMessage(null);

    // Auto-upload after selection
    await uploadFiles(files);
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

  const handleDrop = async (e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    const files = Array.from(e.dataTransfer.files).filter(f => f.name.endsWith('.csv'));

    if (files.length === 0) {
      setMessage({ type: 'error', text: 'Please drop CSV files' });
      return;
    }

    setSelectedFiles(files);
    setMessage(null);

    // Auto-upload after drop
    await uploadFiles(files);
  };

  const uploadFiles = async (files) => {
    if (!files || files.length === 0) {
      setMessage({ type: 'error', text: 'Please select at least one CSV file' });
      return;
    }

    setUploading(true);
    setMessage(null);

    try {
      const formData = new FormData();
      files.forEach(file => {
        formData.append('files', file);
      });

      const result = await squareApi.uploadCSV(formData);

      setMessage({
        type: 'success',
        text: result.message || 'Files uploaded successfully'
      });

      // If date ranges were detected, notify parent component
      if (result.date_ranges && onDateRangeDetected) {
        // Use the widest date range from both locations
        const allDates = Object.values(result.date_ranges).flatMap(r => [r.start, r.end]);
        if (allDates.length > 0) {
          onDateRangeDetected({
            start: allDates.sort()[0],
            end: allDates.sort()[allDates.length - 1]
          });
        }
      }

      // Clear file selections
      setSelectedFiles([]);
      // Reset file input
      const fileInput = document.getElementById('csv-upload');
      if (fileInput) fileInput.value = '';

      // Reload status
      await loadStatus();
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.response?.data?.error || error.message || 'Failed to upload files'
      });
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (location) => {
    try {
      await squareApi.deleteCSV(location);
      setMessage({
        type: 'success',
        text: `${location.charAt(0).toUpperCase() + location.slice(1)} CSV deleted`
      });
      await loadStatus();
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.response?.data?.error || `Failed to delete ${location} CSV`
      });
    }
  };

  const hasCSVData = csvStatus && (csvStatus.central?.exists || csvStatus.inman?.exists);

  return (
    <Paper sx={PAPER_CONTAINER}>
      <Stack spacing={2}>
        <SectionHeader
          title="Square Sales Data (CSV)"
          badgeLabel={hasCSVData ? "CSV Data Available" : undefined}
          badgeColor="success"
          badgeIcon={hasCSVData ? <CheckCircleIcon /> : undefined}
        />

        <Typography variant="body2" color="text.secondary">
          Upload Square sales summary CSV exports for more accurate data (tax, gift cards, etc.)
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
          inputId="csv-upload"
          accept=".csv"
          multiple={true}
          label="Drop Square CSV files here"
          selectedLabel={selectedFiles.length > 0 ? `${selectedFiles.length} file(s) selected` : null}
        />

        {selectedFiles.length > 0 && (
          <Box sx={{ mt: 2 }}>
            <Typography variant="subtitle2" gutterBottom>
              Selected files:
            </Typography>
            {selectedFiles.map((file, idx) => (
              <Typography key={idx} variant="caption" sx={FILE_LIST_ITEM}>
                • {file.name}
              </Typography>
            ))}
          </Box>
        )}

        {/* Show current uploaded files */}
        {(csvStatus?.central?.exists || csvStatus?.inman?.exists) && (
          <Stack direction="row" spacing={2} sx={{ mt: 2 }}>
            {csvStatus?.central?.exists && (
              <Chip
                label={`Central: ${new Date(csvStatus.central.modified).toLocaleDateString()}`}
                size="small"
                color="primary"
                variant="outlined"
                onDelete={() => handleDelete('central')}
              />
            )}
            {csvStatus?.inman?.exists && (
              <Chip
                label={`Inman: ${new Date(csvStatus.inman.modified).toLocaleDateString()}`}
                size="small"
                color="primary"
                variant="outlined"
                onDelete={() => handleDelete('inman')}
              />
            )}
          </Stack>
        )}

        {uploading && <LinearProgress />}

        <Alert severity="info" sx={{ mt: 2 }}>
          <Typography variant="caption">
            Export from Square: Reports → Sales Summary → Daily → Export
          </Typography>
        </Alert>
      </Stack>
    </Paper>
  );
}
