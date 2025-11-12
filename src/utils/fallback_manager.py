"""
Fallback utilities for development mode data handling.

This module provides utilities to intelligently handle fallbacks from
time-delayed API data to mock data in development scenarios.
"""

import logging
import os
from typing import Dict, Any, Optional
from pathlib import Path


class FallbackManager:
    """Manages intelligent fallback from API data to mock data in development."""
    
    def __init__(self):
        self._logger = logging.getLogger(f"{__name__}.FallbackManager")
        self._is_dev_mode = self._detect_dev_mode()
        
    def _detect_dev_mode(self) -> bool:
        """Detect if we're running in development mode."""
        # Check for common development indicators
        dev_indicators = [
            os.getenv("DEVELOPMENT", "").lower() in ("true", "1", "yes"),
            os.getenv("NODE_ENV", "").lower() == "development",
            os.getenv("ENVIRONMENT", "").lower() in ("dev", "development"),
            Path(".git").exists(),  # Git repository indicates development
            Path("venv").exists() or Path(".venv").exists(),  # Virtual environment
        ]
        
        return any(dev_indicators)
    
    def should_use_mock_fallback(self, error: Exception, api_client_available: bool = True) -> tuple[bool, str]:
        """
        Determine if we should fall back to mock data and provide appropriate messaging.
        
        Args:
            error: The exception that occurred during API call
            api_client_available: Whether an API client is configured
            
        Returns:
            Tuple of (should_use_mock, reason_message)
        """
        if not api_client_available:
            return True, "No API client configured, using mock data for development"
            
        error_msg = str(error).lower()
        
        # Time-delayed data issues
        if any(term in error_msg for term in ['delayed', 'unavailable', 'market closed']):
            if self._is_dev_mode:
                return True, f"Time-delayed data not accessible in development mode, using mock data: {error}"
            else:
                return True, f"Market data temporarily unavailable, using cached mock data: {error}"
                
        # Rate limiting or timeout issues
        if any(term in error_msg for term in ['rate limit', 'timeout', '429', 'too many requests']):
            if self._is_dev_mode:
                return True, f"API rate limited in development, using mock data: {error}"
            else:
                return True, f"API temporarily throttled, using fallback data: {error}"
                
        # Authentication or permission issues
        if any(term in error_msg for term in ['unauthorized', '401', '403', 'forbidden', 'token']):
            if self._is_dev_mode:
                return True, f"Authentication issue in development, using mock data: {error}"
            else:
                return False, f"Authentication required: {error}"
                
        # Network or connectivity issues
        if any(term in error_msg for term in ['connection', 'network', 'dns', 'resolve']):
            if self._is_dev_mode:
                return True, f"Network issue in development mode, using mock data: {error}"
            else:
                return True, f"Network connectivity issue, using cached data: {error}"
                
        # Generic API errors
        if self._is_dev_mode:
            return True, f"API call failed in development mode, falling back to mock data: {error}"
        else:
            return True, f"API temporarily unavailable, using fallback data: {error}"
    
    def log_fallback_usage(self, tool_name: str, reason: str, success: bool = True):
        """Log fallback usage with appropriate level based on context."""
        if success:
            if self._is_dev_mode:
                self._logger.info(f"{tool_name}: {reason}")
            else:
                self._logger.warning(f"{tool_name}: {reason}")
        else:
            self._logger.error(f"{tool_name}: Failed to use fallback - {reason}")
    
    def get_mock_data_disclaimer(self) -> str:
        """Get appropriate disclaimer text for mock data usage."""
        if self._is_dev_mode:
            return "📋 Using mock data for development - replace with real API token for live data"
        else:
            return "⚠️ Using fallback data - some information may not be current"
            
    def is_development_mode(self) -> bool:
        """Check if currently running in development mode."""
        return self._is_dev_mode


# Global instance for easy access
fallback_manager = FallbackManager()