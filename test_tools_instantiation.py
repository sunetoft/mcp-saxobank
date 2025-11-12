#!/usr/bin/env python3
"""
Quick test to verify all trading tools can be instantiated correctly.
"""

import sys
import os

# Add project root to path for imports
project_root = os.path.dirname(__file__)
sys.path.insert(0, project_root)

from src.tools.trading_tools import GetPositionsTool, GetAccountSummaryTool, SearchInstrumentsTool, GetQuoteTool

def test_tool_instantiation():
    """Test that all trading tools can be instantiated without API client."""
    print("🔧 Testing trading tool instantiation...")
    
    try:
        # Create mock auth_manager and formatter_factory
        from unittest.mock import Mock
        
        mock_auth_manager = Mock()
        mock_formatter_factory = Mock()
        
        # Test without API client (mock mode)
        positions_tool = GetPositionsTool(
            auth_manager=mock_auth_manager,
            formatter_factory=mock_formatter_factory
        )
        print("  ✅ GetPositionsTool created successfully")
        
        account_tool = GetAccountSummaryTool(
            auth_manager=mock_auth_manager,
            formatter_factory=mock_formatter_factory
        )
        print("  ✅ GetAccountSummaryTool created successfully")
        
        search_tool = SearchInstrumentsTool(
            auth_manager=mock_auth_manager,
            formatter_factory=mock_formatter_factory
        )
        print("  ✅ SearchInstrumentsTool created successfully")
        
        quote_tool = GetQuoteTool(
            auth_manager=mock_auth_manager,
            formatter_factory=mock_formatter_factory
        )
        print("  ✅ GetQuoteTool created successfully")
        
        print("\n🎉 All trading tools instantiated successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Tool instantiation failed: {e}")
        return False

if __name__ == "__main__":
    success = test_tool_instantiation()
    sys.exit(0 if success else 1)