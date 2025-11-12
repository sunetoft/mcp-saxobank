"""
MCP Server for Saxo Bank trading operations.

This module provides the main MCP server implementation with stdio transport,
tool registration, authentication integration, and comprehensive error handling
following constitutional principles of security, reliability, simplicity, and user experience.

Key Features:
- MCP stdio transport with proper message handling
- Dynamic tool registration and discovery
- Integrated authentication with mode-aware configuration
- Comprehensive logging with structured output
- Graceful shutdown and resource cleanup
- Constitutional compliance throughout

Constitutional Compliance:
- Security: Secure credential handling, input validation, audit logging
- Reliability: Robust error handling, graceful degradation, proper cleanup
- Simplicity: Clean interfaces, minimal complexity, clear abstractions
- User Experience: Helpful error messages, performance optimization, clear responses

Usage:
    # Direct execution
    python -m src.server

    # Or as library
    from src.server import SaxoMCPServer
    server = SaxoMCPServer()
    await server.run()
"""

import asyncio
import logging
import signal
import sys
from typing import Any, Optional

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolResult,
    ListToolsResult,
    TextContent,
    Tool,
)

from .auth.auth_factory import AuthFactory
from .client import SaxoAPIClient
from .config.config_loader import ConfigLoader
from .config.mode_manager import ModeManager
from .formatters import ResponseFormatterFactory
from .tools import ToolRegistry
from .tools.trading_tools import (
    GetAccountSummaryTool,
    GetPositionsTool,
    GetQuoteTool,
    SearchInstrumentsTool,
)


class SaxoMCPServer:
    """
    Main MCP server for Saxo Bank trading operations.

    Provides comprehensive trading functionality through MCP protocol with
    constitutional compliance ensuring security, reliability, simplicity, and
    excellent user experience.
    """

    def __init__(self, config_path: Optional[str] = None) -> None:
        """
        Initialize MCP server.

        Args:
            config_path: Optional path to configuration file
        """
        self._config_path = config_path
        self._logger = logging.getLogger(__name__)

        # Core components
        self._config_loader: Optional[ConfigLoader] = None
        self._loaded_config: Optional[dict[str, Any]] = None
        self._mode_manager: Optional[ModeManager] = None
        self._auth_manager: Optional[Any] = None
        self._saxo_client: Optional[SaxoAPIClient] = None
        self._formatter_factory = ResponseFormatterFactory()
        self._tool_registry = ToolRegistry()

        # MCP server
        self._mcp_server = Server("saxo-trading-server")

        # Shutdown flag
        self._shutdown_requested = False

        self._logger.info("Saxo MCP Server initialized")

    async def initialize(self) -> None:
        """
        Initialize all server components.

        Raises:
            RuntimeError: If initialization fails
        """
        try:
            self._logger.info("Starting server initialization...")

            # Load configuration
            await self._load_configuration()

            # Initialize authentication
            await self._initialize_authentication()

            # Initialize API client
            await self._initialize_api_client()

            # Register tools
            await self._register_tools()

            # Set up MCP handlers
            self._setup_mcp_handlers()

            # Set up signal handlers
            self._setup_signal_handlers()

            self._logger.info("Server initialization completed successfully")

        except Exception as e:
            self._logger.error(f"Server initialization failed: {e}")
            raise RuntimeError(f"Failed to initialize server: {e}") from e

    async def _load_configuration(self) -> None:
        """Load and validate configuration."""
        self._config_loader = ConfigLoader(self._config_path)
        self._loaded_config = self._config_loader.load()  # Load and store config
        self._mode_manager = ModeManager(self._loaded_config)

        self._logger.info(f"Configuration loaded - Mode: {self._mode_manager.mode.value}")

    async def _initialize_authentication(self) -> None:
        """Initialize authentication system."""
        if not self._loaded_config or not self._mode_manager:
            raise RuntimeError("Configuration must be loaded before authentication")

        config = self._loaded_config
        mode = self._mode_manager.mode.value

        self._auth_manager = AuthFactory.create_auth_manager(mode, config)

        if not self._auth_manager.is_authenticated():
            # Provide helpful guidance for authentication setup
            if self._mode_manager.is_test_mode():
                raise RuntimeError(
                    "Test mode requires valid access token in configuration. "
                    "Please set 'access_token' in config file or SAXO_ACCESS_TOKEN environment variable."
                )
            else:
                raise RuntimeError(
                    "Live mode requires OAuth authentication. "
                    "Please complete OAuth flow first or check token configuration."
                )

        self._logger.info("Authentication initialized successfully")

    async def _initialize_api_client(self) -> None:
        """Initialize Saxo API client."""
        if not self._auth_manager or not self._mode_manager:
            raise RuntimeError("Authentication must be initialized before API client")

        config = self._loaded_config if self._loaded_config else {}

        self._saxo_client = SaxoAPIClient(
            auth_manager=self._auth_manager,
            mode_manager=self._mode_manager,
            config=config.get("api_client", {})
        )

        await self._saxo_client.initialize()
        self._logger.info("Saxo API client initialized successfully")

    async def _register_tools(self) -> None:
        """Register all available tools."""
        if not self._saxo_client or not self._formatter_factory:
            raise RuntimeError("API client and formatters must be initialized before tools")

        # Create and register core trading tools with Saxo API client
        tools = [
            GetPositionsTool(self._auth_manager, self._formatter_factory, self._saxo_client),
            GetAccountSummaryTool(self._auth_manager, self._formatter_factory, self._saxo_client),
            SearchInstrumentsTool(self._auth_manager, self._formatter_factory, self._saxo_client),
            GetQuoteTool(self._auth_manager, self._formatter_factory, self._saxo_client),
        ]

        for tool in tools:
            self._tool_registry.register_tool(tool)

        self._logger.info(f"Registered {len(tools)} tools successfully")

    def _setup_mcp_handlers(self) -> None:
        """Set up MCP protocol handlers."""

        @self._mcp_server.list_tools()
        async def list_tools() -> ListToolsResult:
            """List all available tools."""
            try:
                tools = []
                for tool_name in self._tool_registry.list_tools():
                    tool_info = self._tool_registry.get_tool_info(tool_name)
                    if tool_info:
                        # Get the tool's parameter schema
                        parameters = tool_info.get("parameters", {})
                        
                        tools.append(Tool(
                            name=tool_info["name"],
                            description=tool_info["description"],
                            inputSchema=parameters if parameters else {
                                "type": "object",
                                "properties": {},
                                "required": []
                            }
                        ))

                return ListToolsResult(tools=tools)

            except Exception as e:
                self._logger.error(f"Error listing tools: {e}")
                return ListToolsResult(tools=[])

        @self._mcp_server.call_tool()
        async def call_tool(name: str, arguments: dict[str, Any]) -> CallToolResult:
            """Execute a tool with given arguments."""
            try:
                self._logger.info(f"Executing tool: {name} with args: {self._sanitize_args(arguments)}")

                # Execute the tool
                result = await self._tool_registry.execute_tool(name, **arguments)

                # Format response
                if result.get("success", False):
                    return CallToolResult(
                        content=[TextContent(
                            type="text",
                            text=self._format_success_response(result)
                        )]
                    )
                else:
                    return CallToolResult(
                        content=[TextContent(
                            type="text",
                            text=self._format_error_response(result)
                        )],
                        isError=True
                    )

            except ValueError as e:
                # Tool not found or invalid arguments
                error_msg = f"Tool execution failed: {e}"
                self._logger.warning(error_msg)
                return CallToolResult(
                    content=[TextContent(type="text", text=error_msg)],
                    isError=True
                )

            except Exception as e:
                # Unexpected error
                error_msg = f"Unexpected error executing tool '{name}': {e}"
                self._logger.error(error_msg)
                return CallToolResult(
                    content=[TextContent(type="text", text=error_msg)],
                    isError=True
                )

    def _setup_signal_handlers(self) -> None:
        """Set up graceful shutdown signal handlers."""
        def signal_handler(signum, frame):
            self._logger.info(f"Received signal {signum}, initiating graceful shutdown...")
            self._shutdown_requested = True

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

    async def run(self) -> None:
        """
        Run the MCP server with stdio transport.

        This method will block until the server is shut down.
        """
        try:
            # Initialize server components
            await self.initialize()

            self._logger.info("Starting MCP server with stdio transport...")

            # Run server with stdio transport
            async with stdio_server() as (read_stream, write_stream):
                await self._mcp_server.run(
                    read_stream,
                    write_stream,
                    self._mcp_server.create_initialization_options()
                )

        except KeyboardInterrupt:
            self._logger.info("Server interrupted by user")
        except Exception as e:
            self._logger.error(f"Server error: {e}")
            raise
        finally:
            await self.cleanup()

    async def cleanup(self) -> None:
        """Clean up server resources."""
        self._logger.info("Starting server cleanup...")

        try:
            # Close API client
            if self._saxo_client:
                await self._saxo_client.close()
                self._logger.info("API client closed")

            # Log final statistics
            if self._tool_registry:
                stats = self._tool_registry.get_all_tool_info()
                self._logger.info(f"Tool execution statistics: {stats}")

            self._logger.info("Server cleanup completed")

        except Exception as e:
            self._logger.error(f"Error during cleanup: {e}")

    def _format_success_response(self, result: dict[str, Any]) -> str:
        """Format successful tool response for display."""
        data = result.get("data", {})
        tool_name = result.get("tool", "unknown")
        execution_time = result.get("execution_time", "unknown")

        # Format based on tool type
        if "positions" in tool_name.lower():
            return self._format_positions_response(data)
        elif "account" in tool_name.lower():
            return self._format_account_response(data)
        elif "instruments" in tool_name.lower():
            return self._format_instruments_response(data)
        elif "quote" in tool_name.lower():
            return self._format_quote_response(data)
        else:
            return f"✅ Tool '{tool_name}' executed successfully at {execution_time}\n\n{data}"

    def _format_error_response(self, result: dict[str, Any]) -> str:
        """Format error response for display."""
        error = result.get("error", {})
        tool_name = result.get("tool", "unknown")

        if isinstance(error, dict):
            message = error.get("message", "Unknown error occurred")
            error_type = error.get("type", "Error")
            guidance = error.get("guidance", "Please check your parameters and try again")

            return f"❌ {error_type} in '{tool_name}': {message}\n\n💡 {guidance}"
        else:
            return f"❌ Error in '{tool_name}': {error}"

    def _format_positions_response(self, data: dict[str, Any]) -> str:
        """Format positions data for display."""
        if not data or "positions" not in data:
            return "No positions found"

        positions = data["positions"]
        if not positions:
            return "No open positions"

        response = "📊 **Current Positions**\n\n"

        for position in positions:
            symbol = position.get("position_summary", {}).get("symbol", "Unknown")
            direction = position.get("position_details", {}).get("direction", "Unknown")
            size = position.get("position_details", {}).get("size", 0)
            pnl = position.get("performance", {}).get("unrealized_pnl", 0)
            pnl_pct = position.get("performance", {}).get("pnl_percentage", 0)

            status_emoji = "📈" if pnl > 0 else "📉" if pnl < 0 else "➖"

            response += f"{status_emoji} **{symbol}** ({direction})\n"
            response += f"   Size: {size:,.2f}\n"
            response += f"   P&L: {pnl:,.2f} ({pnl_pct:+.2f}%)\n\n"

        return response

    def _format_account_response(self, data: dict[str, Any]) -> str:
        """Format account data for display."""
        if not data:
            return "No account data available"

        overview = data.get("account_overview", {})
        balance = data.get("balance_breakdown", {})
        margin = data.get("margin_details", {})

        response = "💰 **Account Summary**\n\n"
        response += f"Total Value: {overview.get('total_value', 0):,.2f} {overview.get('currency', 'USD')}\n"
        response += f"Cash Balance: {balance.get('cash_balance', 0):,.2f}\n"
        response += f"Securities Value: {balance.get('securities_value', 0):,.2f}\n"
        response += f"Buying Power: {margin.get('buying_power', 0):,.2f}\n"
        response += f"Margin Utilization: {margin.get('utilization_percentage', 0):.1f}%\n"

        return response

    def _format_instruments_response(self, data: dict[str, Any]) -> str:
        """Format instruments search results for display."""
        if not data or "instruments" not in data:
            return "No instruments found"

        instruments = data["instruments"]
        count = data.get("count", 0)

        if count == 0:
            return "No instruments found matching your search"

        response = f"🔍 **Found {count} Instrument(s)**\n\n"

        for instrument in instruments[:5]:  # Show first 5 results
            identification = instrument.get("identification", {})
            classification = instrument.get("classification", {})
            trading = instrument.get("trading_specs", {})

            symbol = identification.get("symbol", "N/A")
            description = identification.get("description", "Unknown")
            asset_type = classification.get("asset_type", "Unknown")
            currency = classification.get("currency", "USD")
            tradable = "✅" if trading.get("tradable", False) else "❌"

            response += f"**{symbol}** - {description}\n"
            response += f"   Type: {asset_type} | Currency: {currency} | Tradable: {tradable}\n\n"

        if count > 5:
            response += f"... and {count - 5} more results\n"

        return response

    def _format_quote_response(self, data: dict[str, Any]) -> str:
        """Format quote data for display."""
        if not data:
            return "No quote data available"

        summary = data.get("quote_summary", {})
        prices = data.get("current_prices", {})
        movement = data.get("price_movement", {})
        spread = data.get("spread_analysis", {})

        symbol = summary.get("symbol", "Unknown")
        currency = summary.get("currency", "USD")

        bid = prices.get("bid", 0)
        ask = prices.get("ask", 0)
        last = prices.get("last", 0)

        change = movement.get("change_amount", 0)
        change_pct = movement.get("change_percentage", 0)
        direction = movement.get("direction", "Unchanged")

        direction_emoji = "📈" if direction == "Up" else "📉" if direction == "Down" else "➖"

        response = f"💹 **{symbol}** Quote ({currency})\n\n"
        response += f"Bid: {bid:.4f} | Ask: {ask:.4f} | Last: {last:.4f}\n"
        response += f"{direction_emoji} Change: {change:+.4f} ({change_pct:+.2f}%)\n"
        response += f"Spread: {spread.get('spread_percentage', 0):.3f}% ({spread.get('spread_quality', 'Unknown')})\n"

        return response

    def _sanitize_args(self, args: dict[str, Any]) -> dict[str, Any]:
        """Sanitize arguments for logging."""
        sanitized = {}
        sensitive_keys = {'token', 'password', 'secret', 'key', 'credential'}

        for key, value in args.items():
            if any(sensitive in key.lower() for sensitive in sensitive_keys):
                sanitized[key] = "[REDACTED]"
            else:
                sanitized[key] = value

        return sanitized


async def main() -> None:
    """Main entry point for the server."""
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stderr),  # MCP uses stderr for logging
        ]
    )

    logger = logging.getLogger(__name__)

    try:
        # Create and run server
        server = SaxoMCPServer()
        await server.run()

    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
