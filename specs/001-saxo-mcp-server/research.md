# Research: Saxo Bank MCP Server

**Feature**: Saxo Bank MCP Server  
**Date**: 2025-10-31  
**Purpose**: Resolve technical unknowns and establish implementation approach

## MCP Python SDK Integration

**Decision**: Use official MCP Python SDK with stdio transport  
**Rationale**: 
- Official SDK provides type safety and protocol compliance
- stdio transport is the standard for local MCP servers with Claude Desktop
- Active development and documentation from Anthropic
- Handles JSON-RPC protocol complexity automatically

**Alternatives considered**:
- Custom MCP implementation: Rejected due to protocol complexity and maintenance burden
- WebSocket transport: Rejected as not supported by Claude Desktop for local servers

**Implementation approach**:
```python
from mcp import server, types
import asyncio

# Server initialization with stdio transport
server = server.Server("saxo-bank-mcp")

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    # Tool routing and execution
    pass
```

## Saxo Bank API Integration

**Decision**: Use saxo_openapi community library as primary API client  
**Rationale**:
- Well-maintained community wrapper with active development
- Handles authentication flows (both OAuth and token-based)
- Provides typed Python interfaces for Saxo's 17 service groups
- Reduces custom HTTP client implementation complexity
- Supports both simulation and live environments

**Alternatives considered**:
- Direct HTTP requests with requests library: Rejected due to authentication complexity
- Official Saxo SDK: None exists for Python

**Implementation approach**:
```python
from saxo_openapi import API

# Dual client initialization based on mode
if mode_manager.is_test_mode():
    client = API(access_token=test_token, environment="sim")
else:
    client = API(access_token=oauth_token, environment="live")
```

## Dual Authentication Architecture

**Decision**: Factory pattern with mode-specific auth managers  
**Rationale**:
- Clear separation of concerns between test and live authentication
- Enables independent testing of each mode
- Simplifies token management logic
- Allows for different error handling strategies per mode

**Implementation approach**:
```python
class AuthFactory:
    @staticmethod
    def create_auth_manager(mode: OperatingMode, config: dict):
        if mode == OperatingMode.TEST:
            return TestTokenManager(config)
        return OAuthManager(config)
```

**Test Mode Strategy**:
- Store 24-hour token in plain text (acceptable due to short expiry)
- Track expiration timestamp for warnings
- No refresh capability (by design)
- Clear error messages on expiry with renewal instructions

**Live Mode Strategy**:
- Encrypt access and refresh tokens using Fernet symmetric encryption
- Derive encryption key from machine identifier + user-provided passphrase
- Automatic token refresh before expiry (60-second buffer)
- Secure storage with file permissions (chmod 600)

## Configuration Management

**Decision**: JSON configuration files with environment variable overrides  
**Rationale**:
- JSON provides structured configuration with type validation
- Environment variables allow secure credential injection
- Mode-specific config files enable clean separation
- File-based approach aligns with local-only architecture

**Structure**:
```json
{
  "version": "1.0",
  "mode": "test|live",
  "environment": "sim|live",
  "test_mode": { /* test-specific config */ },
  "live_mode": { /* live-specific config */ },
  "cache": { /* caching TTL settings */ }
}
```

## Mode-Aware Response Formatting

**Decision**: Decorator pattern with mode-specific formatters  
**Rationale**:
- Consistent response formatting across all tools
- Easy to add mode indicators and warnings
- Centralizes display logic for maintenance
- Supports different formatting per mode

**Implementation approach**:
```python
class ResponseFormatter:
    def format_response(self, data: dict, response_type: str) -> str:
        output = [self.mode_manager.get_mode_label()]
        
        if self.mode_manager.is_test_mode():
            warning = self.auth_manager.get_expiry_warning()
            if warning:
                output.append(warning)
        
        output.append(self._format_data(data, response_type))
        return "\n".join(output)
```

## Error Handling Strategy

**Decision**: Hierarchical error handling with mode-specific recovery  
**Rationale**:
- Different error scenarios require different handling per mode
- Clear user guidance improves troubleshooting experience
- Graceful degradation maintains system reliability

**Error Categories**:
1. **Authentication Errors**:
   - Test mode: Clear expiry messages with renewal steps
   - Live mode: Automatic refresh attempts, then re-auth guidance

2. **API Errors**: 
   - Retry with exponential backoff for transient failures
   - Clear error messages with suggested actions
   - Preserve error context for debugging

3. **Network Errors**:
   - Timeout handling with configurable retry counts
   - Connection failure guidance
   - Rate limiting respect

## Caching Strategy

**Decision**: In-memory caching with mode-specific TTLs  
**Rationale**:
- Reduces API calls and improves response times
- Different cache durations appropriate for delayed vs real-time data
- Simple LRU cache sufficient for single-user scenario

**Cache Configuration**:
- Test mode: Longer TTLs due to data delay (60s quotes, 1h instruments)
- Live mode: Shorter TTLs for real-time data (5s quotes, 1h instruments)
- Never cache: Positions, balances, orders (always fetch fresh)

## Testing Approach

**Decision**: Multi-tier testing with real token integration  
**Rationale**:
- Unit tests for isolated component logic
- Integration tests with actual Saxo API (simulation environment)
- Mode-switching tests to ensure clean transitions

**Testing Strategy**:
- Unit tests: Mock external dependencies, focus on business logic
- Integration tests: Use actual 24-hour tokens for test mode validation
- Live mode testing: Simulation environment only (never live trading)
- Time mocking: freezegun for token expiry scenarios

## Performance Optimization

**Decision**: Async/await throughout with connection pooling  
**Rationale**:
- MCP protocol is inherently async
- Multiple concurrent API calls possible (portfolio + quotes)
- Connection reuse reduces latency

**Optimization Techniques**:
- Async HTTP client with connection pooling
- Concurrent API calls where possible
- Response caching with appropriate TTLs
- Lazy loading of expensive operations

## Security Implementation

**Decision**: Defense-in-depth with multiple validation layers  
**Rationale**:
- Financial data requires maximum security
- Input validation prevents injection attacks
- Secure storage protects credentials
- Audit logging provides accountability

**Security Measures**:
- Input validation on all user parameters
- File permission enforcement (chmod 600 for config)
- Token encryption for live mode credentials
- Audit logging for all trading operations
- Rate limiting to prevent API abuse
- No sensitive data in logs or error messages

## Development Workflow

**Decision**: TDD with constitution compliance checks  
**Rationale**:
- Financial software requires high reliability
- Tests document expected behavior
- Constitution compliance ensures quality standards

**Workflow**:
1. Write failing tests for new functionality
2. Implement minimum code to pass tests
3. Refactor with constitution compliance check
4. Integration test with actual Saxo API
5. Update documentation

## Deployment Strategy

**Decision**: Package distribution with setup automation  
**Rationale**:
- Easy installation for end users
- Consistent environment setup
- Clear migration path between modes

**Distribution approach**:
- Python package with entry points
- Example configuration files
- Setup scripts for both modes
- Clear documentation for each mode

## Risk Mitigation

**Identified Risks and Mitigations**:

1. **Token Expiry During Operation**:
   - Risk: User loses access mid-session
   - Mitigation: Proactive warnings, graceful error handling

2. **API Rate Limiting**:
   - Risk: Requests blocked by Saxo
   - Mitigation: Respect rate limits, queue requests

3. **Network Failures During Trading**:
   - Risk: Uncertain order status
   - Mitigation: Order status verification, clear error messages

4. **Configuration Errors**:
   - Risk: Wrong mode or invalid credentials
   - Mitigation: Configuration validation on startup

5. **Mode Confusion**:
   - Risk: User thinks they're in live mode when in test
   - Mitigation: Clear mode indicators in all responses