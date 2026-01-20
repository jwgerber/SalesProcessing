"""
QuickBooks Service - Business logic for journal entry uploads
"""
from typing import List, Dict, Optional
from decimal import Decimal
from datetime import date
from quickbooks_client import QuickBooksClient
from transform_service import JournalEntry, JournalLine
from local_storage import LocalStorage


class QuickBooksService:
    """Service for uploading journal entries to QuickBooks."""

    def __init__(self, access_token: str, realm_id: str):
        """
        Initialize QuickBooks service.

        Args:
            access_token: OAuth access token
            realm_id: Company ID (realm ID)
        """
        self.client = QuickBooksClient(access_token, realm_id)
        self.storage = LocalStorage()

    def fetch_and_store_chart_of_accounts(self) -> List[Dict]:
        """
        Fetch Chart of Accounts from QuickBooks and store locally.

        Returns:
            List of account dictionaries
        """
        accounts = self.client.get_chart_of_accounts()

        # Store in local settings
        settings = self.storage.load_settings()
        settings['quickbooks'] = settings.get('quickbooks', {})
        settings['quickbooks']['chart_of_accounts'] = accounts
        self.storage.save_settings(settings)

        return accounts

    def get_account_mapping(self) -> Dict[str, str]:
        """
        Get account name to QuickBooks account ID mapping.

        Returns:
            Dictionary mapping account names to QB account IDs
        """
        settings = self.storage.load_settings()
        qb_settings = settings.get('quickbooks', {})

        # Return custom mappings if they exist
        if 'account_mapping' in qb_settings:
            return qb_settings['account_mapping']

        # Otherwise, generate auto-mapping
        chart_of_accounts = qb_settings.get('chart_of_accounts', [])
        return self._auto_map_accounts(chart_of_accounts)

    def save_account_mapping(self, mapping: Dict[str, str]) -> None:
        """
        Save custom account mapping to settings.

        Args:
            mapping: Dictionary mapping account names to QB account IDs
        """
        settings = self.storage.load_settings()
        settings['quickbooks'] = settings.get('quickbooks', {})
        settings['quickbooks']['account_mapping'] = mapping
        self.storage.save_settings(settings)

    def _auto_map_accounts(self, chart_of_accounts: List[Dict]) -> Dict[str, str]:
        """
        Automatically map account names to QuickBooks account IDs.

        Uses fuzzy matching to find the best match for each account name.

        Args:
            chart_of_accounts: List of QB account dictionaries

        Returns:
            Dictionary mapping account names to QB account IDs
        """
        # Standard account names used in our journal entries
        standard_accounts = [
            '1140 Square - ACH Holding',
            '1040 QuickBooks Checking',
            '1100 Cash Drawer (Vault)',
            '4030 Gift Cards Redeemed',
            '2100 Gift Card Liability',
            '4010 Sales - Coffee & Tea',
            '4020 Sales - Food',
            '5040 Square Transaction Fees',
            '2200 Sales Tax Payable',
        ]

        mapping = {}

        for account_name in standard_accounts:
            # Try exact match first
            exact_match = next(
                (acc for acc in chart_of_accounts if acc['name'] == account_name),
                None
            )

            if exact_match:
                mapping[account_name] = exact_match['id']
                continue

            # Try partial match
            # Remove account numbers and match on name only
            clean_name = account_name.split(' ', 1)[-1].lower()
            partial_match = next(
                (
                    acc for acc in chart_of_accounts
                    if clean_name in acc['name'].lower()
                    or acc['name'].lower() in clean_name
                ),
                None
            )

            if partial_match:
                mapping[account_name] = partial_match['id']

        return mapping

    def upload_journal_entry(
        self,
        entry: JournalEntry,
        account_mapping: Dict[str, str]
    ) -> Dict:
        """
        Upload a single journal entry to QuickBooks.

        Args:
            entry: JournalEntry object to upload
            account_mapping: Mapping of account names to QB account IDs

        Returns:
            Dictionary with upload result
        """
        # Convert journal entry lines to QB format
        qb_lines = []
        unmapped_accounts = []

        for line in entry.lines:
            account_id = account_mapping.get(line.account)

            if not account_id:
                unmapped_accounts.append(line.account)
                continue

            qb_lines.append({
                'account_id': account_id,
                'amount': abs(line.amount),
                'is_debit': line.is_debit,
                'description': line.description,
            })

        if unmapped_accounts:
            return {
                'success': False,
                'error': f"Unmapped accounts: {', '.join(set(unmapped_accounts))}",
                'journal_number': entry.journal_number,
            }

        if not entry.is_balanced:
            return {
                'success': False,
                'error': f"Entry is not balanced (off by ${abs(entry.total):.2f})",
                'journal_number': entry.journal_number,
            }

        # Upload to QuickBooks
        try:
            result = self.client.create_journal_entry(
                journal_date=entry.journal_date,
                lines=qb_lines,
                doc_number=entry.journal_number,
                private_note=f"Auto-generated from Sales Processing - {entry.location_class}"
            )

            return {
                'success': True,
                'journal_number': entry.journal_number,
                'qb_id': result['id'],
                'qb_doc_number': result['doc_number'],
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'journal_number': entry.journal_number,
            }

    def upload_journal_entries(
        self,
        entries: List[JournalEntry],
        account_mapping: Dict[str, str] = None
    ) -> Dict:
        """
        Upload multiple journal entries to QuickBooks.

        Args:
            entries: List of JournalEntry objects
            account_mapping: Optional custom account mapping

        Returns:
            Dictionary with upload results
        """
        if not account_mapping:
            account_mapping = self.get_account_mapping()

        results = {
            'total': len(entries),
            'successful': 0,
            'failed': 0,
            'details': []
        }

        for entry in entries:
            result = self.upload_journal_entry(entry, account_mapping)
            results['details'].append(result)

            if result['success']:
                results['successful'] += 1
            else:
                results['failed'] += 1

        return results

    def get_classes(self) -> List[Dict]:
        """
        Fetch QuickBooks classes (for location tracking).

        Returns:
            List of class dictionaries
        """
        return self.client.get_classes()

    def test_connection(self) -> Dict:
        """
        Test connection to QuickBooks.

        Returns:
            Dictionary with connection status
        """
        return self.client.test_connection()
