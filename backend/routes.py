"""
API Routes for the Sales Processing app.
"""
import os
from datetime import datetime, date
from flask import Blueprint, jsonify, request, Response
from decimal import Decimal

api_bp = Blueprint('api', __name__)


# =============================================================================
# Square API Routes
# =============================================================================

@api_bp.route('/square/sales', methods=['GET'])
def get_square_sales():
    """
    Fetch sales data from Square - tries CSV exports first, falls back to API.

    Query params:
        start_date: YYYY-MM-DD
        end_date: YYYY-MM-DD

    Returns:
        { central: [...], inman: [...] }
    """
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    if not start_date or not end_date:
        return jsonify({'error': 'start_date and end_date are required'}), 400

    try:
        import os
        from square_csv_service import SquareCSVService

        # Try to find CSV files in data directory
        data_dir = os.path.join(os.path.dirname(__file__), 'data', 'square_exports')
        central_csv = os.path.join(data_dir, 'central.csv')
        inman_csv = os.path.join(data_dir, 'inman.csv')

        central_data = []
        inman_data = []

        csv_service = SquareCSVService()

        # Try CSV first
        if os.path.exists(central_csv):
            central_data = csv_service.parse_csv(central_csv, 'Central')
            # Filter to date range
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            central_data = [d for d in central_data if start <= d.date <= end]

        if os.path.exists(inman_csv):
            inman_data = csv_service.parse_csv(inman_csv, 'Inman')
            start = datetime.strptime(start_date, '%Y-%m-%d').date()
            end = datetime.strptime(end_date, '%Y-%m-%d').date()
            inman_data = [d for d in inman_data if start <= d.date <= end]

        # Fall back to API if no CSV data
        if not central_data or not inman_data:
            from square_service import SquareService
            service = SquareService()

            if not central_data:
                central_data = service.get_sales_summary(
                    start_date=datetime.strptime(start_date, '%Y-%m-%d').date(),
                    end_date=datetime.strptime(end_date, '%Y-%m-%d').date(),
                    location='central'
                )

            if not inman_data:
                inman_data = service.get_sales_summary(
                    start_date=datetime.strptime(start_date, '%Y-%m-%d').date(),
                    end_date=datetime.strptime(end_date, '%Y-%m-%d').date(),
                    location='inman'
                )

        return jsonify({
            'central': [d.to_dict() for d in central_data],
            'inman': [d.to_dict() for d in inman_data]
        })

    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Failed to fetch Square data: {str(e)}'}), 500


@api_bp.route('/square/locations', methods=['GET'])
def get_square_locations():
    """Get available Square locations."""
    try:
        from square_service import SquareService
        service = SquareService()
        locations = service.get_locations()
        return jsonify(locations)
    except Exception as e:
        return jsonify({'error': f'Failed to fetch locations: {str(e)}'}), 500


@api_bp.route('/square/upload-csv', methods=['POST'])
def upload_square_csv():
    """
    Upload Square CSV export(s). Auto-detects location from CSV content.

    Expects multipart/form-data with one or more 'files' entries.
    """
    import os
    from square_csv_service import SquareCSVService

    if 'files' not in request.files:
        return jsonify({'error': 'No files provided'}), 400

    files = request.files.getlist('files')
    if not files or all(not f.filename for f in files):
        return jsonify({'error': 'No files selected'}), 400

    data_dir = os.path.join(os.path.dirname(__file__), 'data', 'square_exports')
    os.makedirs(data_dir, exist_ok=True)

    csv_service = SquareCSVService()
    uploaded = []
    errors = []
    date_ranges = {}

    for file in files:
        if not file.filename:
            continue

        try:
            # Save to temp location first
            temp_path = os.path.join(data_dir, f'temp_{file.filename}')
            file.save(temp_path)

            # Detect location
            location = csv_service.detect_location_from_csv(temp_path)
            if not location:
                errors.append(f'{file.filename}: Could not detect location')
                os.remove(temp_path)
                continue

            # Parse to get date range
            sales_data = csv_service.parse_csv(temp_path, location)
            if sales_data:
                dates = [s.date for s in sales_data]
                date_ranges[location.lower()] = {
                    'start': min(dates).isoformat(),
                    'end': max(dates).isoformat()
                }

            # Move to permanent location
            final_path = os.path.join(data_dir, f'{location.lower()}.csv')
            os.rename(temp_path, final_path)

            uploaded.append(location)

        except Exception as e:
            errors.append(f'{file.filename}: {str(e)}')
            if os.path.exists(temp_path):
                os.remove(temp_path)

    if not uploaded:
        return jsonify({'error': 'No files were uploaded successfully', 'errors': errors}), 400

    return jsonify({
        'success': True,
        'uploaded': uploaded,
        'date_ranges': date_ranges,
        'errors': errors if errors else None,
        'message': f'Successfully uploaded {len(uploaded)} file(s) ({", ".join(uploaded)})'
    })


@api_bp.route('/square/csv-status', methods=['GET'])
def get_csv_status():
    """Check which CSV files are currently uploaded."""
    import os

    data_dir = os.path.join(os.path.dirname(__file__), 'data', 'square_exports')
    central_path = os.path.join(data_dir, 'central.csv')
    inman_path = os.path.join(data_dir, 'inman.csv')

    status = {
        'central': {
            'exists': os.path.exists(central_path),
            'size': os.path.getsize(central_path) if os.path.exists(central_path) else 0,
            'modified': datetime.fromtimestamp(os.path.getmtime(central_path)).isoformat() if os.path.exists(central_path) else None
        },
        'inman': {
            'exists': os.path.exists(inman_path),
            'size': os.path.getsize(inman_path) if os.path.exists(inman_path) else 0,
            'modified': datetime.fromtimestamp(os.path.getmtime(inman_path)).isoformat() if os.path.exists(inman_path) else None
        }
    }

    return jsonify(status)


@api_bp.route('/square/delete-csv/<location>', methods=['DELETE'])
def delete_csv(location):
    """Delete uploaded CSV file for a specific location."""
    import os

    if location not in ['central', 'inman']:
        return jsonify({'error': 'location must be "central" or "inman"'}), 400

    data_dir = os.path.join(os.path.dirname(__file__), 'data', 'square_exports')
    csv_path = os.path.join(data_dir, f'{location}.csv')

    if not os.path.exists(csv_path):
        return jsonify({'error': f'No CSV file found for {location}'}), 404

    try:
        os.remove(csv_path)
        return jsonify({
            'success': True,
            'message': f'{location.capitalize()} CSV deleted successfully'
        })
    except Exception as e:
        return jsonify({'error': f'Failed to delete CSV: {str(e)}'}), 500


# =============================================================================
# Google Sheets Routes
# =============================================================================

@api_bp.route('/sheets/variance', methods=['GET'])
def get_sheets_variance():
    """
    Fetch cash variance data from Google Sheets.

    Query params:
        start_date: YYYY-MM-DD
        end_date: YYYY-MM-DD
        location: 'central' or 'inman'
    """
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    location = request.args.get('location')

    if not all([start_date, end_date, location]):
        return jsonify({'error': 'start_date, end_date, and location are required'}), 400

    if location not in ['central', 'inman']:
        return jsonify({'error': 'location must be "central" or "inman"'}), 400

    try:
        from sheets_service import SheetsService
        service = SheetsService()

        variance_data = service.get_variance(
            start_date=datetime.strptime(start_date, '%Y-%m-%d').date(),
            end_date=datetime.strptime(end_date, '%Y-%m-%d').date(),
            location=location
        )

        return jsonify([v.to_dict() for v in variance_data])

    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Failed to fetch variance data: {str(e)}'}), 500


@api_bp.route('/sheets/paidouts', methods=['GET'])
def get_sheets_paidouts():
    """
    Fetch paid out items from Google Sheets.

    Query params:
        start_date: YYYY-MM-DD
        end_date: YYYY-MM-DD
        location: 'central' or 'inman'
    """
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    location = request.args.get('location')

    if not all([start_date, end_date, location]):
        return jsonify({'error': 'start_date, end_date, and location are required'}), 400

    if location not in ['central', 'inman']:
        return jsonify({'error': 'location must be "central" or "inman"'}), 400

    try:
        from sheets_service import SheetsService
        service = SheetsService()

        paidouts = service.get_paid_outs(
            start_date=datetime.strptime(start_date, '%Y-%m-%d').date(),
            end_date=datetime.strptime(end_date, '%Y-%m-%d').date(),
            location=location
        )

        return jsonify([p.to_dict() for p in paidouts])

    except ValueError as e:
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        return jsonify({'error': f'Failed to fetch paid outs: {str(e)}'}), 500


@api_bp.route('/sheets/all', methods=['GET'])
def get_all_sheets_data():
    """
    Fetch all data from Google Sheets for both locations.

    Query params:
        start_date: YYYY-MM-DD
        end_date: YYYY-MM-DD

    Returns:
        {
            central: { variance: [...], paidouts: [...] },
            inman: { variance: [...], paidouts: [...] }
        }
    """
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')

    if not start_date or not end_date:
        return jsonify({'error': 'start_date and end_date are required'}), 400

    try:
        from sheets_service import SheetsService
        service = SheetsService()

        start = datetime.strptime(start_date, '%Y-%m-%d').date()
        end = datetime.strptime(end_date, '%Y-%m-%d').date()

        result = {
            'central': {
                'variance': [v.to_dict() for v in service.get_variance(start, end, 'central')],
                'paidouts': [p.to_dict() for p in service.get_paid_outs(start, end, 'central')]
            },
            'inman': {
                'variance': [v.to_dict() for v in service.get_variance(start, end, 'inman')],
                'paidouts': [p.to_dict() for p in service.get_paid_outs(start, end, 'inman')]
            }
        }

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': f'Failed to fetch sheets data: {str(e)}'}), 500


# =============================================================================
# Transform Routes
# =============================================================================

@api_bp.route('/transform/preview', methods=['POST'])
def transform_preview():
    """
    Generate journal entries preview from sales and variance data.

    Request body:
        {
            sales_data: { central: [...], inman: [...] },
            variance_data: { central: [...], inman: [...] },
            paid_outs: { central: [...], inman: [...] },
            starting_journal_number: int
        }

    Returns:
        {
            entries: [...],
            warnings: [...],
            unbalanced_days: [...]
        }
    """
    data = request.get_json()

    if not data:
        return jsonify({'error': 'Request body is required'}), 400

    required_fields = ['sales_data', 'starting_journal_number']
    for field in required_fields:
        if field not in data:
            return jsonify({'error': f'{field} is required'}), 400

    try:
        from transform_service import TransformService
        service = TransformService()

        result = service.transform_all(
            sales_data=data['sales_data'],
            variance_data=data.get('variance_data', {}),
            paid_outs=data.get('paid_outs', {}),
            starting_journal_number=data['starting_journal_number']
        )

        return jsonify(result)

    except Exception as e:
        return jsonify({'error': f'Transformation failed: {str(e)}'}), 500


@api_bp.route('/transform/validate', methods=['POST'])
def transform_validate():
    """
    Validate that journal entries are balanced.

    Request body:
        { entries: [...] }

    Returns:
        { valid: bool, unbalanced: [...] }
    """
    data = request.get_json()

    if not data or 'entries' not in data:
        return jsonify({'error': 'entries are required'}), 400

    try:
        from transform_service import TransformService
        service = TransformService()

        unbalanced = service.validate_balance(data['entries'])

        return jsonify({
            'valid': len(unbalanced) == 0,
            'unbalanced': unbalanced
        })

    except Exception as e:
        return jsonify({'error': f'Validation failed: {str(e)}'}), 500


# =============================================================================
# Export Routes
# =============================================================================

@api_bp.route('/export/csv', methods=['POST'])
def export_csv():
    """
    Generate QuickBooks-compatible CSV from journal entries.

    Request body:
        {
            entries: [...],
            filename: str (optional)
        }

    Returns:
        CSV file download
    """
    data = request.get_json()

    if not data or 'entries' not in data:
        return jsonify({'error': 'entries are required'}), 400

    try:
        from export_service import ExportService
        service = ExportService()

        csv_content = service.generate_csv(data['entries'])
        filename = data.get('filename', f'sales_journal_{date.today().isoformat()}.csv')

        return Response(
            csv_content,
            mimetype='text/csv',
            headers={
                'Content-Disposition': f'attachment; filename={filename}',
                'Content-Type': 'text/csv; charset=utf-8'
            }
        )

    except Exception as e:
        return jsonify({'error': f'CSV generation failed: {str(e)}'}), 500


# =============================================================================
# Settings Routes
# =============================================================================

@api_bp.route('/settings/accounts', methods=['GET'])
def get_accounts():
    """Get the list of available QuickBooks accounts for categorization."""
    # Static list based on the Excel Account List
    accounts = [
        {'name': 'Food', 'type': 'Cost of Goods Sold'},
        {'name': '6410 Supplies', 'type': 'Expenses'},
        {'name': '6420 Cleaning Supplies', 'type': 'Expenses'},
        {'name': '6430 Paper Goods', 'type': 'Expenses'},
        {'name': '6440 Smallwares', 'type': 'Expenses'},
        {'name': '6500 Repairs & Maintenance', 'type': 'Expenses'},
        {'name': '6600 Utilities', 'type': 'Expenses'},
        {'name': 'Petty Cash:Central Box', 'type': 'Asset'},
        {'name': 'Petty Cash:Inman Box', 'type': 'Asset'},
    ]
    return jsonify(accounts)


@api_bp.route('/settings/mappings', methods=['GET'])
def get_mappings():
    """Get saved paid out description to account mappings from local file."""
    from local_storage import load_mappings
    mappings = load_mappings()
    return jsonify(mappings)


@api_bp.route('/settings/mappings', methods=['POST'])
def save_mapping():
    """Save a new paid out mapping to local file."""
    data = request.get_json()

    if not data or 'pattern' not in data or 'account' not in data:
        return jsonify({'error': 'pattern and account are required'}), 400

    from local_storage import add_mapping
    result = add_mapping(data['pattern'], data['account'])
    return jsonify(result)


@api_bp.route('/settings/last-journal', methods=['GET'])
def get_last_journal():
    """Get the last used journal number."""
    from local_storage import load_settings
    settings = load_settings()
    return jsonify({
        'number': settings.get('last_journal_number', 46027),
        'date': settings.get('last_processed_date')
    })


@api_bp.route('/settings/last-journal', methods=['POST'])
def save_last_journal():
    """Save the last used journal number."""
    data = request.get_json()
    if not data or 'number' not in data:
        return jsonify({'error': 'number is required'}), 400

    from local_storage import save_settings
    save_settings({
        'last_journal_number': data['number'],
        'last_processed_date': data.get('date')
    })
    return jsonify({'success': True})


# =============================================================================
# Deposit Tracking Routes
# =============================================================================

@api_bp.route('/deposits/parse', methods=['POST'])
def parse_deposits():
    """
    Parse Square transfer details CSV and convert to QuickBooks deposit format.

    Expects multipart/form-data with a 'file' entry.

    Returns:
        { entries: [...], csv_content: "..." }
    """
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    if not file.filename:
        return jsonify({'error': 'No file selected'}), 400

    try:
        from deposit_service import DepositService
        service = DepositService()

        # Read CSV content
        csv_content = file.read().decode('utf-8')

        # Parse to deposit entries
        entries = service.parse_transfer_details(csv_content)

        # Generate QuickBooks CSV
        qb_csv = service.generate_quickbooks_csv(entries)

        return jsonify({
            'entries': [e.to_dict() for e in entries],
            'csv_content': qb_csv,
            'entry_count': len(entries),
            'deposit_count': len(entries) // 2  # Two lines per deposit
        })

    except Exception as e:
        return jsonify({'error': f'Failed to parse deposits: {str(e)}'}), 500


@api_bp.route('/deposits/download', methods=['POST'])
def download_deposits_csv():
    """
    Generate and download QuickBooks deposit CSV.

    Request body:
        { csv_content: "..." }

    Returns:
        CSV file download
    """
    data = request.get_json()

    if not data or 'csv_content' not in data:
        return jsonify({'error': 'csv_content is required'}), 400

    try:
        filename = f'deposits_{date.today().isoformat()}.csv'

        return Response(
            data['csv_content'],
            mimetype='text/csv',
            headers={
                'Content-Disposition': f'attachment; filename={filename}',
                'Content-Type': 'text/csv; charset=utf-8'
            }
        )

    except Exception as e:
        return jsonify({'error': f'CSV download failed: {str(e)}'}), 500


# =============================================================================
# Utility Routes
# =============================================================================

@api_bp.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({'status': 'healthy', 'service': 'sales-processing-api'})
