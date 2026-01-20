import { useState } from 'react';
import {
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
} from '@mui/material';
import { useApp } from '../context/AppContext';
import {
  formatCurrency,
  formatDateShort,
  calculateSalesTotals,
} from '../utils/formatters';
import SectionHeader from './common/SectionHeader';
import LocationTabs from './common/LocationTabs';
import EmptyState from './common/EmptyState';
import TotalsRow from './common/TotalsRow';
import { PAPER_CONTAINER } from '../styles/constants';

export default function SalesDataTable() {
  const { salesData } = useApp();
  const [selectedTab, setSelectedTab] = useState(0);

  const handleTabChange = (event, newValue) => {
    setSelectedTab(newValue);
  };

  const currentLocation = selectedTab === 0 ? 'central' : 'inman';
  const currentData = salesData[currentLocation] || [];
  const totals = calculateSalesTotals(currentData);

  const hasData = currentData.length > 0;

  return (
    <Paper sx={PAPER_CONTAINER}>
      <SectionHeader
        title="Step 2: Review Sales Data"
        badgeLabel={hasData ? `${currentData.length} days` : null}
        badgeColor="primary"
        sx={{ mb: 2 }}
      />

      <LocationTabs
        value={selectedTab}
        onChange={handleTabChange}
        centralCount={salesData.central?.length || 0}
        inmanCount={salesData.inman?.length || 0}
      />

      {!hasData ? (
        <EmptyState message="No sales data loaded. Select a date range and click 'Fetch Data'." />
      ) : (
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Date</TableCell>
                <TableCell align="right">Net Sales</TableCell>
                <TableCell align="right">Tax</TableCell>
                <TableCell align="right">Tips</TableCell>
                <TableCell align="right">GC Sales</TableCell>
                <TableCell align="right">GC Redeem</TableCell>
                <TableCell align="right">Cash</TableCell>
                <TableCell align="right">Card</TableCell>
                <TableCell align="right">Fees</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {currentData.map((row, index) => (
                <TableRow key={index} hover>
                  <TableCell>{formatDateShort(row.date)}</TableCell>
                  <TableCell align="right">{formatCurrency(row.net_sales)}</TableCell>
                  <TableCell align="right">{formatCurrency(row.tax_collected)}</TableCell>
                  <TableCell align="right">{formatCurrency(row.tips)}</TableCell>
                  <TableCell align="right">{formatCurrency(row.gift_card_sales)}</TableCell>
                  <TableCell align="right">{formatCurrency(row.gift_card_redemptions)}</TableCell>
                  <TableCell align="right">{formatCurrency(row.cash_payments)}</TableCell>
                  <TableCell align="right">{formatCurrency(row.card_payments)}</TableCell>
                  <TableCell align="right" sx={{ color: 'error.main' }}>
                    {formatCurrency(row.square_fees)}
                  </TableCell>
                </TableRow>
              ))}

              {/* Totals row */}
              <TotalsRow>
                <TableCell>TOTAL</TableCell>
                <TableCell align="right">{formatCurrency(totals.net_sales)}</TableCell>
                <TableCell align="right">{formatCurrency(totals.tax_collected)}</TableCell>
                <TableCell align="right">{formatCurrency(totals.tips)}</TableCell>
                <TableCell align="right">{formatCurrency(totals.gift_card_sales)}</TableCell>
                <TableCell align="right">{formatCurrency(totals.gift_card_redemptions)}</TableCell>
                <TableCell align="right">{formatCurrency(totals.cash_payments)}</TableCell>
                <TableCell align="right">{formatCurrency(totals.card_payments)}</TableCell>
                <TableCell align="right" sx={{ color: 'error.main' }}>
                  {formatCurrency(totals.square_fees)}
                </TableCell>
              </TotalsRow>
            </TableBody>
          </Table>
        </TableContainer>
      )}
    </Paper>
  );
}
