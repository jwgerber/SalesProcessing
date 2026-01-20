"""
Square CSV Service - Parse Square sales summary CSV exports.
"""
import csv
from datetime import datetime, date
from decimal import Decimal
from typing import List, Dict, Optional
from square_service import SquareSalesData


class SquareCSVService:
    """Service for parsing Square sales summary CSV exports."""

    def detect_location_from_csv(self, csv_path: str) -> Optional[str]:
        """
        Auto-detect location from CSV file.

        Returns:
            'Central' or 'Inman' based on CSV content, or None if not detected
        """
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            rows = list(reader)

        if len(rows) < 3:
            return None

        # Row 2 (index 1) contains "Filtered By Location: 1369 Central" or "1369 Inman"
        location_row = rows[1] if len(rows) > 1 else []
        location_text = ' '.join(location_row).lower()

        if 'central' in location_text:
            return 'Central'
        elif 'inman' in location_text:
            return 'Inman'

        return None

    def parse_csv(self, csv_path: str, location_name: Optional[str] = None) -> List[SquareSalesData]:
        """
        Parse a Square sales summary CSV export.

        Args:
            csv_path: Path to the CSV file
            location_name: 'Central' or 'Inman' (auto-detected if not provided)

        Returns:
            List of SquareSalesData objects, one per day
        """
        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            rows = list(reader)

        # Auto-detect location if not provided
        if not location_name:
            location_name = self.detect_location_from_csv(csv_path)
            if not location_name:
                raise ValueError('Could not detect location from CSV file')

        if len(rows) < 31:
            raise ValueError('CSV file does not have enough rows')

        # Row 11 (index 10) has the dates
        date_row = rows[10]
        dates = []
        for col_idx in range(1, len(date_row)):
            date_str = date_row[col_idx].strip()
            if date_str:
                try:
                    parsed_date = datetime.strptime(date_str, '%m/%d/%Y').date()
                    dates.append((col_idx, parsed_date))
                except ValueError:
                    continue

        # Extract data from specific rows
        gross_sales_row = rows[11]      # Row 12
        net_sales_row = rows[16]        # Row 17
        gift_card_sales_row = rows[17]  # Row 18
        tax_row = rows[18]              # Row 19
        tip_row = rows[19]              # Row 20
        refunds_row = rows[20]          # Row 21
        cash_row = rows[25]             # Row 26
        card_row = rows[26]             # Row 27
        gift_card_redemption_row = rows[28]  # Row 29
        fees_row = rows[29]             # Row 30

        results = []

        for col_idx, parsed_date in dates:
            # Parse currency values
            gross_sales = self._parse_currency(gross_sales_row[col_idx] if col_idx < len(gross_sales_row) else '')
            net_sales = self._parse_currency(net_sales_row[col_idx] if col_idx < len(net_sales_row) else '')
            gift_card_sales = self._parse_currency(gift_card_sales_row[col_idx] if col_idx < len(gift_card_sales_row) else '')
            tax = self._parse_currency(tax_row[col_idx] if col_idx < len(tax_row) else '')
            tips = self._parse_currency(tip_row[col_idx] if col_idx < len(tip_row) else '')
            refunds = self._parse_currency(refunds_row[col_idx] if col_idx < len(refunds_row) else '')
            cash = self._parse_currency(cash_row[col_idx] if col_idx < len(cash_row) else '')
            card = self._parse_currency(card_row[col_idx] if col_idx < len(card_row) else '')
            gift_card_redemptions = self._parse_currency(gift_card_redemption_row[col_idx] if col_idx < len(gift_card_redemption_row) else '')
            fees = self._parse_currency(fees_row[col_idx] if col_idx < len(fees_row) else '')

            # Skip dates with all zero values (incomplete/future dates)
            if (gross_sales == 0 and net_sales == 0 and gift_card_sales == 0 and
                tax == 0 and tips == 0 and cash == 0 and card == 0 and
                gift_card_redemptions == 0 and fees == 0):
                continue

            results.append(SquareSalesData(
                date=parsed_date,
                location_id='',  # Not available in CSV
                location_name=location_name,
                gross_sales=gross_sales,
                net_sales=net_sales,
                tax_collected=tax,
                tips=tips,
                gift_card_sales=gift_card_sales,
                gift_card_redemptions=gift_card_redemptions,
                refunds=abs(refunds),  # Make positive
                discounts=Decimal('0'),  # Not easily available
                cash_payments=cash,
                card_payments=card,
                other_payments=Decimal('0'),
                square_fees=fees  # Keep negative (fees are expenses that reduce Square holding)
            ))

        return results

    def _parse_currency(self, value: str) -> Decimal:
        """Parse a currency string like '$1,234.56' or '($123.45)' to Decimal."""
        if not value or value == '$0.00':
            return Decimal('0')

        # Remove dollar signs, commas, and whitespace
        cleaned = value.replace('$', '').replace(',', '').replace(' ', '').strip()

        # Handle parentheses (negative values)
        if cleaned.startswith('(') and cleaned.endswith(')'):
            cleaned = '-' + cleaned[1:-1]

        try:
            return Decimal(cleaned)
        except:
            return Decimal('0')
