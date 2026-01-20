import { useState } from 'react';
import {
  Paper,
  Chip,
  Stack,
  Alert,
} from '@mui/material';
import { useApp } from '../context/AppContext';
import { formatDateShort, formatVariance, getVarianceColor } from '../utils/formatters';
import SectionHeader from './common/SectionHeader';
import LocationTabs from './common/LocationTabs';
import EmptyState from './common/EmptyState';
import { PAPER_CONTAINER } from '../styles/constants';

export default function VarianceDisplay() {
  const { varianceData, salesData } = useApp();
  const [selectedTab, setSelectedTab] = useState(0);

  const handleTabChange = (event, newValue) => {
    setSelectedTab(newValue);
  };

  const currentLocation = selectedTab === 0 ? 'central' : 'inman';
  const currentVariance = varianceData[currentLocation] || [];
  const salesDates = (salesData[currentLocation] || []).map((s) => s.date);

  // Check for missing variance data
  const missingDates = salesDates.filter(
    (date) => !currentVariance.find((v) => v.date === date)
  );

  const hasData = currentVariance.length > 0;

  return (
    <Paper sx={PAPER_CONTAINER}>
      <SectionHeader title="Cash Variance" sx={{ mb: 2 }} />

      <LocationTabs
        value={selectedTab}
        onChange={handleTabChange}
        centralCount={varianceData.central?.length || 0}
        inmanCount={varianceData.inman?.length || 0}
      />

      {missingDates.length > 0 && (
        <Alert severity="warning" sx={{ mb: 2 }}>
          Missing variance data for: {missingDates.map(formatDateShort).join(', ')}
        </Alert>
      )}

      {!hasData ? (
        <EmptyState message="No variance data loaded." sx={{ py: 2 }} />
      ) : (
        <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
          {currentVariance.map((item, index) => {
            const colorKey = getVarianceColor(item.variance);
            return (
              <Chip
                key={index}
                label={`${formatDateShort(item.date)}: ${formatVariance(item.variance)}`}
                color={colorKey}
                variant={colorKey === 'default' ? 'outlined' : 'filled'}
                size="small"
                sx={{ mb: 1 }}
              />
            );
          })}
        </Stack>
      )}
    </Paper>
  );
}
