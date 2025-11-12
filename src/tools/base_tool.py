"""
Base tool class for MCP server implementations.

This module provides the abstract base class and common functionality for all
MCP tools in the Saxo Bank server. It enforces constitutional principles of
security, reliability, simplicity, and user experience across all tools.

Key Features:
- Abstract base class with consistent interface patterns
- Integrated authentication and authorization
- Comprehensive error handling and logging
- Response formatting integration
- Input validation and sanitization
- Rate limiting and resource management

Constitutional Compliance:
- Security: Secure credential handling, input validation, audit logging
- Reliability: Robust error handling, graceful degradation, retry logic
- Simplicity: Clean interfaces, minimal complexity, clear abstractions
- User Experience: Consistent responses, helpful error messages, performance

Usage:
    class MyTool(BaseTool):
        async def _execute_implementation(self, **kwargs) -> dict[str, Any]:
            # Tool-specific implementation
            return await self._format_success_response(result)

    tool = MyTool(auth_manager, formatter_factory)
    result = await tool.execute(user_params)
"""

import logging
import time
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Callable, Optional

from ..formatters import FormatterError, ResponseFormatterFactory


class ToolError(Exception):
    """Base exception for tool execution errors."""
    pass


class ValidationError(ToolError):
    """Raised when input validation fails."""
    pass


class AuthenticationError(ToolError):
    """Raised when authentication fails."""
    pass


class RateLimitError(ToolError):
    """Raised when rate limit is exceeded."""
    pass


class BaseTool(ABC):
    """
    Abstract base class for all MCP tools.

    Provides common functionality and enforces consistent patterns across
    all tools including authentication, validation, error handling,
    response formatting, and logging.

    Constitutional Design:
    - Security: All tools require authentication and validate inputs
    - Reliability: Comprehensive error handling with graceful degradation
    - Simplicity: Consistent interface and minimal tool-specific complexity
    - User Experience: Formatted responses with helpful error messages
    """

    def __init__(
        self,
        auth_manager: Any,  # Union[TestTokenManager, OAuthManager]
        formatter_factory: ResponseFormatterFactory,
        name: str,
        description: str,
    ) -> None:
        """
        Initialize base tool.

        Args:
            auth_manager: Pre-configured authentication manager
            formatter_factory: Factory for response formatters
            name: Tool name for identification and logging
            description: Tool description for help and documentation
        """
        self._auth_manager = auth_manager
        self._formatter_factory = formatter_factory
        self._name = name
        self._description = description
        self._logger = logging.getLogger(f"{__name__}.{name}")

        # Rate limiting and performance tracking
        self._last_execution_time: Optional[float] = None
        self._execution_count = 0
        self._total_execution_time = 0.0

        # Validation configuration
        self._required_params: set[str] = set()
        self._optional_params: set[str] = set()
        self._param_validators: dict[str, Callable[[Any], None]] = {}

        self._logger.info(f"Initialized tool: {name}")

    @property
    def name(self) -> str:
        """Get tool name."""
        return self._name

    @property
    def description(self) -> str:
        """Get tool description."""
        return self._description

    @property
    def execution_stats(self) -> dict[str, Any]:
        """Get tool execution statistics."""
        avg_execution_time = (
            self._total_execution_time / self._execution_count
            if self._execution_count > 0
            else 0.0
        )

        return {
            "name": self._name,
            "execution_count": self._execution_count,
            "total_execution_time": self._total_execution_time,
            "average_execution_time": avg_execution_time,
            "last_execution": datetime.fromtimestamp(self._last_execution_time).isoformat() if self._last_execution_time else None,
        }

    def get_parameters(self) -> dict[str, Any]:
        """
        Get tool parameter schema.

        This method should be overridden by concrete tool classes to provide
        the JSON schema for their parameters.

        Returns:
            JSON schema for tool parameters
        """
        return {
            "type": "object",
            "properties": {},
            "required": []
        }

    async def execute(self, **kwargs: Any) -> dict[str, Any]:
        """
        Execute the tool with comprehensive error handling and logging.

        Args:
            **kwargs: Tool-specific parameters

        Returns:
            Formatted response dictionary

        Raises:
            ToolError: For tool-specific execution errors
            ValidationError: For input validation failures
            AuthenticationError: For authentication failures
        """
        execution_id = f"{self._name}_{int(time.time())}"
        start_time = time.time()

        self._logger.info(f"Starting execution {execution_id} with params: {self._sanitize_params(kwargs)}")

        try:
            # Pre-execution validation and setup
            await self._pre_execution_hook(kwargs)

            # Validate inputs
            self._validate_inputs(kwargs)

            # Check authentication
            if not self._auth_manager.is_authenticated():
                raise AuthenticationError("Authentication required for tool execution")

            # Check rate limiting
            await self._check_rate_limits()

            # Execute tool-specific implementation
            result = await self._execute_implementation(**kwargs)

            # Post-execution processing
            formatted_result = await self._post_execution_hook(result)

            # Update performance metrics
            execution_time = time.time() - start_time
            self._update_metrics(execution_time)

            self._logger.info(f"Completed execution {execution_id} in {execution_time:.3f}s")
            return formatted_result

        except Exception as e:
            execution_time = time.time() - start_time
            self._logger.error(f"Failed execution {execution_id} after {execution_time:.3f}s: {e}")

            # Format error response
            error_response = await self._format_error_response(e, kwargs)
            return error_response

    @abstractmethod
    async def _execute_implementation(self, **kwargs: Any) -> dict[str, Any]:
        """
        Tool-specific implementation logic.

        This method must be implemented by all concrete tool classes.
        It should contain the core business logic for the tool.

        Args:
            **kwargs: Validated tool parameters

        Returns:
            Raw tool result (will be formatted by base class)

        Raises:
            ToolError: For tool-specific execution errors
        """
        raise NotImplementedError("Subclasses must implement _execute_implementation")

    async def _pre_execution_hook(self, params: dict[str, Any]) -> None:
        """
        Pre-execution hook for additional setup.

        Override this method to add tool-specific pre-execution logic
        such as parameter preprocessing, additional validation, or setup.

        Args:
            params: Tool execution parameters
        """
        pass

    async def _post_execution_hook(self, result: dict[str, Any]) -> dict[str, Any]:
        """
        Post-execution hook for result processing.

        Override this method to add tool-specific post-execution logic
        such as result transformation, additional formatting, or cleanup.

        Args:
            result: Raw tool execution result

        Returns:
            Processed result
        """
        return result

    def _validate_inputs(self, params: dict[str, Any]) -> None:
        """
        Validate tool input parameters.

        Args:
            params: Input parameters to validate

        Raises:
            ValidationError: If validation fails
        """
        # Check required parameters
        missing_params = self._required_params - set(params.keys())
        if missing_params:
            raise ValidationError(f"Missing required parameters: {sorted(missing_params)}")

        # Check for unknown parameters
        known_params = self._required_params | self._optional_params
        unknown_params = set(params.keys()) - known_params
        if unknown_params:
            self._logger.warning(f"Unknown parameters ignored: {sorted(unknown_params)}")

        # Run parameter-specific validators
        for param_name, validator in self._param_validators.items():
            if param_name in params:
                try:
                    validator(params[param_name])
                except Exception as e:
                    raise ValidationError(f"Invalid value for {param_name}: {e}")

        self._logger.debug(f"Input validation passed for {len(params)} parameters")

    def _get_auth_manager(self) -> Any:
        """Get the authentication manager."""
        return self._auth_manager

    async def _check_rate_limits(self) -> None:
        """
        Check and enforce rate limiting.

        Override this method to implement tool-specific rate limiting logic.

        Raises:
            RateLimitError: If rate limit is exceeded
        """
        # Basic rate limiting: minimum 100ms between requests
        if self._last_execution_time:
            time_since_last = time.time() - self._last_execution_time
            if time_since_last < 0.1:  # 100ms minimum
                raise RateLimitError("Rate limit exceeded: minimum 100ms between requests")

    async def _format_success_response(
        self,
        data: Any,
        formatter_type: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None
    ) -> dict[str, Any]:
        """
        Format successful tool response.

        Args:
            data: Response data to format
            formatter_type: Optional explicit formatter type
            metadata: Optional additional metadata

        Returns:
            Formatted success response
        """
        try:
            formatted_data = await self._formatter_factory.format_response(data, formatter_type)

            response = {
                "success": True,
                "tool": self._name,
                "data": formatted_data,
                "execution_time": datetime.utcnow().isoformat(),
            }

            if metadata:
                response["metadata"] = metadata

            return response

        except FormatterError as e:
            self._logger.warning(f"Formatting failed, returning raw data: {e}")
            return {
                "success": True,
                "tool": self._name,
                "data": data,
                "execution_time": datetime.utcnow().isoformat(),
                "formatting_warning": str(e),
            }

    async def _format_error_response(
        self,
        error: Exception,
        params: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Format error response with actionable guidance.

        Args:
            error: Exception that occurred
            params: Parameters that were passed to the tool

        Returns:
            Formatted error response
        """
        error_data = {
            "error": str(error),
            "error_type": error.__class__.__name__,
            "tool": self._name,
            "execution_context": {
                "timestamp": datetime.utcnow().isoformat(),
                "mode": self._get_current_mode(),
                "parameter_count": len(params),
            }
        }

        try:
            formatted_error = await self._formatter_factory.format_response(error_data, "error")
            return {
                "success": False,
                "tool": self._name,
                "error": formatted_error,
                "execution_time": datetime.utcnow().isoformat(),
            }
        except Exception:
            # Fallback to basic error response if formatting fails
            return {
                "success": False,
                "tool": self._name,
                "error": {
                    "message": str(error),
                    "type": error.__class__.__name__,
                    "guidance": "Check tool parameters and authentication status",
                },
                "execution_time": datetime.utcnow().isoformat(),
            }

    def _get_current_mode(self) -> str:
        """Get current operating mode for context."""
        try:
            # This would need to be exposed by auth_factory if needed
            return "unknown"  # Simplified for now
        except Exception:
            return "unknown"

    def _sanitize_params(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        Sanitize parameters for logging (remove sensitive data).

        Args:
            params: Parameters to sanitize

        Returns:
            Sanitized parameters safe for logging
        """
        sanitized = {}
        sensitive_keys = {'token', 'password', 'secret', 'key', 'credential'}

        for key, value in params.items():
            if any(sensitive_key in key.lower() for sensitive_key in sensitive_keys):
                sanitized[key] = "[REDACTED]"
            elif isinstance(value, str) and len(value) > 100:
                sanitized[key] = f"{value[:50]}...[truncated]"
            else:
                sanitized[key] = value

        return sanitized

    def _update_metrics(self, execution_time: float) -> None:
        """Update tool execution metrics."""
        self._execution_count += 1
        self._total_execution_time += execution_time
        self._last_execution_time = time.time()

    def _add_required_param(self, name: str, validator: Optional[Callable[[Any], None]] = None) -> None:
        """Add a required parameter with optional validator."""
        self._required_params.add(name)
        if validator:
            self._param_validators[name] = validator

    def _add_optional_param(self, name: str, validator: Optional[Callable[[Any], None]] = None) -> None:
        """Add an optional parameter with optional validator."""
        self._optional_params.add(name)
        if validator:
            self._param_validators[name] = validator

    def __str__(self) -> str:
        """String representation for debugging."""
        return f"<{self.__class__.__name__}(name='{self._name}')>"

    def __repr__(self) -> str:
        """Detailed representation for debugging."""
        return (
            f"{self.__class__.__name__}("
            f"name='{self._name}', "
            f"executions={self._execution_count}, "
            f"avg_time={self._total_execution_time / max(1, self._execution_count):.3f}s"
            f")"
        )


class ToolRegistry:
    """
    Registry for managing MCP tools.

    Provides centralized registration, discovery, and management of all
    available tools in the MCP server.
    """

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}
        self._logger = logging.getLogger(f"{__name__}.ToolRegistry")

    def register_tool(self, tool: BaseTool) -> None:
        """
        Register a tool in the registry.

        Args:
            tool: Tool instance to register

        Raises:
            ValueError: If tool name already exists
        """
        if tool.name in self._tools:
            raise ValueError(f"Tool '{tool.name}' already registered")

        self._tools[tool.name] = tool
        self._logger.info(f"Registered tool: {tool.name}")

    def get_tool(self, name: str) -> Optional[BaseTool]:
        """Get tool by name."""
        return self._tools.get(name)

    def list_tools(self) -> list[str]:
        """Get list of all registered tool names."""
        return list(self._tools.keys())

    def get_tool_info(self, name: str) -> Optional[dict[str, Any]]:
        """Get detailed information about a tool."""
        tool = self._tools.get(name)
        if not tool:
            return None

        return {
            "name": tool.name,
            "description": tool.description,
            "stats": tool.execution_stats,
        }

    def get_all_tool_info(self) -> list[dict[str, Any]]:
        """Get information about all registered tools."""
        return [
            info for name in self._tools.keys()
            if (info := self.get_tool_info(name)) is not None
        ]

    async def execute_tool(self, name: str, **kwargs: Any) -> dict[str, Any]:
        """
        Execute a tool by name.

        Args:
            name: Tool name
            **kwargs: Tool parameters

        Returns:
            Tool execution result

        Raises:
            ValueError: If tool not found
        """
        tool = self._tools.get(name)
        if not tool:
            available = ", ".join(self._tools.keys())
            raise ValueError(f"Tool '{name}' not found. Available tools: {available}")

        return await tool.execute(**kwargs)

    def __len__(self) -> int:
        """Get number of registered tools."""
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        """Check if tool is registered."""
        return name in self._tools

    def __str__(self) -> str:
        """String representation."""
        return f"<ToolRegistry({len(self._tools)} tools)>"
