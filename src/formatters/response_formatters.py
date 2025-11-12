"""
Response formatters for Saxo Bank API data transformation.

This module provides specialized formatter classes that transform raw Saxo Bank
API responses into user-friendly, structured formats. Each formatter follows
constitutional principles of clarity, consistency, and excellent user experience.

Key Features:
- Position formatting with P&L calculations and risk metrics
- Account summary with balance breakdowns and performance indicators
- Instrument search results with detailed specifications
- Real-time quote formatting with bid/ask spreads
- Comprehensive error formatting with actionable guidance
- Factory pattern for easy formatter selection

Constitutional Compliance:
- Security: No sensitive data logging, secure data handling
- Reliability: Robust error handling, data validation
- Simplicity: Clean interfaces, minimal complexity
- User Experience: Human-readable output, consistent formatting

Usage:
    formatter = ResponseFormatterFactory.get_formatter("positions")
    result = await formatter.format(api_response)
    # Returns structured, user-friendly representation
"""

import logging
from datetime import datetime
from decimal import Decimal
from typing import Any, Optional, Union

logger = logging.getLogger(__name__)


class FormatterError(Exception):
    """Base exception for response formatting errors."""
    pass


class BaseFormatter:
    """
    Base class for all response formatters.

    Provides common functionality for data validation, error handling,
    and consistent output structure across all formatters.
    """

    def __init__(self) -> None:
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    async def format(self, data: Any) -> dict[str, Any]:
        """
        Format API response data.

        Args:
            data: Raw API response data

        Returns:
            Formatted response dictionary

        Raises:
            FormatterError: If formatting fails
        """
        try:
            if not self._validate_input(data):
                raise FormatterError("Invalid input data for formatting")

            formatted = await self._format_data(data)
            return self._add_metadata(formatted)

        except Exception as e:
            self.logger.error(f"Formatting failed: {e}")
            raise FormatterError(f"Failed to format response: {e}") from e

    def _validate_input(self, data: Any) -> bool:
        """Validate input data structure."""
        return data is not None

    async def _format_data(self, data: Any) -> dict[str, Any]:
        """Format the core data - to be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement _format_data")

    def _add_metadata(self, formatted_data: dict[str, Any]) -> dict[str, Any]:
        """Add common metadata to formatted response."""
        return {
            **formatted_data,
            "formatted_at": datetime.utcnow().isoformat(),
            "formatter": self.__class__.__name__,
        }

    def _safe_decimal(self, value: Any, default: Decimal = Decimal('0')) -> Decimal:
        """Safely convert value to Decimal."""
        if value is None:
            return default
        try:
            return Decimal(str(value))
        except (ValueError, TypeError):
            self.logger.warning(f"Could not convert {value} to Decimal, using default")
            return default

    def _safe_get(self, data: dict[str, Any], key: str, default: Any = None) -> Any:
        """Safely get value from dictionary with nested key support."""
        try:
            keys = key.split('.')
            result = data
            for k in keys:
                result = result[k]
            return result
        except (KeyError, TypeError):
            return default


class PositionFormatter(BaseFormatter):
    """
    Formats position data with P&L calculations and risk metrics.

    Transforms raw position data into comprehensive summaries including:
    - Current market value and unrealized P&L
    - Position size and average cost basis
    - Risk metrics and exposure calculations
    - Performance indicators and percentages
    """

    def _validate_input(self, data: Any) -> bool:
        """Validate position data structure."""
        if not isinstance(data, dict):
            return False
        # Handle both single position and API response with Data array
        if 'Data' in data:
            return isinstance(data['Data'], list) and len(data['Data']) > 0
        return 'NetPositionId' in data or 'PositionBase' in data

    async def _format_data(self, data: dict[str, Any]) -> dict[str, Any]:
        """Format position data with comprehensive metrics."""
        # Handle API response with Data array
        if 'Data' in data:
            positions_list = data['Data']
            if not positions_list:
                return {"positions": [], "count": 0}
            
            # Format all positions
            formatted_positions = []
            for position in positions_list:
                formatted_position = await self._format_single_position(position)
                formatted_positions.append(formatted_position)
            
            # Calculate portfolio summary
            portfolio_summary = self._calculate_portfolio_summary(formatted_positions)
            
            result = {
                "portfolio_summary": portfolio_summary,
                "positions": formatted_positions,
                "count": len(formatted_positions),
                "mock_data_notice": self._safe_get(data, '_mock_data_notice')
            }
            
            return result
        
        # Single position
        return await self._format_single_position(data)
    
    async def _format_single_position(self, data: dict[str, Any]) -> dict[str, Any]:
        """Format a single position with comprehensive metrics."""
        # Extract core position information
        position_id = self._safe_get(data, 'NetPositionId')
        instrument = self._safe_get(data, 'DisplayAndFormat.Description', 'Unknown')
        symbol = self._safe_get(data, 'DisplayAndFormat.Symbol', 'N/A')

        # Position sizing
        position_size = self._safe_decimal(self._safe_get(data, 'NetPositionBase'))
        market_value = self._safe_decimal(self._safe_get(data, 'MarketValue'))

        # P&L calculations
        unrealized_pnl = self._safe_decimal(self._safe_get(data, 'UnrealizedPositionProfitLoss'))
        pnl_percentage = Decimal('0')
        if market_value and market_value != 0:
            pnl_percentage = (unrealized_pnl / market_value) * Decimal('100')

        # Risk and exposure
        exposure = self._safe_decimal(self._safe_get(data, 'Exposure'))
        currency = self._safe_get(data, 'DisplayAndFormat.Currency', 'USD')

        # Get status indicators
        direction = "📈 Long" if position_size > 0 else "📉 Short" if position_size < 0 else "➖ Flat"
        pnl_status = "🟢 Profitable" if unrealized_pnl > 0 else "🔴 Loss" if unrealized_pnl < 0 else "⚪ Breakeven"
        risk_category = self._categorize_risk(pnl_percentage)
        risk_indicator = "🔴" if "High Risk" in risk_category else "🟡" if "Medium" in risk_category else "🟢"
        
        return {
            "📌 position_summary": {
                "id": position_id,
                "instrument": instrument,
                "symbol": symbol,
                "currency": currency,
            },
            "📊 position_details": {
                "size": float(position_size),
                "market_value": float(market_value),
                "exposure": float(exposure),
                "direction": direction,
            },
            "💰 performance": {
                "unrealized_pnl": float(unrealized_pnl),
                "pnl_percentage": float(pnl_percentage.quantize(Decimal('0.01'))),
                "status": pnl_status,
                "pnl_visual": self._create_pnl_bar(pnl_percentage),
            },
            "⚠️ risk_metrics": {
                "exposure_amount": float(exposure),
                "position_currency": currency,
                "risk_category": f"{risk_indicator} {risk_category}",
            }
        }

    def _categorize_risk(self, pnl_percentage: Decimal) -> str:
        """Categorize position risk based on P&L percentage."""
        if pnl_percentage <= -10:
            return "High Risk"
        elif pnl_percentage <= -5:
            return "Medium Risk"
        elif pnl_percentage >= 10:
            return "High Reward"
        elif pnl_percentage >= 5:
            return "Medium Reward"
        else:
            return "Low Risk"
    
    def _create_pnl_bar(self, pnl_percentage: Decimal) -> str:
        """Create a visual P&L bar showing gain/loss magnitude."""
        if pnl_percentage == 0:
            return "━━━━━━━━━━ (0.0%)"
        
        # Scale: each block represents 2%
        abs_pnl = abs(pnl_percentage)
        blocks = min(int(abs_pnl / 2), 10)  # Max 10 blocks
        
        if pnl_percentage > 0:
            bar = "🟢" * blocks + "⬜" * (10 - blocks)
            return f"{bar} (+{float(pnl_percentage):.2f}%)"
        else:
            bar = "🔴" * blocks + "⬜" * (10 - blocks)
            return f"{bar} ({float(pnl_percentage):.2f}%)"
    
    def _calculate_portfolio_summary(self, positions: list[dict[str, Any]]) -> dict[str, Any]:
        """Calculate portfolio-wide summary statistics."""
        total_market_value = Decimal('0')
        total_pnl = Decimal('0')
        total_exposure = Decimal('0')
        profitable_positions = 0
        losing_positions = 0
        
        for position in positions:
            market_value = Decimal(str(position['📊 position_details']['market_value']))
            pnl = Decimal(str(position['💰 performance']['unrealized_pnl']))
            exposure = Decimal(str(position['📊 position_details']['exposure']))
            
            total_market_value += market_value
            total_pnl += pnl
            total_exposure += exposure
            
            if pnl > 0:
                profitable_positions += 1
            elif pnl < 0:
                losing_positions += 1
        
        # Calculate portfolio P&L percentage
        portfolio_pnl_pct = Decimal('0')
        if total_market_value and total_market_value != 0:
            portfolio_pnl_pct = (total_pnl / total_market_value) * Decimal('100')
        
        # Win rate
        total_positions = len(positions)
        win_rate = Decimal('0')
        if total_positions > 0:
            win_rate = (Decimal(profitable_positions) / Decimal(total_positions)) * Decimal('100')
        
        return {
            "total_positions": total_positions,
            "total_market_value": float(total_market_value),
            "total_unrealized_pnl": float(total_pnl),
            "portfolio_pnl_percentage": float(portfolio_pnl_pct.quantize(Decimal('0.01'))),
            "total_exposure": float(total_exposure),
            "performance_breakdown": {
                "profitable_positions": profitable_positions,
                "losing_positions": losing_positions,
                "breakeven_positions": total_positions - profitable_positions - losing_positions,
                "win_rate_percentage": float(win_rate.quantize(Decimal('0.01')))
            },
            "status": "🟢 Profitable" if total_pnl > 0 else "🔴 Losing" if total_pnl < 0 else "⚪ Breakeven",
            "pnl_visual": self._create_pnl_bar(portfolio_pnl_pct)
        }


class AccountSummaryFormatter(BaseFormatter):
    """
    Formats account summary with balance breakdowns and performance.

    Provides comprehensive account overview including:
    - Available cash and buying power
    - Total equity and margin utilization
    - Performance metrics and portfolio allocation
    - Risk exposure and compliance status
    """

    def _validate_input(self, data: Any) -> bool:
        """Validate account summary data structure."""
        if not isinstance(data, dict):
            return False
        # Account data is typically a single object, not an array
        return 'TotalValue' in data or 'CashBalance' in data or 'AccountKey' in data

    async def _format_data(self, data: dict[str, Any]) -> dict[str, Any]:
        """Format account summary with detailed breakdowns."""
        # Add mock data notice if present
        mock_notice = self._safe_get(data, '_mock_data_notice')
        
        # Core balance information
        total_value = self._safe_decimal(self._safe_get(data, 'TotalValue'))
        cash_balance = self._safe_decimal(self._safe_get(data, 'CashBalance'))
        securities_value = self._safe_decimal(self._safe_get(data, 'SecuritiesValue'))

        # Margin and buying power
        margin_available = self._safe_decimal(self._safe_get(data, 'MarginAvailable'))
        margin_used = self._safe_decimal(self._safe_get(data, 'MarginUsed'))
        buying_power = self._safe_decimal(self._safe_get(data, 'BuyingPower'))

        # Calculate utilization percentages
        margin_utilization = Decimal('0')
        if margin_available and (margin_used + margin_available) != 0:
            margin_utilization = (margin_used / (margin_used + margin_available)) * Decimal('100')

        # Portfolio allocation
        cash_percentage = Decimal('0')
        securities_percentage = Decimal('0')
        if total_value and total_value != 0:
            cash_percentage = (cash_balance / total_value) * Decimal('100')
            securities_percentage = (securities_value / total_value) * Decimal('100')

        # Get status indicators
        margin_status = self._get_margin_status(margin_utilization)
        overall_risk = self._assess_account_risk(margin_utilization, cash_percentage)
        diversification = self._assess_diversification(cash_percentage, securities_percentage)
        
        result = {
            "💰 account_overview": {
                "total_value": float(total_value),
                "currency": self._safe_get(data, 'Currency', 'USD'),
                "account_status": "✅ Active",
            },
            "📊 balance_breakdown": {
                "cash_balance": float(cash_balance),
                "securities_value": float(securities_value),
                "cash_percentage": float(cash_percentage.quantize(Decimal('0.01'))),
                "securities_percentage": float(securities_percentage.quantize(Decimal('0.01'))),
                "allocation_visual": self._create_allocation_bar(cash_percentage, securities_percentage),
            },
            "⚡ buying_power": {
                "available": float(buying_power),
                "status": "🟢 High" if buying_power > (total_value * Decimal('0.5')) else "🟡 Moderate" if buying_power > (total_value * Decimal('0.2')) else "🔴 Low",
                "as_percentage_of_portfolio": float((buying_power / total_value * Decimal('100')).quantize(Decimal('0.01'))) if total_value > 0 else 0.0,
            },
            "📈 margin_details": {
                "margin_available": float(margin_available),
                "margin_used": float(margin_used),
                "utilization_percentage": float(margin_utilization.quantize(Decimal('0.01'))),
                "utilization_status": f"{'🔴' if margin_utilization >= 80 else '🟡' if margin_utilization >= 50 else '🟢'} {margin_status}",
            },
            "🎯 risk_assessment": {
                "overall_risk": f"{'🔴' if 'High' in overall_risk else '🟡' if 'Medium' in overall_risk else '🟢'} {overall_risk}",
                "diversification": f"{'⚖️' if diversification == 'Balanced' else '💵' if 'Cash' in diversification else '📊'} {diversification}",
                "recommendations": self._get_recommendations(margin_utilization, cash_percentage),
            }
        }
        
        # Add mock data notice if present
        if mock_notice:
            result["⚠️ notice"] = mock_notice
            
        return result

    def _get_margin_status(self, utilization: Decimal) -> str:
        """Get margin utilization status."""
        if utilization >= 80:
            return "High Utilization"
        elif utilization >= 50:
            return "Moderate Utilization"
        elif utilization >= 20:
            return "Low Utilization"
        else:
            return "Minimal Utilization"

    def _assess_account_risk(self, margin_util: Decimal, cash_pct: Decimal) -> str:
        """Assess overall account risk level."""
        if margin_util >= 70 or cash_pct <= 5:
            return "High Risk"
        elif margin_util >= 40 or cash_pct <= 15:
            return "Medium Risk"
        else:
            return "Low Risk"

    def _assess_diversification(self, cash_pct: Decimal, securities_pct: Decimal) -> str:
        """Assess portfolio diversification."""
        if cash_pct >= 50:
            return "Cash Heavy"
        elif securities_pct >= 90:
            return "Fully Invested"
        else:
            return "Balanced"

    def _get_recommendations(self, margin_util: Decimal, cash_pct: Decimal) -> list[str]:
        """Generate account recommendations."""
        recommendations = []

        if margin_util >= 80:
            recommendations.append("⚠️ Consider reducing margin utilization")

        if cash_pct <= 5:
            recommendations.append("⚠️ Consider maintaining higher cash reserves")
        elif cash_pct >= 40:
            recommendations.append("💡 Consider deploying excess cash")

        if not recommendations:
            recommendations.append("✅ Account appears well-balanced")

        return recommendations
    
    def _create_allocation_bar(self, cash_pct: Decimal, securities_pct: Decimal) -> str:
        """Create a visual allocation bar."""
        # Create a 20-character bar
        cash_blocks = int(cash_pct / 5)  # Each block represents 5%
        securities_blocks = int(securities_pct / 5)
        
        cash_bar = "💵" * cash_blocks
        securities_bar = "📊" * securities_blocks
        remaining = 20 - cash_blocks - securities_blocks
        empty_bar = "⬜" * remaining
        
        return f"{cash_bar}{securities_bar}{empty_bar} (Cash: {float(cash_pct):.1f}% | Securities: {float(securities_pct):.1f}%)"


class InstrumentFormatter(BaseFormatter):
    """
    Formats instrument search results with detailed specifications.

    Transforms instrument data into comprehensive summaries including:
    - Basic instrument identification and classification
    - Trading specifications and market details
    - Risk characteristics and contract specifications
    - Availability and trading hours information
    """

    def _validate_input(self, data: Any) -> bool:
        """Validate instrument data structure."""
        if isinstance(data, list):
            return len(data) > 0 and isinstance(data[0], dict)
        elif isinstance(data, dict):
            # Handle API response with Data array
            if 'Data' in data:
                return isinstance(data['Data'], list) and len(data['Data']) > 0
            return 'Identifier' in data or 'Symbol' in data
        return False

    async def _format_data(self, data: Union[dict[str, Any], list[dict[str, Any]]]) -> dict[str, Any]:
        """Format instrument data with detailed specifications."""
        mock_notice = None
        
        # Handle API response with Data array
        if isinstance(data, dict) and 'Data' in data:
            instruments = data['Data']
            mock_notice = self._safe_get(data, '_mock_data_notice')
            result_type = "search_results"
        # Handle both single instrument and list of instruments
        elif isinstance(data, list):
            instruments = data
            result_type = "search_results"
        else:
            instruments = [data]
            result_type = "single_instrument"

        formatted_instruments = []
        for instrument in instruments:
            formatted_instrument = await self._format_single_instrument(instrument)
            formatted_instruments.append(formatted_instrument)

        result = {
            "result_type": result_type,
            "count": len(formatted_instruments),
            "instruments": formatted_instruments,
        }
        
        if mock_notice:
            result["mock_data_notice"] = mock_notice
            
        return result

    async def _format_single_instrument(self, instrument: dict[str, Any]) -> dict[str, Any]:
        """Format a single instrument with full details."""
        # Basic identification
        identifier = self._safe_get(instrument, 'Identifier')
        symbol = self._safe_get(instrument, 'Symbol', 'N/A')
        description = self._safe_get(instrument, 'Description', 'Unknown Instrument')

        # Classification
        asset_type = self._safe_get(instrument, 'AssetType', 'Unknown')
        exchange = self._safe_get(instrument, 'ExchangeId', 'Unknown')
        currency = self._safe_get(instrument, 'CurrencyCode', 'USD')

        # Trading specifications
        tick_size = self._safe_decimal(self._safe_get(instrument, 'TickSize'))
        lot_size = self._safe_decimal(self._safe_get(instrument, 'LotSize', 1))

        # Get asset type icon
        asset_icon = self._get_asset_icon(asset_type)
        trading_status = self._get_trading_status(instrument)
        status_indicator = "✅" if "Available" in trading_status else "⛔"
        
        return {
            "🏷️ identification": {
                "identifier": identifier,
                "symbol": f"{asset_icon} {symbol}",
                "description": description,
                "isin": self._safe_get(instrument, 'Isin'),
            },
            "📂 classification": {
                "asset_type": asset_type,
                "exchange": exchange,
                "currency": currency,
                "sector": self._safe_get(instrument, 'Sector'),
                "country": self._safe_get(instrument, 'Country'),
            },
            "⚙️ trading_specs": {
                "tick_size": float(tick_size),
                "lot_size": float(lot_size),
                "minimum_trade_size": float(lot_size),
                "tradable": f"{status_indicator} {trading_status}",
            },
            "🕐 market_info": {
                "session": self._get_market_session(instrument),
                "last_updated": datetime.utcnow().isoformat(),
            }
        }

    def _get_asset_icon(self, asset_type: str) -> str:
        """Get emoji icon for asset type."""
        icons = {
            "Stock": "📈",
            "FxSpot": "💱",
            "CfdOnStock": "📊",
            "CfdOnIndex": "📉",
            "Bond": "💵",
            "Option": "🎯",
            "Future": "🔮",
            "Etf": "📦",
            "Index": "📊"
        }
        return icons.get(asset_type, "💼")
    
    def _get_trading_status(self, instrument: dict[str, Any]) -> str:
        """Determine trading status from instrument data."""
        if not self._safe_get(instrument, 'IsTradable', True):
            return "Not Tradable"
        return "Available"

    def _get_market_session(self, instrument: dict[str, Any]) -> str:
        """Determine current market session."""
        # This would ideally use real market hours data
        return "Regular Hours"  # Simplified for now


class QuoteFormatter(BaseFormatter):
    """
    Formats real-time quotes with bid/ask spreads and market indicators.

    Transforms quote data into comprehensive market summaries including:
    - Current bid/ask prices and spread analysis
    - Price movement and volatility indicators
    - Volume and liquidity metrics
    - Market depth and order book insights
    """

    def _validate_input(self, data: Any) -> bool:
        """Validate quote data structure."""
        if not isinstance(data, dict):
            return False
        return 'Bid' in data or 'Ask' in data or 'LastPrice' in data

    async def _format_data(self, data: dict[str, Any]) -> dict[str, Any]:
        """Format quote data with comprehensive market analysis."""
        # Get mock notice if present
        mock_notice = self._safe_get(data, '_mock_data_notice')
        
        # Core price data
        bid = self._safe_decimal(self._safe_get(data, 'Bid'))
        ask = self._safe_decimal(self._safe_get(data, 'Ask'))
        last_price = self._safe_decimal(self._safe_get(data, 'LastPrice'))

        # Calculate spread metrics
        spread = ask - bid if bid and ask else Decimal('0')
        mid_price = (bid + ask) / Decimal('2') if bid and ask else last_price
        spread_percentage = Decimal('0')
        if mid_price and mid_price != 0:
            spread_percentage = (spread / mid_price) * Decimal('100')

        # Volume and activity
        volume = self._safe_decimal(self._safe_get(data, 'Volume'))
        high = self._safe_decimal(self._safe_get(data, 'High'))
        low = self._safe_decimal(self._safe_get(data, 'Low'))

        # Price movement analysis
        price_change = self._safe_decimal(self._safe_get(data, 'PriceChange'))
        change_percentage = self._safe_decimal(self._safe_get(data, 'PriceChangePercentage'))

        # Get visual indicators
        direction_icon = "📈" if price_change > 0 else "📉" if price_change < 0 else "➖"
        spread_quality = self._assess_spread_quality(spread_percentage)
        spread_icon = "🟢" if "Excellent" in spread_quality or "Good" in spread_quality else "🟡" if "Fair" in spread_quality else "🔴"
        momentum = self._assess_momentum(change_percentage)
        momentum_icon = "🚀" if "Strong" in momentum else "💨" if "Moderate" in momentum else "🐌"
        
        result = {
            "📊 quote_summary": {
                "symbol": self._safe_get(data, 'DisplayAndFormat.Symbol', 'N/A'),
                "description": self._safe_get(data, 'DisplayAndFormat.Description', 'Unknown'),
                "currency": self._safe_get(data, 'DisplayAndFormat.Currency', 'USD'),
                "quote_time": self._safe_get(data, 'PriceDateTime', datetime.utcnow().isoformat()),
            },
            "💵 current_prices": {
                "bid": float(bid),
                "ask": float(ask),
                "last": float(last_price),
                "mid": float(mid_price),
                "spread": float(spread),
            },
            "💧 spread_analysis": {
                "spread_percentage": float(spread_percentage.quantize(Decimal('0.0001'))),
                "quality": f"{spread_icon} {spread_quality}",
                "liquidity": self._assess_liquidity(spread_percentage, volume),
                "tradability": "Good for trading" if spread_percentage <= Decimal('0.25') else "Caution: wide spread",
            },
            "📈 price_movement": {
                "change_amount": float(price_change),
                "change_percentage": float(change_percentage),
                "direction": f"{direction_icon} {'Up' if price_change > 0 else 'Down' if price_change < 0 else 'Unchanged'}",
                "momentum": f"{momentum_icon} {momentum}",
                "movement_visual": self._create_price_movement_bar(change_percentage),
            },
            "📊 daily_range": {
                "high": float(high),
                "low": float(low),
                "current": float(last_price),
                "range_position": f"{self._calculate_range_percentage(high, low, last_price):.1f}%",
                "range_visual": self._create_range_bar(high, low, last_price),
            },
            "📦 market_activity": {
                "volume": float(volume),
                "activity_level": self._assess_activity_level(volume),
                "market_sentiment": self._assess_sentiment(price_change, volume),
            }
        }
        
        if mock_notice:
            result["⚠️ notice"] = mock_notice
            
        return result

    def _assess_spread_quality(self, spread_pct: Decimal) -> str:
        """Assess spread quality for trading."""
        if spread_pct <= Decimal('0.1'):
            return "Excellent"
        elif spread_pct <= Decimal('0.25'):
            return "Good"
        elif spread_pct <= Decimal('0.5'):
            return "Fair"
        else:
            return "Wide"

    def _assess_liquidity(self, spread_pct: Decimal, volume: Decimal) -> str:
        """Assess market liquidity."""
        if spread_pct <= Decimal('0.1') and volume >= Decimal('10000'):
            return "High Liquidity"
        elif spread_pct <= Decimal('0.25') and volume >= Decimal('1000'):
            return "Medium Liquidity"
        else:
            return "Low Liquidity"

    def _assess_momentum(self, change_pct: Decimal) -> str:
        """Assess price momentum."""
        abs_change = abs(change_pct)
        if abs_change >= Decimal('5'):
            return "Strong"
        elif abs_change >= Decimal('2'):
            return "Moderate"
        elif abs_change >= Decimal('0.5'):
            return "Weak"
        else:
            return "Minimal"

    def _calculate_range_percentage(self, high: Decimal, low: Decimal, current: Decimal) -> float:
        """Calculate position within daily range."""
        if high == low:
            return 50.0  # Middle if no range

        range_position = ((current - low) / (high - low)) * Decimal('100')
        return float(range_position.quantize(Decimal('0.1')))

    def _assess_activity_level(self, volume: Decimal) -> str:
        """Assess trading activity level."""
        if volume >= Decimal('100000'):
            return "Very High"
        elif volume >= Decimal('10000'):
            return "High"
        elif volume >= Decimal('1000'):
            return "Medium"
        elif volume >= Decimal('100'):
            return "Low"
        else:
            return "Very Low"

    def _assess_sentiment(self, price_change: Decimal, volume: Decimal) -> str:
        """Assess market sentiment."""
        if price_change > 0 and volume >= Decimal('1000'):
            return "🐂 Bullish"
        elif price_change < 0 and volume >= Decimal('1000'):
            return "🐻 Bearish"
        elif abs(price_change) <= Decimal('0.1'):
            return "😐 Neutral"
        else:
            return "🔀 Mixed"
    
    def _create_price_movement_bar(self, change_pct: Decimal) -> str:
        """Create visual bar showing price movement direction and magnitude."""
        if change_pct == 0:
            return "━━━━━━━━━━ (0.0%)"
        
        # Scale: each block represents 1%
        abs_change = abs(change_pct)
        blocks = min(int(abs_change), 10)  # Max 10 blocks
        
        if change_pct > 0:
            bar = "🟩" * blocks + "⬜" * (10 - blocks)
            return f"{bar} (+{float(change_pct):.2f}%)"
        else:
            bar = "🟥" * blocks + "⬜" * (10 - blocks)
            return f"{bar} ({float(change_pct):.2f}%)"
    
    def _create_range_bar(self, high: Decimal, low: Decimal, current: Decimal) -> str:
        """Create visual bar showing position within daily range."""
        if high == low:
            return "━━━━━⬤━━━━━ (Middle)"
        
        # Calculate position (0-10 scale)
        range_size = high - low
        position_from_low = current - low
        position_blocks = int((position_from_low / range_size) * Decimal('10'))
        position_blocks = max(0, min(10, position_blocks))  # Clamp to 0-10
        
        bar = "━" * position_blocks + "⬤" + "━" * (10 - position_blocks)
        
        # Add labels
        position_label = ""
        if position_blocks <= 2:
            position_label = " (Near Low)"
        elif position_blocks >= 8:
            position_label = " (Near High)"
        else:
            position_label = " (Mid-Range)"
        
        return f"{bar}{position_label}"


class ErrorFormatter(BaseFormatter):
    """
    Formats error responses with actionable guidance.

    Transforms API error responses into user-friendly messages with:
    - Clear error descriptions and root causes
    - Actionable steps for resolution
    - Contact information and escalation paths
    - Context-aware guidance based on error type
    """

    def _validate_input(self, data: Any) -> bool:
        """Validate error data structure."""
        if not isinstance(data, dict):
            return False
        return 'ErrorCode' in data or 'Message' in data or 'error' in data

    async def _format_data(self, data: dict[str, Any]) -> dict[str, Any]:
        """Format error data with actionable guidance."""
        # Extract error information
        error_code = self._safe_get(data, 'ErrorCode') or self._safe_get(data, 'code')
        message = self._safe_get(data, 'Message') or self._safe_get(data, 'message') or self._safe_get(data, 'error')
        details = self._safe_get(data, 'Details') or self._safe_get(data, 'details')

        # Categorize error
        error_category = self._categorize_error(error_code, message)
        severity = self._assess_severity(error_code, error_category)

        # Generate actionable guidance
        guidance = self._generate_guidance(error_code, error_category, message)

        return {
            "error_summary": {
                "code": error_code,
                "message": message,
                "category": error_category,
                "severity": severity,
                "timestamp": datetime.utcnow().isoformat(),
            },
            "error_details": {
                "description": self._get_user_friendly_description(error_code, message),
                "technical_details": details or message,
                "affected_operation": self._identify_operation(data),
            },
            "resolution_guidance": {
                "immediate_actions": guidance.get("immediate", []),
                "next_steps": guidance.get("next_steps", []),
                "prevention_tips": guidance.get("prevention", []),
            },
            "support_info": {
                "can_retry": self._can_retry(error_code, error_category),
                "escalation_needed": severity in ["High", "Critical"],
                "documentation_links": self._get_documentation_links(error_category),
            }
        }

    def _categorize_error(self, error_code: Optional[str], message: Optional[str]) -> str:
        """Categorize error type for appropriate handling."""
        if not error_code and not message:
            return "Unknown"

        error_text = f"{error_code or ''} {message or ''}".lower()

        if any(term in error_text for term in ['auth', 'token', 'credential', 'unauthorized']):
            return "Authentication"
        elif any(term in error_text for term in ['rate', 'limit', 'throttle', 'quota']):
            return "Rate Limiting"
        elif any(term in error_text for term in ['network', 'connection', 'timeout']):
            return "Network"
        elif any(term in error_text for term in ['invalid', 'parameter', 'validation']):
            return "Validation"
        elif any(term in error_text for term in ['permission', 'access', 'forbidden']):
            return "Authorization"
        elif any(term in error_text for term in ['market', 'trading', 'instrument']):
            return "Market Data"
        else:
            return "General"

    def _assess_severity(self, error_code: Optional[str], category: str) -> str:
        """Assess error severity level."""
        if category == "Authentication":
            return "High"
        elif category in ["Rate Limiting", "Network"]:
            return "Medium"
        elif category in ["Validation", "Market Data"]:
            return "Low"
        elif category == "Authorization":
            return "High"
        else:
            return "Medium"

    def _generate_guidance(self, error_code: Optional[str], category: str, message: Optional[str]) -> dict[str, list[str]]:
        """Generate actionable guidance based on error type."""
        guidance: dict[str, list[str]] = {
            "immediate": [],
            "next_steps": [],
            "prevention": []
        }

        if category == "Authentication":
            guidance["immediate"] = [
                "Verify your API credentials are correct",
                "Check if your token has expired",
                "Ensure you're using the correct authentication method"
            ]
            guidance["next_steps"] = [
                "Regenerate API token if needed",
                "Review authentication configuration",
                "Contact support if credentials are correct"
            ]
            guidance["prevention"] = [
                "Set up token expiry notifications",
                "Use automated token refresh",
                "Store credentials securely"
            ]

        elif category == "Rate Limiting":
            guidance["immediate"] = [
                "Reduce request frequency",
                "Wait before retrying",
                "Check current rate limit status"
            ]
            guidance["next_steps"] = [
                "Implement exponential backoff",
                "Review API usage patterns",
                "Consider upgrading API tier"
            ]
            guidance["prevention"] = [
                "Implement request queuing",
                "Monitor API usage",
                "Cache frequently requested data"
            ]

        elif category == "Network":
            guidance["immediate"] = [
                "Check internet connection",
                "Retry the request",
                "Verify API endpoint availability"
            ]
            guidance["next_steps"] = [
                "Check for service outages",
                "Test with different network",
                "Review firewall settings"
            ]
            guidance["prevention"] = [
                "Implement retry logic",
                "Monitor service status",
                "Have backup connectivity"
            ]

        elif category == "Validation":
            guidance["immediate"] = [
                "Review request parameters",
                "Check data format requirements",
                "Validate input values"
            ]
            guidance["next_steps"] = [
                "Consult API documentation",
                "Test with known good values",
                "Review error message details"
            ]
            guidance["prevention"] = [
                "Implement input validation",
                "Use API schema validation",
                "Test edge cases"
            ]

        else:
            guidance["immediate"] = [
                "Review the error message carefully",
                "Check recent changes to your setup",
                "Try the operation again"
            ]
            guidance["next_steps"] = [
                "Consult documentation",
                "Check service status",
                "Contact support with details"
            ]
            guidance["prevention"] = [
                "Monitor for similar issues",
                "Keep dependencies updated",
                "Review best practices"
            ]

        return guidance

    def _get_user_friendly_description(self, error_code: Optional[str], message: Optional[str]) -> str:
        """Convert technical error to user-friendly description."""
        if not message:
            return "An unexpected error occurred"

        # Common error patterns and their user-friendly translations
        friendly_messages = {
            "unauthorized": "Your credentials are invalid or expired",
            "forbidden": "You don't have permission for this operation",
            "rate_limit": "Too many requests - please wait before trying again",
            "invalid_parameter": "One or more request parameters are invalid",
            "not_found": "The requested resource could not be found",
            "timeout": "The request took too long to complete",
            "server_error": "A server error occurred - please try again later",
        }

        message_lower = message.lower()
        for pattern, friendly in friendly_messages.items():
            if pattern in message_lower:
                return friendly

        return message  # Return original if no pattern matches

    def _identify_operation(self, data: dict[str, Any]) -> str:
        """Identify the operation that failed."""
        # Try to extract operation context from error data
        if 'url' in data:
            url = data['url']
            if '/positions' in url:
                return "Position Management"
            elif '/accounts' in url:
                return "Account Information"
            elif '/instruments' in url:
                return "Instrument Search"
            elif '/quotes' in url:
                return "Market Data"
            elif '/orders' in url:
                return "Order Management"

        return "Unknown Operation"

    def _can_retry(self, error_code: Optional[str], category: str) -> bool:
        """Determine if the operation can be retried."""
        non_retryable_categories = ["Authentication", "Authorization", "Validation"]
        return category not in non_retryable_categories

    def _get_documentation_links(self, category: str) -> list[str]:
        """Get relevant documentation links for error category."""
        base_docs = "https://www.developer.saxo/openapi/learn"

        links = {
            "Authentication": [f"{base_docs}/authentication"],
            "Rate Limiting": [f"{base_docs}/rate-limiting"],
            "Network": [f"{base_docs}/connectivity"],
            "Validation": [f"{base_docs}/api-reference"],
            "Authorization": [f"{base_docs}/permissions"],
            "Market Data": [f"{base_docs}/market-data"],
        }

        return links.get(category, [f"{base_docs}/error-handling"])


class ResponseFormatterFactory:
    """
    Factory for creating appropriate response formatters.

    Provides centralized formatter creation with automatic type detection
    and configuration-based customization for different response types.
    """

    _formatters = {
        "positions": PositionFormatter,
        "position": PositionFormatter,
        "account": AccountSummaryFormatter,
        "account_summary": AccountSummaryFormatter,
        "instruments": InstrumentFormatter,
        "instrument": InstrumentFormatter,
        "quotes": QuoteFormatter,
        "quote": QuoteFormatter,
        "error": ErrorFormatter,
        "errors": ErrorFormatter,
    }

    @classmethod
    def get_formatter(cls, formatter_type: str) -> BaseFormatter:
        """
        Get formatter instance for specified type.

        Args:
            formatter_type: Type of formatter needed

        Returns:
            Appropriate formatter instance

        Raises:
            FormatterError: If formatter type not found
        """
        formatter_class = cls._formatters.get(formatter_type.lower())
        if not formatter_class:
            available = ", ".join(cls._formatters.keys())
            raise FormatterError(f"Unknown formatter type: {formatter_type}. Available: {available}")

        return formatter_class()

    @classmethod
    def detect_formatter_type(cls, data: Any) -> str:
        """
        Auto-detect appropriate formatter type from data structure.

        Args:
            data: API response data to analyze

        Returns:
            Detected formatter type
        """
        if not isinstance(data, dict):
            return "error"

        # Check for error indicators first
        if any(key in data for key in ['ErrorCode', 'Message', 'error', 'code']):
            return "error"

        # Check for specific data types
        if 'NetPositionId' in data or 'PositionBase' in data:
            return "positions"
        elif 'TotalValue' in data or 'CashBalance' in data:
            return "account"
        elif 'Identifier' in data or 'Symbol' in data:
            return "instruments"
        elif 'Bid' in data or 'Ask' in data or 'LastPrice' in data:
            return "quotes"

        # Default to error formatter for unknown structures
        return "error"

    @classmethod
    async def format_response(cls, data: Any, formatter_type: Optional[str] = None) -> dict[str, Any]:
        """
        Format response with automatic type detection.

        Args:
            data: API response data
            formatter_type: Optional explicit formatter type

        Returns:
            Formatted response
        """
        if not formatter_type:
            formatter_type = cls.detect_formatter_type(data)

        formatter = cls.get_formatter(formatter_type)
        return await formatter.format(data)
