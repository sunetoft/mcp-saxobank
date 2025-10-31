"""
Authentication factory for Saxo Bank MCP Server.

Creates appropriate authentication manager based on operating mode
(test vs live) with proper configuration and dependencies.
"""

from typing import Dict, Any, Union
import logging

from .test_token_manager import TestTokenManager
from .oauth_manager import OAuthManager
from .token_store import TokenStore

logger = logging.getLogger(__name__)


class AuthFactory:
    """
    Factory for creating authentication managers.
    
    Returns appropriate authentication manager based on mode
    configuration with all required dependencies.
    """
    
    @staticmethod
    def create_auth_manager(
        mode: str, 
        config: Dict[str, Any],
        token_store: TokenStore = None
    ) -> Union[TestTokenManager, OAuthManager]:
        """
        Create authentication manager for specified mode.
        
        Args:
            mode: Operating mode ("test" or "live")
            config: Full configuration dictionary
            token_store: Optional token store instance (required for live mode)
            
        Returns:
            Appropriate authentication manager instance
            
        Raises:
            ValueError: If mode is invalid or configuration is incomplete
        """
        mode = mode.lower()
        
        if mode == "test":
            return AuthFactory._create_test_auth_manager(config)
        elif mode == "live":
            return AuthFactory._create_live_auth_manager(config, token_store)
        else:
            raise ValueError(f"Invalid authentication mode: {mode}. Must be 'test' or 'live'")
    
    @staticmethod
    def _create_test_auth_manager(config: Dict[str, Any]) -> TestTokenManager:
        """
        Create test mode authentication manager.
        
        Args:
            config: Configuration dictionary
            
        Returns:
            TestTokenManager instance
            
        Raises:
            ValueError: If test mode configuration is invalid
        """
        if "test_mode" not in config:
            raise ValueError("Test mode configuration missing 'test_mode' section")
        
        test_config = config["test_mode"]
        
        # Validate required fields
        required_fields = ["access_token"]
        for field in required_fields:
            if not test_config.get(field):
                raise ValueError(f"Test mode requires '{field}' in test_mode configuration")
        
        logger.info("Creating test mode authentication manager")
        return TestTokenManager(test_config)
    
    @staticmethod
    def _create_live_auth_manager(
        config: Dict[str, Any], 
        token_store: TokenStore = None
    ) -> OAuthManager:
        """
        Create live mode authentication manager.
        
        Args:
            config: Configuration dictionary
            token_store: Token storage instance
            
        Returns:
            OAuthManager instance
            
        Raises:
            ValueError: If live mode configuration is invalid
        """
        if "live_mode" not in config:
            raise ValueError("Live mode configuration missing 'live_mode' section")
        
        live_config = config["live_mode"]
        
        # Validate required fields
        required_fields = ["client_id", "client_secret"]
        for field in required_fields:
            if not live_config.get(field):
                raise ValueError(f"Live mode requires '{field}' in live_mode configuration")
        
        # Create token store if not provided
        if token_store is None:
            token_store = TokenStore(live_config)
        
        # Add environment from global config
        live_config_with_env = live_config.copy()
        live_config_with_env["environment"] = config.get("environment", "sim")
        
        logger.info("Creating live mode authentication manager")
        return OAuthManager(live_config_with_env, token_store)
    
    @staticmethod
    def validate_auth_config(mode: str, config: Dict[str, Any]) -> None:
        """
        Validate authentication configuration for specified mode.
        
        Args:
            mode: Operating mode to validate
            config: Configuration dictionary
            
        Raises:
            ValueError: If configuration is invalid
        """
        mode = mode.lower()
        
        if mode == "test":
            AuthFactory._validate_test_config(config)
        elif mode == "live":
            AuthFactory._validate_live_config(config)
        else:
            raise ValueError(f"Invalid mode for validation: {mode}")
    
    @staticmethod
    def _validate_test_config(config: Dict[str, Any]) -> None:
        """
        Validate test mode configuration.
        
        Args:
            config: Configuration dictionary
            
        Raises:
            ValueError: If test configuration is invalid
        """
        if "test_mode" not in config:
            raise ValueError("Test mode requires 'test_mode' configuration section")
        
        test_config = config["test_mode"]
        
        # Check required fields
        if not test_config.get("access_token"):
            raise ValueError("Test mode requires 'access_token'")
        
        # Check for placeholder values
        token = test_config["access_token"]
        if token == "YOUR_24_HOUR_TOKEN_HERE":
            raise ValueError("Test mode access_token is still placeholder value")
        
        if len(token) < 10:
            raise ValueError("Test mode access_token appears to be invalid (too short)")
        
        logger.debug("Test mode configuration validation passed")
    
    @staticmethod
    def _validate_live_config(config: Dict[str, Any]) -> None:
        """
        Validate live mode configuration.
        
        Args:
            config: Configuration dictionary
            
        Raises:
            ValueError: If live configuration is invalid
        """
        if "live_mode" not in config:
            raise ValueError("Live mode requires 'live_mode' configuration section")
        
        live_config = config["live_mode"]
        
        # Check required fields
        required_fields = ["client_id", "client_secret"]
        for field in required_fields:
            if not live_config.get(field):
                raise ValueError(f"Live mode requires '{field}'")
        
        # Check for placeholder values
        client_id = live_config["client_id"]
        client_secret = live_config["client_secret"]
        
        if client_id == "YOUR_CLIENT_ID_HERE":
            raise ValueError("Live mode client_id is still placeholder value")
        
        if client_secret == "YOUR_CLIENT_SECRET_HERE":
            raise ValueError("Live mode client_secret is still placeholder value")
        
        if len(client_id) < 5:
            raise ValueError("Live mode client_id appears to be invalid")
        
        if len(client_secret) < 10:
            raise ValueError("Live mode client_secret appears to be invalid")
        
        logger.debug("Live mode configuration validation passed")
    
    @staticmethod
    def get_supported_modes() -> list[str]:
        """
        Get list of supported authentication modes.
        
        Returns:
            List of supported mode strings
        """
        return ["test", "live"]
    
    @staticmethod
    def get_mode_requirements(mode: str) -> Dict[str, Any]:
        """
        Get configuration requirements for specified mode.
        
        Args:
            mode: Mode to get requirements for
            
        Returns:
            Dictionary describing configuration requirements
            
        Raises:
            ValueError: If mode is not supported
        """
        mode = mode.lower()
        
        if mode == "test":
            return {
                "section": "test_mode",
                "required_fields": ["access_token"],
                "optional_fields": ["token_created_at", "token_expires_at"],
                "description": "24-hour token authentication for evaluation",
                "setup_time": "5 minutes",
                "capabilities": ["portfolio_monitoring", "market_data"],
                "limitations": ["delayed_data", "no_trading", "24h_expiry"]
            }
        elif mode == "live":
            return {
                "section": "live_mode", 
                "required_fields": ["client_id", "client_secret"],
                "optional_fields": ["redirect_uri", "auto_refresh", "refresh_buffer_minutes"],
                "description": "OAuth 2.0 authentication for production trading",
                "setup_time": "30 minutes (one-time)",
                "capabilities": ["portfolio_monitoring", "market_data", "trading", "real_time_data"],
                "limitations": ["oauth_setup_required"]
            }
        else:
            raise ValueError(f"Unsupported mode: {mode}")
    
    @staticmethod
    def create_example_config(mode: str) -> Dict[str, Any]:
        """
        Create example configuration for specified mode.
        
        Args:
            mode: Mode to create example for
            
        Returns:
            Example configuration dictionary
            
        Raises:
            ValueError: If mode is not supported
        """
        mode = mode.lower()
        
        if mode == "test":
            return {
                "access_token": "YOUR_24_HOUR_TOKEN_HERE",
                "token_created_at": "2025-10-31T08:00:00Z",
                "token_expires_at": "2025-11-01T08:00:00Z"
            }
        elif mode == "live":
            return {
                "client_id": "YOUR_CLIENT_ID_HERE",
                "client_secret": "YOUR_CLIENT_SECRET_HERE",
                "redirect_uri": "http://localhost:8080/callback",
                "auto_refresh": True,
                "refresh_buffer_minutes": 1
            }
        else:
            raise ValueError(f"Unsupported mode: {mode}")
    
    @staticmethod
    def get_setup_instructions(mode: str) -> str:
        """
        Get setup instructions for specified mode.
        
        Args:
            mode: Mode to get instructions for
            
        Returns:
            Detailed setup instructions
            
        Raises:
            ValueError: If mode is not supported
        """
        mode = mode.lower()
        
        if mode == "test":
            return """
Test Mode Setup (5 minutes):

1. Visit https://www.developer.saxo/openapi/token
2. Log in with your Saxo Bank account
3. Click "Generate 24-hour Token"
4. Copy the generated token
5. Update your configuration:
   - Set "mode": "test"
   - Set "access_token" to your token
   - Set token timestamps
6. Restart MCP server

Test mode provides:
- Delayed market data (15-20 minutes)
- Portfolio monitoring
- No actual trading
- 24-hour token expiry
            """.strip()
        
        elif mode == "live":
            return """
Live Mode Setup (30 minutes, one-time):

1. Visit https://www.developer.saxo/accounts/sim/developer
2. Create new application:
   - Name: "Personal MCP Server"  
   - Type: "Desktop Application"
   - Redirect URI: "http://localhost:8080/callback"
3. Save Client ID and Client Secret
4. Update your configuration:
   - Set "mode": "live"
   - Set "client_id" and "client_secret"
5. Run OAuth setup: python -m saxo_mcp_server.setup_oauth
6. Complete browser authorization flow
7. Restart MCP server

Live mode provides:
- Real-time market data
- Full trading capabilities
- Automatic token refresh
- Secure token storage
            """.strip()
        
        else:
            raise ValueError(f"Unsupported mode: {mode}")
    
    def __str__(self) -> str:
        """String representation of auth factory."""
        return "AuthFactory(modes=['test', 'live'])"