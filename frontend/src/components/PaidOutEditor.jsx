import { useState } from 'react';
import {
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Select,
  MenuItem,
  FormControl,
  Checkbox,
  FormControlLabel,
  IconButton,
  Tooltip,
  TextField,
} from '@mui/material';
import SaveIcon from '@mui/icons-material/Save';
import { useApp } from '../context/AppContext';
import { formatDateShort, formatCurrency, sum } from '../utils/formatters';
import SectionHeader from './common/SectionHeader';
import LocationTabs from './common/LocationTabs';
import EmptyState from './common/EmptyState';
import TotalsRow from './common/TotalsRow';
import { PAPER_CONTAINER } from '../styles/constants';

export default function PaidOutEditor() {
  const {
    paidOuts,
    accounts,
    updatePaidOutCategory,
    updatePaidOutDescription,
    saveMappingForPaidOut,
  } = useApp();

  const [selectedTab, setSelectedTab] = useState(0);
  const [saveMapping, setSaveMapping] = useState({});

  const handleTabChange = (event, newValue) => {
    setSelectedTab(newValue);
  };

  const currentLocation = selectedTab === 0 ? 'central' : 'inman';
  const currentPaidOuts = paidOuts[currentLocation] || [];

  const totalPaidOuts = sum(currentPaidOuts.map((p) => p.amount));
  const hasData = currentPaidOuts.length > 0;

  const handleCategoryChange = (index, category) => {
    updatePaidOutCategory(currentLocation, index, category);
  };

  const handleDescriptionChange = (index, description) => {
    updatePaidOutDescription(currentLocation, index, description);
  };

  const handleSaveMapping = (index, item) => {
    if (saveMapping[`${currentLocation}-${index}`]) {
      saveMappingForPaidOut(item.description, item.account_category);
      setSaveMapping((prev) => ({
        ...prev,
        [`${currentLocation}-${index}`]: false,
      }));
    }
  };

  const toggleSaveMapping = (index) => {
    setSaveMapping((prev) => ({
      ...prev,
      [`${currentLocation}-${index}`]: !prev[`${currentLocation}-${index}`],
    }));
  };

  return (
    <Paper sx={PAPER_CONTAINER}>
      <SectionHeader
        title="Paid Outs"
        badgeLabel={hasData ? `Total: ${formatCurrency(totalPaidOuts)}` : null}
        badgeColor="warning"
        sx={{ mb: 2 }}
      />

      <LocationTabs
        value={selectedTab}
        onChange={handleTabChange}
        centralCount={paidOuts.central?.length || 0}
        inmanCount={paidOuts.inman?.length || 0}
      />

      {!hasData ? (
        <EmptyState message="No paid outs for this period." sx={{ py: 2 }} />
      ) : (
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Date</TableCell>
                <TableCell>Description</TableCell>
                <TableCell align="right">Amount</TableCell>
                <TableCell>Category</TableCell>
                <TableCell align="center">Save</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {currentPaidOuts.map((item, index) => (
                <TableRow key={index} hover>
                  <TableCell>{formatDateShort(item.date)}</TableCell>
                  <TableCell>
                    <TextField
                      value={item.description || ''}
                      onChange={(e) => handleDescriptionChange(index, e.target.value)}
                      size="small"
                      fullWidth
                      variant="standard"
                    />
                  </TableCell>
                  <TableCell align="right">{formatCurrency(item.amount)}</TableCell>
                  <TableCell>
                    <FormControl size="small" fullWidth>
                      <Select
                        value={item.account_category || 'Food'}
                        onChange={(e) => handleCategoryChange(index, e.target.value)}
                        size="small"
                      >
                        {accounts.map((account) => (
                          <MenuItem key={account.name} value={account.name}>
                            {account.name}
                          </MenuItem>
                        ))}
                        {/* Fallback if accounts haven't loaded */}
                        {accounts.length === 0 && (
                          <>
                            <MenuItem value="Food">Food</MenuItem>
                            <MenuItem value="6410 Supplies">6410 Supplies</MenuItem>
                            <MenuItem value="6420 Cleaning Supplies">6420 Cleaning Supplies</MenuItem>
                          </>
                        )}
                      </Select>
                    </FormControl>
                  </TableCell>
                  <TableCell align="center">
                    <Tooltip title="Save this mapping for future use">
                      <Checkbox
                        checked={saveMapping[`${currentLocation}-${index}`] || false}
                        onChange={() => toggleSaveMapping(index)}
                        size="small"
                      />
                    </Tooltip>
                    {saveMapping[`${currentLocation}-${index}`] && (
                      <Tooltip title="Confirm save">
                        <IconButton
                          size="small"
                          color="primary"
                          onClick={() => handleSaveMapping(index, item)}
                        >
                          <SaveIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    )}
                  </TableCell>
                </TableRow>
              ))}

              {/* Total row */}
              <TotalsRow>
                <TableCell colSpan={2}>TOTAL</TableCell>
                <TableCell align="right">{formatCurrency(totalPaidOuts)}</TableCell>
                <TableCell colSpan={2} />
              </TotalsRow>
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </Paper>
  );
}
