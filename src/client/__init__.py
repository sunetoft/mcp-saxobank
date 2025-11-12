"""
Saxo Bank API client with comprehensive trading operations support.

This package provides a high-level, async wrapper around the Saxo Bank OpenAPI
with integrated authentication, rate limiting, retry logic, and constitutional
compliance for secure and reliable trading operations.
"""

from .saxo_client import (
    AuthenticationFailedError,
    InstrumentNotFoundError,
    InsufficientFundsError,
    MarketClosedError,
    RateLimiter,
    RateLimitExceededError,
    SaxoAPIClient,
    SaxoAPIError,
)

__all__ = [
    "SaxoAPIClient",
    "RateLimiter",
    "SaxoAPIError",
    "RateLimitExceededError",
    "AuthenticationFailedError",
    "InstrumentNotFoundError",
    "InsufficientFundsError",
    "MarketClosedError",
]
