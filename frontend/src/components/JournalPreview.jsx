import { useState } from 'react';
import {
  Box,
  Paper,
  Typography,
  Button,
  TextField,
  Accordion,
  AccordionSummary,
  AccordionDetails,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Chip,
  Stack,
  Alert,
  InputAdornment,
} from '@mui/material';
import ExpandMoreIcon from '@mui/icons-material/ExpandMore';
import CheckCircleIcon from '@mui/icons-material/CheckCircle';
import WarningIcon from '@mui/icons-material/Warning';
import PreviewIcon from '@mui/icons-material/Preview';
import { useApp } from '../context/AppContext';
import { formatCurrency, formatDateShort, getDayName } from '../utils/formatters';
import SectionHeader from './common/SectionHeader';
import EmptyState from './common/EmptyState';
import TotalsRow from './common/TotalsRow';
import { PAPER_CONTAINER } from '../styles/constants';

export default function JournalPreview() {
  const {
    journalEntries,
    warnings,
    startingJournalNumber,
    setStartingJournalNumber,
    generatePreview,
    loading,
    salesData,
  } = useApp();

  const [expanded, setExpanded] = useState(false);

  const handleAccordionChange = (panel) => (event, isExpanded) => {
    setExpanded(isExpanded ? panel : false);
  };

  const handleJournalNumberChange = (e) => {
    const value = parseInt(e.target.value, 10);
    if (!isNaN(value) && value > 0) {
      setStartingJournalNumber(value);
    }
  };

  const hasData = salesData.central?.length > 0 || salesData.inman?.length > 0;
  const hasEntries = journalEntries.length > 0;

  // Separate entries by location
  const centralEntries = journalEntries.filter((e) => e.location_class === 'Central');
  const inmanEntries = journalEntries.filter((e) => e.location_class === 'Inman');

  return (
    <Paper sx={PAPER_CONTAINER}>
      <SectionHeader title="Step 4: Preview & Export" sx={{ mb: 2 }} />

      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} sx={{ mb: 3 }}>
        <TextField
          label="Starting Journal #"
          type="number"
          value={startingJournalNumber}
          onChange={handleJournalNumberChange}
          size="small"
          sx={{ width: 180 }}
          InputProps={{
            startAdornment: <InputAdornment position="start">#</InputAdornment>,
          }}
        />

        <Button
          variant="contained"
          startIcon={<PreviewIcon />}
          onClick={generatePreview}
          disabled={!hasData || loading}
        >
          {loading ? 'Generating...' : 'Generate Preview'}
        </Button>
      </Stack>

      {warnings.length > 0 && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          <Typography variant="subtitle2" gutterBottom>
            Warnings ({warnings.length}):
          </Typography>
          <ul style={{ margin: 0, paddingLeft: 20 }}>
            {warnings.map((warning, index) => (
              <li key={index}>{warning}</li>
            ))}
          </ul>
        </Alert>
      )}

      {!hasEntries ? (
        <EmptyState message='Click "Generate Preview" to create journal entries.' />
      ) : (
        <Box>
          <Typography variant="subtitle2" color="text.secondary" sx={{ mb: 2 }}>
            {journalEntries.length} journal entries generated
            ({centralEntries.length} Central, {inmanEntries.length} Inman)
          </Typography>

          {/* Central Entries */}
          {centralEntries.length > 0 && (
            <Box sx={{ mb: 2 }}>
              <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 600 }}>
                Central
              </Typography>
              {centralEntries.map((entry, index) => (
                <JournalEntryAccordion
                  key={entry.journal_number}
                  entry={entry}
                  expanded={expanded === `central-${index}`}
                  onChange={handleAccordionChange(`central-${index}`)}
                />
              ))}
            </Box>
          )}

          {/* Inman Entries */}
          {inmanEntries.length > 0 && (
            <Box>
              <Typography variant="subtitle1" sx={{ mb: 1, fontWeight: 600 }}>
                Inman
              </Typography>
              {inmanEntries.map((entry, index) => (
                <JournalEntryAccordion
                  key={entry.journal_number}
                  entry={entry}
                  expanded={expanded === `inman-${index}`}
                  onChange={handleAccordionChange(`inman-${index}`)}
                />
              ))}
            </Box>
          )}
        </Box>
      )}
    </Paper>
  );
}

function JournalEntryAccordion({ entry, expanded, onChange }) {
  const isBalanced = entry.is_balanced;

  return (
    <Accordion expanded={expanded} onChange={onChange} sx={{ mb: 1 }}>
      <AccordionSummary expandIcon={<ExpandMoreIcon />}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 2, width: '100%' }}>
          {isBalanced ? (
            <CheckCircleIcon color="success" fontSize="small" />
          ) : (
            <WarningIcon color="error" fontSize="small" />
          )}

          <Typography sx={{ flexGrow: 1 }}>
            {entry.journal_number}
          </Typography>

          <Typography variant="caption" color="text.secondary">
            {formatDateShort(entry.journal_date)}
          </Typography>

          <Chip
            label={isBalanced ? 'Balanced' : `Off by ${formatCurrency(Math.abs(entry.total))}`}
            color={isBalanced ? 'success' : 'error'}
            size="small"
            variant={isBalanced ? 'outlined' : 'filled'}
          />
        </Box>
      </AccordionSummary>

      <AccordionDetails>
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Account</TableCell>
                <TableCell align="right">Debit</TableCell>
                <TableCell align="right">Credit</TableCell>
                <TableCell>Description</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {entry.lines.map((line, index) => (
                <TableRow key={index}>
                  <TableCell>{line.account}</TableCell>
                  <TableCell align="right">
                    {line.is_debit ? formatCurrency(line.amount) : ''}
                  </TableCell>
                  <TableCell align="right">
                    {!line.is_debit ? formatCurrency(Math.abs(line.amount)) : ''}
                  </TableCell>
                  <TableCell>{line.description}</TableCell>
                </TableRow>
              ))}

              {/* Total row */}
              <TotalsRow>
                <TableCell>TOTAL</TableCell>
                <TableCell align="right">
                  {formatCurrency(
                    entry.lines.filter((l) => l.is_debit).reduce((sum, l) => sum + l.amount, 0)
                  )}
                </TableCell>
                <TableCell align="right">
                  {formatCurrency(
                    Math.abs(entry.lines.filter((l) => !l.is_debit).reduce((sum, l) => sum + l.amount, 0))
                  )}
                </TableCell>
                <TableCell />
              </TotalsRow>
            </TableBody>
          </Table>
        </TableContainer>
      </AccordionDetails>
    </Accordion>
  );
}
