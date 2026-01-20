"""
QuickBooks API Client - Interact with QuickBooks Online API
"""
import os
from typing import List, Dict, Optional
from quickbooks import QuickBooks
from quickbooks.objects.account import Account
from quickbooks.objects.journalentry import JournalEntry, JournalEntryLine
from intuitlib.client import AuthClient
from decimal import Decimal
from datetime import date


class QuickBooksClient:
    """Client for interacting with QuickBooks Online API."""

    def __init__(self, access_token: str, realm_id: str):
        """
        Initialize QuickBooks client.

        Args:
            access_token: OAuth access token
            realm_id: Company ID (realm ID)
        """
        self.realm_id = realm_id
        self.environment = os.getenv('QUICKBOOKS_ENVIRONMENT', 'sandbox')
        self.is_sandbox = self.environment == 'sandbox'

        # Create auth client with token
        auth_client = AuthClient(
            client_id=os.getenv('QUICKBOOKS_CLIENT_ID'),
            client_secret=os.getenv('QUICKBOOKS_CLIENT_SECRET'),
            environment=self.environment,
            redirect_uri=os.getenv('QUICKBOOKS_REDIRECT_URI')
        )
        auth_client.access_token = access_token
        auth_client.realm_id = realm_id

        self.client = QuickBooks(
            sandbox=self.is_sandbox,
            auth_client=auth_client,
            company_id=realm_id,
            minorversion=65  # API version
        )

    def get_chart_of_accounts(self) -> List[Dict]:
        """
        Fetch all accounts from QuickBooks Chart of Accounts.

        Returns:
            List of account dictionaries with id, name, type, and active status
        """
        try:
            accounts = Account.all(qb=self.client)

            return [
                {
                    'id': str(account.Id),
                    'name': account.Name,
                    'type': account.AccountType,
                    'sub_type': account.AccountSubType or '',
                    'active': account.Active,
                    'fully_qualified_name': account.FullyQualifiedName or account.Name,
                }
                for account in accounts
                if account.Active  # Only include active accounts
            ]
        except Exception as e:
            raise Exception(f"Failed to fetch Chart of Accounts: {str(e)}")

    def create_journal_entry(
        self,
        journal_date: date,
        lines: List[Dict],
        doc_number: str = None,
        private_note: str = None
    ) -> Dict:
        """
        Create a journal entry in QuickBooks.

        Args:
            journal_date: Date of the journal entry
            lines: List of journal entry lines with structure:
                {
                    'account_id': str,  # QuickBooks Account ID
                    'amount': Decimal,
                    'is_debit': bool,
                    'description': str,
                }
            doc_number: Optional document number
            private_note: Optional private note

        Returns:
            Dictionary with created journal entry information
        """
        try:
            # Create journal entry object
            journal_entry = JournalEntry()
            journal_entry.TxnDate = journal_date.isoformat()

            if doc_number:
                journal_entry.DocNumber = str(doc_number)

            if private_note:
                journal_entry.PrivateNote = private_note

            # Add lines
            journal_entry.Line = []
            for line_data in lines:
                line = JournalEntryLine()
                line.Amount = float(abs(line_data['amount']))
                line.Description = line_data.get('description', '')

                # Set debit or credit
                line.PostingType = 'Debit' if line_data['is_debit'] else 'Credit'

                # Set account reference
                line.JournalEntryLineDetail = {
                    'AccountRef': {
                        'value': str(line_data['account_id'])
                    }
                }

                # Add class if provided
                if 'class_id' in line_data:
                    line.JournalEntryLineDetail['ClassRef'] = {
                        'value': str(line_data['class_id'])
                    }

                journal_entry.Line.append(line)

            # Validate entry is balanced
            total_debits = sum(
                float(line['amount']) for line in lines if line['is_debit']
            )
            total_credits = sum(
                float(line['amount']) for line in lines if not line['is_debit']
            )

            if abs(total_debits - total_credits) > 0.01:
                raise ValueError(
                    f"Journal entry is not balanced: "
                    f"Debits ${total_debits:.2f} != Credits ${total_credits:.2f}"
                )

            # Save to QuickBooks
            journal_entry.save(qb=self.client)

            return {
                'id': str(journal_entry.Id),
                'doc_number': journal_entry.DocNumber,
                'txn_date': journal_entry.TxnDate,
                'success': True,
            }

        except Exception as e:
            raise Exception(f"Failed to create journal entry: {str(e)}")

    def get_classes(self) -> List[Dict]:
        """
        Fetch all classes from QuickBooks.

        Returns:
            List of class dictionaries with id, name, and active status
        """
        try:
            from quickbooks.objects.qbclass import Class
            classes = Class.all(qb=self.client)

            return [
                {
                    'id': str(cls.Id),
                    'name': cls.Name,
                    'active': cls.Active,
                    'fully_qualified_name': cls.FullyQualifiedName or cls.Name,
                }
                for cls in classes
                if cls.Active
            ]
        except Exception as e:
            # Classes might not be enabled in all QuickBooks companies
            print(f"Note: Could not fetch classes: {str(e)}")
            return []

    def test_connection(self) -> Dict:
        """
        Test the QuickBooks API connection.

        Returns:
            Dictionary with connection status
        """
        try:
            from quickbooks.objects.company import CompanyInfo
            company = CompanyInfo.get(1, qb=self.client)

            return {
                'success': True,
                'company_name': company.CompanyName,
                'realm_id': self.realm_id,
                'environment': self.environment,
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
            }
