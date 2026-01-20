import { TableRow } from '@mui/material';

/**
 * Reusable table totals row component with bold text and top border.
 *
 * @param {Object} props
 * @param {React.ReactNode} props.children - TableCell children
 * @param {Object} props.sx - Additional sx styles (optional)
 */
export default function TotalsRow({ children, sx }) {
  return (
    <TableRow
      sx={{
        '& td': { fontWeight: 600, borderTop: 2 },
        ...sx,
      }}
    >
      {children}
    </TableRow>
  );
}
