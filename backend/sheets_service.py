"""
Google Sheets Service - Fetches cash variance and paid out data.
"""
import os
import json
import base64
import re
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass


@dataclass
class CashVarianceData:
    """Cash variance data for a single day."""
    date: date
    location_name: str
    variance: Decimal  # Positive = over, Negative = under

    def to_dict(self) -> Dict[str, Any]:
        return {
            'date': self.date.isoformat(),
            'location_name': self.location_name,
            'variance': float(self.variance)
        }


@dataclass
class PaidOutItem:
    """A paid out expense item."""
    date: date
    location_name: str
    description: str
    amount: Decimal
    account_category: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'date': self.date.isoformat(),
            'location_name': self.location_name,
            'description': self.description,
            'amount': float(self.amount),
            'account_category': self.account_category
        }


class SheetsService:
    """Service for fetching cash variance and paid outs from Google Sheets."""

    SHEET_IDS = {
        'central': os.getenv('GOOGLE_SHEET_CENTRAL', '1Dzg-OyRYqZYU8T76Jkq1TKHnbqEB6bOTCZwnN5Vh5EM'),
        'inman': os.getenv('GOOGLE_SHEET_INMAN', '1iyGGiJNdAbt9DF7J9T92hDvtUSVz8VbS07dRBBmkqxw')
    }

    LOCATION_NAMES = {
        'central': 'Central',
        'inman': 'Inman'
    }

    def __init__(self):
        """Initialize the Google Sheets service."""
        creds_base64 = os.getenv('GOOGLE_SHEETS_CREDENTIALS_BASE64')
        if not creds_base64:
            raise ValueError('GOOGLE_SHEETS_CREDENTIALS_BASE64 environment variable is not set')

        try:
            creds_json = base64.b64decode(creds_base64)
            creds_info = json.loads(creds_json)
        except Exception as e:
            raise ValueError(f'Failed to decode Google credentials: {str(e)}')

        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        credentials = service_account.Credentials.from_service_account_info(
            creds_info,
            scopes=['https://www.googleapis.com/auth/spreadsheets.readonly']
        )

        self.service = build('sheets', 'v4', credentials=credentials)

    def _read_sheet_tab(self, sheet_id: str, tab_name: str, range_spec: str = 'A1:Z1000'):
        """Read data from a specific sheet tab."""
        import sys
        full_range = f"'{tab_name}'!{range_spec}"
        sys.stderr.write(f"Reading from sheet: {full_range}\n")
        sys.stderr.flush()

        result = self.service.spreadsheets().values().get(
            spreadsheetId=sheet_id,
            range=full_range
        ).execute()

        values = result.get('values', [])
        sys.stderr.write(f"Got {len(values)} rows\n")
        if values:
            sys.stderr.write(f"First row: {values[0]}\n")
            if len(values) > 1:
                sys.stderr.write(f"Second row: {values[1]}\n")
        sys.stderr.flush()

        return values

    def get_variance(
        self,
        start_date: date,
        end_date: date,
        location: str
    ) -> List[CashVarianceData]:
        """
        Fetch cash variance values for a date range.

        Now reads from the BalanceSummary tab for cleaner parsing.

        Args:
            start_date: Start of date range
            end_date: End of date range
            location: 'central' or 'inman'

        Returns:
            List of CashVarianceData for each day
        """
        if location not in self.SHEET_IDS:
            raise ValueError(f'Invalid location: {location}')

        sheet_id = self.SHEET_IDS[location]
        location_name = self.LOCATION_NAMES[location]

        # Try reading from BalanceSummary tab first
        import sys
        try:
            sys.stderr.write(f"\n=== Trying BalanceSummary tab for {location} ===\n")
            values = self._read_sheet_tab(sheet_id, 'BalanceSummary')
            if values and len(values) > 1:
                return self._parse_balance_summary(values, start_date, end_date, location_name)
        except Exception as e:
            sys.stderr.write(f"BalanceSummary failed: {e}\n")
            sys.stderr.flush()

        # Fall back to old method
        sys.stderr.write(f"Falling back to old parsing method\n")
        sys.stderr.flush()

        # Fetch a large range - the sheet has many columns
        result = self.service.spreadsheets().values().get(
            spreadsheetId=sheet_id,
            range='A1:ZZ100'
        ).execute()

        values = result.get('values', [])

        if not values:
            return []

        # Find the header row with dates (usually row 1, but look for date patterns)
        date_columns = self._find_date_columns(values, start_date, end_date)

        if not date_columns:
            return []

        # Find the VARIANCE row
        variance_row = self._find_row_by_label(values, 'VARIANCE')

        if variance_row is None:
            return []

        # Extract variance values for each date
        results = []
        for col_idx, col_date in date_columns.items():
            variance_value = Decimal('0')

            if col_idx < len(values[variance_row]):
                raw_value = values[variance_row][col_idx]
                variance_value = self._parse_currency(raw_value)

            results.append(CashVarianceData(
                date=col_date,
                location_name=location_name,
                variance=variance_value
            ))

        return sorted(results, key=lambda x: x.date)

    def _parse_balance_summary(
        self,
        values: List[List[str]],
        start_date: date,
        end_date: date,
        location_name: str
    ) -> List[CashVarianceData]:
        """Parse variance data from BalanceSummary tab.

        Structure: Each date has two rows:
        - Row 1: Date, "DEBIT", ...
        - Row 2: "", "CREDIT", ..., Variance (column 11)
        """
        import sys
        results = []

        if not values or len(values) < 2:
            return results

        # Find the Variance column index
        headers = values[0]
        variance_col_idx = None
        for idx, header in enumerate(headers):
            if header and 'variance' in header.lower():
                variance_col_idx = idx
                break

        if variance_col_idx is None:
            sys.stderr.write(f"Warning: Could not find 'Variance' column in headers\n")
            sys.stderr.flush()
            return results

        sys.stderr.write(f"BalanceSummary: Variance column is at index {variance_col_idx}\n")
        sys.stderr.flush()

        # Parse rows - looking for DEBIT/CREDIT pairs
        row_idx = 1
        while row_idx < len(values) - 1:
            row = values[row_idx]
            next_row = values[row_idx + 1] if row_idx + 1 < len(values) else []

            # Check if this is a DEBIT row with a date
            if len(row) > 1 and row[1] == 'DEBIT' and row[0]:
                row_date = self._parse_date_header(row[0])

                if row_date and start_date <= row_date <= end_date:
                    # Check if next row is CREDIT and has the variance
                    if len(next_row) > variance_col_idx and next_row[1] == 'CREDIT':
                        variance = self._parse_currency(next_row[variance_col_idx])
                        sys.stderr.write(f"Row {row_idx}/{row_idx+1}: date={row_date}, variance=${variance}\n")
                        sys.stderr.flush()

                        results.append(CashVarianceData(
                            date=row_date,
                            location_name=location_name,
                            variance=variance
                        ))
                        row_idx += 2  # Skip both DEBIT and CREDIT rows
                        continue

            row_idx += 1

        sys.stderr.write(f"Parsed {len(results)} variance entries from BalanceSummary\n")
        sys.stderr.flush()
        return sorted(results, key=lambda x: x.date)

    def get_paid_outs(
        self,
        start_date: date,
        end_date: date,
        location: str
    ) -> List[PaidOutItem]:
        """
        Fetch paid out items for a date range.

        Now reads from the PaidOutSummary tab for cleaner parsing.

        Args:
            start_date: Start of date range
            end_date: End of date range
            location: 'central' or 'inman'

        Returns:
            List of PaidOutItem for each paid out
        """
        if location not in self.SHEET_IDS:
            raise ValueError(f'Invalid location: {location}')

        sheet_id = self.SHEET_IDS[location]
        location_name = self.LOCATION_NAMES[location]

        # Try reading from PaidOutSummary tab first
        import sys
        try:
            sys.stderr.write(f"\n=== Trying PaidOutSummary tab for {location} ===\n")
            values = self._read_sheet_tab(sheet_id, 'PaidOutSummary')
            if values and len(values) > 1:
                return self._parse_paidout_summary(values, start_date, end_date, location_name)
        except Exception as e:
            sys.stderr.write(f"PaidOutSummary failed: {e}\n")
            sys.stderr.flush()

        # Fall back to old method
        sys.stderr.write(f"Falling back to old parsing method\n")
        sys.stderr.flush()

        # Fetch a large range
        result = self.service.spreadsheets().values().get(
            spreadsheetId=sheet_id,
            range='A1:ZZ100'
        ).execute()

        values = result.get('values', [])

        if not values:
            return []

        # Find date columns
        date_columns = self._find_date_columns(values, start_date, end_date)

        if not date_columns:
            return []

        # Find PAID OUT DETAILS section
        paidout_start_row = self._find_row_by_label(values, 'PAID OUT DETAILS')

        if paidout_start_row is None:
            return []

        # Find the TOTAL row that ends the paid out section
        paidout_end_row = self._find_row_by_label(values, 'TOTAL', start_after=paidout_start_row)

        if paidout_end_row is None:
            paidout_end_row = len(values)

        # Extract paid out items
        results = []

        # Debug: Log the structure we're parsing
        import sys
        sys.stderr.write(f"\n=== PAID OUT PARSING DEBUG ({location}) ===\n")
        sys.stderr.write(f"Start row: {paidout_start_row}, End row: {paidout_end_row}\n")
        sys.stderr.write(f"Date columns: {date_columns}\n")

        # Show more context - a few rows before and the header
        for i in range(max(0, paidout_start_row - 2), min(len(values), paidout_start_row + 10)):
            sys.stderr.write(f"Row {i}: {values[i][:30]}\n")  # First 30 columns

        sys.stderr.flush()

        # The paid out rows are between the header and TOTAL
        for row_idx in range(paidout_start_row + 1, paidout_end_row):
            if row_idx >= len(values):
                break

            row = values[row_idx]
            sys.stderr.write(f"\nRow {row_idx}: {row[:10] if len(row) > 10 else row}\n")
            sys.stderr.flush()

            # Look for descriptions in the first few columns
            # Try to find item descriptions in columns A and B
            item_description = None
            for i in range(min(3, len(row))):  # Check first 3 columns
                cell_value = str(row[i]).strip() if i < len(row) else ''
                if cell_value and not self._is_currency(cell_value) and cell_value.upper() not in ['PAID OUT DETAILS', 'TOTAL', 'VARIANCE']:
                    item_description = cell_value
                    sys.stderr.write(f"  Found description in col {i}: '{item_description}'\n")
                    sys.stderr.flush()
                    break

            # Now look for amounts in the date columns
            for col_idx, col_date in date_columns.items():
                if col_idx < len(row):
                    raw_amount = row[col_idx]
                    amount = self._parse_currency(raw_amount)

                    if amount > 0:
                        sys.stderr.write(f"  Found amount ${amount} in col {col_idx} (date {col_date})\n")
                        sys.stderr.flush()

                        # Use the item description from this row
                        if item_description:
                            results.append(PaidOutItem(
                                date=col_date,
                                location_name=location_name,
                                description=item_description,
                                amount=amount
                            ))
                            sys.stderr.write(f"  ✓ Added: {item_description} ${amount} on {col_date}\n")
                            sys.stderr.flush()

        sys.stderr.write(f"\n=== Found {len(results)} paid outs ===\n\n")
        sys.stderr.flush()
        return sorted(results, key=lambda x: (x.date, x.description))

    def _parse_paidout_summary(
        self,
        values: List[List[str]],
        start_date: date,
        end_date: date,
        location_name: str
    ) -> List[PaidOutItem]:
        """Parse paid out data from PaidOutSummary tab."""
        import sys
        results = []

        if not values or len(values) < 2:
            return results

        # Expecting columns: Date, Description, Amount
        headers = values[0]
        sys.stderr.write(f"PaidOutSummary headers: {headers}\n")

        # Debug: show first 10 data rows
        sys.stderr.write(f"First 10 data rows:\n")
        for i in range(1, min(11, len(values))):
            sys.stderr.write(f"  Row {i}: {values[i]}\n")
        sys.stderr.flush()

        for row_idx in range(1, len(values)):
            row = values[row_idx]
            if len(row) < 1:
                continue

            # Try to parse date from first column with multiple formats
            row_date = self._parse_date_header(row[0])

            if not row_date:
                continue

            if start_date <= row_date <= end_date:
                description = row[1].strip() if len(row) > 1 else ''
                amount = self._parse_currency(row[2]) if len(row) > 2 else Decimal('0')

                sys.stderr.write(f"Row {row_idx}: date={row_date}, desc='{description}', amt=${amount}\n")
                sys.stderr.flush()

                if description and amount > 0:
                    results.append(PaidOutItem(
                        date=row_date,
                        location_name=location_name,
                        description=description,
                        amount=amount
                    ))

        sys.stderr.write(f"Parsed {len(results)} paid outs from PaidOutSummary\n")
        sys.stderr.flush()
        return sorted(results, key=lambda x: (x.date, x.description))

    def _find_date_columns(
        self,
        values: List[List[str]],
        start_date: date,
        end_date: date
    ) -> Dict[int, date]:
        """
        Find column indices that correspond to dates in the range.

        The sheet uses various date formats like "Mon 1/5/26", "Tue 1/6/26", etc.

        Returns:
            Dict mapping column index to date
        """
        date_columns = {}

        # Look in the first few rows for date headers
        for row_idx in range(min(5, len(values))):
            row = values[row_idx]

            for col_idx, cell in enumerate(row):
                if not cell:
                    continue

                parsed_date = self._parse_date_header(str(cell))

                if parsed_date and start_date <= parsed_date <= end_date:
                    date_columns[col_idx] = parsed_date

        return date_columns

    def _parse_date_header(self, text: str) -> Optional[date]:
        """
        Parse a date from various header formats.

        Handles formats like:
        - "Mon 1/5/26"
        - "1/5/26"
        - "01/05/2026"
        - "Thu 1/1/26"
        """
        text = text.strip()

        # Remove day name prefix (Mon, Tue, Wed, Thu, Fri, Sat, Sun)
        text = re.sub(r'^(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+', '', text, flags=re.IGNORECASE)

        # Try various date formats
        formats = [
            '%m/%d/%y',      # 1/5/26
            '%m/%d/%Y',      # 1/5/2026
            '%-m/%-d/%y',    # 1/5/26 (without leading zeros)
            '%-m/%-d/%Y',    # 1/5/2026 (without leading zeros)
        ]

        for fmt in formats:
            try:
                return datetime.strptime(text, fmt).date()
            except ValueError:
                continue

        # Try manual parsing for formats like "1/5/26"
        match = re.match(r'(\d{1,2})/(\d{1,2})/(\d{2,4})', text)
        if match:
            month, day, year = int(match.group(1)), int(match.group(2)), int(match.group(3))
            if year < 100:
                year += 2000
            try:
                return date(year, month, day)
            except ValueError:
                pass

        return None

    def _find_row_by_label(
        self,
        values: List[List[str]],
        label: str,
        start_after: int = 0
    ) -> Optional[int]:
        """Find the row index containing a specific label."""
        label_lower = label.lower()

        for row_idx in range(start_after, len(values)):
            row = values[row_idx]
            for cell in row[:5]:  # Only check first few columns
                if cell and label_lower in str(cell).lower():
                    return row_idx

        return None

    def _parse_currency(self, value: Any) -> Decimal:
        """Parse a currency value from various formats."""
        if value is None:
            return Decimal('0')

        if isinstance(value, (int, float)):
            return Decimal(str(value))

        text = str(value).strip()

        if not text:
            return Decimal('0')

        # Remove currency symbols and formatting
        text = re.sub(r'[$,\s]', '', text)

        # Handle parentheses for negative numbers
        if text.startswith('(') and text.endswith(')'):
            text = '-' + text[1:-1]

        try:
            return Decimal(text)
        except InvalidOperation:
            return Decimal('0')

    def _is_currency(self, value: str) -> bool:
        """Check if a string looks like a currency value."""
        if not value:
            return False
        # Contains $ or is a number
        return '$' in value or bool(re.match(r'^-?[\d,]+\.?\d*$', value.strip()))
