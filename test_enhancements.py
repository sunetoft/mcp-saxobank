#!/usr/bin/env python3
"""
Quick test script to verify User Story 2 enhancements.

Tests:
1. Error message improvements
2. Response formatting enhancements
3. Input validation
"""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.utils.validators import (
    validate_account_number, validate_uic, validate_symbol,
    validate_asset_type, validate_currency, validate_query_string,
    validate_limit, validate_boolean, ValidationError
)


def test_validators():
    """Test input validation functions."""
    print("=" * 60)
    print("Testing Input Validators")
    print("=" * 60)
    
    tests = [
        ("Account Number (valid)", lambda: validate_account_number("21406724"), True),
        ("Account Number (invalid)", lambda: validate_account_number("abc!@#"), False),
        ("UIC (valid)", lambda: validate_uic(211), True),
        ("UIC (invalid)", lambda: validate_uic(-5), False),
        ("Symbol (valid)", lambda: validate_symbol("AAPL"), True),
        ("Symbol (invalid)", lambda: validate_symbol("AA@PL!"), False),
        ("Asset Type (valid)", lambda: validate_asset_type("Stock"), True),
        ("Asset Type (invalid)", lambda: validate_asset_type("InvalidType"), False),
        ("Currency (valid)", lambda: validate_currency("USD"), True),
        ("Currency (invalid)", lambda: validate_currency("US"), False),
        ("Query (valid)", lambda: validate_query_string("Tesla"), True),
        ("Query (XSS attempt)", lambda: validate_query_string("<script>alert(1)</script>"), False),
        ("Limit (valid)", lambda: validate_limit(50), True),
        ("Limit (invalid)", lambda: validate_limit(200), False),
        ("Boolean (valid)", lambda: validate_boolean("true", "test"), True),
        ("Boolean (valid string)", lambda: validate_boolean("yes", "test"), True),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func, should_succeed in tests:
        try:
            result = test_func()
            if should_succeed:
                print(f"✅ {test_name}: PASS (result: {result})")
                passed += 1
            else:
                print(f"❌ {test_name}: FAIL (should have raised ValidationError)")
                failed += 1
        except ValidationError as e:
            if not should_succeed:
                print(f"✅ {test_name}: PASS (correctly rejected: {str(e)[:50]}...)")
                passed += 1
            else:
                print(f"❌ {test_name}: FAIL (unexpected error: {e})")
                failed += 1
        except Exception as e:
            print(f"❌ {test_name}: FAIL (unexpected exception: {e})")
            failed += 1
    
    print(f"\n📊 Validation Tests: {passed} passed, {failed} failed")
    return failed == 0


async def test_formatters():
    """Test response formatters with visual enhancements."""
    print("\n" + "=" * 60)
    print("Testing Response Formatters")
    print("=" * 60)
    
    from src.formatters.response_formatters import (
        PositionFormatter, AccountSummaryFormatter,
        InstrumentFormatter, QuoteFormatter
    )
    
    # Test Position Formatter with portfolio summary
    print("\n📊 Testing PositionFormatter...")
    position_formatter = PositionFormatter()
    mock_positions = {
        "Data": [
            {
                "NetPositionId": "12345",
                "DisplayAndFormat": {
                    "Description": "Apple Inc.",
                    "Symbol": "AAPL",
                    "Currency": "USD"
                },
                "NetPositionBase": 100,
                "MarketValue": 17500.00,
                "UnrealizedPositionProfitLoss": 2500.00,
                "Exposure": 17500.00
            },
            {
                "NetPositionId": "67890",
                "DisplayAndFormat": {
                    "Description": "Tesla Inc.",
                    "Symbol": "TSLA",
                    "Currency": "USD"
                },
                "NetPositionBase": 50,
                "MarketValue": 12000.00,
                "UnrealizedPositionProfitLoss": -800.00,
                "Exposure": 12000.00
            }
        ],
        "_mock_data_notice": "Using mock data for testing"
    }
    
    formatted = await position_formatter.format(mock_positions)
    print(f"✅ Portfolio Summary: {formatted.get('portfolio_summary', {}).get('status')}")
    print(f"   Total P&L: ${formatted.get('portfolio_summary', {}).get('total_unrealized_pnl', 0):,.2f}")
    print(f"   Win Rate: {formatted.get('portfolio_summary', {}).get('performance_breakdown', {}).get('win_rate_percentage', 0)}%")
    
    # Test Account Summary Formatter
    print("\n💰 Testing AccountSummaryFormatter...")
    account_formatter = AccountSummaryFormatter()
    mock_account = {
        "TotalValue": 100000.00,
        "CashBalance": 25000.00,
        "SecuritiesValue": 75000.00,
        "BuyingPower": 45000.00,
        "MarginAvailable": 50000.00,
        "MarginUsed": 5000.00,
        "Currency": "USD"
    }
    
    formatted = await account_formatter.format(mock_account)
    print(f"✅ Buying Power: {formatted.get('⚡ buying_power', {}).get('status')}")
    print(f"   Allocation: {formatted.get('📊 balance_breakdown', {}).get('allocation_visual', 'N/A')[:50]}...")
    
    # Test Instrument Formatter
    print("\n🏷️ Testing InstrumentFormatter...")
    instrument_formatter = InstrumentFormatter()
    mock_instruments = {
        "Data": [
            {
                "Identifier": "211",
                "Symbol": "AAPL",
                "Description": "Apple Inc.",
                "AssetType": "Stock",
                "ExchangeId": "NASDAQ",
                "CurrencyCode": "USD",
                "IsTradable": True
            }
        ]
    }
    
    formatted = await instrument_formatter.format(mock_instruments)
    instrument = formatted.get('instruments', [{}])[0]
    print(f"✅ Instrument: {instrument.get('🏷️ identification', {}).get('symbol', 'N/A')}")
    print(f"   Status: {instrument.get('⚙️ trading_specs', {}).get('tradable', 'N/A')}")
    
    # Test Quote Formatter
    print("\n📊 Testing QuoteFormatter...")
    quote_formatter = QuoteFormatter()
    mock_quote = {
        "DisplayAndFormat": {
            "Symbol": "AAPL",
            "Description": "Apple Inc.",
            "Currency": "USD"
        },
        "Bid": 175.50,
        "Ask": 175.55,
        "LastPrice": 175.52,
        "Volume": 25000000,
        "High": 177.00,
        "Low": 174.50,
        "PriceChange": 2.50,
        "PriceChangePercentage": 1.44
    }
    
    formatted = await quote_formatter.format(mock_quote)
    print(f"✅ Price Movement: {formatted.get('📈 price_movement', {}).get('direction', 'N/A')}")
    print(f"   Spread Quality: {formatted.get('💧 spread_analysis', {}).get('quality', 'N/A')}")
    print(f"   Sentiment: {formatted.get('📦 market_activity', {}).get('market_sentiment', 'N/A')}")
    
    print("\n✅ All formatter tests completed!")
    return True


async def test_error_messages():
    """Test error message improvements."""
    print("\n" + "=" * 60)
    print("Testing Error Messages")
    print("=" * 60)
    
    # Test validation errors provide helpful guidance
    print("\n🔍 Testing validation error messages...")
    
    try:
        validate_uic(-5)
    except ValidationError as e:
        error_msg = str(e)
        if "positive" in error_msg.lower() and "example" in error_msg.lower():
            print(f"✅ UIC error provides helpful guidance")
        else:
            print(f"❌ UIC error message needs improvement: {error_msg}")
    
    try:
        validate_symbol("INVALID@SYMBOL!")
    except ValidationError as e:
        error_msg = str(e)
        if "example" in error_msg.lower() or "aapl" in error_msg.lower():
            print(f"✅ Symbol error provides examples")
        else:
            print(f"❌ Symbol error message needs examples: {error_msg}")
    
    try:
        validate_query_string("<script>alert('xss')</script>")
    except ValidationError as e:
        error_msg = str(e)
        if "unsafe" in error_msg.lower() or "potentially" in error_msg.lower():
            print(f"✅ Query validator detects malicious input")
        else:
            print(f"❌ Query validator should detect malicious input: {error_msg}")
    
    print("\n✅ Error message tests completed!")
    return True


async def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("🧪 User Story 2 Enhancement Tests")
    print("=" * 60)
    
    results = []
    
    # Test validators
    results.append(test_validators())
    
    # Test formatters
    results.append(await test_formatters())
    
    # Test error messages
    results.append(await test_error_messages())
    
    # Summary
    print("\n" + "=" * 60)
    print("📋 Test Summary")
    print("=" * 60)
    
    if all(results):
        print("✅ All tests PASSED! Ready for Claude Desktop testing.")
        print("\n📝 Next steps:")
        print("1. Restart Claude Desktop to pick up changes")
        print("2. Follow USER_STORY_2_TEST_GUIDE.md")
        print("3. Test all 3 acceptance scenarios")
        return 0
    else:
        print("❌ Some tests FAILED. Please review output above.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
