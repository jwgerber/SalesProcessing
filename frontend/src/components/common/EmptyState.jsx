import { Typography } from '@mui/material';

/**
 * Reusable empty state message component.
 *
 * @param {Object} props
 * @param {string} props.message - Message to display
 * @param {Object} props.sx - Additional sx styles (optional)
 */
export default function EmptyState({ message, sx }) {
  return (
    <Typography
      color="text.secondary"
      sx={{ py: 4, textAlign: 'center', ...sx }}
    >
      {message}
    </Typography>
  );
}
