# Implementation Plan: Saxo Bank MCP Server

**Branch**: `001-saxo-mcp-server` | **Date**: 2025-10-31 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `/specs/001-saxo-mcp-server/spec.md`

**Note**: This template is filled in by the `/speckit.plan` command. See `.specify/templates/commands/plan.md` for the execution workflow.

## Summary

A Model Context Protocol (MCP) server enabling natural language trading interactions between Claude Desktop and Saxo Bank accounts. Features dual-mode architecture: test mode (24-hour tokens, delayed data, 5-minute setup) for evaluation, and live mode (OAuth 2.0, real-time data, 30-minute setup) for production trading. Emphasizes security-first design with explicit confirmations, mode-aware responses, and local-only deployment.

## Technical Context

**Language/Version**: Python 3.9+  
**Primary Dependencies**: MCP Python SDK, saxo_openapi (community wrapper), python-dotenv, cryptography  
**Storage**: File-based configuration with encrypted credentials (no database)  
**Testing**: pytest with asyncio support, coverage reporting, time mocking for token expiry  
**Target Platform**: Local desktop (Linux/macOS/Windows) via stdio protocol
**Project Type**: Single project (MCP server)  
**Performance Goals**: <2s response time (live mode), <20s response time (test mode), <500ms startup  
**Constraints**: <100MB memory, local-only deployment, secure credential storage (chmod 600)  
**Scale/Scope**: Single-user personal trading, 18 functional requirements, 4 user stories, dual authentication modes

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

**Security First Requirements**:
- [x] Credential storage plan uses secure file permissions (chmod 600)
- [x] No sensitive data logging in design
- [x] Multi-layer validation strategy defined
- [x] User confirmation required for all trading operations
- [x] Read-only default for ambiguous permissions
- [x] Test/live mode credential isolation verified

**Reliability & Resilience Requirements**:
- [x] Graceful degradation strategy for external service failures
- [x] Exponential backoff retry logic planned
- [x] Clear error messages with actionable suggestions
- [x] Token refresh handling (live mode) and expiry warnings (test mode)
- [x] No data loss scenarios identified and mitigated

**Simplicity & Maintainability Requirements**:
- [x] Single-user, local-only architecture confirmed
- [x] Existing library usage (saxo_openapi) over custom implementations
- [x] Each MCP tool has single, clear responsibility
- [x] Test/live mode separation clearly defined
- [x] Configuration-driven environment handling
- [x] Cyclomatic complexity limit (10) design consideration

**User Experience Requirements**:
- [x] Natural language interaction design confirmed
- [x] Performance targets defined (2s live, 20s test mode)
- [x] Error message strategy provides clear solutions
- [x] Mode switching without code changes
- [x] Test mode data delay indicators planned
- [x] Setup time targets achievable (30min/5min)

**Constitution Compliance**: ✅ ALL REQUIREMENTS PASSED
- Security: File permissions enforced, credentials encrypted (live mode), input validation at multiple layers
- Reliability: Graceful error handling, automatic retries, clear recovery instructions  
- Simplicity: Single project structure, leverages saxo_openapi library, clear mode separation
- UX: MCP natural language interface, performance targets met, 5min/30min setup times achieved

## Project Structure

### Documentation (this feature)

```text
specs/[###-feature]/
├── plan.md              # This file (/speckit.plan command output)
├── research.md          # Phase 0 output (/speckit.plan command)
├── data-model.md        # Phase 1 output (/speckit.plan command)
├── quickstart.md        # Phase 1 output (/speckit.plan command)
├── contracts/           # Phase 1 output (/speckit.plan command)
└── tasks.md             # Phase 2 output (/speckit.tasks command - NOT created by /speckit.plan)
```

### Source Code (repository root)

```text
saxo-mcp-server/
├── src/
│   ├── __init__.py
│   ├── server.py                    # MCP server entry point
│   ├── config/
│   │   ├── __init__.py
│   │   ├── mode_manager.py          # Mode detection & validation  
│   │   └── config_loader.py         # Configuration file handling
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── oauth_manager.py         # OAuth flow & token management (live)
│   │   ├── test_token_manager.py    # 24-hour token management (test)
│   │   ├── auth_factory.py          # Returns appropriate auth manager
│   │   └── token_store.py           # Secure token persistence
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── portfolio.py             # Portfolio tools (positions, balances)
│   │   ├── market_data.py           # Market data tools (search, quotes)
│   │   ├── trading.py               # Trading tools (orders)
│   │   ├── history.py               # History tools (transactions, performance)
│   │   └── base_tool.py             # Base class with mode awareness
│   ├── client/
│   │   ├── __init__.py
│   │   └── saxo_client.py           # Wrapper around saxo_openapi
│   ├── formatters/
│   │   ├── __init__.py
│   │   └── response_formatter.py    # Mode-aware response formatting
│   └── utils/
│       ├── __init__.py
│       ├── validation.py            # Input validation
│       ├── time_utils.py            # Token expiry calculations
│       └── mode_indicator.py        # Mode labeling for responses

config/
├── config.test.example.json         # Test mode template
├── config.live.example.json         # Live mode template
└── .env.example

tests/
├── unit/
│   ├── config/
│   │   ├── test_mode_manager.py
│   │   └── test_config_loader.py
│   ├── auth/
│   │   ├── test_test_token_manager.py
│   │   ├── test_oauth_manager.py
│   │   └── test_auth_factory.py
│   ├── tools/
│   │   ├── test_portfolio.py
│   │   ├── test_market_data.py
│   │   └── test_trading.py
│   └── formatters/
│       └── test_response_formatter.py
├── integration/
│   ├── test_mode_test.py            # Integration tests for test mode
│   ├── test_mode_live.py            # Integration tests for live mode
│   └── test_mode_switching.py       # Mode switching tests
└── fixtures/
    ├── test_tokens.json
    └── mock_responses.json

docs/
├── setup-test-mode.md               # Test mode quick start (5 min)
├── setup-live-mode.md               # Live mode setup guide (30 min)
├── switching-modes.md               # How to switch between modes
├── api-reference.md                 # Auto-generated from docstrings
└── troubleshooting.md               # Common issues and solutions

pyproject.toml                       # Python project configuration
README.md                            # Main project documentation
```

**Structure Decision**: Single project structure selected as this is a standalone MCP server with no frontend/backend separation needed. The structure emphasizes mode-aware components with clear separation between authentication strategies, tool implementations, and response formatting to support the dual-mode architecture requirements.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
