#!/usr/bin/env python3
"""
Quick setup script for Saxo Bank MCP Server.

This script helps users set up the MCP server in test mode in under 5 minutes,
following constitutional requirements for user experience excellence.

Usage:
    python setup.py --test    # Quick test mode setup
    python setup.py --live    # Full live mode setup
    python setup.py --help    # Show detailed help
"""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, Any


def print_banner():
    """Print setup banner."""
    banner = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                    Saxo Bank MCP Server Setup                               ║
║                                                                              ║
║  Constitutional Compliance: Security, Reliability, Simplicity, UX           ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """
    print(banner)


def check_dependencies():
    """Check that required dependencies are installed."""
    required_modules = [
        ('mcp', 'MCP SDK'),
        ('saxo_openapi', 'Saxo Bank OpenAPI'),
        ('httpx', 'HTTP client'),
        ('cryptography', 'Encryption support')
    ]
    
    missing = []
    for module, description in required_modules:
        try:
            __import__(module)
        except ImportError:
            missing.append((module, description))
    
    if missing:
        print("❌ Missing required dependencies:")
        for module, description in missing:
            print(f"   - {module} ({description})")
        print("\n💡 Install with: pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies are installed")
    return True


def setup_test_mode():
    """Set up test mode configuration."""
    print("\n🧪 Setting up TEST MODE (Quick Start)")
    print("=" * 50)
    
    # Check for access token
    access_token = os.getenv('SAXO_ACCESS_TOKEN')
    if not access_token:
        print("\n📝 You need a Saxo Bank 24-hour access token for test mode.")
        print("   1. Go to https://www.developer.saxo/")
        print("   2. Sign up for a developer account")
        print("   3. Get a 24-hour access token")
        print("   4. Set it as environment variable:")
        print("      export SAXO_ACCESS_TOKEN='your_token_here'")
        print("\n❓ Do you want to enter the token now? (y/n): ", end="")
        
        response = input().strip().lower()
        if response == 'y':
            print("🔐 Enter your 24-hour access token: ", end="")
            access_token = input().strip()
            if access_token:
                print(f"\n💡 Remember to set this permanently:")
                print(f"   export SAXO_ACCESS_TOKEN='{access_token}'")
            else:
                print("❌ No token provided. Setup cancelled.")
                return False
        else:
            print("❌ Access token required for test mode. Setup cancelled.")
            return False
    
    # Create .env file
    env_file = Path('.env')
    env_content = f"""# Saxo Bank MCP Server - Test Mode Configuration
SAXO_ACCESS_TOKEN={access_token}
SAXO_MODE=test
SAXO_CONFIG_FILE=config/test_mode.json
"""
    
    env_file.write_text(env_content)
    os.chmod(env_file, 0o600)  # Secure file permissions
    
    print("✅ Test mode configuration complete!")
    print("\n🚀 Quick Test:")
    print("   python main.py --config config/test_mode.json --debug")
    print("\n📋 Test Mode Features:")
    print("   - 🧪 TEST MODE indicator on all responses")
    print("   - ⚠️ 15-20 minute data delay warnings")
    print("   - 🔄 24-hour token expiry (no auto-refresh)")
    print("   - 🛡️ Safe simulation environment")
    
    return True


def setup_live_mode():
    """Set up live mode configuration."""
    print("\n🔴 Setting up LIVE MODE (Full Setup)")
    print("=" * 50)
    print("⚠️  WARNING: This is for REAL TRADING with REAL MONEY")
    print("❓ Are you sure you want to continue? (yes/no): ", end="")
    
    response = input().strip().lower()
    if response != 'yes':
        print("❌ Live mode setup cancelled.")
        return False
    
    # Check for OAuth credentials
    app_key = os.getenv('SAXO_APP_KEY')
    app_secret = os.getenv('SAXO_APP_SECRET')
    
    if not app_key or not app_secret:
        print("\n📝 You need OAuth application credentials for live mode.")
        print("   1. Go to https://www.developer.saxo/")
        print("   2. Create an OAuth application")
        print("   3. Get your app key and secret")
        print("   4. Set environment variables:")
        print("      export SAXO_APP_KEY='your_app_key'")
        print("      export SAXO_APP_SECRET='your_app_secret'")
        
        if not app_key:
            print("🔐 Enter your app key: ", end="")
            app_key = input().strip()
        
        if not app_secret:
            print("🔐 Enter your app secret: ", end="")
            app_secret = input().strip()
        
        if not app_key or not app_secret:
            print("❌ OAuth credentials required for live mode. Setup cancelled.")
            return False
    
    # Create secure directories
    home = Path.home()
    saxo_dir = home / '.saxo_mcp'
    tokens_dir = saxo_dir / 'tokens'
    logs_dir = saxo_dir / 'logs'
    audit_dir = saxo_dir / 'audit'
    
    for directory in [saxo_dir, tokens_dir, logs_dir, audit_dir]:
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    
    # Create .env file
    env_file = Path('.env')
    env_content = f"""# Saxo Bank MCP Server - Live Mode Configuration
SAXO_APP_KEY={app_key}
SAXO_APP_SECRET={app_secret}
SAXO_MODE=live
SAXO_CONFIG_FILE=config/live_mode.json
"""
    
    env_file.write_text(env_content)
    os.chmod(env_file, 0o600)  # Secure file permissions
    
    print("✅ Live mode configuration complete!")
    print("\n🔒 Security Setup:")
    print(f"   - Created secure directory: {saxo_dir}")
    print(f"   - Token storage: {tokens_dir}")
    print(f"   - Audit logging: {audit_dir}")
    print("   - File permissions: 600 (owner read/write only)")
    
    print("\n🚀 Next Steps:")
    print("   1. python main.py --config config/live_mode.json")
    print("   2. Complete OAuth authorization in browser")
    print("   3. Start trading with real-time data")
    
    print("\n📋 Live Mode Features:")
    print("   - 🔴 LIVE MODE indicator on all responses")
    print("   - ⚡ Real-time market data")
    print("   - 🔄 Automatic token refresh")
    print("   - 🛡️ Full audit logging")
    print("   - ✅ Confirmation required for trades")
    
    return True


def create_requirements_file():
    """Create requirements.txt if it doesn't exist."""
    requirements_file = Path('requirements.txt')
    if requirements_file.exists():
        return
    
    requirements = """# Saxo Bank MCP Server Dependencies
mcp>=1.0.0
saxo-openapi>=0.6.0
httpx>=0.25.0
cryptography>=41.0.0
python-dotenv>=1.0.0
aiofiles>=23.0.0
"""
    
    requirements_file.write_text(requirements)
    print("📦 Created requirements.txt")


def main():
    """Main setup function."""
    parser = argparse.ArgumentParser(
        description="Saxo Bank MCP Server Setup",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python setup.py --test     # Quick test mode setup (<5 minutes)
  python setup.py --live     # Full live mode setup (OAuth required)
  
Constitutional Compliance:
  - Security: Secure file permissions, encrypted token storage
  - Reliability: Dependency validation, configuration verification
  - Simplicity: One-command setup, clear instructions
  - User Experience: <5 minute test setup, helpful guidance
        """
    )
    
    parser.add_argument('--test', action='store_true', help='Set up test mode (quick)')
    parser.add_argument('--live', action='store_true', help='Set up live mode (full)')
    parser.add_argument('--check', action='store_true', help='Check dependencies only')
    
    args = parser.parse_args()
    
    print_banner()
    
    # Check dependencies first
    if not check_dependencies():
        create_requirements_file()
        sys.exit(1)
    
    if args.check:
        print("✅ Dependency check complete")
        return
    
    if args.test:
        success = setup_test_mode()
    elif args.live:
        success = setup_live_mode()
    else:
        print("❓ Choose setup mode:")
        print("   python setup.py --test    # Quick test mode (<5 minutes)")
        print("   python setup.py --live    # Full live mode (OAuth required)")
        print("   python setup.py --help    # Detailed help")
        return
    
    if success:
        print("\n🎉 Setup complete! Your Saxo Bank MCP Server is ready.")
        print("📚 See README.md for usage examples and troubleshooting.")
    else:
        print("\n💥 Setup failed. Please check the errors above.")
        sys.exit(1)


if __name__ == "__main__":
    main()