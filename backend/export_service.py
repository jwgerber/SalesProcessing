"""
Export Service - Generates QuickBooks-compatible CSV files.
"""
import csv
import io
from datetime import date
from typing import List, Dict, Any


class ExportService:
    """Service for generating QuickBooks import CSV files."""

    CSV_HEADERS = [
        'Journal No',
        'Journal Date',
        'Memo',
        ' Account ',  # Note: QB expects spaces around "Account"
        ' Amount',
        ' Description',
        'Class '
    ]

    def generate_csv(
        self,
        entries: List[Dict[str, Any]],
        order: str = 'central_first'
    ) -> str:
        """
        Generate QuickBooks-compatible CSV from journal entries.

        Format requirements:
        - Journal Date only appears on first line of each entry
        - Amount formatted with 2 decimal places
        - Class contains store name
        - Entries ordered by: Central Mon-Sun, then Inman Mon-Sun

        Args:
            entries: List of journal entry dicts
            order: 'central_first' or 'interleaved'

        Returns:
            CSV string ready for download
        """
        output = io.StringIO()
        writer = csv.writer(output)

        # Write header row
        writer.writerow(self.CSV_HEADERS)

        # Sort entries
        sorted_entries = self._sort_entries(entries, order)

        # Write each entry
        for entry in sorted_entries:
            self._write_entry(writer, entry)

        return output.getvalue()

    def _sort_entries(
        self,
        entries: List[Dict[str, Any]],
        order: str
    ) -> List[Dict[str, Any]]:
        """
        Sort entries by location and date.

        order='central_first': All Central entries, then all Inman entries
        order='interleaved': Alternate between locations by date
        """
        if order == 'central_first':
            # Separate by location
            central = [e for e in entries if e.get('location_class') == 'Central']
            inman = [e for e in entries if e.get('location_class') == 'Inman']

            # Sort each by date
            central.sort(key=lambda x: x.get('journal_date', ''))
            inman.sort(key=lambda x: x.get('journal_date', ''))

            return central + inman

        else:  # interleaved
            return sorted(entries, key=lambda x: (
                x.get('journal_date', ''),
                0 if x.get('location_class') == 'Central' else 1
            ))

    def _write_entry(self, writer: csv.writer, entry: Dict[str, Any]) -> None:
        """Write a single journal entry to the CSV."""
        journal_no = entry.get('journal_number', '')
        journal_date = entry.get('journal_date', '')
        location_class = entry.get('location_class', '')
        memo = entry.get('memo', '')
        lines = entry.get('lines', [])

        first_line = True

        for line in lines:
            account = line.get('account', '')
            amount = line.get('amount', 0)
            description = line.get('description', '')

            # Format amount with 2 decimal places
            # Negate the amount for QuickBooks (debits positive, credits negative)
            formatted_amount = f"{amount:.2f}"

            writer.writerow([
                journal_no,
                journal_date if first_line else '',
                memo if first_line else '',
                account,
                formatted_amount,
                description,
                location_class
            ])

            first_line = False

    def generate_combined_csv(
        self,
        entries: List[Dict[str, Any]],
        include_header: bool = True
    ) -> str:
        """
        Generate a combined CSV with both stores' journal entries.

        This creates the format matching the Excel "Combined Sales" tabs.
        """
        output = io.StringIO()
        writer = csv.writer(output)

        if include_header:
            writer.writerow(self.CSV_HEADERS)

        # Sort: Central first by date, then Inman by date
        sorted_entries = self._sort_entries(entries, 'central_first')

        for entry in sorted_entries:
            self._write_entry(writer, entry)

        return output.getvalue()


def escape_csv_field(value: str) -> str:
    """
    Escape a field value for CSV output.

    Handles:
    - Values containing commas
    - Values containing quotes
    - Values containing newlines
    """
    if not value:
        return ''

    # Check if escaping is needed
    needs_escaping = any(c in value for c in [',', '"', '\n', '\r'])

    if needs_escaping:
        # Escape double quotes by doubling them
        value = value.replace('"', '""')
        # Wrap in quotes
        value = f'"{value}"'

    return value
