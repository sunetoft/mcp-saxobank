"""
Configuration file loading and validation for Saxo Bank MCP Server.

Handles JSON configuration files with environment variable overrides
and validation of configuration structure.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)


class ConfigurationError(Exception):
    """Raised when configuration is invalid or missing."""
    pass


class ConfigLoader:
    """
    Loads and validates JSON configuration files.
    
    Supports environment variable overrides and configuration validation
    for both test and live modes.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize configuration loader.
        
        Args:
            config_path: Path to configuration file. If None, will search default locations.
        """
        self._config_path = self._resolve_config_path(config_path)
        self._config: Dict[str, Any] = {}
        self._loaded = False
    
    def _resolve_config_path(self, config_path: Optional[str]) -> Path:
        """
        Resolve configuration file path from multiple sources.
        
        Args:
            config_path: Explicit config path or None
            
        Returns:
            Resolved Path object
            
        Raises:
            ConfigurationError: If no valid config path found
        """
        # 1. Explicit path parameter
        if config_path:
            path = Path(config_path).expanduser().resolve()
            if path.exists():
                return path
            else:
                raise ConfigurationError(f"Configuration file not found: {path}")
        
        # 2. Environment variable
        env_path = os.getenv("SAXO_CONFIG_PATH")
        if env_path:
            path = Path(env_path).expanduser().resolve()
            if path.exists():
                return path
            else:
                raise ConfigurationError(f"Configuration file from SAXO_CONFIG_PATH not found: {path}")
        
        # 3. Default locations
        default_paths = [
            Path.home() / ".saxo" / "config.json",
            Path.cwd() / "config.json",
            Path.cwd() / "config" / "config.json",
        ]
        
        for path in default_paths:
            if path.exists():
                return path
        
        raise ConfigurationError(
            f"No configuration file found. Checked: {[str(p) for p in default_paths]}. "
            f"Set SAXO_CONFIG_PATH environment variable or provide config_path parameter."
        )
    
    def load(self) -> Dict[str, Any]:
        """
        Load configuration from file with environment variable overrides.
        
        Returns:
            Configuration dictionary
            
        Raises:
            ConfigurationError: If configuration cannot be loaded or is invalid
        """
        if self._loaded:
            return self._config
        
        try:
            with open(self._config_path, 'r') as f:
                self._config = json.load(f)
        except json.JSONDecodeError as e:
            raise ConfigurationError(f"Invalid JSON in configuration file {self._config_path}: {e}")
        except IOError as e:
            raise ConfigurationError(f"Cannot read configuration file {self._config_path}: {e}")
        
        # Apply environment variable overrides
        self._apply_env_overrides()
        
        # Validate configuration structure
        self._validate_config()
        
        self._loaded = True
        logger.info(f"Configuration loaded from {self._config_path}")
        
        return self._config
    
    def _apply_env_overrides(self) -> None:
        """Apply environment variable overrides to configuration."""
        env_overrides = {
            "SAXO_MODE": ("mode",),
            "SAXO_TEST_TOKEN": ("test_mode", "access_token"),
            "SAXO_CLIENT_ID": ("live_mode", "client_id"),
            "SAXO_CLIENT_SECRET": ("live_mode", "client_secret"),
            "SAXO_LOG_LEVEL": ("logging", "level"),
            "SAXO_LOG_FILE": ("logging", "file"),
            "SAXO_API_TIMEOUT": ("api", "timeout_seconds"),
            "SAXO_RETRY_ATTEMPTS": ("api", "retry_attempts"),
            "SAXO_RATE_LIMIT": ("api", "rate_limit_per_minute"),
            "SAXO_QUOTE_TTL": ("cache", "quote_ttl_seconds"),
            "SAXO_INSTRUMENT_TTL": ("cache", "instrument_ttl_seconds"),
            "SAXO_MAX_CACHE_SIZE": ("cache", "max_cache_size"),
        }
        
        for env_var, config_path in env_overrides.items():
            value = os.getenv(env_var)
            if value is not None:
                # Navigate to nested config location
                current = self._config
                for key in config_path[:-1]:
                    if key not in current:
                        current[key] = {}
                    current = current[key]
                
                # Convert value to appropriate type
                final_key = config_path[-1]
                if final_key.endswith("_seconds") or final_key.endswith("_attempts") or final_key.endswith("_minute") or final_key.endswith("_size"):
                    try:
                        current[final_key] = int(value)
                    except ValueError:
                        logger.warning(f"Invalid integer value for {env_var}: {value}")
                else:
                    current[final_key] = value
                
                logger.debug(f"Applied environment override: {env_var} -> {'.'.join(config_path)}")
    
    def _validate_config(self) -> None:
        """
        Validate configuration structure and required fields.
        
        Raises:
            ConfigurationError: If configuration is invalid
        """
        # Required top-level fields
        required_fields = ["version", "mode"]
        for field in required_fields:
            if field not in self._config:
                raise ConfigurationError(f"Missing required configuration field: {field}")
        
        # Version validation
        version = self._config.get("version")
        if version != "1.0":
            raise ConfigurationError(f"Unsupported configuration version: {version}")
        
        # Mode-specific validation
        mode = self._config.get("mode", "").lower()
        
        if mode == "test":
            self._validate_test_mode_config()
        elif mode == "live":
            self._validate_live_mode_config()
        else:
            raise ConfigurationError(f"Invalid mode: {mode}. Must be 'test' or 'live'")
        
        # Optional section defaults
        self._set_defaults()
    
    def _validate_test_mode_config(self) -> None:
        """Validate test mode specific configuration."""
        if "test_mode" not in self._config:
            raise ConfigurationError("Test mode requires 'test_mode' configuration section")
        
        test_config = self._config["test_mode"]
        
        # Required fields for test mode
        if not test_config.get("access_token"):
            raise ConfigurationError("Test mode requires 'access_token' in test_mode section")
        
        # Validate token format (basic check)
        token = test_config["access_token"]
        if len(token) < 10 or token == "YOUR_24_HOUR_TOKEN_HERE":
            raise ConfigurationError("Test mode access_token appears to be placeholder or invalid")
    
    def _validate_live_mode_config(self) -> None:
        """Validate live mode specific configuration."""
        if "live_mode" not in self._config:
            raise ConfigurationError("Live mode requires 'live_mode' configuration section")
        
        live_config = self._config["live_mode"]
        
        # Required fields for live mode
        required_live_fields = ["client_id", "client_secret"]
        for field in required_live_fields:
            if not live_config.get(field):
                raise ConfigurationError(f"Live mode requires '{field}' in live_mode section")
        
        # Validate client credentials format
        client_id = live_config["client_id"]
        client_secret = live_config["client_secret"]
        
        if client_id == "YOUR_CLIENT_ID_HERE" or client_secret == "YOUR_CLIENT_SECRET_HERE":
            raise ConfigurationError("Live mode client credentials appear to be placeholders")
        
        if len(client_id) < 5 or len(client_secret) < 10:
            raise ConfigurationError("Live mode client credentials appear to be invalid")
    
    def _set_defaults(self) -> None:
        """Set default values for optional configuration sections."""
        # Default cache settings
        if "cache" not in self._config:
            self._config["cache"] = {}
        
        cache_defaults = {
            "quote_ttl_seconds": 60 if self._config["mode"] == "test" else 5,
            "instrument_ttl_seconds": 3600,
            "max_cache_size": 1000
        }
        
        for key, default_value in cache_defaults.items():
            if key not in self._config["cache"]:
                self._config["cache"][key] = default_value
        
        # Default API settings
        if "api" not in self._config:
            self._config["api"] = {}
        
        api_defaults = {
            "timeout_seconds": 10,
            "retry_attempts": 3,
            "rate_limit_per_minute": 100
        }
        
        for key, default_value in api_defaults.items():
            if key not in self._config["api"]:
                self._config["api"][key] = default_value
        
        # Default logging settings
        if "logging" not in self._config:
            self._config["logging"] = {}
        
        logging_defaults = {
            "level": "INFO",
            "file": "~/.saxo/logs/saxo-mcp.log",
            "max_file_size_mb": 10,
            "backup_count": 5
        }
        
        for key, default_value in logging_defaults.items():
            if key not in self._config["logging"]:
                self._config["logging"][key] = default_value
        
        # Default security settings
        if "security" not in self._config:
            self._config["security"] = {}
        
        security_defaults = {
            "encrypt_tokens": self._config["mode"] == "live",
            "file_permissions": "600"
        }
        
        for key, default_value in security_defaults.items():
            if key not in self._config["security"]:
                self._config["security"][key] = default_value
    
    def get_config(self) -> Dict[str, Any]:
        """
        Get loaded configuration.
        
        Returns:
            Configuration dictionary
            
        Raises:
            ConfigurationError: If configuration not loaded
        """
        if not self._loaded:
            raise ConfigurationError("Configuration not loaded. Call load() first.")
        
        return self._config
    
    def reload(self) -> Dict[str, Any]:
        """
        Reload configuration from file.
        
        Returns:
            Reloaded configuration dictionary
        """
        self._loaded = False
        self._config = {}
        return self.load()
    
    @property
    def config_path(self) -> Path:
        """Get path to configuration file."""
        return self._config_path
    
    def create_example_config(self, mode: str, output_path: Optional[str] = None) -> Path:
        """
        Create example configuration file for specified mode.
        
        Args:
            mode: "test" or "live"
            output_path: Where to create the file, or None for default location
            
        Returns:
            Path to created configuration file
            
        Raises:
            ConfigurationError: If mode is invalid or file cannot be created
        """
        if mode not in ["test", "live"]:
            raise ConfigurationError(f"Invalid mode for example config: {mode}")
        
        if output_path:
            target_path = Path(output_path).expanduser().resolve()
        else:
            # Create in ~/.saxo/ directory
            saxo_dir = Path.home() / ".saxo"
            saxo_dir.mkdir(exist_ok=True, mode=0o700)
            target_path = saxo_dir / "config.json"
        
        # Load template from repository
        project_root = Path(__file__).parent.parent.parent
        template_path = project_root / "config" / f"config.{mode}.example.json"
        
        if not template_path.exists():
            raise ConfigurationError(f"Template configuration not found: {template_path}")
        
        try:
            # Copy template to target location
            with open(template_path, 'r') as src:
                config_content = src.read()
            
            with open(target_path, 'w') as dst:
                dst.write(config_content)
            
            # Set secure permissions
            target_path.chmod(0o600)
            
            logger.info(f"Created example {mode} mode configuration at {target_path}")
            return target_path
            
        except IOError as e:
            raise ConfigurationError(f"Cannot create example configuration: {e}")
    
    def __str__(self) -> str:
        """String representation of config loader."""
        return f"ConfigLoader(path={self._config_path}, loaded={self._loaded})"