"""
Local file storage for settings and mappings.
No database required - just JSON files.
"""
import os
import json
from pathlib import Path

# Store data in a local data directory
DATA_DIR = Path(__file__).parent / 'data'
MAPPINGS_FILE = DATA_DIR / 'mappings.json'
SETTINGS_FILE = DATA_DIR / 'settings.json'


def ensure_data_dir():
    """Ensure the data directory exists."""
    DATA_DIR.mkdir(exist_ok=True)


def load_mappings():
    """Load paid out mappings from local file."""
    ensure_data_dir()

    if not MAPPINGS_FILE.exists():
        # Return default mappings
        return get_default_mappings()

    try:
        with open(MAPPINGS_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return get_default_mappings()


def get_default_mappings():
    """Get default paid out category mappings."""
    return [
        {'pattern': 'milk', 'account': 'Food'},
        {'pattern': 'ice', 'account': 'Food'},
        {'pattern': 'cream', 'account': 'Food'},
        {'pattern': 'tahini', 'account': 'Food'},
        {'pattern': 'koji', 'account': 'Food'},
        {'pattern': 'hg', 'account': 'Food'},
        {'pattern': 'supplies', 'account': '6410 Supplies'},
        {'pattern': 'cleaning', 'account': '6420 Cleaning Supplies'},
        {'pattern': 'paper', 'account': '6430 Paper Goods'},
    ]


def save_mappings(mappings):
    """Save paid out mappings to local file."""
    ensure_data_dir()

    with open(MAPPINGS_FILE, 'w') as f:
        json.dump(mappings, f, indent=2)


def add_mapping(pattern, account):
    """Add a new mapping (or update existing)."""
    mappings = load_mappings()

    # Check if pattern already exists
    existing = next((m for m in mappings if m['pattern'].lower() == pattern.lower()), None)

    if existing:
        existing['account'] = account
    else:
        mappings.append({'pattern': pattern.lower(), 'account': account})

    save_mappings(mappings)

    return {'success': True, 'pattern': pattern, 'account': account}


def load_settings():
    """Load application settings from local file."""
    ensure_data_dir()

    if not SETTINGS_FILE.exists():
        return get_default_settings()

    try:
        with open(SETTINGS_FILE, 'r') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return get_default_settings()


def get_default_settings():
    """Get default settings."""
    return {
        'last_journal_number': 46027,
        'last_processed_date': None,
    }


def save_settings(settings):
    """Save application settings to local file."""
    ensure_data_dir()

    # Merge with existing settings
    current = load_settings()
    current.update(settings)

    with open(SETTINGS_FILE, 'w') as f:
        json.dump(current, f, indent=2)


class LocalStorage:
    """Class-based wrapper for local storage functions."""

    def load_settings(self):
        """Load application settings."""
        return load_settings()

    def save_settings(self, settings):
        """Save application settings."""
        return save_settings(settings)

    def load_mappings(self):
        """Load paid out mappings."""
        return load_mappings()

    def save_mappings(self, mappings):
        """Save paid out mappings."""
        return save_mappings(mappings)
