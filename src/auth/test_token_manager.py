"""
24-hour token management for Saxo Bank test mode.

Handles token expiry tracking, validation, and user warnings
for the 24-hour token authentication used in test mode.
"""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class TokenExpiredError(Exception):
    """Raised when 24-hour token has expired."""
    pass


class TestTokenManager:
    """
    Manages 24-hour access tokens for test mode.
    
    Provides token validation, expiry tracking, and user warnings
    for the simplified authentication used in test mode.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize test token manager.
        
        Args:
            config: Test mode configuration containing token details
        """
        self._config = config
        self._access_token = config.get("access_token")
        self._token_created_at = self._parse_datetime(config.get("token_created_at"))
        self._token_expires_at = self._parse_datetime(config.get("token_expires_at"))
        
        if not self._access_token:
            raise ValueError("Test mode requires 'access_token' in configuration")
        
        logger.info(f"Test token manager initialized, expires at {self._token_expires_at}")
    
    def _parse_datetime(self, dt_str: Optional[str]) -> Optional[datetime]:
        """
        Parse ISO datetime string.
        
        Args:
            dt_str: ISO datetime string or None
            
        Returns:
            Parsed datetime or None
        """
        if not dt_str:
            return None
        
        try:
            # Parse ISO format with Z suffix
            if dt_str.endswith('Z'):
                dt_str = dt_str[:-1] + '+00:00'
            return datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
        except ValueError as e:
            logger.warning(f"Invalid datetime format: {dt_str}, error: {e}")
            return None
    
    def get_access_token(self) -> str:
        """
        Get current access token.
        
        Returns:
            Access token string
            
        Raises:
            TokenExpiredError: If token has expired
        """
        if self.is_expired():
            raise TokenExpiredError(
                "24-hour test token has expired. Please generate a new token from "
                "https://www.developer.saxo/openapi/token and update your configuration."
            )
        
        return self._access_token
    
    def is_expired(self) -> bool:
        """
        Check if token has expired.
        
        Returns:
            True if token is expired
        """
        if not self._token_expires_at:
            # If no expiry time set, assume token is old
            logger.warning("No token expiry time configured, assuming expired")
            return True
        
        return datetime.now(self._token_expires_at.tzinfo) >= self._token_expires_at
    
    def is_expiring_soon(self, warning_hours: int = 2) -> bool:
        """
        Check if token will expire within specified hours.
        
        Args:
            warning_hours: Hours before expiry to start warning
            
        Returns:
            True if token expires within warning period
        """
        if not self._token_expires_at:
            return True
        
        warning_time = datetime.now(self._token_expires_at.tzinfo) + timedelta(hours=warning_hours)
        return warning_time >= self._token_expires_at
    
    def get_time_until_expiry(self) -> Optional[timedelta]:
        """
        Get time remaining until token expires.
        
        Returns:
            Time until expiry or None if expiry time unknown
        """
        if not self._token_expires_at:
            return None
        
        now = datetime.now(self._token_expires_at.tzinfo)
        if now >= self._token_expires_at:
            return timedelta(0)  # Already expired
        
        return self._token_expires_at - now
    
    def get_expiry_warning(self) -> Optional[str]:
        """
        Get expiry warning message if token is expiring soon.
        
        Returns:
            Warning message string or None if no warning needed
        """
        if self.is_expired():
            return (
                "⚠️ TEST TOKEN EXPIRED: Please generate a new 24-hour token from "
                "https://www.developer.saxo/openapi/token"
            )
        
        time_left = self.get_time_until_expiry()
        if not time_left:
            return None
        
        # Show warnings for different time thresholds
        total_hours = time_left.total_seconds() / 3600
        
        if total_hours < 0.5:  # Less than 30 minutes
            minutes = int(time_left.total_seconds() / 60)
            return f"⚠️ TEST TOKEN EXPIRES IN {minutes} MINUTES"
        elif total_hours < 2:  # Less than 2 hours
            hours = int(total_hours)
            minutes = int((time_left.total_seconds() % 3600) / 60)
            return f"⚠️ Test token expires in {hours}h {minutes}m"
        elif total_hours < 6:  # Less than 6 hours
            hours = int(total_hours)
            return f"📋 Test token expires in {hours} hours"
        
        return None  # No warning needed
    
    def get_token_info(self) -> Dict[str, Any]:
        """
        Get comprehensive token information.
        
        Returns:
            Dictionary with token status and timing information
        """
        time_left = self.get_time_until_expiry()
        
        info = {
            "is_expired": self.is_expired(),
            "is_expiring_soon": self.is_expiring_soon(),
            "expires_at": self._token_expires_at.isoformat() if self._token_expires_at else None,
            "created_at": self._token_created_at.isoformat() if self._token_created_at else None,
            "time_until_expiry_seconds": int(time_left.total_seconds()) if time_left else 0,
        }
        
        # Add human-readable time
        if time_left and time_left.total_seconds() > 0:
            total_hours = int(time_left.total_seconds() / 3600)
            remaining_minutes = int((time_left.total_seconds() % 3600) / 60)
            
            if total_hours > 0:
                info["time_until_expiry_human"] = f"{total_hours}h {remaining_minutes}m"
            else:
                info["time_until_expiry_human"] = f"{remaining_minutes}m"
        else:
            info["time_until_expiry_human"] = "Expired"
        
        return info
    
    def validate_token(self) -> None:
        """
        Validate token and configuration.
        
        Raises:
            ValueError: If token configuration is invalid
            TokenExpiredError: If token has expired
        """
        if not self._access_token:
            raise ValueError("No access token configured")
        
        if len(self._access_token) < 10:
            raise ValueError("Access token appears to be invalid (too short)")
        
        if self._access_token == "YOUR_24_HOUR_TOKEN_HERE":
            raise ValueError("Access token is still placeholder value")
        
        if self.is_expired():
            raise TokenExpiredError("Token has expired and needs renewal")
        
        logger.debug("Test token validation passed")
    
    def create_auth_headers(self) -> Dict[str, str]:
        """
        Create authentication headers for API requests.
        
        Returns:
            Dictionary with Authorization header
            
        Raises:
            TokenExpiredError: If token has expired
        """
        token = self.get_access_token()  # This will raise if expired
        
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
    
    def refresh_token(self) -> None:
        """
        Refresh token (not supported in test mode).
        
        Raises:
            NotImplementedError: Always, as test tokens cannot be refreshed
        """
        raise NotImplementedError(
            "Test mode tokens cannot be refreshed. Generate a new 24-hour token from "
            "https://www.developer.saxo/openapi/token and update your configuration."
        )
    
    def get_renewal_instructions(self) -> str:
        """
        Get instructions for renewing expired token.
        
        Returns:
            Detailed renewal instructions
        """
        return """
To renew your 24-hour test token:

1. Visit https://www.developer.saxo/openapi/token
2. Log in with your Saxo Bank account credentials
3. Click "Generate 24-hour Token"
4. Copy the generated token
5. Update your configuration file with the new token:
   - Update "access_token" field
   - Update "token_created_at" to current time
   - Update "token_expires_at" to 24 hours from now
6. Restart the MCP server

Example configuration update:
{
  "test_mode": {
    "access_token": "YOUR_NEW_TOKEN_HERE",
    "token_created_at": "2025-10-31T12:00:00Z",
    "token_expires_at": "2025-11-01T12:00:00Z"
  }
}
        """.strip()
    
    def __str__(self) -> str:
        """String representation of token manager."""
        status = "expired" if self.is_expired() else "valid"
        return f"TestTokenManager(status={status})"
    
    def __repr__(self) -> str:
        """Detailed string representation."""
        time_left = self.get_time_until_expiry()
        time_str = f"{int(time_left.total_seconds())}s" if time_left else "unknown"
        return f"TestTokenManager(expires_in={time_str}, expired={self.is_expired()})"