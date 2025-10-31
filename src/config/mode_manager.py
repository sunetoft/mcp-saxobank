"""
Operating mode management for Saxo Bank MCP Server.

Handles detection and validation of test vs live mode operations
with environment-specific configuration and behavior.
"""

from enum import Enum
from typing import Dict, Any, Optional
import os
import logging

logger = logging.getLogger(__name__)


class OperatingMode(Enum):
    """Operating modes for the Saxo MCP server."""
    TEST = "test"
    LIVE = "live"


class Environment(Enum):
    """Saxo Bank API environments."""
    SIMULATION = "sim"
    LIVE = "live"


class ModeManager:
    """
    Manages operating mode detection and validation.
    
    Provides mode-aware behavior configuration and validation
    for test vs live operations.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize mode manager with configuration.
        
        Args:
            config: Configuration dictionary containing mode settings
        """
        self._config = config
        self._mode = self._detect_mode()
        self._environment = self._detect_environment()
        
        logger.info(f"Operating in {self._mode.value} mode, {self._environment.value} environment")
        
    def _detect_mode(self) -> OperatingMode:
        """
        Detect operating mode from configuration and environment.
        
        Returns:
            OperatingMode enum value
            
        Raises:
            ValueError: If mode is invalid or not specified
        """
        # Check environment variable first
        env_mode = os.getenv("SAXO_MODE")
        if env_mode:
            try:
                return OperatingMode(env_mode.lower())
            except ValueError:
                logger.warning(f"Invalid SAXO_MODE environment variable: {env_mode}")
        
        # Check configuration
        config_mode = self._config.get("mode")
        if config_mode:
            try:
                return OperatingMode(config_mode.lower())
            except ValueError:
                raise ValueError(f"Invalid mode in configuration: {config_mode}")
        
        raise ValueError("Operating mode not specified. Set 'mode' in config or SAXO_MODE environment variable")
    
    def _detect_environment(self) -> Environment:
        """
        Detect Saxo environment from configuration.
        
        Returns:
            Environment enum value
            
        Raises:
            ValueError: If environment is invalid or not specified
        """
        # Check environment variable first
        env_environment = os.getenv("SAXO_ENVIRONMENT")
        if env_environment:
            try:
                return Environment(env_environment.lower())
            except ValueError:
                logger.warning(f"Invalid SAXO_ENVIRONMENT: {env_environment}")
        
        # Check configuration
        config_env = self._config.get("environment")
        if config_env:
            try:
                return Environment(config_env.lower())
            except ValueError:
                raise ValueError(f"Invalid environment in configuration: {config_env}")
        
        # Default to simulation for safety
        logger.warning("Environment not specified, defaulting to simulation")
        return Environment.SIMULATION
    
    @property
    def mode(self) -> OperatingMode:
        """Get current operating mode."""
        return self._mode
    
    @property
    def environment(self) -> Environment:
        """Get current Saxo environment."""
        return self._environment
    
    def is_test_mode(self) -> bool:
        """Check if currently in test mode."""
        return self._mode == OperatingMode.TEST
    
    def is_live_mode(self) -> bool:
        """Check if currently in live mode."""
        return self._mode == OperatingMode.LIVE
    
    def is_simulation_environment(self) -> bool:
        """Check if using simulation environment."""
        return self._environment == Environment.SIMULATION
    
    def is_live_environment(self) -> bool:
        """Check if using live environment."""
        return self._environment == Environment.LIVE
    
    def get_mode_label(self) -> str:
        """
        Get display label for current mode.
        
        Returns:
            Formatted mode label for user display
        """
        if self.is_test_mode():
            return "🧪 TEST MODE"
        else:
            return "💼 LIVE MODE"
    
    def get_environment_label(self) -> str:
        """
        Get display label for current environment.
        
        Returns:
            Formatted environment label
        """
        if self.is_simulation_environment():
            return "📊 SIMULATION"
        else:
            return "🔴 LIVE TRADING"
    
    def validate_mode_configuration(self) -> None:
        """
        Validate that mode configuration is consistent and safe.
        
        Raises:
            ValueError: If configuration is invalid or unsafe
        """
        # Test mode validation
        if self.is_test_mode():
            if "test_mode" not in self._config:
                raise ValueError("Test mode configuration missing 'test_mode' section")
            
            test_config = self._config["test_mode"]
            if not test_config.get("access_token"):
                raise ValueError("Test mode requires 'access_token' in configuration")
        
        # Live mode validation
        if self.is_live_mode():
            if "live_mode" not in self._config:
                raise ValueError("Live mode configuration missing 'live_mode' section")
            
            live_config = self._config["live_mode"]
            if not live_config.get("client_id"):
                raise ValueError("Live mode requires 'client_id' in configuration")
            if not live_config.get("client_secret"):
                raise ValueError("Live mode requires 'client_secret' in configuration")
        
        # Safety checks
        if self.is_live_mode() and self.is_live_environment():
            logger.warning("⚠️  LIVE MODE + LIVE ENVIRONMENT: Real money operations enabled!")
        
        logger.info("Mode configuration validation passed")
    
    def get_api_base_url(self) -> str:
        """
        Get appropriate Saxo API base URL for current mode/environment.
        
        Returns:
            API base URL string
        """
        if self.is_simulation_environment():
            return "https://gateway.saxobank.com/sim/openapi"
        else:
            return "https://gateway.saxobank.com/openapi"
    
    def get_auth_url(self) -> str:
        """
        Get appropriate Saxo authorization URL for current environment.
        
        Returns:
            Authorization URL string
        """
        if self.is_simulation_environment():
            return "https://sim.logonvalidation.net/authorize"
        else:
            return "https://live.logonvalidation.net/authorize"
    
    def get_token_url(self) -> str:
        """
        Get appropriate Saxo token URL for current environment.
        
        Returns:
            Token URL string
        """
        if self.is_simulation_environment():
            return "https://sim.logonvalidation.net/token"
        else:
            return "https://live.logonvalidation.net/token"
    
    def should_encrypt_tokens(self) -> bool:
        """
        Determine if tokens should be encrypted based on mode.
        
        Returns:
            True if tokens should be encrypted
        """
        # Always encrypt in live mode, optional in test mode
        if self.is_live_mode():
            return True
        
        # Test mode: check configuration preference
        return self._config.get("security", {}).get("encrypt_tokens", False)
    
    def get_cache_ttl_seconds(self, cache_type: str) -> int:
        """
        Get cache TTL for given cache type based on mode.
        
        Args:
            cache_type: Type of cache (quote, instrument, etc.)
            
        Returns:
            TTL in seconds
        """
        cache_config = self._config.get("cache", {})
        
        # Mode-specific defaults
        if self.is_test_mode():
            defaults = {
                "quote": 60,      # Longer TTL for delayed data
                "instrument": 3600,
                "position": 30,
                "balance": 30
            }
        else:
            defaults = {
                "quote": 5,       # Shorter TTL for real-time data
                "instrument": 3600, 
                "position": 10,
                "balance": 10
            }
        
        cache_key = f"{cache_type}_ttl_seconds"
        return cache_config.get(cache_key, defaults.get(cache_type, 300))
    
    def __str__(self) -> str:
        """String representation of mode manager."""
        return f"ModeManager(mode={self._mode.value}, environment={self._environment.value})"
    
    def __repr__(self) -> str:
        """Detailed string representation."""
        return (f"ModeManager(mode={self._mode.value}, environment={self._environment.value}, "
                f"encrypt_tokens={self.should_encrypt_tokens()})")