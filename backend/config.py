"""
Configuration classes for the Sales Processing app.
"""
import os


class Config:
    """Base configuration."""
    SECRET_KEY = os.getenv('FLASK_SECRET_KEY', 'dev-secret-key')

    # Square API
    SQUARE_ACCESS_TOKEN = os.getenv('SQUARE_ACCESS_TOKEN')
    SQUARE_ENVIRONMENT = os.getenv('SQUARE_ENVIRONMENT', 'production')
    SQUARE_LOCATION_CENTRAL = os.getenv('SQUARE_LOCATION_CENTRAL')
    SQUARE_LOCATION_INMAN = os.getenv('SQUARE_LOCATION_INMAN')

    # Google Sheets
    GOOGLE_SHEETS_CREDENTIALS_BASE64 = os.getenv('GOOGLE_SHEETS_CREDENTIALS_BASE64')
    GOOGLE_SHEET_CENTRAL = os.getenv(
        'GOOGLE_SHEET_CENTRAL',
        '1Dzg-OyRYqZYU8T76Jkq1TKHnbqEB6bOTCZwnN5Vh5EM'
    )
    GOOGLE_SHEET_INMAN = os.getenv(
        'GOOGLE_SHEET_INMAN',
        '1iyGGiJNdAbt9DF7J9T92hDvtUSVz8VbS07dRBBmkqxw'
    )

    # Supabase (optional auth)
    SUPABASE_URL = os.getenv('SUPABASE_URL')
    SUPABASE_SERVICE_KEY = os.getenv('SUPABASE_SERVICE_KEY')

    # CORS
    CORS_ORIGINS = os.getenv('CORS_ORIGINS', 'http://localhost:5173')


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False


# Configuration map
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}


def get_config():
    """Get the appropriate configuration based on environment."""
    env = os.getenv('FLASK_ENV', 'development')
    return config.get(env, config['default'])
