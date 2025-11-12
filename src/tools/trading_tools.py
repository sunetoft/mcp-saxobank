"""
Trading tools for Saxo Bank MCP Server.

This module implements the core trading tools that provide natural language
interface to Saxo Bank trading operations with constitutional compliance
ensuring security, reliability, simplicity, and excellent user experience.

Tools Implemented:
- GetPositionsTool: Retrieve current trading positions
- GetAccountSummaryTool: Get account balance and summary information
- SearchInstrumentsTool: Search for tradeable instruments
- GetQuoteTool: Get real-time quotes for instruments

Each tool follows constitutional principles:
- Security: Input validation, secure credential handling, audit logging
- Reliability: Comprehensive error handling, graceful degradation
- Simplicity: Clean interfaces, minimal complexity, clear abstractions
- User Experience: Helpful error messages, formatted responses, performance optimization
"""

import logging
from datetime import datetime
from typing import Any, Optional

from ..client import SaxoAPIClient
from ..formatters import ResponseFormatterFactory
from ..tools.base_tool import BaseTool
from ..utils.fallback_manager import fallback_manager


class GetPositionsTool(BaseTool):
    """
    Tool for retrieving current trading positions.

    Provides comprehensive position information including performance metrics,
    market values, and risk indicators with user-friendly formatting.
    """

    def __init__(self, auth_manager: Any, formatter_factory: ResponseFormatterFactory, 
                 saxo_client: Optional[SaxoAPIClient] = None):
        super().__init__(
            auth_manager=auth_manager,
            formatter_factory=formatter_factory,
            name="get_positions",
            description="Retrieve current trading positions with detailed performance metrics, market values, and risk indicators. Shows open positions across all accounts."
        )
        self._logger = logging.getLogger(f"{__name__}.GetPositionsTool")
        self._saxo_client = saxo_client



    def get_parameters(self) -> dict[str, Any]:
        """Get tool parameters schema."""
        return {
            "type": "object",
            "properties": {
                "account_key": {
                    "type": "string",
                    "description": "Optional account key to filter positions (default: all accounts)",
                    "pattern": r"^[A-Za-z0-9_-]+$"
                },
                "instrument_type": {
                    "type": "string",
                    "description": "Optional filter by instrument type (Stock, FxSpot, CfdOnStock, etc.)",
                    "enum": ["Stock", "FxSpot", "CfdOnStock", "CfdOnIndex", "Bond", "Option", "Future"]
                },
                "include_closed": {
                    "type": "boolean",
                    "description": "Include recently closed positions (default: false)",
                    "default": False
                }
            },
            "required": []
        }

    async def _execute_implementation(self, **kwargs: Any) -> dict[str, Any]:
        """Execute position retrieval."""
        try:
            # Import validators
            from ..utils.validators import (
                validate_account_number, validate_instrument_type_filter, 
                validate_boolean, ValidationError
            )
            
            # Extract and validate parameters
            account_key = kwargs.get("account_key")
            instrument_type = kwargs.get("instrument_type")
            include_closed = kwargs.get("include_closed", False)
            
            # Validate inputs
            if account_key:
                try:
                    account_key = validate_account_number(account_key)
                except ValidationError as ve:
                    raise ValueError(str(ve))
            
            if instrument_type:
                try:
                    instrument_type = validate_instrument_type_filter(instrument_type)
                except ValidationError as ve:
                    raise ValueError(str(ve))
            
            try:
                include_closed = validate_boolean(include_closed, "include_closed")
            except ValidationError as ve:
                raise ValueError(str(ve))

            self._logger.info(f"Retrieving positions - account: {account_key}, type: {instrument_type}")

            # Get positions from API client
            positions_data = await self._get_positions_data(
                account_key=account_key,
                instrument_type=instrument_type,
                include_closed=include_closed
            )

            # Format response
            formatter = self._formatter_factory.get_formatter("position")
            formatted_data = await formatter.format(positions_data)

            # Add summary statistics
            formatted_data["summary"] = self._calculate_position_summary(positions_data)

            return {
                "success": True,
                "data": formatted_data,
                "count": len(positions_data.get("positions", [])),
                "timestamp": datetime.utcnow().isoformat()
            }

        except ValueError as e:
            self._logger.warning(f"Invalid parameters for get_positions: {e}")
            return {
                "success": False,
                "error": {
                    "type": "ValidationError",
                    "message": str(e),
                    "guidance": "Valid instrument types: Stock, FxSpot, CfdOnStock, CfdOnIndex, Bond, Option, Future. Account key should be alphanumeric."
                }
            }
        except KeyError as e:
            self._logger.warning(f"No positions found: {e}")
            return {
                "success": True,
                "data": {
                    "positions": [],
                    "count": 0,
                    "message": "No open positions found for the specified criteria",
                    "suggestions": [
                        "Try removing filters to see all positions",
                        "Check if you have any open trades",
                        "Verify the account key is correct"
                    ]
                }
            }
        except PermissionError as e:
            self._logger.error(f"Permission denied for positions: {e}")
            return {
                "success": False,
                "error": {
                    "type": "PermissionError",
                    "message": "You don't have permission to access positions for this account",
                    "guidance": "Verify your token has portfolio access permissions and the account key is correct"
                }
            }
        except Exception as e:
            self._logger.error(f"Error retrieving positions: {e}")
            error_msg = str(e).lower()
            
            # Provide specific guidance based on error type
            if "timeout" in error_msg or "connection" in error_msg:
                guidance = "Network issue detected. Check your internet connection and try again."
            elif "unauthorized" in error_msg or "401" in error_msg:
                guidance = "Authentication failed. Your token may have expired. Token expires Nov 4, 2025 12:00 UTC."
            elif "403" in error_msg or "forbidden" in error_msg:
                guidance = "Access denied. Verify your account permissions and token scope."
            elif "404" in error_msg or "not found" in error_msg:
                guidance = "Account or resource not found. Verify account key 77775 is correct."
            elif "429" in error_msg or "rate limit" in error_msg:
                guidance = "Too many requests. Please wait a moment and try again."
            elif "500" in error_msg or "503" in error_msg:
                guidance = "Saxo API service issue. Using mock data as fallback. Try again in a few moments."
            else:
                guidance = "Unexpected error occurred. Check server logs for details or use mock data mode."
            
            return {
                "success": False,
                "error": {
                    "type": "APIError",
                    "message": f"Failed to retrieve positions: {e}",
                    "guidance": guidance
                }
            }

    async def _get_positions_data(self, account_key: Optional[str] = None,
                                  instrument_type: Optional[str] = None,
                                  include_closed: bool = False) -> dict[str, Any]:
        """Get positions data from Saxo API with intelligent fallback to mock data."""
        if self._saxo_client:
            try:
                # Use real API client
                positions_response = await self._saxo_client.get_positions(
                    account_key=account_key,
                    asset_type=instrument_type,
                    include_closed=include_closed
                )
                
                # Transform Saxo format to expected format
                if "Data" in positions_response:
                    transformed_data = []
                    for pos in positions_response["Data"]:
                        # Get UIC for instrument lookup
                        uic = self._safe_get(pos, 'PositionBase.Uic')
                        
                        # Get position info
                        position_base = pos.get("PositionBase", {})
                        position_view = pos.get("PositionView", {})
                        
                        transformed_pos = {
                            "NetPositionId": pos.get("NetPositionId", ""),
                            "NetPositionBase": position_base.get("Amount", 0),
                            "MarketValue": position_view.get("MarketValue", 0),
                            "UnrealizedPositionProfitLoss": position_view.get("ProfitLossOnTrade", 0),
                            "Exposure": position_view.get("Exposure", 0),
                            "DisplayAndFormat": {
                                "Description": position_view.get("InstrumentPriceDayPercentChange", "Unknown Instrument"),  # Will need instrument lookup
                                "Symbol": str(uic),  # Temporary, should look up symbol
                                "Currency": position_view.get("ExposureCurrency", "EUR")
                            },
                            "PositionBase": position_base
                        }
                        transformed_data.append(transformed_pos)
                    
                    positions_response["Data"] = transformed_data
                
                self._logger.info("Successfully retrieved and transformed positions from Saxo API")
                return positions_response
            except Exception as e:
                # Use intelligent fallback decision
                should_fallback, reason = fallback_manager.should_use_mock_fallback(e, True)
                if should_fallback:
                    fallback_manager.log_fallback_usage("GetPositionsTool", reason)
                else:
                    # Re-raise if fallback is not appropriate
                    raise e
        else:
            # No API client configured
            _, reason = fallback_manager.should_use_mock_fallback(Exception("No API client"), False)
            fallback_manager.log_fallback_usage("GetPositionsTool", reason)
        
        # Fallback to mock data structure matching Saxo API format
        mock_data = {
            "Data": [
                {
                    "NetPositionId": "pos_123_mock",
                    "NetPositionBase": 100,
                    "MarketValue": 15025.00,
                    "UnrealizedPositionProfitLoss": 125.50,
                    "Exposure": 15025.00,
                    "DisplayAndFormat": {
                        "Description": "Apple Inc (Mock Data)",
                        "Symbol": "AAPL",
                        "Currency": "USD"
                    },
                    "PositionBase": {
                        "AssetType": "Stock",
                        "Amount": 100,
                        "OpenPrice": 150.25
                    }
                }
            ],
            "__Count": 1,
            "_mock_data_notice": fallback_manager.get_mock_data_disclaimer()
        }
        return mock_data

    def _safe_get(self, data: dict, key_path: str, default=None):
        """Safely get nested dictionary value."""
        keys = key_path.split('.')
        value = data
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
                if value is None:
                    return default
            else:
                return default
        return value if value is not None else default

    def _calculate_position_summary(self, positions_data: dict[str, Any]) -> dict[str, Any]:
        """Calculate summary statistics for positions."""
        positions = positions_data.get("positions", [])

        if not positions:
            return {"total_positions": 0, "total_pnl": 0, "total_exposure": 0}

        total_pnl = sum(pos.get("performance", {}).get("unrealized_pnl", 0) for pos in positions)
        total_exposure = sum(pos.get("risk_metrics", {}).get("exposure", 0) for pos in positions)

        return {
            "total_positions": len(positions),
            "total_pnl": total_pnl,
            "total_exposure": total_exposure,
            "avg_pnl_percentage": total_pnl / total_exposure * 100 if total_exposure > 0 else 0
        }


class GetAccountSummaryTool(BaseTool):
    """
    Tool for retrieving account summary information.

    Provides comprehensive account overview including balances, buying power,
    margin utilization, and portfolio allocation with clear presentation.
    """

    def __init__(self, auth_manager: Any, formatter_factory: ResponseFormatterFactory,
                 saxo_client: Optional[SaxoAPIClient] = None):
        super().__init__(
            auth_manager=auth_manager, 
            formatter_factory=formatter_factory,
            name="get_account_summary",
            description="Retrieve comprehensive account summary including balances, buying power, margin utilization, and portfolio allocation across all account types."
        )
        self._logger = logging.getLogger(f"{__name__}.GetAccountSummaryTool")
        self._saxo_client = saxo_client

    def get_parameters(self) -> dict[str, Any]:
        """Get tool parameters schema."""
        return {
            "type": "object",
            "properties": {
                "account_key": {
                    "type": "string",
                    "description": "Optional specific account key (default: primary account)",
                    "pattern": r"^[A-Za-z0-9_-]+$"
                },
                "include_details": {
                    "type": "boolean",
                    "description": "Include detailed breakdown of holdings (default: true)",
                    "default": True
                },
                "currency": {
                    "type": "string",
                    "description": "Currency for display (default: account base currency)",
                    "pattern": r"^[A-Z]{3}$"
                }
            },
            "required": []
        }

    async def _execute_implementation(self, **kwargs: Any) -> dict[str, Any]:
        """Execute account summary retrieval."""
        try:
            # Import validators
            from ..utils.validators import (
                validate_account_number, validate_currency, 
                validate_boolean, ValidationError
            )
            
            # Extract and validate parameters
            account_key = kwargs.get("account_key")
            include_details = kwargs.get("include_details", True)
            currency = kwargs.get("currency")
            
            # Validate inputs
            if account_key:
                try:
                    account_key = validate_account_number(account_key)
                except ValidationError as ve:
                    raise ValueError(str(ve))
            
            if currency:
                try:
                    currency = validate_currency(currency)
                except ValidationError as ve:
                    raise ValueError(str(ve))
            
            try:
                include_details = validate_boolean(include_details, "include_details")
            except ValidationError as ve:
                raise ValueError(str(ve))

            self._logger.info(f"Retrieving account summary - account: {account_key}")

            # Get account data from API client
            account_data = await self._get_account_data(
                account_key=account_key,
                include_details=include_details,
                currency=currency
            )

            # Format response
            formatter = self._formatter_factory.get_formatter("account")
            formatted_data = await formatter.format(account_data)

            return {
                "success": True,
                "data": formatted_data,
                "account_key": account_data.get("account_key"),
                "timestamp": datetime.utcnow().isoformat()
            }

        except ValueError as e:
            self._logger.warning(f"Invalid parameters for get_account_summary: {e}")
            return {
                "success": False,
                "error": {
                    "type": "ValidationError",
                    "message": str(e),
                    "guidance": "Currency must be 3-letter code (e.g., USD, EUR, GBP). Account key should be alphanumeric."
                }
            }
        except PermissionError as e:
            self._logger.error(f"Permission denied for account summary: {e}")
            return {
                "success": False,
                "error": {
                    "type": "PermissionError",
                    "message": "You don't have permission to access this account",
                    "guidance": "Verify your token has account access permissions and the account key (77775) is correct"
                }
            }
        except Exception as e:
            self._logger.error(f"Error retrieving account summary: {e}")
            error_msg = str(e).lower()
            
            # Provide specific guidance based on error type
            if "timeout" in error_msg or "connection" in error_msg:
                guidance = "Network issue detected. Check your internet connection and try again."
            elif "unauthorized" in error_msg or "401" in error_msg:
                guidance = "Authentication failed. Your token may have expired (expires Nov 4, 2025 12:00 UTC)."
            elif "403" in error_msg or "forbidden" in error_msg:
                guidance = "Access denied. Your account (77775) may not have the necessary permissions."
            elif "404" in error_msg or "not found" in error_msg:
                guidance = "Account not found. Verify account key 77775 is correct and accessible."
            elif "429" in error_msg or "rate limit" in error_msg:
                guidance = "Too many requests. Please wait a moment and try again."
            else:
                guidance = "Unexpected error. Using mock data as fallback. Check server logs for details."
            
            return {
                "success": False,
                "error": {
                    "type": "APIError",
                    "message": f"Failed to retrieve account summary: {e}",
                    "guidance": guidance
                }
            }

    async def _get_account_data(self, account_key: Optional[str] = None,
                                include_details: bool = True,
                                currency: Optional[str] = None) -> dict[str, Any]:
        """Get account data from Saxo API with intelligent fallback to mock data."""
        if self._saxo_client:
            try:
                # Use real API client - get balance which has more complete information
                balance_data = await self._saxo_client.get_account_balance(account_key=account_key)
                
                # Map Saxo balance format to our expected format
                account_data = {
                    "TotalValue": balance_data.get("TotalValue", 0),
                    "CashBalance": balance_data.get("CashBalance", 0),
                    "SecuritiesValue": balance_data.get("UnrealizedPositionsValue", 0) + balance_data.get("UnrealizedPositionsValueExcludingCostToClosePositions", 0),
                    "MarginAvailable": balance_data.get("MarginAvailableForTrading", 0),
                    "MarginUsed": balance_data.get("MarginUsedByCurrentPositions", 0),
                    "BuyingPower": balance_data.get("MarginAvailableForTrading", 0),
                    "Currency": balance_data.get("Currency", "EUR"),
                    "UnrealizedMarginClosedProfitLoss": balance_data.get("UnrealizedMarginClosedProfitLoss", 0),
                    "UnrealizedMarginOpenProfitLoss": balance_data.get("UnrealizedMarginOpenProfitLoss", 0),
                    "_raw_balance": balance_data  # Keep raw data for debugging
                }
                
                self._logger.info("Successfully retrieved account data from Saxo API")
                return account_data
            except Exception as e:
                # Use intelligent fallback decision
                should_fallback, reason = fallback_manager.should_use_mock_fallback(e, True)
                if should_fallback:
                    fallback_manager.log_fallback_usage("GetAccountSummaryTool", reason)
                else:
                    # Re-raise if fallback is not appropriate
                    raise e
        else:
            # No API client configured
            _, reason = fallback_manager.should_use_mock_fallback(Exception("No API client"), False)
            fallback_manager.log_fallback_usage("GetAccountSummaryTool", reason)
        
        # Fallback to mock data structure matching Saxo API format
        mock_data = {
            "AccountKey": account_key or "acc_456_mock",
            "AccountType": "Normal",
            "Currency": currency or "USD",
            "TotalValue": 100000.00,
            "CashBalance": 25000.00,
            "SecuritiesValue": 75000.00,
            "MarginAvailable": 75000.00,
            "MarginUsed": 75000.00,
            "BuyingPower": 150000.00,
            "UnrealizedMarginClosedProfitLoss": 1250.50,
            "UnrealizedMarginOpenProfitLoss": 450.25,
            "CashAvailableForTrading": 25000.00,
            "CashBlocked": 0.00,
            "_mock_data_notice": fallback_manager.get_mock_data_disclaimer()
        }
        return mock_data


class SearchInstrumentsTool(BaseTool):
    """
    Tool for searching tradeable instruments.

    Provides comprehensive instrument search with filtering by asset type,
    exchange, currency, and other criteria with detailed results.
    """

    def __init__(self, auth_manager: Any, formatter_factory: ResponseFormatterFactory,
                 saxo_client: Optional[SaxoAPIClient] = None):
        super().__init__(
            auth_manager=auth_manager, 
            formatter_factory=formatter_factory,
            name="search_instruments",
            description="Search for tradeable instruments by symbol, name, or other criteria. Returns detailed instrument information including trading specifications."
        )
        self._logger = logging.getLogger(f"{__name__}.SearchInstrumentsTool")
        self._saxo_client = saxo_client

    def get_parameters(self) -> dict[str, Any]:
        """Get tool parameters schema."""
        return {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query (symbol, company name, or keywords)",
                    "minLength": 1,
                    "maxLength": 100
                },
                "asset_type": {
                    "type": "string",
                    "description": "Filter by asset type",
                    "enum": ["Stock", "FxSpot", "CfdOnStock", "CfdOnIndex", "Bond", "Option", "Future", "Etf"]
                },
                "exchange": {
                    "type": "string",
                    "description": "Filter by exchange code (e.g., NASDAQ, NYSE, LSE)",
                    "pattern": r"^[A-Z]{3,10}$"
                },
                "currency": {
                    "type": "string",
                    "description": "Filter by trading currency",
                    "pattern": r"^[A-Z]{3}$"
                },
                "limit": {
                    "type": "integer",
                    "description": "Maximum number of results (default: 20, max: 100)",
                    "minimum": 1,
                    "maximum": 100,
                    "default": 20
                }
            },
            "required": ["query"]
        }

    async def _execute_implementation(self, **kwargs: Any) -> dict[str, Any]:
        """Execute instrument search."""
        try:
            # Import validators
            from ..utils.validators import (
                validate_query_string, validate_asset_type, validate_currency,
                validate_limit, sanitize_string, ValidationError
            )
            
            # Extract and validate parameters
            query = kwargs.get("query", "")
            asset_type = kwargs.get("asset_type")
            exchange = kwargs.get("exchange")
            currency = kwargs.get("currency")
            limit = kwargs.get("limit", 20)
            
            # Validate inputs
            try:
                query = validate_query_string(query, min_length=1, max_length=100)
            except ValidationError as ve:
                raise ValueError(str(ve))
            
            if asset_type:
                try:
                    asset_type = validate_asset_type(asset_type)
                except ValidationError as ve:
                    raise ValueError(str(ve))
            
            if exchange:
                exchange = sanitize_string(exchange, max_length=10).upper()
                if not exchange or len(exchange) < 3:
                    raise ValueError("Exchange code must be at least 3 characters (e.g., 'NASDAQ', 'NYSE', 'LSE')")
            
            if currency:
                try:
                    currency = validate_currency(currency)
                except ValidationError as ve:
                    raise ValueError(str(ve))
            
            try:
                limit = validate_limit(limit, min_val=1, max_val=100)
            except ValidationError as ve:
                raise ValueError(str(ve))

            self._logger.info(f"Searching instruments - query: '{query}', type: {asset_type}")

            # Search instruments via API client
            search_results = await self._search_instruments(
                query=query,
                asset_type=asset_type,
                exchange=exchange,
                currency=currency,
                limit=limit
            )

            # Format response
            formatter = self._formatter_factory.get_formatter("instrument")
            formatted_data = await formatter.format(search_results)

            return {
                "success": True,
                "data": formatted_data,
                "count": len(search_results.get("instruments", [])),
                "query": query,
                "timestamp": datetime.utcnow().isoformat()
            }

        except ValueError as e:
            self._logger.warning(f"Invalid parameters for search_instruments: {e}")
            return {
                "success": False,
                "error": {
                    "type": "ValidationError",
                    "message": str(e),
                    "guidance": "Query is required. Valid asset types: Stock, FxSpot, CfdOnStock, etc. Currency must be 3-letter code (USD, EUR, GBP). Limit must be 1-100."
                }
            }
        except KeyError as e:
            query = kwargs.get("query", "unknown")
            self._logger.info(f"No instruments found for query: {query}")
            return {
                "success": True,
                "data": {
                    "instruments": [],
                    "count": 0,
                    "message": f"No instruments found matching '{query}'",
                    "suggestions": [
                        "Try a broader search term (e.g., 'Apple' instead of full company name)",
                        "Use common stock symbols (e.g., 'AAPL', 'TSLA', 'MSFT')",
                        "Remove filters to see more results",
                        "Check spelling of company name or symbol"
                    ]
                },
                "query": query,
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            self._logger.error(f"Error searching instruments: {e}")
            error_msg = str(e).lower()
            
            # Provide specific guidance based on error type
            if "timeout" in error_msg or "connection" in error_msg:
                guidance = "Network issue detected. Check your internet connection and try again."
            elif "unauthorized" in error_msg or "401" in error_msg:
                guidance = "Authentication failed. Your token may have expired (expires Nov 4, 2025 12:00 UTC)."
            elif "429" in error_msg or "rate limit" in error_msg:
                guidance = "Too many search requests. Please wait a moment and try again."
            elif "invalid" in error_msg or "bad request" in error_msg:
                guidance = "Invalid search query. Try simple terms like 'Apple', 'Tesla', or use stock symbols like 'AAPL'."
            else:
                guidance = "Unexpected search error. Try simpler search terms or check server logs."
            
            return {
                "success": False,
                "error": {
                    "type": "APIError",
                    "message": f"Failed to search instruments: {e}",
                    "guidance": guidance
                }
            }

    async def _search_instruments(self, query: str, asset_type: Optional[str] = None,
                                  exchange: Optional[str] = None, currency: Optional[str] = None,
                                  limit: int = 20) -> dict[str, Any]:
        """Search instruments via Saxo API with intelligent fallback to mock data."""
        if self._saxo_client:
            try:
                # Use real API client
                search_results = await self._saxo_client.search_instruments(
                    query=query,
                    asset_type=asset_type,
                    exchange=exchange,
                    currency=currency,
                    limit=limit
                )
                self._logger.info("Successfully retrieved instrument search results from Saxo API")
                return search_results
            except Exception as e:
                # Use intelligent fallback decision
                should_fallback, reason = fallback_manager.should_use_mock_fallback(e, True)
                if should_fallback:
                    fallback_manager.log_fallback_usage("SearchInstrumentsTool", reason)
                else:
                    # Re-raise if fallback is not appropriate
                    raise e
        else:
            # No API client configured
            _, reason = fallback_manager.should_use_mock_fallback(Exception("No API client"), False)
            fallback_manager.log_fallback_usage("SearchInstrumentsTool", reason)
        
        # Fallback to mock data structure matching Saxo API format
        mock_data = {
            "Data": [
                {
                    "Identifier": 211,
                    "Symbol": keywords or "AAPL",
                    "Description": "Apple Inc (Mock Data)",
                    "AssetType": asset_types[0] if asset_types else "Stock",
                    "ExchangeId": "NASDAQ",
                    "CurrencyCode": "USD",
                    "IsTradable": True,
                    "TickSize": 0.01,
                    "LotSize": 1,
                    "MinimumTradeSize": 1,
                    "Sector": "Technology",
                    "Country": "USA",
                    "Isin": "US0378331005"
                }
            ],
            "__Count": 1,
            "_mock_data_notice": fallback_manager.get_mock_data_disclaimer()
        }
        return mock_data


class GetQuoteTool(BaseTool):
    """
    Tool for retrieving real-time quotes.

    Provides current market data including bid/ask prices, last trade,
    volume, and market movement with comprehensive analysis.
    """

    def __init__(self, auth_manager: Any, formatter_factory: ResponseFormatterFactory,
                 saxo_client: Optional[SaxoAPIClient] = None):
        super().__init__(
            auth_manager=auth_manager, 
            formatter_factory=formatter_factory,
            name="get_quote",
            description="Get real-time market quotes including bid/ask prices, last trade, volume, and movement analysis for specified instruments."
        )
        self._logger = logging.getLogger(f"{__name__}.GetQuoteTool")
        self._saxo_client = saxo_client

    def get_parameters(self) -> dict[str, Any]:
        """Get tool parameters schema."""
        return {
            "type": "object",
            "properties": {
                "uic": {
                    "type": "integer",
                    "description": "Unique Instrument Code (UIC) for the instrument",
                    "minimum": 1
                },
                "symbol": {
                    "type": "string",
                    "description": "Instrument symbol (alternative to UIC)",
                    "pattern": r"^[A-Z0-9._-]{1,20}$"
                },
                "asset_type": {
                    "type": "string",
                    "description": "Asset type (required if using symbol)",
                    "enum": ["Stock", "FxSpot", "CfdOnStock", "CfdOnIndex", "Bond", "Option", "Future"]
                },
                "include_greeks": {
                    "type": "boolean",
                    "description": "Include option Greeks (for options only, default: false)",
                    "default": False
                },
                "include_depth": {
                    "type": "boolean",
                    "description": "Include market depth/order book (default: false)",
                    "default": False
                }
            },
            "anyOf": [
                {"required": ["uic"]},
                {"required": ["symbol", "asset_type"]}
            ]
        }

    async def _execute_implementation(self, **kwargs: Any) -> dict[str, Any]:
        """Execute quote retrieval."""
        try:
            # Import validators
            from ..utils.validators import (
                validate_uic, validate_symbol, validate_asset_type,
                validate_boolean, ValidationError
            )
            
            # Extract and validate parameters
            uic = kwargs.get("uic")
            symbol = kwargs.get("symbol")
            asset_type = kwargs.get("asset_type")
            include_greeks = kwargs.get("include_greeks", False)
            include_depth = kwargs.get("include_depth", False)

            # Validate required parameters
            if not uic and not (symbol and asset_type):
                raise ValueError("Either 'uic' or both 'symbol' and 'asset_type' must be provided")
            
            # Validate inputs
            if uic:
                try:
                    uic = validate_uic(uic)
                except ValidationError as ve:
                    raise ValueError(str(ve))
            
            if symbol:
                try:
                    symbol = validate_symbol(symbol)
                except ValidationError as ve:
                    raise ValueError(str(ve))
            
            if asset_type:
                try:
                    asset_type = validate_asset_type(asset_type)
                except ValidationError as ve:
                    raise ValueError(str(ve))
            
            try:
                include_greeks = validate_boolean(include_greeks, "include_greeks")
                include_depth = validate_boolean(include_depth, "include_depth")
            except ValidationError as ve:
                raise ValueError(str(ve))

            self._logger.info(f"Getting quote - UIC: {uic}, symbol: {symbol}")

            # Get quote data from API client
            quote_data = await self._get_quote_data(
                uic=uic,
                symbol=symbol,
                asset_type=asset_type,
                include_greeks=include_greeks,
                include_depth=include_depth
            )

            # Format response
            formatter = self._formatter_factory.get_formatter("quote")
            formatted_data = await formatter.format(quote_data)

            return {
                "success": True,
                "data": formatted_data,
                "instrument": {
                    "uic": quote_data.get("uic"),
                    "symbol": quote_data.get("symbol")
                },
                "timestamp": datetime.utcnow().isoformat()
            }

        except ValueError as e:
            self._logger.warning(f"Invalid parameters for get_quote: {e}")
            return {
                "success": False,
                "error": {
                    "type": "ValidationError",
                    "message": str(e),
                    "guidance": "Provide either UIC (e.g., 211 for AAPL) or symbol + asset_type (e.g., symbol='AAPL', asset_type='Stock'). Valid asset types: Stock, FxSpot, CfdOnStock, CfdOnIndex, Bond, Option, Future."
                }
            }
        except KeyError as e:
            identifier = kwargs.get("symbol") or kwargs.get("uic", "unknown")
            self._logger.info(f"Instrument not found: {identifier}")
            return {
                "success": False,
                "error": {
                    "type": "NotFoundError",
                    "message": f"Instrument not found: {identifier}",
                    "guidance": "Instrument does not exist or is not available for trading. Use search_instruments to find valid instruments and their UICs.",
                    "suggestions": [
                        "Verify the symbol or UIC is correct",
                        "Use search_instruments to find the instrument (e.g., search for 'Apple' to find AAPL)",
                        "Check if the instrument is supported on Saxo platform",
                        "Try searching by company name instead of symbol"
                    ]
                }
            }
        except PermissionError as e:
            self._logger.error(f"Permission denied for quote access: {e}")
            return {
                "success": False,
                "error": {
                    "type": "PermissionError",
                    "message": "Access denied for quote data",
                    "guidance": f"Account 77775 may not have permission for this instrument or market data. Check your subscription level or account permissions."
                }
            }
        except Exception as e:
            self._logger.error(f"Error retrieving quote: {e}")
            error_msg = str(e).lower()
            
            # Provide specific guidance based on error type
            if "timeout" in error_msg or "connection" in error_msg:
                guidance = "Network issue detected. Market data connection may be interrupted. Check internet connection and try again."
            elif "unauthorized" in error_msg or "401" in error_msg:
                guidance = "Authentication failed. Your token may have expired (expires Nov 4, 2025 12:00 UTC). Refresh your token."
            elif "forbidden" in error_msg or "403" in error_msg:
                guidance = "Access denied. You may not have market data permissions for this instrument. Check your account subscriptions."
            elif "not found" in error_msg or "404" in error_msg:
                guidance = "Instrument not found. Use search_instruments to find valid instrument UICs."
            elif "429" in error_msg or "rate limit" in error_msg:
                guidance = "Too many quote requests. Please wait a moment before requesting more quotes."
            elif "market closed" in error_msg or "outside trading hours" in error_msg:
                guidance = "Market is currently closed. Quote may show last traded price. Check exchange trading hours."
            elif "500" in error_msg or "503" in error_msg:
                guidance = "Saxo API service issue. Check https://www.saxobank.com/about-us/system-status/ for status updates."
            else:
                guidance = "Unexpected error retrieving quote. Check that the instrument exists and is tradeable."
            
            return {
                "success": False,
                "error": {
                    "type": "APIError",
                    "message": f"Failed to retrieve quote: {e}",
                    "guidance": guidance
                }
            }

    async def _get_quote_data(self, uic: Optional[int] = None, symbol: Optional[str] = None,
                              asset_type: Optional[str] = None, include_greeks: bool = False,
                              include_depth: bool = False) -> dict[str, Any]:
        """Get quote data from Saxo API with intelligent fallback to mock data."""
        if self._saxo_client:
            try:
                # Use real API client
                quote_data = await self._saxo_client.get_quotes(
                    uic=uic,
                    symbol=symbol,
                    asset_type=asset_type,
                    include_greeks=include_greeks,
                    include_depth=include_depth
                )
                self._logger.info("Successfully retrieved quote data from Saxo API")
                return quote_data
            except Exception as e:
                # Use intelligent fallback decision
                should_fallback, reason = fallback_manager.should_use_mock_fallback(e, True)
                if should_fallback:
                    fallback_manager.log_fallback_usage("GetQuoteTool", reason)
                else:
                    # Re-raise if fallback is not appropriate
                    raise e
        else:
            # No API client configured
            _, reason = fallback_manager.should_use_mock_fallback(Exception("No API client"), False)
            fallback_manager.log_fallback_usage("GetQuoteTool", reason)
        
        # Fallback to mock data structure matching Saxo API format
        mock_data = {
            "Uic": uic or 211,
            "AssetType": asset_type or "Stock",
            "Bid": 150.25,
            "Ask": 150.27,
            "LastPrice": 150.26,
            "PriceChange": 1.25,
            "PriceChangePercentage": 0.84,
            "Volume": 15000000,
            "High": 151.50,
            "Low": 149.75,
            "Open": 150.00,
            "PriceDateTime": datetime.utcnow().isoformat(),
            "DisplayAndFormat": {
                "Symbol": symbol or "AAPL",
                "Description": "Apple Inc (Mock Data)",
                "Currency": "USD",
                "Decimals": 2
            },
            "MarketState": "Open",
            "ExchangeId": "NASDAQ",
            "_mock_data_notice": fallback_manager.get_mock_data_disclaimer()
        }
        return mock_data
