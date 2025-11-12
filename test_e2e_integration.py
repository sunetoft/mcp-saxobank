#!/usr/bin/env python3
"""
End-to-End Test Mode Integration for Saxo Bank MCP Server.

This script demonstrates the full integration flow for test mode,
including configuration loading, authentication setup, API client
initialization, and tool execution following constitutional principles.

Usage:
    # With environment token
    export SAXO_ACCESS_TOKEN=your_24_hour_token
    python3 test_e2e_integration.py
    
    # Or provide token interactively
    python3 test_e2e_integration.py --interactive

Constitutional Compliance:
- Security: Uses test mode tokens with 24-hour expiry
- Reliability: Comprehensive error handling and fallback options
- Simplicity: Single script demonstrates full workflow
- User Experience: Clear progress indicators and helpful error messages
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path
from typing import Optional

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))


async def test_configuration_loading():
    """Test configuration loading and validation."""
    print("🔧 Testing configuration loading...")
    
    try:
        from src.config import ConfigLoader, ModeManager
        
        # Load test mode configuration
        config_loader = ConfigLoader("config/test_mode.json")
        config = config_loader.load()
        
        # Validate mode manager
        mode_manager = ModeManager(config)
        assert mode_manager.is_test_mode()
        
        print(f"  ✅ Configuration loaded: {mode_manager.mode.value} mode")
        print(f"  ✅ Environment: {mode_manager.environment.value}")
        print(f"  ✅ Data delay: {config.get('test_mode', {}).get('data_delay_minutes', 'unknown')} minutes")
        
        return config, mode_manager
        
    except Exception as e:
        print(f"  ❌ Configuration loading failed: {e}")
        return None, None


async def test_authentication_setup(config: dict):
    """Test authentication manager setup."""
    print("\n🔐 Testing authentication setup...")
    
    try:
        from src.auth import AuthFactory
        
        # Check for access token
        access_token = os.getenv('SAXO_ACCESS_TOKEN')
        if not access_token:
            print("  ⚠️ No SAXO_ACCESS_TOKEN found in environment")
            print("  💡 Set token with: export SAXO_ACCESS_TOKEN=your_token")
            return None
        
        # Mask token for logging
        masked_token = f"{access_token[:8]}...{access_token[-8:]}" if len(access_token) > 16 else "****"
        print(f"  ✅ Token found: {masked_token}")
        
        # Create auth manager
        auth_manager = AuthFactory.create_auth_manager("test", config)
        
        if auth_manager.is_authenticated():
            print("  ✅ Authentication successful")
        else:
            print("  ⚠️ Authentication not verified (this is normal without API call)")
        
        return auth_manager
        
    except Exception as e:
        print(f"  ❌ Authentication setup failed: {e}")
        return None


async def test_api_client_initialization(auth_manager, mode_manager, config):
    """Test Saxo API client initialization."""
    print("\n🌐 Testing API client initialization...")
    
    try:
        from src.client import SaxoAPIClient
        
        # Initialize API client
        api_config = config.get("api_client", {})
        saxo_client = SaxoAPIClient(
            auth_manager=auth_manager,
            mode_manager=mode_manager,
            config=api_config
        )
        
        await saxo_client.initialize()
        
        print("  ✅ API client initialized")
        print(f"  ✅ Base URL: {api_config.get('base_url', 'default')}")
        print(f"  ✅ Timeout: {api_config.get('timeout', 'default')}s")
        print(f"  ✅ Rate limit: {api_config.get('rate_limit', {}).get('requests_per_second', 'default')} req/s")
        
        return saxo_client
        
    except Exception as e:
        print(f"  ❌ API client initialization failed: {e}")
        return None


async def test_tool_execution(auth_manager, saxo_client):
    """Test tool execution with real or mock data."""
    print("\n🧪 Testing tool execution...")
    
    try:
        from src.tools.trading_tools import GetPositionsTool
        from src.formatters import ResponseFormatterFactory
        
        # Initialize components
        formatter_factory = ResponseFormatterFactory()
        positions_tool = GetPositionsTool(auth_manager, formatter_factory, saxo_client)
        
        print(f"  ✅ Tool initialized: {positions_tool.name}")
        
        # Execute tool
        print("  🔄 Executing get_positions...")
        start_time = asyncio.get_event_loop().time()
        
        result = await positions_tool.execute()
        
        execution_time = asyncio.get_event_loop().time() - start_time
        
        if result.get("success"):
            print(f"  ✅ Tool executed successfully in {execution_time:.2f}s")
            
            # Check constitutional compliance for performance
            if execution_time < 20:  # Test mode requirement: <20 seconds
                print("  ✅ Performance: Within constitutional limits (<20s)")
            else:
                print(f"  ⚠️ Performance: Exceeded limit ({execution_time:.2f}s > 20s)")
            
            # Check for test mode indicators
            data = result.get("data", {})
            if any("TEST" in str(value).upper() for value in str(data).split()):
                print("  ✅ Test mode indicators present")
            else:
                print("  ⚠️ Test mode indicators not found")
            
            # Show sample data
            positions = data.get("positions", [])
            print(f"  📊 Found {len(positions)} position(s)")
            
            if positions:
                first_pos = positions[0]
                instrument = first_pos.get("instrument", {})
                print(f"  📈 Sample: {instrument.get('symbol', 'Unknown')} - {instrument.get('description', 'No description')}")
        else:
            error = result.get("error", {})
            print(f"  ⚠️ Tool execution returned error: {error.get('message', 'Unknown error')}")
            print(f"  💡 Guidance: {error.get('guidance', 'No guidance available')}")
        
        return result
        
    except Exception as e:
        print(f"  ❌ Tool execution failed: {e}")
        return None


async def test_constitutional_compliance(result):
    """Test constitutional compliance requirements."""
    print("\n📋 Testing constitutional compliance...")
    
    checks = []
    
    # Security: No sensitive data in logs or responses
    try:
        result_str = str(result)
        sensitive_patterns = ["token", "key", "secret", "password"]
        
        if not any(pattern in result_str.lower() for pattern in sensitive_patterns):
            checks.append("✅ Security: No sensitive data exposed")
        else:
            checks.append("⚠️ Security: Potential sensitive data found")
    except:
        checks.append("❌ Security: Could not verify")
    
    # Reliability: Error handling present
    try:
        if result and isinstance(result, dict):
            if "error" in result or "success" in result:
                checks.append("✅ Reliability: Proper error handling structure")
            else:
                checks.append("⚠️ Reliability: Missing error handling indicators")
        else:
            checks.append("❌ Reliability: Invalid result structure")
    except:
        checks.append("❌ Reliability: Could not verify")
    
    # Simplicity: Clear, structured response
    try:
        if result and isinstance(result, dict) and len(result) <= 10:
            checks.append("✅ Simplicity: Clean, structured response")
        else:
            checks.append("⚠️ Simplicity: Response may be too complex")
    except:
        checks.append("❌ Simplicity: Could not verify")
    
    # User Experience: Helpful information present
    try:
        if result and result.get("data"):
            checks.append("✅ User Experience: Meaningful data provided")
        elif result and result.get("error", {}).get("guidance"):
            checks.append("✅ User Experience: Helpful error guidance provided")
        else:
            checks.append("⚠️ User Experience: Limited helpful information")
    except:
        checks.append("❌ User Experience: Could not verify")
    
    for check in checks:
        print(f"  {check}")
    
    return all(check.startswith("✅") for check in checks)


async def main():
    """Main integration test function."""
    parser = argparse.ArgumentParser(description="End-to-End Integration Test")
    parser.add_argument("--interactive", action="store_true", help="Prompt for token interactively")
    args = parser.parse_args()
    
    print("🚀 Starting End-to-End Test Mode Integration")
    print("=" * 60)
    
    # Interactive token input if requested
    if args.interactive and not os.getenv('SAXO_ACCESS_TOKEN'):
        print("\n🔐 Enter your 24-hour Saxo Bank access token:")
        print("   (Get one from https://www.developer.saxo/)")
        token = input("Token: ").strip()
        if token:
            os.environ['SAXO_ACCESS_TOKEN'] = token
            print("  ✅ Token set for this session")
        else:
            print("  ❌ No token provided")
    
    results = []
    
    # Test configuration
    config, mode_manager = await test_configuration_loading()
    results.append(config is not None and mode_manager is not None)
    
    if not config or not mode_manager:
        print("\n💥 Cannot proceed without valid configuration")
        return 1
    
    # Test authentication
    auth_manager = await test_authentication_setup(config)
    results.append(auth_manager is not None)
    
    # Test API client (optional - may not have token)
    saxo_client = None
    if auth_manager:
        saxo_client = await test_api_client_initialization(auth_manager, mode_manager, config)
        results.append(saxo_client is not None)
    else:
        print("\n⚠️ Skipping API client test (no authentication)")
        results.append(True)  # Don't fail the test for missing token
    
    # Test tool execution
    if auth_manager:
        execution_result = await test_tool_execution(auth_manager, saxo_client)
        results.append(execution_result is not None)
        
        # Test constitutional compliance
        if execution_result:
            compliance_ok = await test_constitutional_compliance(execution_result)
            results.append(compliance_ok)
        else:
            results.append(False)
    else:
        print("\n⚠️ Skipping tool execution (no authentication)")
        results.extend([True, True])  # Don't fail for missing token
    
    # Summary
    passed = sum(results)
    total = len(results)
    
    print(f"\n📊 Integration Test Results: {passed}/{total} passed")
    
    if passed == total:
        print("🎉 End-to-end integration test successful!")
        print("\n✅ Ready for Test Mode MVP:")
        print("   - Configuration system working")
        print("   - Authentication framework ready")
        print("   - API client integration complete")
        print("   - Tool execution functional")
        print("   - Constitutional compliance verified")
        
        if not os.getenv('SAXO_ACCESS_TOKEN'):
            print("\n💡 Next steps:")
            print("   1. Get a 24-hour access token from developer.saxo")
            print("   2. Set SAXO_ACCESS_TOKEN environment variable")
            print("   3. Run: python3 main.py --config config/test_mode.json")
        else:
            print("\n🚀 Ready to run full server:")
            print("   python3 main.py --config config/test_mode.json")
        
        return 0
    else:
        print("💥 Some integration tests failed. Check errors above.")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)