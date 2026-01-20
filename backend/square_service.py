"""
Square API Service - Fetches sales data from Square.
"""
import os
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict


@dataclass
class SquareSalesData:
    """Sales data for a single day/location from Square."""
    date: date
    location_id: str
    location_name: str  # "Central" or "Inman"

    gross_sales: Decimal
    net_sales: Decimal
    tax_collected: Decimal
    tips: Decimal
    gift_card_sales: Decimal
    gift_card_redemptions: Decimal
    refunds: Decimal
    discounts: Decimal

    cash_payments: Decimal
    card_payments: Decimal
    other_payments: Decimal
    square_fees: Decimal

    @property
    def total_collected(self) -> Decimal:
        return self.cash_payments + self.card_payments + self.gift_card_redemptions + self.other_payments

    def to_dict(self) -> Dict[str, Any]:
        return {
            'date': self.date.isoformat(),
            'location_id': self.location_id,
            'location_name': self.location_name,
            'gross_sales': float(self.gross_sales),
            'net_sales': float(self.net_sales),
            'tax_collected': float(self.tax_collected),
            'tips': float(self.tips),
            'gift_card_sales': float(self.gift_card_sales),
            'gift_card_redemptions': float(self.gift_card_redemptions),
            'refunds': float(self.refunds),
            'discounts': float(self.discounts),
            'cash_payments': float(self.cash_payments),
            'card_payments': float(self.card_payments),
            'other_payments': float(self.other_payments),
            'square_fees': float(self.square_fees),
            'total_collected': float(self.total_collected),
        }


class SquareService:
    """Service for fetching sales data from Square API."""

    def __init__(self):
        self.access_token = os.getenv('SQUARE_ACCESS_TOKEN')
        if not self.access_token:
            raise ValueError('SQUARE_ACCESS_TOKEN environment variable is not set')

        self.environment = os.getenv('SQUARE_ENVIRONMENT', 'production')

        self.locations = {
            'central': {
                'id': os.getenv('SQUARE_LOCATION_CENTRAL'),
                'name': 'Central'
            },
            'inman': {
                'id': os.getenv('SQUARE_LOCATION_INMAN'),
                'name': 'Inman'
            }
        }

        # Initialize Square client (SDK v42+ API)
        from square.client import Square, SquareEnvironment

        # Map environment string to SquareEnvironment enum
        env = SquareEnvironment.PRODUCTION if self.environment == 'production' else SquareEnvironment.SANDBOX

        self.client = Square(
            token=self.access_token,
            environment=env
        )

    def get_locations(self) -> List[Dict[str, str]]:
        """Get list of available locations."""
        from square.core.api_error import ApiError

        try:
            # SDK v42+ uses simplified method names and returns iterable
            response = self.client.locations.list()
            locations = []
            for location in response:
                locations.append({
                    'id': location.id,
                    'name': location.name
                })
            return locations
        except ApiError as e:
            error_messages = [error.detail for error in e.errors]
            raise ValueError(f'Failed to fetch locations: {", ".join(error_messages)}')

    def get_sales_summary(
        self,
        start_date: date,
        end_date: date,
        location: str
    ) -> List[SquareSalesData]:
        """
        Fetch daily sales summaries for a date range and location.

        Optimized to fetch all data for the range at once, then group by day.

        Args:
            start_date: Start of date range (inclusive)
            end_date: End of date range (inclusive)
            location: 'central' or 'inman'

        Returns:
            List of SquareSalesData objects, one per day
        """
        if location not in self.locations:
            raise ValueError(f'Invalid location: {location}. Must be "central" or "inman"')

        location_info = self.locations[location]
        location_id = location_info['id']

        if not location_id:
            raise ValueError(f'SQUARE_LOCATION_{location.upper()} environment variable is not set')

        # Fetch all data for the range at once (much faster than day-by-day)
        return self._get_range_summary(start_date, end_date, location_id, location_info['name'])

    def _get_range_summary(
        self,
        start_date: date,
        end_date: date,
        location_id: str,
        location_name: str
    ) -> List[SquareSalesData]:
        """
        Get sales summary for a date range (optimized - fetches all at once).

        This is much faster than the old day-by-day approach because it makes
        only 3 API calls total instead of 3 calls per day.
        """
        from square.core.api_error import ApiError
        from collections import defaultdict

        # Time range for the entire period (in RFC3339 format)
        start_time = datetime.combine(start_date, datetime.min.time()).isoformat() + 'Z'
        end_time = datetime.combine(end_date + timedelta(days=1), datetime.min.time()).isoformat() + 'Z'

        # Initialize data structures grouped by date
        daily_data = defaultdict(lambda: {
            'gross_sales': Decimal('0'),
            'net_sales': Decimal('0'),
            'tax_collected': Decimal('0'),
            'tips': Decimal('0'),
            'gift_card_sales': Decimal('0'),
            'gift_card_redemptions': Decimal('0'),
            'refunds': Decimal('0'),
            'discounts': Decimal('0'),
            'cash_payments': Decimal('0'),
            'card_payments': Decimal('0'),
            'other_payments': Decimal('0'),
            'square_fees': Decimal('0'),
        })

        # Fetch ALL payments for the entire range at once
        try:
            payments = self.client.payments.list(
                begin_time=start_time,
                end_time=end_time,
                location_id=location_id,
                limit=100
            )

            for payment in payments:
                if payment.status != 'COMPLETED':
                    continue

                # Extract date from payment timestamp
                payment_date = datetime.fromisoformat(payment.created_at.replace('Z', '+00:00')).date()

                # Get daily bucket
                day = daily_data[payment_date]

                # Amount is in cents, convert to dollars
                amount = Decimal(payment.amount_money.amount) / 100 if payment.amount_money else Decimal('0')

                # Tips
                tip_amount = Decimal(payment.tip_money.amount) / 100 if payment.tip_money else Decimal('0')
                day['tips'] += tip_amount

                # Processing fees (negative value)
                if payment.processing_fee:
                    for fee in payment.processing_fee:
                        fee_amount = Decimal(fee.amount_money.amount) / 100 if fee.amount_money else Decimal('0')
                        day['square_fees'] -= fee_amount

                # Payment method breakdown
                source_type = payment.source_type if payment.source_type else ''

                if source_type == 'CASH':
                    day['cash_payments'] += amount
                elif source_type == 'CARD':
                    day['card_payments'] += amount
                elif source_type == 'SQUARE_GIFT_CARD':
                    day['gift_card_redemptions'] += amount
                else:
                    day['card_payments'] += amount

                # Gross sales (doesn't include tips)
                day['gross_sales'] += amount - tip_amount

        except ApiError as e:
            error_messages = [error.detail for error in e.errors]
            raise ValueError(f'Failed to fetch payments: {", ".join(error_messages)}')

        # Fetch ALL refunds for the entire range
        try:
            refund_list = self.client.refunds.list(
                begin_time=start_time,
                end_time=end_time,
                location_id=location_id,
                limit=100
            )

            for refund in refund_list:
                if refund.status != 'COMPLETED':
                    continue

                refund_date = datetime.fromisoformat(refund.created_at.replace('Z', '+00:00')).date()
                refund_amount = Decimal(refund.amount_money.amount) / 100 if refund.amount_money else Decimal('0')
                daily_data[refund_date]['refunds'] += refund_amount

        except ApiError:
            pass

        # Fetch ALL orders for the entire range
        try:
            order_response = self.client.orders.search(
                location_ids=[location_id],
                query={
                    'filter': {
                        'date_time_filter': {
                            'created_at': {
                                'start_at': start_time,
                                'end_at': end_time
                            }
                        },
                        'state_filter': {
                            'states': ['COMPLETED']
                        }
                    }
                },
                limit=100
            )

            if hasattr(order_response, 'orders') and order_response.orders:
                for order in order_response.orders:
                    order_date = datetime.fromisoformat(order.created_at.replace('Z', '+00:00')).date()
                    day = daily_data[order_date]

                    # Get tax from order
                    if hasattr(order, 'total_tax_money') and order.total_tax_money:
                        tax_amount = Decimal(order.total_tax_money.amount) / 100
                        day['tax_collected'] += tax_amount

                    # Check line items for gift card sales
                    if hasattr(order, 'line_items') and order.line_items:
                        for item in order.line_items:
                            item_name = item.name.lower() if hasattr(item, 'name') and item.name else ''
                            if 'gift card' in item_name or 'gift certificate' in item_name:
                                gc_amount = Decimal(item.total_money.amount) / 100 if hasattr(item, 'total_money') and item.total_money else Decimal('0')
                                day['gift_card_sales'] += gc_amount

                    # Sum discounts
                    if hasattr(order, 'discounts') and order.discounts:
                        for discount in order.discounts:
                            if hasattr(discount, 'applied_money') and discount.applied_money:
                                discount_amount = Decimal(discount.applied_money.amount) / 100
                                day['discounts'] += discount_amount

        except ApiError:
            pass

        # Build results for each day in the range
        results = []
        current_date = start_date
        while current_date <= end_date:
            day = daily_data[current_date]

            # Calculate net sales (gross - tax)
            net_sales = day['gross_sales'] - day['tax_collected']

            results.append(SquareSalesData(
                date=current_date,
                location_id=location_id,
                location_name=location_name,
                gross_sales=day['gross_sales'],
                net_sales=net_sales,
                tax_collected=day['tax_collected'],
                tips=day['tips'],
                gift_card_sales=day['gift_card_sales'],
                gift_card_redemptions=day['gift_card_redemptions'],
                refunds=day['refunds'],
                discounts=day['discounts'],
                cash_payments=day['cash_payments'],
                card_payments=day['card_payments'],
                other_payments=day['other_payments'],
                square_fees=day['square_fees']
            ))
            current_date += timedelta(days=1)

        return results

    def _get_day_summary(
        self,
        day: date,
        location_id: str,
        location_name: str
    ) -> SquareSalesData:
        """
        Get sales summary for a single day.

        Uses Square's Payments and Orders APIs to aggregate:
        - Payment totals by tender type (cash, card, gift card)
        - Tax collected (from Orders)
        - Tips
        - Refunds
        - Processing fees
        """
        from square.core.api_error import ApiError

        # Time range for the day (in RFC3339 format)
        start_time = datetime.combine(day, datetime.min.time()).isoformat() + 'Z'
        end_time = datetime.combine(day + timedelta(days=1), datetime.min.time()).isoformat() + 'Z'

        # Initialize accumulators
        gross_sales = Decimal('0')
        net_sales = Decimal('0')
        tax_collected = Decimal('0')
        tips = Decimal('0')
        gift_card_sales = Decimal('0')
        gift_card_redemptions = Decimal('0')
        refunds = Decimal('0')
        discounts = Decimal('0')
        cash_payments = Decimal('0')
        card_payments = Decimal('0')
        other_payments = Decimal('0')
        square_fees = Decimal('0')

        # Store payment IDs to link with orders
        payment_ids = set()

        # Fetch payments for this day (SDK v42+ uses simplified API)
        try:
            payments = self.client.payments.list(
                begin_time=start_time,
                end_time=end_time,
                location_id=location_id,
                limit=100
            )

            # The list() method returns a SyncPager that's iterable
            for payment in payments:
                # Skip non-completed payments
                if payment.status != 'COMPLETED':
                    continue

                payment_ids.add(payment.id)

                # Amount is in cents, convert to dollars
                amount = Decimal(payment.amount_money.amount) / 100 if payment.amount_money else Decimal('0')

                # Tips
                tip_amount = Decimal(payment.tip_money.amount) / 100 if payment.tip_money else Decimal('0')
                tips += tip_amount

                # Processing fees (negative value)
                if payment.processing_fee:
                    for fee in payment.processing_fee:
                        fee_amount = Decimal(fee.amount_money.amount) / 100 if fee.amount_money else Decimal('0')
                        square_fees -= fee_amount  # Fees are reported as positive, we want negative

                # Payment method breakdown
                source_type = payment.source_type if payment.source_type else ''

                if source_type == 'CASH':
                    cash_payments += amount
                elif source_type == 'CARD':
                    card_payments += amount
                elif source_type == 'SQUARE_GIFT_CARD':
                    gift_card_redemptions += amount
                else:
                    # External cards, wallets, etc.
                    card_payments += amount

                # For now, calculate gross sales from payment amount
                # We'll adjust with tax from orders
                gross_sales += amount - tip_amount  # Gross doesn't include tips

        except ApiError as e:
            error_messages = [error.detail for error in e.errors]
            raise ValueError(f'Failed to fetch payments: {", ".join(error_messages)}')

        # Fetch refunds for this day
        try:
            refund_list = self.client.refunds.list(
                begin_time=start_time,
                end_time=end_time,
                location_id=location_id,
                limit=100
            )

            for refund in refund_list:
                if refund.status != 'COMPLETED':
                    continue

                refund_amount = Decimal(refund.amount_money.amount) / 100 if refund.amount_money else Decimal('0')
                refunds += refund_amount

        except ApiError:
            # Refunds API might fail if no refunds - that's ok
            pass

        # Fetch orders to get tax, gift card sales, and discounts
        try:
            order_response = self.client.orders.search(
                location_ids=[location_id],
                query={
                    'filter': {
                        'date_time_filter': {
                            'created_at': {
                                'start_at': start_time,
                                'end_at': end_time
                            }
                        },
                        'state_filter': {
                            'states': ['COMPLETED']
                        }
                    }
                },
                limit=100
            )

            # Access orders from the response object
            if hasattr(order_response, 'orders') and order_response.orders:
                for order in order_response.orders:
                    # Get tax from order (not available on Payment objects)
                    if hasattr(order, 'total_tax_money') and order.total_tax_money:
                        tax_amount = Decimal(order.total_tax_money.amount) / 100
                        tax_collected += tax_amount

                    # Check line items for gift card sales
                    if hasattr(order, 'line_items') and order.line_items:
                        for item in order.line_items:
                            item_name = item.name.lower() if hasattr(item, 'name') and item.name else ''
                            if 'gift card' in item_name or 'gift certificate' in item_name:
                                gc_amount = Decimal(item.total_money.amount) / 100 if hasattr(item, 'total_money') and item.total_money else Decimal('0')
                                gift_card_sales += gc_amount

                    # Sum discounts
                    if hasattr(order, 'discounts') and order.discounts:
                        for discount in order.discounts:
                            if hasattr(discount, 'applied_money') and discount.applied_money:
                                discount_amount = Decimal(discount.applied_money.amount) / 100
                                discounts += discount_amount

        except ApiError:
            # Orders API might fail - continue without order data
            pass

        # Calculate net sales (gross - tax)
        net_sales = gross_sales - tax_collected

        return SquareSalesData(
            date=day,
            location_id=location_id,
            location_name=location_name,
            gross_sales=gross_sales,
            net_sales=net_sales,
            tax_collected=tax_collected,
            tips=tips,
            gift_card_sales=gift_card_sales,
            gift_card_redemptions=gift_card_redemptions,
            refunds=refunds,
            discounts=discounts,
            cash_payments=cash_payments,
            card_payments=card_payments,
            other_payments=other_payments,
            square_fees=square_fees
        )
