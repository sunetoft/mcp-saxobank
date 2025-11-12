"""
Tool registry for managing MCP tools.

This module provides a centralized registry for managing tool instances,
execution, and metadata with constitutional compliance ensuring security,
reliability, simplicity, and excellent user experience.

Key Features:
- Dynamic tool registration and discovery
- Thread-safe tool execution with metrics
- Comprehensive error handling and validation
- Performance monitoring and statistics
- Constitutional compliance throughout

Constitutional Compliance:
- Security: Input validation, secure execution context, audit logging
- Reliability: Error isolation, graceful failure handling, resource management
- Simplicity: Clean registry interface, minimal complexity, clear abstractions
- User Experience: Performance metrics, helpful error messages, tool discovery
"""

import logging
import threading
from collections import defaultdict
from datetime import datetime
from typing import Any, Optional

from .base_tool import BaseTool


class ToolRegistry:
    """
    Central registry for managing MCP tools.

    Provides thread-safe registration, execution, and management of tools
    with comprehensive metrics and error handling.
    """

    def __init__(self) -> None:
        """Initialize tool registry."""
        self._tools: dict[str, BaseTool] = {}
        self._tool_metadata: dict[str, dict[str, Any]] = {}
        self._execution_stats: dict[str, dict[str, Any]] = defaultdict(lambda: {
            "total_executions": 0,
            "successful_executions": 0,
            "failed_executions": 0,
            "total_execution_time": 0.0,
            "avg_execution_time": 0.0,
            "last_execution": None,
            "last_success": None,
            "last_failure": None
        })

        self._lock = threading.RLock()
        self._logger = logging.getLogger(__name__)

        self._logger.info("Tool registry initialized")

    def register_tool(self, tool: BaseTool) -> None:
        """
        Register a tool in the registry.

        Args:
            tool: Tool instance to register

        Raises:
            ValueError: If tool is invalid or name conflicts
        """
        if not isinstance(tool, BaseTool):
            raise ValueError(f"Tool must be instance of BaseTool, got {type(tool)}")

        tool_name = tool.name
        if not tool_name:
            raise ValueError("Tool name cannot be empty")

        with self._lock:
            if tool_name in self._tools:
                self._logger.warning(f"Overriding existing tool: {tool_name}")

            self._tools[tool_name] = tool
            self._tool_metadata[tool_name] = {
                "name": tool_name,
                "description": tool.description,
                "parameters": tool.get_parameters(),
                "registered_at": datetime.utcnow().isoformat(),
                "tool_class": tool.__class__.__name__
            }

            self._logger.info(f"Registered tool: {tool_name}")

    def unregister_tool(self, tool_name: str) -> bool:
        """
        Unregister a tool from the registry.

        Args:
            tool_name: Name of tool to unregister

        Returns:
            True if tool was unregistered, False if not found
        """
        with self._lock:
            if tool_name not in self._tools:
                return False

            del self._tools[tool_name]
            if tool_name in self._tool_metadata:
                del self._tool_metadata[tool_name]

            self._logger.info(f"Unregistered tool: {tool_name}")
            return True

    def list_tools(self) -> list[str]:
        """
        Get list of registered tool names.

        Returns:
            List of tool names
        """
        with self._lock:
            return list(self._tools.keys())

    def get_tool(self, tool_name: str) -> Optional[BaseTool]:
        """
        Get tool instance by name.

        Args:
            tool_name: Name of tool to retrieve

        Returns:
            Tool instance or None if not found
        """
        with self._lock:
            return self._tools.get(tool_name)

    def get_tool_info(self, tool_name: str) -> Optional[dict[str, Any]]:
        """
        Get tool metadata by name.

        Args:
            tool_name: Name of tool

        Returns:
            Tool metadata or None if not found
        """
        with self._lock:
            metadata = self._tool_metadata.get(tool_name)
            if metadata:
                # Include execution statistics
                stats = self._execution_stats[tool_name].copy()
                return {**metadata, "execution_stats": stats}
            return None

    def get_all_tool_info(self) -> dict[str, Optional[dict[str, Any]]]:
        """
        Get metadata for all registered tools.

        Returns:
            Dictionary mapping tool names to metadata
        """
        with self._lock:
            result = {}
            for tool_name in self._tools:
                result[tool_name] = self.get_tool_info(tool_name)
            return result

    async def execute_tool(self, tool_name: str, **kwargs: Any) -> dict[str, Any]:
        """
        Execute a tool with given parameters.

        Args:
            tool_name: Name of tool to execute
            **kwargs: Tool parameters

        Returns:
            Tool execution result

        Raises:
            ValueError: If tool not found or parameters invalid
        """
        # Get tool instance
        tool = self.get_tool(tool_name)
        if not tool:
            raise ValueError(f"Tool not found: {tool_name}")

        start_time = datetime.utcnow()

        try:
            self._logger.info(f"Executing tool: {tool_name}")

            # Execute tool
            result = await tool.execute(**kwargs)

            # Update success statistics
            self._update_execution_stats(
                tool_name,
                start_time,
                success=result.get("success", False)
            )

            # Add tool metadata to result
            result["tool"] = tool_name
            result["execution_time"] = (datetime.utcnow() - start_time).total_seconds()

            return result

        except Exception as e:
            # Update failure statistics
            self._update_execution_stats(tool_name, start_time, success=False)

            self._logger.error(f"Tool execution failed: {tool_name} - {e}")

            return {
                "success": False,
                "tool": tool_name,
                "execution_time": (datetime.utcnow() - start_time).total_seconds(),
                "error": {
                    "type": "ExecutionError",
                    "message": str(e),
                    "guidance": "Please check tool parameters and try again"
                }
            }

    def _update_execution_stats(self, tool_name: str, start_time: datetime, success: bool) -> None:
        """Update execution statistics for a tool."""
        with self._lock:
            stats = self._execution_stats[tool_name]
            execution_time = (datetime.utcnow() - start_time).total_seconds()

            # Update counters
            stats["total_executions"] += 1
            if success:
                stats["successful_executions"] += 1
                stats["last_success"] = datetime.utcnow().isoformat()
            else:
                stats["failed_executions"] += 1
                stats["last_failure"] = datetime.utcnow().isoformat()

            # Update timing
            stats["total_execution_time"] += execution_time
            stats["avg_execution_time"] = (
                stats["total_execution_time"] / stats["total_executions"]
            )
            stats["last_execution"] = datetime.utcnow().isoformat()

    def get_execution_statistics(self) -> dict[str, Any]:
        """
        Get comprehensive execution statistics.

        Returns:
            Dictionary with execution statistics
        """
        with self._lock:
            total_executions = sum(
                stats["total_executions"]
                for stats in self._execution_stats.values()
            )

            total_successes = sum(
                stats["successful_executions"]
                for stats in self._execution_stats.values()
            )

            total_failures = sum(
                stats["failed_executions"]
                for stats in self._execution_stats.values()
            )

            avg_execution_time = 0.0
            if total_executions > 0:
                total_time = sum(
                    stats["total_execution_time"]
                    for stats in self._execution_stats.values()
                )
                avg_execution_time = total_time / total_executions

            return {
                "summary": {
                    "registered_tools": len(self._tools),
                    "total_executions": total_executions,
                    "successful_executions": total_successes,
                    "failed_executions": total_failures,
                    "success_rate": total_successes / total_executions if total_executions > 0 else 0,
                    "avg_execution_time": avg_execution_time
                },
                "by_tool": dict(self._execution_stats)
            }

    def health_check(self) -> dict[str, Any]:
        """
        Perform health check on registered tools.

        Returns:
            Health check results
        """
        with self._lock:
            healthy_tools = []
            unhealthy_tools = []

            for tool_name, tool in self._tools.items():
                try:
                    # Basic health check - ensure tool can provide metadata
                    if tool.description and tool.get_parameters():
                        healthy_tools.append(tool_name)
                    else:
                        unhealthy_tools.append({
                            "name": tool_name,
                            "issue": "Missing description or parameters"
                        })
                except Exception as e:
                    unhealthy_tools.append({
                        "name": tool_name,
                        "issue": f"Health check failed: {e}"
                    })

            stats = self.get_execution_statistics()

            return {
                "healthy": len(unhealthy_tools) == 0,
                "registered_tools": len(self._tools),
                "healthy_tools": healthy_tools,
                "unhealthy_tools": unhealthy_tools,
                "execution_stats": stats["summary"]
            }

    def clear_statistics(self) -> None:
        """Clear all execution statistics."""
        with self._lock:
            self._execution_stats.clear()
            self._logger.info("Execution statistics cleared")

    def get_tool_names_by_category(self) -> dict[str, list[str]]:
        """
        Group tools by category based on naming convention.

        Returns:
            Dictionary mapping categories to tool names
        """
        categories: dict[str, list[str]] = defaultdict(list)

        with self._lock:
            for tool_name in self._tools:
                # Simple categorization based on tool name prefix
                if tool_name.startswith("get_"):
                    categories["query"].append(tool_name)
                elif tool_name.startswith("search_"):
                    categories["search"].append(tool_name)
                elif tool_name.startswith("create_") or tool_name.startswith("place_"):
                    categories["action"].append(tool_name)
                elif tool_name.startswith("update_") or tool_name.startswith("modify_"):
                    categories["modification"].append(tool_name)
                elif tool_name.startswith("delete_") or tool_name.startswith("cancel_"):
                    categories["deletion"].append(tool_name)
                else:
                    categories["other"].append(tool_name)

        return dict(categories)

    def __len__(self) -> int:
        """Get number of registered tools."""
        with self._lock:
            return len(self._tools)

    def __contains__(self, tool_name: str) -> bool:
        """Check if tool is registered."""
        with self._lock:
            return tool_name in self._tools

    def __repr__(self) -> str:
        """String representation of registry."""
        with self._lock:
            tool_count = len(self._tools)
            tool_names = list(self._tools.keys())[:3]  # Show first 3

            if len(self._tools) > 3:
                tool_names.append("...")

            return f"ToolRegistry({tool_count} tools: {tool_names})"
