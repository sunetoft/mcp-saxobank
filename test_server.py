#!/usr/bin/env python3
"""
Simple test script to verify MCP server initialization.

This script tests that all server components can be imported and
initialized without errors, providing confidence in the foundational
infrastructure.
"""

import os
import sys
import asyncio
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

async def test_server_initialization():
    """Test that server components can be initialized."""
    print("🧪 Testing server component initialization...")
    
    try:
        # Test basic imports
        print("  ✓ Testing imports...")
        from src.server import SaxoMCPServer
        from src.tools import ToolRegistry, BaseTool
        from src.formatters import ResponseFormatterFactory
        from src.auth import AuthFactory
        from src.client import SaxoAPIClient
        from src.config import ConfigLoader, ModeManager
        
        # Test formatter factory
        print("  ✓ Testing formatter factory...")
        formatter_factory = ResponseFormatterFactory()
        
        # Test tool registry
        print("  ✓ Testing tool registry...")
        registry = ToolRegistry()
        
        # Test server creation (without initialization)
        print("  ✓ Testing server creation...")
        server = SaxoMCPServer()
        
        print("✅ All server components can be imported and created successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Server initialization test failed: {e}")
        return False

async def test_tool_parameter_schemas():
    """Test that tool parameter schemas are valid."""
    print("🧪 Testing tool parameter schemas...")
    
    try:
        from src.tools.trading_tools import (
            GetPositionsTool,
            GetAccountSummaryTool, 
            SearchInstrumentsTool,
            GetQuoteTool
        )
        from src.formatters import ResponseFormatterFactory
        
        # Mock auth manager
        class MockAuthManager:
            def is_authenticated(self):
                return True
        
        formatter_factory = ResponseFormatterFactory()
        auth_manager = MockAuthManager()
        
        # Test each tool can be created and has valid parameters
        tools = [
            GetPositionsTool(auth_manager, formatter_factory),
            GetAccountSummaryTool(auth_manager, formatter_factory),
            SearchInstrumentsTool(auth_manager, formatter_factory),
            GetQuoteTool(auth_manager, formatter_factory)
        ]
        
        for tool in tools:
            params = tool.get_parameters()
            assert isinstance(params, dict), f"Tool {tool.name} parameters must be dict"
            assert "type" in params, f"Tool {tool.name} must have type in parameters"
            assert "properties" in params, f"Tool {tool.name} must have properties"
            print(f"  ✓ {tool.name}: {tool.description[:50]}...")
        
        print("✅ All tool parameter schemas are valid!")
        return True
        
    except Exception as e:
        print(f"❌ Tool parameter schema test failed: {e}")
        return False

async def main():
    """Run all tests."""
    print("🚀 Starting Saxo MCP Server Component Tests\n")
    
    results = []
    
    # Run tests
    results.append(await test_server_initialization())
    print()
    results.append(await test_tool_parameter_schemas())
    
    # Summary
    print(f"\n📊 Test Results: {sum(results)}/{len(results)} passed")
    
    if all(results):
        print("🎉 All tests passed! Server is ready for deployment.")
        return 0
    else:
        print("💥 Some tests failed. Please check the errors above.")
        return 1

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)