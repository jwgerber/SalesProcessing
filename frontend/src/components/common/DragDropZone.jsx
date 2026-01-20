import { Box, Typography } from '@mui/material';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';

/**
 * Reusable drag-and-drop upload zone component.
 *
 * @param {Object} props
 * @param {boolean} props.isDragging - Whether files are being dragged over
 * @param {Function} props.onDragOver - Handler for drag over event
 * @param {Function} props.onDragLeave - Handler for drag leave event
 * @param {Function} props.onDrop - Handler for drop event
 * @param {Function} props.onChange - Handler for file input change
 * @param {string} props.inputId - Unique ID for the file input
 * @param {string} props.accept - Accepted file types (e.g., ".csv")
 * @param {boolean} props.multiple - Whether to accept multiple files
 * @param {string} props.label - Display text when no files selected
 * @param {string} props.selectedLabel - Display text when files are selected
 * @param {string} props.hint - Hint text below the label
 */
export default function DragDropZone({
  isDragging,
  onDragOver,
  onDragLeave,
  onDrop,
  onChange,
  inputId,
  accept = '.csv',
  multiple = false,
  label = 'Drop files here',
  selectedLabel = null,
  hint = 'or click to browse',
}) {
  return (
    <Box
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      onDrop={onDrop}
      sx={{
        border: 2,
        borderStyle: 'dashed',
        borderColor: isDragging ? 'primary.main' : 'grey.300',
        borderRadius: 2,
        p: 3,
        textAlign: 'center',
        bgcolor: isDragging ? 'action.hover' : 'background.paper',
        transition: 'all 0.2s ease',
        cursor: 'pointer',
        '&:hover': {
          borderColor: 'primary.light',
          bgcolor: 'action.hover',
        },
      }}
    >
      <input
        accept={accept}
        style={{ display: 'none' }}
        id={inputId}
        type="file"
        multiple={multiple}
        onChange={onChange}
      />
      <label htmlFor={inputId} style={{ cursor: 'pointer', display: 'block' }}>
        <CloudUploadIcon sx={{ fontSize: 48, color: 'primary.main', mb: 1 }} />
        <Typography variant="h6" gutterBottom>
          {selectedLabel || label}
        </Typography>
        <Typography variant="body2" color="text.secondary">
          {hint}
        </Typography>
      </label>
    </Box>
  );
}
