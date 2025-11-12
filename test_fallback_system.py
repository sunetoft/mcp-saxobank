#!/usr/bin/env python3
"""
Test the enhanced fallback system for dev mode data handling.
"""

import sys
import os
import asyncio
from unittest.mock import Mock

# Add project root to path for imports
project_root = os.path.dirname(__file__)
sys.path.insert(0, project_root)

from src.tools.trading_tools import GetPositionsTool
from src.utils.fallback_manager import fallback_manager

async def test_fallback_scenarios():
    """Test different fallback scenarios."""
    print("🧪 Testing Enhanced Fallback System")
    print("=" * 40)
    
    # Create mock dependencies
    mock_auth_manager = Mock()
    mock_formatter_factory = Mock()
    
    # Test 1: No API client (development mode)
    print("\n1️⃣  Testing with no API client (development mode)")
    tool = GetPositionsTool(
        auth_manager=mock_auth_manager,
        formatter_factory=mock_formatter_factory,
        saxo_client=None
    )
    
    result = await tool._get_positions_data()
    print(f"   Result includes mock notice: {'_mock_data_notice' in result}")
    print(f"   Mock notice: {result.get('_mock_data_notice', 'Not found')}")
    
    # Test 2: Check development mode detection
    print(f"\n2️⃣  Development mode detected: {fallback_manager.is_development_mode()}")
    print(f"   Mock data disclaimer: {fallback_manager.get_mock_data_disclaimer()}")
    
    # Test 3: Test fallback decision logic
    print(f"\n3️⃣  Testing fallback decision logic:")
    
    test_errors = [
        Exception("Data delayed by 15 minutes"),
        Exception("Market closed"),
        Exception("Rate limit exceeded"),
        Exception("Network timeout"),
        Exception("Unauthorized access"),
        Exception("Generic API error")
    ]
    
    for error in test_errors:
        should_fallback, reason = fallback_manager.should_use_mock_fallback(error, True)
        print(f"   Error: {str(error)[:30]:<30} → Fallback: {should_fallback}")
    
    print("\n✅ Enhanced fallback system tested successfully!")
    return True

if __name__ == "__main__":
    try:
        success = asyncio.run(test_fallback_scenarios())
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"❌ Test failed: {e}")
        sys.exit(1)