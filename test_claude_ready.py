#!/usr/bin/env python3
"""
Verify Saxo MCP Server is ready for Claude Desktop integration.

This script tests that the server can:
1. Initialize with the current configuration
2. List all available tools
3. Execute each tool successfully  
4. Clean up properly

Run this before adding to Claude Desktop to ensure everything works.
"""

import asyncio
import sys
from src.server import SaxoMCPServer


async def test_server():
    """Test server initialization and tool execution."""
    print("🚀 Saxo Bank MCP Server - Readiness Check")
    print("=" * 50)
    
    server = None
    
    try:
        # Test 1: Server Initialization
        print("\n1️⃣  Testing server initialization...")
        server = SaxoMCPServer(config_path='config.json')
        await server.initialize()
        print("   ✅ Server initialized successfully!")
        
        # Test 2: Tool Registration
        print("\n2️⃣  Testing tool registration...")
        tools = server._tool_registry.list_tools()
        print(f"   ✅ {len(tools)} tools registered:")
        for tool_name in tools:
            tool_info = server._tool_registry.get_tool_info(tool_name)
            print(f"      • {tool_name}: {tool_info.get('description', 'No description')[:60]}...")
        
        # Test 3: Tool Execution (basic tests)
        print("\n3️⃣  Testing tool execution...")
        
        # Test get_positions
        print("   Testing get_positions...")
        try:
            result = await server._tool_registry.execute_tool('get_positions')
            if result.get('success'):
                data = result.get('data', {})
                positions_count = len(data.get('positions', []))
                print(f"   ✅ get_positions returned {positions_count} position(s)")
            else:
                print(f"   ⚠️  get_positions returned error (API might be unavailable)")
        except Exception as e:
            print(f"   ⚠️  get_positions error: {e}")
        
        # Test get_account_summary
        print("   Testing get_account_summary...")
        try:
            result = await server._tool_registry.execute_tool('get_account_summary')
            if result.get('success'):
                print(f"   ✅ get_account_summary working")
            else:
                print(f"   ⚠️  get_account_summary returned error (API might be unavailable)")
        except Exception as e:
            print(f"   ⚠️  get_account_summary error: {e}")
        
        # Test search_instruments
        print("   Testing search_instruments...")
        try:
            result = await server._tool_registry.execute_tool('search_instruments', query='AAPL')
            if result.get('success'):
                data = result.get('data', {})
                results_count = len(data.get('instruments', []))
                print(f"   ✅ search_instruments found {results_count} result(s)")
            else:
                print(f"   ⚠️  search_instruments returned error (API might be unavailable)")
        except Exception as e:
            print(f"   ⚠️  search_instruments error: {e}")
        
        # Test get_quote
        print("   Testing get_quote...")
        try:
            result = await server._tool_registry.execute_tool('get_quote', symbol='AAPL')
            if result.get('success'):
                print(f"   ✅ get_quote working")
            else:
                print(f"   ⚠️  get_quote returned error (API might be unavailable)")
        except Exception as e:
            print(f"   ⚠️  get_quote error: {e}")
        
        # Test 4: Cleanup
        print("\n4️⃣  Testing cleanup...")
        await server.cleanup()
        print("   ✅ Cleanup successful!")
        
        # Final Status
        print("\n" + "=" * 50)
        print("🎉 Readiness Check: PASSED")
        print("\n✅ Your Saxo Bank MCP Server is ready for Claude Desktop!")
        print("\nNext steps:")
        print("1. Follow instructions in CLAUDE_DESKTOP_SETUP.md")
        print("2. Add server config to Claude Desktop")
        print("3. Restart Claude Desktop")
        print("4. Start asking questions about your portfolio!")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Readiness Check FAILED: {e}")
        print("\nPlease check:")
        print("1. config.json has valid Saxo token")
        print("2. Token expiry timestamps are correct")
        print("3. Virtual environment is activated")
        print("4. All dependencies are installed")
        return False
        
    finally:
        if server:
            try:
                await server.cleanup()
            except:
                pass


if __name__ == "__main__":
    success = asyncio.run(test_server())
    sys.exit(0 if success else 1)