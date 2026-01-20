import { useState } from 'react';
import {
  Box,
  Button,
  ButtonGroup,
  Stack,
  TextField,
  Typography,
  Paper,
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDayjs } from '@mui/x-date-pickers/AdapterDayjs';
import dayjs from 'dayjs';
import RefreshIcon from '@mui/icons-material/Refresh';
import { useApp } from '../context/AppContext';
import { getCurrentWeek, getLastWeek } from '../utils/formatters';

export default function DateRangePicker() {
  const {
    startDate,
    setStartDate,
    endDate,
    setEndDate,
    fetchAllData,
    loading,
  } = useApp();

  const handleThisWeek = () => {
    const { start, end } = getCurrentWeek();
    setStartDate(start);
    setEndDate(end);
  };

  const handleLastWeek = () => {
    const { start, end } = getLastWeek();
    setStartDate(start);
    setEndDate(end);
  };

  const handleStartChange = (newValue) => {
    setStartDate(newValue ? newValue.format('YYYY-MM-DD') : null);
  };

  const handleEndChange = (newValue) => {
    setEndDate(newValue ? newValue.format('YYYY-MM-DD') : null);
  };

  return (
    <Paper sx={{ p: 3 }}>
      <Typography variant="h6" gutterBottom>
        Step 1: Select Date Range
      </Typography>

      <LocalizationProvider dateAdapter={AdapterDayjs}>
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={2} alignItems="center">
          <DatePicker
            label="Start Date"
            value={startDate ? dayjs(startDate) : null}
            onChange={handleStartChange}
            slotProps={{
              textField: {
                size: 'small',
                sx: { minWidth: 160 },
              },
            }}
          />

          <DatePicker
            label="End Date"
            value={endDate ? dayjs(endDate) : null}
            onChange={handleEndChange}
            slotProps={{
              textField: {
                size: 'small',
                sx: { minWidth: 160 },
              },
            }}
          />

          <ButtonGroup variant="outlined" size="small">
            <Button onClick={handleThisWeek}>This Week</Button>
            <Button onClick={handleLastWeek}>Last Week</Button>
          </ButtonGroup>

          <Button
            variant="contained"
            color="primary"
            startIcon={<RefreshIcon />}
            onClick={fetchAllData}
            disabled={!startDate || !endDate || loading}
          >
            {loading ? 'Loading...' : 'Fetch Data'}
          </Button>
        </Stack>
      </LocalizationProvider>

      {startDate && endDate && (
        <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
          Selected range: {startDate} to {endDate}
        </Typography>
      )}
    </Paper>
  );
}
