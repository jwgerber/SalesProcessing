import { Tabs, Tab } from '@mui/material';

/**
 * Reusable location tabs component for switching between Central and Inman.
 *
 * @param {Object} props
 * @param {number} props.value - Current selected tab (0 = Central, 1 = Inman)
 * @param {Function} props.onChange - Handler for tab change
 * @param {number} props.centralCount - Number of items for Central (optional)
 * @param {number} props.inmanCount - Number of items for Inman (optional)
 * @param {Object} props.sx - Additional sx styles (optional)
 */
export default function LocationTabs({
  value,
  onChange,
  centralCount,
  inmanCount,
  sx = { mb: 2 },
}) {
  const formatLabel = (location, count) => {
    if (count !== undefined && count !== null) {
      return `${location} (${count})`;
    }
    return location;
  };

  return (
    <Tabs value={value} onChange={onChange} sx={sx}>
      <Tab label={formatLabel('Central', centralCount)} />
      <Tab label={formatLabel('Inman', inmanCount)} />
    </Tabs>
  );
}
