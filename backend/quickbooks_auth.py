"""
QuickBooks OAuth 2.0 Authentication Service
"""
import os
from typing import Optional, Dict
from intuitlib.client import AuthClient
from intuitlib.enums import Scopes
from datetime import datetime, timedelta


class QuickBooksAuth:
    """Manages QuickBooks OAuth 2.0 authentication and token refresh."""

    def __init__(self):
        self.client_id = os.getenv('QUICKBOOKS_CLIENT_ID')
        self.client_secret = os.getenv('QUICKBOOKS_CLIENT_SECRET')
        self.environment = os.getenv('QUICKBOOKS_ENVIRONMENT', 'sandbox')
        self.redirect_uri = os.getenv('QUICKBOOKS_REDIRECT_URI')

        if not all([self.client_id, self.client_secret, self.redirect_uri]):
            raise ValueError('QuickBooks credentials not configured in .env file')

        self.auth_client = AuthClient(
            client_id=self.client_id,
            client_secret=self.client_secret,
            environment=self.environment,
            redirect_uri=self.redirect_uri,
        )

    def get_authorization_url(self, state: str = None) -> str:
        """
        Generate OAuth authorization URL for user to grant access.

        Args:
            state: Optional state parameter for CSRF protection

        Returns:
            URL to redirect user to for authorization
        """
        scopes = [
            Scopes.ACCOUNTING,  # Access to accounting data
        ]

        # Set state on the auth client if provided
        if state:
            self.auth_client.state_token = state

        return self.auth_client.get_authorization_url(scopes)

    def exchange_code_for_tokens(self, code: str, realm_id: str) -> Dict:
        """
        Exchange authorization code for access and refresh tokens.

        Args:
            code: Authorization code from callback
            realm_id: Company ID (realm ID) from callback

        Returns:
            Dictionary with token information
        """
        self.auth_client.get_bearer_token(code, realm_id=realm_id)

        return {
            'access_token': self.auth_client.access_token,
            'refresh_token': self.auth_client.refresh_token,
            'realm_id': realm_id,
            'expires_at': (datetime.now() + timedelta(seconds=3600)).isoformat(),
            'token_type': 'Bearer',
        }

    def refresh_access_token(self, refresh_token: str) -> Dict:
        """
        Refresh an expired access token.

        Args:
            refresh_token: The refresh token

        Returns:
            Dictionary with new token information
        """
        self.auth_client.refresh(refresh_token=refresh_token)

        return {
            'access_token': self.auth_client.access_token,
            'refresh_token': self.auth_client.refresh_token,
            'expires_at': (datetime.now() + timedelta(seconds=3600)).isoformat(),
            'token_type': 'Bearer',
        }

    def revoke_token(self, token: str) -> bool:
        """
        Revoke an access or refresh token.

        Args:
            token: Token to revoke

        Returns:
            True if successful
        """
        try:
            self.auth_client.revoke(token=token)
            return True
        except Exception as e:
            print(f"Error revoking token: {e}")
            return False

    def validate_token(self, access_token: str, expires_at: str) -> bool:
        """
        Check if an access token is still valid.

        Args:
            access_token: The access token
            expires_at: ISO format expiration datetime

        Returns:
            True if token is still valid
        """
        try:
            expiration = datetime.fromisoformat(expires_at)
            # Consider token expired if less than 5 minutes remaining
            return datetime.now() < (expiration - timedelta(minutes=5))
        except Exception:
            return False
