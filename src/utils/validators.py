"""
Input validation utilities for Saxo Bank MCP Server.

Provides comprehensive validation functions for sanitizing and validating
user inputs before API calls, ensuring security and data integrity.

Constitutional Compliance:
- Security: Input sanitization, SQL injection prevention, XSS prevention
- Reliability: Type checking, range validation, format verification
- Simplicity: Clear validation functions with meaningful error messages
- User Experience: Helpful validation error messages with examples
"""

import re
from decimal import Decimal, InvalidOperation
from typing import Any, Optional, Union


class ValidationError(Exception):
    """Custom exception for validation errors."""
    pass


def validate_account_number(account_number: Union[str, int]) -> str:
    """
    Validate and sanitize account number.
    
    Args:
        account_number: Account number to validate (string or int)
        
    Returns:
        Validated account number as string
        
    Raises:
        ValidationError: If account number is invalid
    """
    if account_number is None:
        raise ValidationError("Account number is required")
    
    # Convert to string and strip whitespace
    account_str = str(account_number).strip()
    
    # Check format (alphanumeric with optional slash, e.g., "21406724" or "77775/21406724")
    if not re.match(r'^[A-Za-z0-9/]+$', account_str):
        raise ValidationError(
            f"Invalid account number format: '{account_str}'. "
            "Account numbers must contain only letters, numbers, and slashes. "
            "Example: '21406724' or '77775/21406724'"
        )
    
    # Length check (reasonable range)
    if len(account_str) < 4 or len(account_str) > 30:
        raise ValidationError(
            f"Account number length invalid: {len(account_str)} characters. "
            "Must be between 4 and 30 characters."
        )
    
    return account_str


def validate_uic(uic: Union[str, int]) -> int:
    """
    Validate Universal Instrument Code (UIC).
    
    Args:
        uic: UIC to validate
        
    Returns:
        Validated UIC as integer
        
    Raises:
        ValidationError: If UIC is invalid
    """
    if uic is None:
        raise ValidationError("UIC is required")
    
    try:
        uic_int = int(uic)
    except (ValueError, TypeError):
        raise ValidationError(
            f"Invalid UIC format: '{uic}'. UIC must be a positive integer. "
            "Example: 211 for AAPL"
        )
    
    # UIC should be positive
    if uic_int <= 0:
        raise ValidationError(
            f"Invalid UIC value: {uic_int}. UIC must be positive. "
            "Example: 211 for AAPL"
        )
    
    # Reasonable upper bound (Saxo UICs are typically < 10 million)
    if uic_int > 100000000:
        raise ValidationError(
            f"UIC value too large: {uic_int}. "
            "Please verify the correct UIC using search_instruments."
        )
    
    return uic_int


def validate_symbol(symbol: str) -> str:
    """
    Validate and sanitize trading symbol.
    
    Args:
        symbol: Trading symbol to validate
        
    Returns:
        Validated symbol in uppercase
        
    Raises:
        ValidationError: If symbol is invalid
    """
    if not symbol:
        raise ValidationError("Symbol is required")
    
    # Convert to string and strip whitespace
    symbol_str = str(symbol).strip().upper()
    
    # Check format (letters, numbers, dots, hyphens, underscores)
    if not re.match(r'^[A-Z0-9._-]{1,20}$', symbol_str):
        raise ValidationError(
            f"Invalid symbol format: '{symbol}'. "
            "Symbols must be 1-20 characters with only letters, numbers, dots, hyphens, or underscores. "
            "Examples: 'AAPL', 'BRK.A', 'EUR-USD'"
        )
    
    return symbol_str


def validate_asset_type(asset_type: str) -> str:
    """
    Validate asset type.
    
    Args:
        asset_type: Asset type to validate
        
    Returns:
        Validated asset type
        
    Raises:
        ValidationError: If asset type is invalid
    """
    if not asset_type:
        raise ValidationError("Asset type is required when using symbol")
    
    valid_types = [
        "Stock", "FxSpot", "CfdOnStock", "CfdOnIndex", 
        "Bond", "Option", "Future", "Etf", "Index"
    ]
    
    asset_type_str = str(asset_type).strip()
    
    if asset_type_str not in valid_types:
        raise ValidationError(
            f"Invalid asset type: '{asset_type}'. "
            f"Valid types: {', '.join(valid_types)}. "
            "Example: 'Stock' for equity securities"
        )
    
    return asset_type_str


def validate_currency(currency: str) -> str:
    """
    Validate currency code.
    
    Args:
        currency: ISO 4217 currency code
        
    Returns:
        Validated currency code in uppercase
        
    Raises:
        ValidationError: If currency is invalid
    """
    if not currency:
        raise ValidationError("Currency code is required")
    
    # Convert to uppercase and strip
    currency_str = str(currency).strip().upper()
    
    # Must be 3 letters
    if not re.match(r'^[A-Z]{3}$', currency_str):
        raise ValidationError(
            f"Invalid currency code: '{currency}'. "
            "Currency must be a 3-letter ISO code. "
            "Examples: 'USD', 'EUR', 'GBP', 'JPY'"
        )
    
    return currency_str


def validate_query_string(query: str, min_length: int = 1, max_length: int = 100) -> str:
    """
    Validate and sanitize search query string.
    
    Args:
        query: Search query to validate
        min_length: Minimum query length
        max_length: Maximum query length
        
    Returns:
        Validated and sanitized query string
        
    Raises:
        ValidationError: If query is invalid
    """
    if not query:
        raise ValidationError("Search query is required")
    
    # Strip whitespace
    query_str = str(query).strip()
    
    # Length check
    if len(query_str) < min_length:
        raise ValidationError(
            f"Query too short: {len(query_str)} characters. "
            f"Minimum length: {min_length}. "
            "Example: 'Apple' or 'AAPL'"
        )
    
    if len(query_str) > max_length:
        raise ValidationError(
            f"Query too long: {len(query_str)} characters. "
            f"Maximum length: {max_length}."
        )
    
    # Check for potentially malicious patterns
    dangerous_patterns = [
        r'<script', r'javascript:', r'onerror=', r'onload=',
        r'eval\(', r'expression\(', r'import\(', r'--', r';'
    ]
    
    query_lower = query_str.lower()
    for pattern in dangerous_patterns:
        if re.search(pattern, query_lower):
            raise ValidationError(
                "Query contains potentially unsafe characters. "
                "Please use only letters, numbers, and basic punctuation."
            )
    
    return query_str


def validate_limit(limit: Union[int, str], min_val: int = 1, max_val: int = 100) -> int:
    """
    Validate pagination limit.
    
    Args:
        limit: Limit value to validate
        min_val: Minimum allowed value
        max_val: Maximum allowed value
        
    Returns:
        Validated limit as integer
        
    Raises:
        ValidationError: If limit is invalid
    """
    try:
        limit_int = int(limit)
    except (ValueError, TypeError):
        raise ValidationError(
            f"Invalid limit format: '{limit}'. "
            f"Limit must be an integer between {min_val} and {max_val}."
        )
    
    if limit_int < min_val or limit_int > max_val:
        raise ValidationError(
            f"Limit out of range: {limit_int}. "
            f"Must be between {min_val} and {max_val}."
        )
    
    return limit_int


def validate_boolean(value: Any, param_name: str = "parameter") -> bool:
    """
    Validate boolean parameter.
    
    Args:
        value: Value to validate as boolean
        param_name: Parameter name for error messages
        
    Returns:
        Boolean value
        
    Raises:
        ValidationError: If value cannot be interpreted as boolean
    """
    if isinstance(value, bool):
        return value
    
    if isinstance(value, str):
        value_lower = value.lower().strip()
        if value_lower in ('true', 'yes', '1', 'on'):
            return True
        elif value_lower in ('false', 'no', '0', 'off'):
            return False
    
    if isinstance(value, (int, float)):
        return bool(value)
    
    raise ValidationError(
        f"Invalid {param_name} value: '{value}'. "
        "Must be true/false, yes/no, 1/0, or boolean."
    )


def sanitize_string(value: str, max_length: int = 1000) -> str:
    """
    Sanitize string input for safe processing.
    
    Args:
        value: String to sanitize
        max_length: Maximum allowed length
        
    Returns:
        Sanitized string
    """
    if not value:
        return ""
    
    # Convert to string and strip
    sanitized = str(value).strip()
    
    # Truncate if too long
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    
    # Remove null bytes
    sanitized = sanitized.replace('\0', '')
    
    # Remove control characters except newline and tab
    sanitized = ''.join(char for char in sanitized 
                       if char == '\n' or char == '\t' or ord(char) >= 32)
    
    return sanitized


def validate_instrument_type_filter(instrument_type: Optional[str]) -> Optional[str]:
    """
    Validate instrument type filter for positions query.
    
    Args:
        instrument_type: Instrument type filter (optional)
        
    Returns:
        Validated instrument type or None
        
    Raises:
        ValidationError: If instrument type is invalid
    """
    if not instrument_type:
        return None
    
    valid_types = [
        "Stock", "FxSpot", "CfdOnStock", "CfdOnIndex",
        "Bond", "Option", "Future", "Etf", "Index", "All"
    ]
    
    type_str = str(instrument_type).strip()
    
    if type_str not in valid_types:
        raise ValidationError(
            f"Invalid instrument type filter: '{instrument_type}'. "
            f"Valid types: {', '.join(valid_types)}. "
            "Example: 'Stock' to see only stock positions"
        )
    
    return type_str if type_str != "All" else None
