"""
Transform Service - Converts sales data into QuickBooks journal entries.
"""
from datetime import date
from decimal import Decimal
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field


@dataclass
class JournalLine:
    """Single line in a journal entry."""
    account: str
    amount: Decimal  # Positive = debit, Negative = credit
    description: str = ""

    @property
    def is_debit(self) -> bool:
        return self.amount > 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            'account': self.account,
            'amount': float(self.amount),
            'description': self.description,
            'is_debit': self.is_debit
        }


@dataclass
class JournalEntry:
    """Complete journal entry for a single day/location."""
    journal_number: str  # e.g., "46027 Monday" or "46027 Monday In"
    journal_date: date
    location_class: str  # "Central" or "Inman"
    lines: List[JournalLine] = field(default_factory=list)
    memo: str = ""

    @property
    def total(self) -> Decimal:
        return sum(line.amount for line in self.lines)

    @property
    def is_balanced(self) -> bool:
        return abs(self.total) < Decimal("0.01")  # Allow for rounding

    def to_dict(self) -> Dict[str, Any]:
        return {
            'journal_number': self.journal_number,
            'journal_date': self.journal_date.isoformat(),
            'location_class': self.location_class,
            'lines': [line.to_dict() for line in self.lines],
            'memo': self.memo,
            'total': float(self.total),
            'is_balanced': self.is_balanced
        }


class TransformService:
    """Service for transforming sales data into journal entries."""

    # QuickBooks account names
    ACCOUNTS = {
        'sales': '3001 Sales - Net:Sales',
        'gc_sold': 'Gift Cards Outstanding:Gift Cards Sold',
        'gc_redeemed': 'Gift Cards Outstanding:Gift Card Redemptions',
        'tax': '2200 Meals Tax Payable',
        'tips': '2125 Tips Payable to Staff',
        'petty_cash_central': 'Petty Cash:Central Box',
        'petty_cash_inman': 'Petty Cash:Inman Box',
        'square_holding': '1140 Square - ACH Holding',
        'over_under': '3003 Sales - Net:Over/Under',
    }

    def transform_all(
        self,
        sales_data: Dict[str, List[Dict]],
        variance_data: Dict[str, List[Dict]],
        paid_outs: Dict[str, List[Dict]],
        starting_journal_number: int
    ) -> Dict[str, Any]:
        """
        Transform all sales data into journal entries.

        Args:
            sales_data: { 'central': [...], 'inman': [...] }
            variance_data: { 'central': [...], 'inman': [...] }
            paid_outs: { 'central': [...], 'inman': [...] }
            starting_journal_number: First journal number to use

        Returns:
            {
                'entries': [...],
                'warnings': [...],
                'unbalanced_days': [...]
            }
        """
        entries = []
        warnings = []
        unbalanced_days = []

        current_number = starting_journal_number

        # Process Central first, then Inman
        for location in ['central', 'inman']:
            location_sales = sales_data.get(location, [])
            location_variance = self._index_by_date(variance_data.get(location, []))
            location_paidouts = self._group_by_date(paid_outs.get(location, []))

            for sale in location_sales:
                sale_date = date.fromisoformat(sale['date'])

                # Get variance for this day (default to 0 if not found)
                variance = location_variance.get(sale_date, {'variance': 0})['variance']

                # Get paid outs for this day (empty list if none)
                day_paidouts = location_paidouts.get(sale_date, [])

                # Check if we should warn about missing variance
                if sale_date not in location_variance:
                    warnings.append(f"No variance data for {location.title()} on {sale_date}")

                # Transform to journal entry
                entry = self.transform_day(
                    sales=sale,
                    variance=Decimal(str(variance)),
                    paid_outs=day_paidouts,
                    journal_number=current_number,
                    location=location
                )

                entries.append(entry)

                if not entry.is_balanced:
                    unbalanced_days.append({
                        'date': sale_date.isoformat(),
                        'location': location,
                        'difference': float(entry.total)
                    })
                    warnings.append(
                        f"Journal entry for {location.title()} on {sale_date} "
                        f"does not balance (off by ${abs(entry.total):.2f})"
                    )

                current_number += 1

        return {
            'entries': [e.to_dict() for e in entries],
            'warnings': warnings,
            'unbalanced_days': unbalanced_days
        }

    def transform_day(
        self,
        sales: Dict[str, Any],
        variance: Decimal,
        paid_outs: List[Dict],
        journal_number: int,
        location: str
    ) -> JournalEntry:
        """
        Transform a single day's data into a journal entry.

        Creates balanced entry with:
        - Credits: Sales, Tax, Tips, GC Sold (negative amounts)
        - Debits: Petty Cash, Square Holding, GC Redeemed, Over/Under, Paid Outs

        Petty Cash = Cash + Other - Variance - Total Paid Outs
        Square Holding = Card Payments + Fees (fees are negative, so this adds them)
        """
        lines = []
        sale_date = date.fromisoformat(sales['date'])
        location_name = 'Central' if location == 'central' else 'Inman'

        # Convert all values to Decimal
        net_sales = Decimal(str(sales.get('net_sales', 0)))
        tax = Decimal(str(sales.get('tax_collected', 0)))
        tips = Decimal(str(sales.get('tips', 0)))
        gc_sales = Decimal(str(sales.get('gift_card_sales', 0)))
        gc_redemptions = Decimal(str(sales.get('gift_card_redemptions', 0)))
        refunds = Decimal(str(sales.get('refunds', 0)))
        cash = Decimal(str(sales.get('cash_payments', 0)))
        card = Decimal(str(sales.get('card_payments', 0)))
        other = Decimal(str(sales.get('other_payments', 0)))
        fees = Decimal(str(sales.get('square_fees', 0)))  # Already negative

        # Calculate total paid outs
        total_paid_outs = sum(Decimal(str(p.get('amount', 0))) for p in paid_outs)

        # =================================================================
        # CREDIT LINES (negative amounts - revenue and liabilities)
        # =================================================================

        # Sales (net sales + refunds since refunds reduce the credit)
        sales_amount = -(net_sales + refunds)
        if sales_amount != 0:
            lines.append(JournalLine(
                account=self.ACCOUNTS['sales'],
                amount=sales_amount
            ))

        # Gift Cards Sold (liability)
        if gc_sales != 0:
            lines.append(JournalLine(
                account=self.ACCOUNTS['gc_sold'],
                amount=-gc_sales
            ))

        # Tax Payable (liability)
        if tax != 0:
            lines.append(JournalLine(
                account=self.ACCOUNTS['tax'],
                amount=-tax
            ))

        # Tips Payable (liability)
        if tips != 0:
            lines.append(JournalLine(
                account=self.ACCOUNTS['tips'],
                amount=-tips
            ))

        # =================================================================
        # DEBIT LINES (positive amounts - assets and expenses)
        # =================================================================

        # Gift Card Redemptions (reduces liability)
        if gc_redemptions != 0:
            lines.append(JournalLine(
                account=self.ACCOUNTS['gc_redeemed'],
                amount=gc_redemptions
            ))

        # Petty Cash (cash received minus variance and paid outs)
        petty_cash_account = (
            self.ACCOUNTS['petty_cash_central']
            if location == 'central'
            else self.ACCOUNTS['petty_cash_inman']
        )
        petty_cash_amount = cash + other - variance - total_paid_outs

        if petty_cash_amount != 0:
            lines.append(JournalLine(
                account=petty_cash_account,
                amount=petty_cash_amount
            ))

        # Square ACH Holding (card payments only - fees not deducted)
        square_holding = card

        if square_holding != 0:
            lines.append(JournalLine(
                account=self.ACCOUNTS['square_holding'],
                amount=square_holding
            ))

        # Over/Under (cash variance)
        if variance != 0:
            lines.append(JournalLine(
                account=self.ACCOUNTS['over_under'],
                amount=variance
            ))

        # Paid out expense lines
        for paidout in paid_outs:
            amount = Decimal(str(paidout.get('amount', 0)))
            if amount > 0:
                account = paidout.get('account_category', 'Food')  # Default to Food
                description = paidout.get('description', '')

                lines.append(JournalLine(
                    account=account,
                    amount=amount,
                    description=description
                ))

        # =================================================================
        # Format journal number
        # =================================================================
        day_name = sale_date.strftime('%A')
        suffix = ' In' if location == 'inman' else ''
        journal_no = f"{journal_number} {day_name}{suffix}"

        return JournalEntry(
            journal_number=journal_no,
            journal_date=sale_date,
            location_class=location_name,
            lines=lines
        )

    def validate_balance(self, entries: List[Dict]) -> List[Dict]:
        """
        Validate that all journal entries are balanced.

        Returns list of unbalanced entries.
        """
        unbalanced = []

        for entry_dict in entries:
            total = sum(Decimal(str(line['amount'])) for line in entry_dict.get('lines', []))

            if abs(total) >= Decimal("0.01"):
                unbalanced.append({
                    'journal_number': entry_dict.get('journal_number'),
                    'date': entry_dict.get('journal_date'),
                    'location': entry_dict.get('location_class'),
                    'difference': float(total)
                })

        return unbalanced

    def _index_by_date(self, items: List[Dict]) -> Dict[date, Dict]:
        """Index a list of items by their date."""
        result = {}
        for item in items:
            item_date = date.fromisoformat(item['date'])
            result[item_date] = item
        return result

    def _group_by_date(self, items: List[Dict]) -> Dict[date, List[Dict]]:
        """Group a list of items by their date."""
        result = {}
        for item in items:
            item_date = date.fromisoformat(item['date'])
            if item_date not in result:
                result[item_date] = []
            result[item_date].append(item)
        return result
