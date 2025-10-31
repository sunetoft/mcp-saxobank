"""
OAuth 2.0 token management for Saxo Bank live mode.

Handles OAuth flow, automatic token refresh, and secure token storage
for production trading operations in live mode.
"""

import asyncio
import aiohttp
import base64
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple
from urllib.parse import urlencode, parse_qs, urlparse
import logging

logger = logging.getLogger(__name__)


class OAuthError(Exception):
    """Raised when OAuth flow encounters an error."""
    pass


class TokenRefreshError(Exception):
    """Raised when token refresh fails."""
    pass


class OAuthManager:
    """
    Manages OAuth 2.0 authentication flow for live mode.
    
    Handles authorization URL generation, token exchange, automatic refresh,
    and secure token storage for production trading operations.
    """
    
    def __init__(self, config: Dict[str, Any], token_store):
        """
        Initialize OAuth manager.
        
        Args:
            config: Live mode configuration containing OAuth settings
            token_store: Token storage instance for secure persistence
        """
        self._config = config
        self._token_store = token_store
        
        # OAuth configuration
        self._client_id = config.get("client_id")
        self._client_secret = config.get("client_secret")
        self._redirect_uri = config.get("redirect_uri", "http://localhost:8080/callback")
        
        # Environment-specific URLs
        self._environment = config.get("environment", "sim")
        if self._environment == "sim":
            self._auth_base_url = "https://sim.logonvalidation.net"
            self._api_base_url = "https://gateway.saxobank.com/sim/openapi"
        else:
            self._auth_base_url = "https://live.logonvalidation.net" 
            self._api_base_url = "https://gateway.saxobank.com/openapi"
        
        # Token management
        self._access_token: Optional[str] = None
        self._refresh_token: Optional[str] = None
        self._token_expires_at: Optional[datetime] = None
        self._refresh_buffer_minutes = config.get("refresh_buffer_minutes", 1)
        
        # OAuth flow state
        self._state: Optional[str] = None
        self._code_verifier: Optional[str] = None
        
        if not self._client_id or not self._client_secret:
            raise ValueError("OAuth requires 'client_id' and 'client_secret' in configuration")
        
        logger.info(f"OAuth manager initialized for {self._environment} environment")
    
    def generate_authorization_url(self) -> Tuple[str, str]:
        """
        Generate OAuth authorization URL and state.
        
        Returns:
            Tuple of (authorization_url, state) for OAuth flow
        """
        # Generate PKCE parameters
        self._code_verifier = self._generate_code_verifier()
        code_challenge = self._generate_code_challenge(self._code_verifier)
        
        # Generate state parameter for CSRF protection
        self._state = secrets.token_urlsafe(32)
        
        # Build authorization URL
        auth_params = {
            "response_type": "code",
            "client_id": self._client_id,
            "redirect_uri": self._redirect_uri,
            "scope": "openapi",
            "state": self._state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
        
        auth_url = f"{self._auth_base_url}/authorize?{urlencode(auth_params)}"
        
        logger.info("Authorization URL generated")
        return auth_url, self._state
    
    def _generate_code_verifier(self) -> str:
        """Generate PKCE code verifier."""
        return base64.urlsafe_b64encode(secrets.token_bytes(32)).decode('utf-8').rstrip('=')
    
    def _generate_code_challenge(self, verifier: str) -> str:
        """Generate PKCE code challenge from verifier."""
        digest = hashlib.sha256(verifier.encode('utf-8')).digest()
        return base64.urlsafe_b64encode(digest).decode('utf-8').rstrip('=')
    
    async def exchange_authorization_code(self, authorization_code: str, state: str) -> Dict[str, Any]:
        """
        Exchange authorization code for access token.
        
        Args:
            authorization_code: Code received from authorization callback
            state: State parameter to validate CSRF protection
            
        Returns:
            Token response dictionary
            
        Raises:
            OAuthError: If code exchange fails
        """
        # Validate state parameter
        if state != self._state:
            raise OAuthError("Invalid state parameter - possible CSRF attack")
        
        if not self._code_verifier:
            raise OAuthError("Code verifier not available - call generate_authorization_url first")
        
        # Prepare token request
        token_data = {
            "grant_type": "authorization_code",
            "client_id": self._client_id,
            "client_secret": self._client_secret,
            "code": authorization_code,
            "redirect_uri": self._redirect_uri,
            "code_verifier": self._code_verifier,
        }
        
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
        }
        
        token_url = f"{self._auth_base_url}/token"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(token_url, data=token_data, headers=headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise OAuthError(f"Token exchange failed: {response.status} - {error_text}")
                    
                    token_response = await response.json()
        
        except aiohttp.ClientError as e:
            raise OAuthError(f"Network error during token exchange: {e}")
        
        # Store tokens
        await self._process_token_response(token_response)
        
        logger.info("Authorization code exchanged successfully")
        return token_response
    
    async def _process_token_response(self, token_response: Dict[str, Any]) -> None:
        """
        Process and store token response.
        
        Args:
            token_response: Token response from OAuth server
        """
        self._access_token = token_response.get("access_token")
        self._refresh_token = token_response.get("refresh_token")
        
        if not self._access_token:
            raise OAuthError("No access token in response")
        
        # Calculate expiry time
        expires_in = token_response.get("expires_in", 3600)  # Default 1 hour
        self._token_expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
        
        # Store tokens securely
        await self._token_store.store_tokens(
            access_token=self._access_token,
            refresh_token=self._refresh_token,
            expires_at=self._token_expires_at
        )
    
    async def get_access_token(self) -> str:
        """
        Get current access token, refreshing if necessary.
        
        Returns:
            Valid access token
            
        Raises:
            OAuthError: If no token available and refresh fails
        """
        # Load tokens if not in memory
        if not self._access_token:
            await self._load_stored_tokens()
        
        # Check if token needs refresh
        if self._should_refresh_token():
            await self.refresh_access_token()
        
        if not self._access_token:
            raise OAuthError("No access token available. Please complete OAuth authorization flow.")
        
        return self._access_token
    
    async def _load_stored_tokens(self) -> None:
        """Load tokens from secure storage."""
        stored_tokens = await self._token_store.load_tokens()
        
        if stored_tokens:
            self._access_token = stored_tokens.get("access_token")
            self._refresh_token = stored_tokens.get("refresh_token")
            self._token_expires_at = stored_tokens.get("expires_at")
            
            logger.info("Tokens loaded from secure storage")
    
    def _should_refresh_token(self) -> bool:
        """
        Check if token should be refreshed.
        
        Returns:
            True if token should be refreshed
        """
        if not self._token_expires_at:
            return True
        
        # Refresh if expiring within buffer time
        refresh_threshold = datetime.utcnow() + timedelta(minutes=self._refresh_buffer_minutes)
        return refresh_threshold >= self._token_expires_at
    
    async def refresh_access_token(self) -> None:
        """
        Refresh access token using refresh token.
        
        Raises:
            TokenRefreshError: If refresh fails
        """
        if not self._refresh_token:
            await self._load_stored_tokens()
        
        if not self._refresh_token:
            raise TokenRefreshError("No refresh token available")
        
        refresh_data = {
            "grant_type": "refresh_token",
            "client_id": self._client_id,
            "client_secret": self._client_secret,
            "refresh_token": self._refresh_token,
        }
        
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
        }
        
        token_url = f"{self._auth_base_url}/token"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(token_url, data=refresh_data, headers=headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise TokenRefreshError(f"Token refresh failed: {response.status} - {error_text}")
                    
                    token_response = await response.json()
            
            await self._process_token_response(token_response)
            logger.info("Access token refreshed successfully")
            
        except aiohttp.ClientError as e:
            raise TokenRefreshError(f"Network error during token refresh: {e}")
    
    async def create_auth_headers(self) -> Dict[str, str]:
        """
        Create authentication headers for API requests.
        
        Returns:
            Dictionary with Authorization header
            
        Raises:
            OAuthError: If token cannot be obtained
        """
        token = await self.get_access_token()
        
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
    
    def is_authenticated(self) -> bool:
        """
        Check if user is currently authenticated.
        
        Returns:
            True if valid tokens are available
        """
        return (
            self._access_token is not None and
            self._token_expires_at is not None and
            datetime.utcnow() < self._token_expires_at
        )
    
    async def revoke_tokens(self) -> None:
        """
        Revoke current tokens and clear storage.
        
        This effectively logs out the user.
        """
        if self._access_token:
            # Attempt to revoke token on server
            try:
                revoke_data = {
                    "token": self._access_token,
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                }
                
                headers = {
                    "Content-Type": "application/x-www-form-urlencoded",
                }
                
                revoke_url = f"{self._auth_base_url}/revoke"
                
                async with aiohttp.ClientSession() as session:
                    async with session.post(revoke_url, data=revoke_data, headers=headers) as response:
                        if response.status == 200:
                            logger.info("Tokens revoked on server")
                        else:
                            logger.warning(f"Token revocation failed: {response.status}")
            
            except Exception as e:
                logger.warning(f"Error revoking tokens: {e}")
        
        # Clear local tokens
        self._access_token = None
        self._refresh_token = None
        self._token_expires_at = None
        
        # Clear stored tokens
        await self._token_store.clear_tokens()
        
        logger.info("Local tokens cleared")
    
    def get_token_info(self) -> Dict[str, Any]:
        """
        Get token status information.
        
        Returns:
            Dictionary with token status and timing
        """
        info = {
            "is_authenticated": self.is_authenticated(),
            "has_access_token": self._access_token is not None,
            "has_refresh_token": self._refresh_token is not None,
            "expires_at": self._token_expires_at.isoformat() if self._token_expires_at else None,
        }
        
        if self._token_expires_at:
            time_left = self._token_expires_at - datetime.utcnow()
            info["expires_in_seconds"] = max(0, int(time_left.total_seconds()))
            
            if time_left.total_seconds() > 0:
                minutes = int(time_left.total_seconds() / 60)
                info["expires_in_minutes"] = minutes
        
        return info
    
    def get_reauthorization_url(self) -> str:
        """
        Get URL for re-authorization when tokens are invalid.
        
        Returns:
            Authorization URL for fresh OAuth flow
        """
        auth_url, _ = self.generate_authorization_url()
        return auth_url
    
    def __str__(self) -> str:
        """String representation of OAuth manager."""
        status = "authenticated" if self.is_authenticated() else "not_authenticated"
        return f"OAuthManager(environment={self._environment}, status={status})"
    
    def __repr__(self) -> str:
        """Detailed string representation."""
        return (f"OAuthManager(environment={self._environment}, "
                f"authenticated={self.is_authenticated()}, "
                f"has_refresh={self._refresh_token is not None})")