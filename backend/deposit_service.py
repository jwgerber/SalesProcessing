"""
Deposit Tracking Service - Parse Square transfer details into QuickBooks format.
"""
import csv
from datetime import datetime
from decimal import Decimal
from typing import List, Dict
from io import StringIO
from collections import defaultdict


class DepositEntry:
    """Represents a QuickBooks deposit entry line."""

    def __init__(self, deposit_no, date, deposit_to_account, line_account,
                 line_amount, line_class, memo):
        self.deposit_no = deposit_no
        self.date = date
        self.deposit_to_account = deposit_to_account
        self.line_account = line_account
        self.line_amount = line_amount
        self.line_class = line_class
        self.memo = memo

    def to_dict(self):
        return {
            'deposit_no': self.deposit_no,
            'date': self.date,
            'deposit_to_account': self.deposit_to_account,
            'line_account': self.line_account,
            'line_amount': float(self.line_amount),
            'line_class': self.line_class,
            'memo': self.memo
        }


class DepositService:
    """Service for processing Square deposit transfers."""

    def parse_transfer_details(self, csv_content: str) -> List[DepositEntry]:
        """
        Parse Square transfer details CSV and convert to QuickBooks deposit format.

        Args:
            csv_content: CSV content from Square transfer details

        Returns:
            List of DepositEntry objects for QuickBooks import
        """
        # Remove BOM if present
        if csv_content.startswith('\ufeff'):
            csv_content = csv_content[1:]

        reader = csv.DictReader(StringIO(csv_content))

        # Group transactions by deposit ID
        deposits = defaultdict(lambda: {
            'location': None,
            'deposit_date': None,
            'total_collected': Decimal('0'),
            'total_fees': Decimal('0'),
            'deposit_id': None
        })

        for row in reader:
            deposit_id = row['Deposit ID']
            location = row['Location']  # "1369 Central" or "1369 Inman"
            deposit_date = row['Deposit Date']
            collected = self._parse_currency(row['Collected'])
            fees = self._parse_currency(row['Fees'])

            deposits[deposit_id]['location'] = location
            deposits[deposit_id]['deposit_date'] = deposit_date
            deposits[deposit_id]['deposit_id'] = deposit_id
            deposits[deposit_id]['total_collected'] += collected
            deposits[deposit_id]['total_fees'] += fees

        # Convert to QuickBooks format
        entries = []
        for deposit_id, data in deposits.items():
            location_name = self._extract_location_name(data['location'])
            deposit_to_account = self._get_bank_account(location_name)
            line_class = location_name
            date_formatted = self._format_date(data['deposit_date'])

            # Use shortened deposit ID (first 8 chars) for Deposit No
            deposit_no_short = deposit_id[:8] if len(deposit_id) > 8 else deposit_id

            # Line 1: Square ACH Holding (gross collected amount before fees)
            entries.append(DepositEntry(
                deposit_no=deposit_no_short,
                date=date_formatted,
                deposit_to_account=deposit_to_account,
                line_account='1140 Square - ACH Holding',
                line_amount=data['total_collected'],
                line_class=line_class,
                memo=deposit_id  # Full ID in memo
            ))

            # Line 2: Credit Card Fees (negative)
            entries.append(DepositEntry(
                deposit_no=deposit_no_short,
                date=date_formatted,
                deposit_to_account=deposit_to_account,
                line_account='Office:Credit Card Fees',
                line_amount=data['total_fees'],  # Already negative from CSV
                line_class=line_class,
                memo=deposit_id  # Full ID in memo
            ))

        # Sort by date, then deposit ID
        entries.sort(key=lambda x: (x.date, x.deposit_no, x.line_account))

        return entries

    def generate_quickbooks_csv(self, entries: List[DepositEntry]) -> str:
        """
        Generate QuickBooks-compatible CSV from deposit entries.

        Args:
            entries: List of DepositEntry objects

        Returns:
            CSV content as string
        """
        output = StringIO()
        writer = csv.writer(output)

        # Write header
        writer.writerow([
            'Deposit No',
            'Date',
            'Deposit To Account',
            'Line Account',
            'Line Amount',
            'Line Class',
            'Memo',
            '',  # Empty columns for QuickBooks compatibility
            '',
            '',
            '',
            '',
            '',
            ''
        ])

        # Write entries
        for entry in entries:
            writer.writerow([
                entry.deposit_no,
                entry.date,
                entry.deposit_to_account,
                entry.line_account,
                f'${entry.line_amount:.2f}' if entry.line_amount >= 0 else f'-${abs(entry.line_amount):.2f}',
                entry.line_class,
                entry.memo,
                '',  # Empty columns
                '',
                '',
                '',
                '',
                '',
                ''
            ])

        return output.getvalue()

    def _parse_currency(self, value: str) -> Decimal:
        """Parse currency string like '$1,234.56', '-$123.45', or '($123.45)' to Decimal."""
        if not value:
            return Decimal('0')

        # Remove dollar signs, commas, and whitespace
        cleaned = value.replace('$', '').replace(',', '').replace(' ', '').strip()

        # Handle parentheses notation for negative values: ($123.45) -> -123.45
        if cleaned.startswith('(') and cleaned.endswith(')'):
            cleaned = '-' + cleaned[1:-1]

        try:
            return Decimal(cleaned)
        except:
            return Decimal('0')

    def _extract_location_name(self, location: str) -> str:
        """Extract 'Central' or 'Inman' from '1369 Central' or '1369 Inman'."""
        if 'Central' in location:
            return 'Central'
        elif 'Inman' in location:
            return 'Inman'
        return location

    def _get_bank_account(self, location: str) -> str:
        """Get bank account name based on location."""
        if location == 'Central':
            return '1002 Cambridge Savings - Central'
        elif location == 'Inman':
            return '1001 Cambridge Savings - Inman'
        return 'Unknown'

    def _format_date(self, date_str: str) -> str:
        """Convert '2026-01-16' or '1/16/26' to '1/16/26'."""
        try:
            # Try YYYY-MM-DD format first
            dt = datetime.strptime(date_str, '%Y-%m-%d')
            return dt.strftime('%-m/%-d/%y')
        except:
            try:
                # Try M/D/YY format
                dt = datetime.strptime(date_str, '%m/%d/%y')
                return dt.strftime('%-m/%-d/%y')
            except:
                # Return as-is if can't parse
                return date_str
