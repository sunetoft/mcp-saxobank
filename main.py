#!/usr/bin/env python3
"""
Main entry point for Saxo Bank MCP Server.

This script provides the main entry point for running the Saxo Bank MCP server
with proper error handling, logging configuration, and constitutional compliance.

Usage:
    python main.py [--config CONFIG_FILE] [--debug] [--log-file LOG_FILE]
    
Arguments:
    --config: Path to configuration file (optional)
    --debug: Enable debug logging (optional)
    --log-file: Path to log file (optional, defaults to stderr only)

Examples:
    # Run with default configuration
    python main.py
    
    # Run with custom config and debug logging
    python main.py --config config/production.json --debug
    
    # Run with file logging
    python main.py --log-file logs/saxo-mcp.log

Constitutional Compliance:
- Security: Secure credential handling, no sensitive data in logs
- Reliability: Comprehensive error handling, graceful failure modes
- Simplicity: Clear command-line interface, minimal complexity
- User Experience: Helpful error messages, progress indicators, clear status
"""

import argparse
import asyncio
import logging
import sys
import os
from pathlib import Path
from typing import Optional

# Ensure src directory is in path for imports
sys.path.insert(0, str(Path(__file__).parent))

from src.server import SaxoMCPServer


def setup_logging(debug: bool = False, log_file: Optional[str] = None) -> None:
    """
    Set up logging configuration.
    
    Args:
        debug: Enable debug-level logging
        log_file: Optional path to log file
    """
    level = logging.DEBUG if debug else logging.INFO
    
    # Create formatters
    detailed_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(funcName)s:%(lineno)d - %(message)s'
    )
    simple_formatter = logging.Formatter(
        '%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Set up handlers
    handlers = []
    
    # Always log to stderr (MCP convention)
    stderr_handler = logging.StreamHandler(sys.stderr)
    stderr_handler.setFormatter(simple_formatter)
    handlers.append(stderr_handler)
    
    # Optional file logging
    if log_file:
        try:
            # Ensure log directory exists
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(detailed_formatter)
            handlers.append(file_handler)
            
            print(f"Logging to file: {log_file}", file=sys.stderr)
            
        except Exception as e:
            print(f"Warning: Could not set up file logging: {e}", file=sys.stderr)
    
    # Configure root logger
    logging.basicConfig(
        level=level,
        handlers=handlers,
        force=True  # Override any existing configuration
    )
    
    # Set specific logger levels
    if not debug:
        # Reduce noise from third-party libraries in production
        logging.getLogger("httpx").setLevel(logging.WARNING)
        logging.getLogger("httpcore").setLevel(logging.WARNING)
        logging.getLogger("urllib3").setLevel(logging.WARNING)


def validate_config_file(config_path: str) -> bool:
    """
    Validate configuration file exists and is readable.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        True if valid, False otherwise
    """
    try:
        path = Path(config_path)
        if not path.exists():
            print(f"Error: Configuration file not found: {config_path}", file=sys.stderr)
            return False
        
        if not path.is_file():
            print(f"Error: Configuration path is not a file: {config_path}", file=sys.stderr)
            return False
            
        if not os.access(path, os.R_OK):
            print(f"Error: Configuration file is not readable: {config_path}", file=sys.stderr)
            return False
            
        return True
    
    except Exception as e:
        print(f"Error: Cannot validate configuration file: {e}", file=sys.stderr)
        return False


def check_environment() -> bool:
    """
    Check environment for required dependencies and configuration.
    
    Returns:
        True if environment is valid, False otherwise
    """
    logger = logging.getLogger(__name__)
    
    try:
        # Check Python version
        if sys.version_info < (3, 9):
            logger.error(f"Python 3.9+ required, found {sys.version_info.major}.{sys.version_info.minor}")
            return False
        
        # Check required modules are available
        required_modules = [
            'mcp.server',
            'saxo_openapi',
            'httpx',
            'cryptography'
        ]
        
        for module in required_modules:
            try:
                __import__(module)
            except ImportError as e:
                logger.error(f"Required module not available: {module} - {e}")
                return False
        
        logger.info("Environment check passed")
        return True
        
    except Exception as e:
        logger.error(f"Environment check failed: {e}")
        return False


def print_startup_banner(config_path: Optional[str], debug: bool) -> None:
    """Print startup banner with configuration info."""
    banner = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                        Saxo Bank MCP Trading Server                         ║
║                                                                              ║
║  A Model Context Protocol server for Saxo Bank trading operations           ║
║  with security-first design and constitutional compliance                   ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """
    
    print(banner, file=sys.stderr)
    print(f"Configuration: {config_path or 'Default'}", file=sys.stderr)
    print(f"Debug Mode: {'Enabled' if debug else 'Disabled'}", file=sys.stderr)
    print(f"Python Version: {sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}", file=sys.stderr)
    print("Starting server...\n", file=sys.stderr)


def parse_arguments() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Saxo Bank MCP Trading Server",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                                    # Run with default settings
  %(prog)s --config config/test.json         # Use specific config file
  %(prog)s --debug --log-file logs/debug.log # Debug mode with file logging
  
Environment Variables:
  SAXO_ACCESS_TOKEN    # Access token for test mode
  SAXO_APP_KEY         # Application key for live mode
  SAXO_APP_SECRET      # Application secret for live mode
  SAXO_CONFIG_FILE     # Default configuration file path
        """
    )
    
    parser.add_argument(
        "--config",
        type=str,
        help="Path to configuration file (JSON format)"
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging"
    )
    
    parser.add_argument(
        "--log-file",
        type=str,
        help="Path to log file (in addition to stderr)"
    )
    
    parser.add_argument(
        "--version",
        action="version",
        version="Saxo Bank MCP Server 1.0.0"
    )
    
    return parser.parse_args()


async def main() -> None:
    """Main entry point."""
    try:
        # Parse command-line arguments
        args = parse_arguments()
        
        # Set up logging early
        setup_logging(debug=args.debug, log_file=args.log_file)
        logger = logging.getLogger(__name__)
        
        # Print startup banner
        print_startup_banner(args.config, args.debug)
        
        # Validate configuration file if provided
        if args.config and not validate_config_file(args.config):
            sys.exit(1)
        
        # Check environment
        if not check_environment():
            logger.error("Environment check failed")
            sys.exit(1)
        
        # Create and run server
        logger.info("Creating MCP server instance...")
        server = SaxoMCPServer(config_path=args.config)
        
        logger.info("Starting MCP server...")
        await server.run()
        
    except KeyboardInterrupt:
        print("\n🛑 Server stopped by user", file=sys.stderr)
        
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Server failed to start: {e}")
        
        # Provide helpful error guidance
        if "Authentication" in str(e):
            print("\n💡 Authentication Help:", file=sys.stderr)
            print("  - For test mode: Set SAXO_ACCESS_TOKEN environment variable", file=sys.stderr)
            print("  - For live mode: Complete OAuth setup in configuration", file=sys.stderr)
            print("  - Check configuration file format and permissions", file=sys.stderr)
        elif "Configuration" in str(e):
            print("\n💡 Configuration Help:", file=sys.stderr)
            print("  - Ensure configuration file exists and is readable", file=sys.stderr)
            print("  - Verify JSON format is valid", file=sys.stderr)
            print("  - Check required configuration parameters", file=sys.stderr)
        elif "Module" in str(e) or "Import" in str(e):
            print("\n💡 Installation Help:", file=sys.stderr)
            print("  - Run: pip install -r requirements.txt", file=sys.stderr)
            print("  - Ensure Python 3.9+ is installed", file=sys.stderr)
            print("  - Check virtual environment is activated", file=sys.stderr)
        
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())