import { Box, Typography, Chip } from '@mui/material';

/**
 * Reusable section header with optional badge chip.
 *
 * @param {Object} props
 * @param {string} props.title - Header title text
 * @param {string} props.variant - Typography variant (default: "h6")
 * @param {string} props.badgeLabel - Badge label text (optional)
 * @param {string} props.badgeColor - Badge color (default: "primary")
 * @param {React.ReactNode} props.badgeIcon - Badge icon component (optional)
 * @param {Object} props.sx - Additional sx styles (optional)
 */
export default function SectionHeader({
  title,
  variant = 'h6',
  badgeLabel,
  badgeColor = 'primary',
  badgeIcon,
  sx,
}) {
  // Build chip props conditionally
  const chipProps = {
    label: badgeLabel,
    color: badgeColor,
    size: 'small',
  };

  // Only add icon prop if it's defined
  if (badgeIcon) {
    chipProps.icon = badgeIcon;
  }

  return (
    <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', ...sx }}>
      <Typography variant={variant}>{title}</Typography>
      {badgeLabel && <Chip {...chipProps} />}
    </Box>
  );
}
