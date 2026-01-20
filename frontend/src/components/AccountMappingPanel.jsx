import { useState, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  Button,
  Stack,
  Alert,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  CircularProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
} from '@mui/material';
import RefreshIcon from '@mui/icons-material/Refresh';
import SaveIcon from '@mui/icons-material/Save';
import AutoFixHighIcon from '@mui/icons-material/AutoFixHigh';
import SectionHeader from './common/SectionHeader';
import { quickbooksApi } from '../services/api';
import { PAPER_CONTAINER } from '../styles/constants';

export default function AccountMappingPanel({ onMappingChange }) {
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState(null);
  const [chartOfAccounts, setChartOfAccounts] = useState([]);
  const [mapping, setMapping] = useState({});
  const [originalMapping, setOriginalMapping] = useState({});
  const [isAutoMapped, setIsAutoMapped] = useState(true);

  // Standard accounts used in journal entries
  const standardAccounts = [
    '1140 Square - ACH Holding',
    '1040 QuickBooks Checking',
    '1100 Cash Drawer (Vault)',
    '4030 Gift Cards Redeemed',
    '2100 Gift Card Liability',
    '4010 Sales - Coffee & Tea',
    '4020 Sales - Food',
    '5040 Square Transaction Fees',
    '2200 Sales Tax Payable',
  ];

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    setMessage(null);

    try {
      // Load Chart of Accounts
      const accountsResult = await quickbooksApi.getChartOfAccounts();
      setChartOfAccounts(accountsResult.accounts || []);

      // Load current mapping
      const mappingResult = await quickbooksApi.getAccountMapping();
      setMapping(mappingResult.mapping || {});
      setOriginalMapping(mappingResult.mapping || {});
      setIsAutoMapped(mappingResult.auto_mapped);
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.response?.data?.error || 'Failed to load account data',
      });
    } finally {
      setLoading(false);
    }
  };

  const handleMappingChange = (accountName, accountId) => {
    const newMapping = { ...mapping, [accountName]: accountId };
    setMapping(newMapping);

    if (onMappingChange) {
      onMappingChange(newMapping);
    }
  };

  const handleSave = async () => {
    setSaving(true);
    setMessage(null);

    try {
      await quickbooksApi.saveAccountMapping(mapping);
      setOriginalMapping(mapping);
      setIsAutoMapped(false);
      setMessage({ type: 'success', text: 'Account mapping saved successfully' });
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.response?.data?.error || 'Failed to save mapping',
      });
    } finally {
      setSaving(false);
    }
  };

  const handleRefresh = async () => {
    await loadData();
  };

  const hasChanges = JSON.stringify(mapping) !== JSON.stringify(originalMapping);
  const unmappedCount = standardAccounts.filter((name) => !mapping[name]).length;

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
        <SectionHeader title="Account Mapping" />

        {message && (
          <Alert severity={message.type} onClose={() => setMessage(null)}>
            {message.text}
          </Alert>
        )}

        {isAutoMapped && (
          <Alert severity="info" icon={<AutoFixHighIcon />}>
            <Typography variant="body2">
              Accounts have been automatically mapped. Review and adjust as needed.
            </Typography>
          </Alert>
        )}

        {unmappedCount > 0 && (
          <Alert severity="warning">
            <Typography variant="body2">
              {unmappedCount} account(s) are not mapped. Journal entries will fail to upload
              until all accounts are mapped.
            </Typography>
          </Alert>
        )}

        <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <Typography variant="body2" color="text.secondary">
            Map your journal entry accounts to QuickBooks accounts
          </Typography>

          <Button
            size="small"
            startIcon={<RefreshIcon />}
            onClick={handleRefresh}
            disabled={loading}
          >
            Refresh
          </Button>
        </Box>

        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Journal Entry Account</TableCell>
                <TableCell>QuickBooks Account</TableCell>
                <TableCell>Status</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {standardAccounts.map((accountName) => {
                const mappedId = mapping[accountName];
                const qbAccount = chartOfAccounts.find((acc) => acc.id === mappedId);

                return (
                  <TableRow key={accountName}>
                    <TableCell>
                      <Typography variant="body2">{accountName}</Typography>
                    </TableCell>
                    <TableCell>
                      <FormControl fullWidth size="small">
                        <Select
                          value={mappedId || ''}
                          onChange={(e) => handleMappingChange(accountName, e.target.value)}
                          displayEmpty
                        >
                          <MenuItem value="">
                            <em>Select account...</em>
                          </MenuItem>
                          {chartOfAccounts.map((acc) => (
                            <MenuItem key={acc.id} value={acc.id}>
                              {acc.fully_qualified_name} ({acc.type})
                            </MenuItem>
                          ))}
                        </Select>
                      </FormControl>
                    </TableCell>
                    <TableCell>
                      {qbAccount ? (
                        <Typography variant="caption" color="success.main">
                          Mapped
                        </Typography>
                      ) : (
                        <Typography variant="caption" color="error.main">
                          Not mapped
                        </Typography>
                      )}
                    </TableCell>
                  </TableRow>
                );
              })}
            </TableBody>
          </Table>
        </TableContainer>

        <Box sx={{ display: 'flex', gap: 2 }}>
          <Button
            variant="contained"
            startIcon={<SaveIcon />}
            onClick={handleSave}
            disabled={!hasChanges || saving || unmappedCount > 0}
          >
            {saving ? 'Saving...' : 'Save Mapping'}
          </Button>

          {hasChanges && (
            <Button variant="outlined" onClick={() => setMapping(originalMapping)}>
              Cancel
            </Button>
          )}
        </Box>
      </Stack>
    </Paper>
  );
}
