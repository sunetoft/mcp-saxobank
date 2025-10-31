---
description: "Task list template for feature implementation"
---

# Tasks: Saxo Bank MCP Server

**Input**: Design documents from `/specs/001-saxo-mcp-server/`
**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Tests are included based on constitution requirements (80% coverage, comprehensive testing)

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/` at repository root
- Paths align with project structure defined in plan.md

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 Create project directory structure per implementation plan
- [x] T002 Initialize Python package with pyproject.toml and dependencies (MCP SDK, saxo_openapi, python-dotenv, cryptography, pytest)
- [x] T003 [P] Configure development tools (black, mypy, pytest-cov, pytest-asyncio, freezegun)
- [x] T004 [P] Create configuration templates in config/config.test.example.json and config/config.live.example.json
- [x] T005 [P] Create .env.example with environment variables documentation
- [x] T006 [P] Setup .gitignore for Python project with credentials exclusion
- [ ] T007 [P] Initialize git repository and create initial commit

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T008 Create config/mode_manager.py with OperatingMode enum and mode detection logic
- [ ] T009 Create config/config_loader.py for JSON configuration file handling
- [ ] T010 Create auth/test_token_manager.py for 24-hour token management with expiry tracking
- [ ] T011 Create auth/oauth_manager.py for OAuth 2.0 flow and automatic token refresh
- [ ] T012 Create auth/auth_factory.py to return appropriate auth manager based on mode
- [ ] T013 Create auth/token_store.py for secure token persistence with encryption (live mode)
- [ ] T014 Create formatters/response_formatter.py for mode-aware response formatting
- [ ] T015 Create tools/base_tool.py abstract base class with mode awareness and error handling
- [ ] T016 Create client/saxo_client.py wrapper around saxo_openapi with retry logic and rate limiting
- [ ] T017 Create utils/validation.py for input validation and parameter checking
- [ ] T018 Create utils/time_utils.py for token expiry calculations and time handling
- [ ] T019 Create utils/mode_indicator.py for mode labeling and response decoration
- [ ] T020 Create src/server.py MCP server entry point with mode detection and tool registration
- [ ] T021 [P] Setup structured logging configuration with mode-aware log formatting
- [ ] T022 [P] Create test fixtures in tests/fixtures/ for mock responses and test tokens

**Checkpoint**: Foundation ready - user story implementation can now begin in parallel

---

## Phase 3: User Story 1 - Test Mode Quick Evaluation (Priority: P1) 🎯 MVP

**Goal**: Enable users to evaluate MCP server in under 5 minutes using 24-hour tokens with delayed data

**Independent Test**: Can be fully tested by obtaining a 24-hour token, setting test mode in config, and successfully querying "What positions do I have?" through Claude Desktop with "TEST MODE - Data delayed 15-20 minutes" warnings

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T023 [P] [US1] Unit test for mode_manager.py in tests/unit/config/test_mode_manager.py
- [ ] T024 [P] [US1] Unit test for test_token_manager.py in tests/unit/auth/test_test_token_manager.py
- [ ] T025 [P] [US1] Unit test for auth_factory.py in tests/unit/auth/test_auth_factory.py
- [ ] T026 [P] [US1] Unit test for response_formatter.py in tests/unit/formatters/test_response_formatter.py
- [ ] T027 [P] [US1] Integration test for test mode workflow in tests/integration/test_mode_test.py

### Implementation for User Story 1

- [ ] T028 [P] [US1] Implement get_account_summary tool in src/tools/portfolio.py extending BaseTool
- [ ] T029 [P] [US1] Implement get_positions tool in src/tools/portfolio.py with mode-aware formatting
- [ ] T030 [US1] Implement search_instruments tool in src/tools/market_data.py with delayed data indicators
- [ ] T031 [US1] Implement get_quote tool in src/tools/market_data.py with test mode warnings
- [ ] T032 [US1] Add tool registration and routing in src/server.py for portfolio and market data tools
- [ ] T033 [US1] Add comprehensive error handling for token expiry and API failures
- [ ] T034 [US1] Add token expiry warnings and countdown notifications for test mode

**Checkpoint**: At this point, User Story 1 should be fully functional - users can evaluate the system in test mode with portfolio monitoring and basic market data queries

---

## Phase 4: User Story 2 - Portfolio Monitoring & Research (Priority: P2)

**Goal**: Provide comprehensive portfolio monitoring and market research capabilities in both test and live modes

**Independent Test**: Can be tested independently by asking "Show me my positions", "What's my buying power?", and "Tell me about Microsoft stock" in either mode, delivering complete portfolio visibility and market research

### Tests for User Story 2

- [ ] T035 [P] [US2] Unit test for portfolio tools in tests/unit/tools/test_portfolio.py
- [ ] T036 [P] [US2] Unit test for market data tools in tests/unit/tools/test_market_data.py
- [ ] T037 [P] [US2] Integration test for portfolio monitoring workflow in tests/integration/test_portfolio_workflow.py

### Implementation for User Story 2

- [ ] T038 [P] [US2] Enhance get_positions tool with profit/loss calculations and performance metrics
- [ ] T039 [P] [US2] Implement get_account_balance tool in src/tools/portfolio.py with buying power calculation
- [ ] T040 [US2] Enhance search_instruments tool with advanced filtering and detailed instrument information
- [ ] T041 [US2] Implement get_instrument_details tool in src/tools/market_data.py for comprehensive security research
- [ ] T042 [US2] Add caching layer with mode-specific TTLs for instrument searches and quotes
- [ ] T043 [US2] Add batch quote functionality for multiple instruments
- [ ] T044 [US2] Implement portfolio performance calculations and reporting

**Checkpoint**: Portfolio monitoring and research capabilities are complete for both modes with comprehensive data and caching

---

## Phase 5: User Story 3 - Trade Execution (Priority: P3)

**Goal**: Enable full trading capabilities in live mode with explicit confirmations and mode indicators

**Independent Test**: Can be tested independently by attempting to place a market order with "Buy 10 shares of Apple", receiving order preview with live mode confirmation, and executing the trade

### Tests for User Story 3

- [ ] T045 [P] [US3] Unit test for order validation in tests/unit/utils/test_validation.py
- [ ] T046 [P] [US3] Unit test for trading tools in tests/unit/tools/test_trading.py
- [ ] T047 [P] [US3] Integration test for trade execution workflow in tests/integration/test_trading_workflow.py

### Implementation for User Story 3

- [ ] T048 [P] [US3] Implement order validation logic in src/utils/validation.py for all order parameters
- [ ] T049 [P] [US3] Implement preview_order tool in src/tools/trading.py with cost estimation and validation
- [ ] T050 [US3] Implement place_order tool in src/tools/trading.py with explicit confirmation flow
- [ ] T051 [US3] Implement get_orders tool in src/tools/trading.py for pending and recent orders
- [ ] T052 [US3] Implement cancel_order tool in src/tools/trading.py with confirmation
- [ ] T053 [US3] Add trading safety mechanisms and maximum order size limits
- [ ] T054 [US3] Add mode restriction for test mode (trading operations return clear error)
- [ ] T055 [US3] Add comprehensive logging for all trading operations with mode indicators

**Checkpoint**: Full trading capabilities available in live mode with safety mechanisms and clear confirmations

---

## Phase 6: User Story 4 - Live Mode Production Setup (Priority: P4)

**Goal**: Enable seamless transition from test to live mode with OAuth setup and automatic token management

**Independent Test**: Can be tested by completing OAuth flow, switching to live mode configuration, and verifying automatic token refresh works transparently

### Tests for User Story 4

- [ ] T056 [P] [US4] Unit test for oauth_manager.py in tests/unit/auth/test_oauth_manager.py
- [ ] T057 [P] [US4] Unit test for token_store.py in tests/unit/auth/test_token_store.py
- [ ] T058 [P] [US4] Integration test for OAuth flow in tests/integration/test_oauth_flow.py
- [ ] T059 [P] [US4] Integration test for mode switching in tests/integration/test_mode_switching.py

### Implementation for User Story 4

- [ ] T060 [P] [US4] Implement OAuth authorization URL generation in src/auth/oauth_manager.py
- [ ] T061 [P] [US4] Implement authorization code exchange and token retrieval in src/auth/oauth_manager.py
- [ ] T062 [US4] Implement automatic token refresh logic with 60-second buffer in src/auth/oauth_manager.py
- [ ] T063 [US4] Implement secure token encryption and storage in src/auth/token_store.py
- [ ] T064 [US4] Create OAuth setup wizard script for initial configuration
- [ ] T065 [US4] Add mode switching validation and configuration verification
- [ ] T066 [US4] Add startup mode detection and token validation

**Checkpoint**: Live mode production setup is complete with OAuth flow, automatic token management, and seamless mode switching

---

## Phase 7: History & Analytics Tools

**Goal**: Provide historical data analysis and trading performance tools

- [ ] T067 [P] Create src/tools/history.py extending BaseTool for historical data tools
- [ ] T068 [P] Implement get_order_history tool with date filtering and status filtering
- [ ] T069 [P] Implement get_transaction_history tool with performance analysis
- [ ] T070 [US4] Implement get_account_performance tool with return calculations
- [ ] T071 [P] Unit test for history tools in tests/unit/tools/test_history.py
- [ ] T072 [P] Integration test for history functionality in tests/integration/test_history.py

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Final improvements and system-wide enhancements

- [ ] T073 [P] Create comprehensive documentation in docs/setup-test-mode.md (5-minute setup guide)
- [ ] T074 [P] Create comprehensive documentation in docs/setup-live-mode.md (30-minute setup guide)
- [ ] T075 [P] Create mode switching guide in docs/switching-modes.md
- [ ] T076 [P] Create troubleshooting guide in docs/troubleshooting.md with common issues
- [ ] T077 [P] Generate API reference documentation from docstrings in docs/api-reference.md
- [ ] T078 [P] Create README.md with project overview and quick start for both modes
- [ ] T079 [P] Add performance monitoring and metrics collection with mode-specific tracking
- [ ] T080 [P] Implement mode-aware caching optimization with hit rate tracking
- [ ] T081 [P] Add comprehensive error recovery and retry mechanisms
- [ ] T082 [P] Security audit for credential storage and file permissions
- [ ] T083 [P] Performance testing and optimization for response time targets (<2s live, <20s test)
- [ ] T084 Final integration testing with real Saxo API in both modes

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3-6)**: All depend on Foundational phase completion
  - User Story 1 (P1): Can start after Foundational - No dependencies on other stories
  - User Story 2 (P2): Can start after Foundational - May enhance US1 but independently testable
  - User Story 3 (P3): Can start after Foundational - Builds on US1/US2 but independently testable
  - User Story 4 (P4): Can start after Foundational - Independent OAuth implementation
- **History & Analytics (Phase 7)**: Can start after Foundational, enhances all user stories
- **Polish (Phase 8)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Test mode evaluation - foundation for all other stories
- **User Story 2 (P2)**: Portfolio monitoring - enhances US1, independent implementation
- **User Story 3 (P3)**: Trading execution - requires US1/US2 context but independently testable
- **User Story 4 (P4)**: Live mode setup - completely independent OAuth implementation

### Within Each User Story

- Tests (included) MUST be written and FAIL before implementation
- Models/data handling before business logic
- Core functionality before enhancements
- Mode awareness integrated throughout
- Independent testing after each story completion

### Parallel Opportunities

- All Setup tasks marked [P] can run in parallel
- All Foundational tasks marked [P] can run in parallel (within Phase 2)
- Once Foundational phase completes, user stories can be worked in parallel
- All tests for a user story marked [P] can run in parallel
- Documentation tasks can be done in parallel with implementation

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1 (Test Mode Quick Evaluation)
4. **STOP and VALIDATE**: Test User Story 1 independently with 24-hour token
5. Deploy/demo test mode capabilities

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Deploy/Demo (MVP!)
3. Add User Story 2 → Test independently → Enhanced portfolio capabilities
4. Add User Story 3 → Test independently → Full trading capabilities (live mode)
5. Add User Story 4 → Test independently → Complete OAuth production setup
6. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1 (Test mode evaluation)
   - Developer B: User Story 2 (Portfolio monitoring)
   - Developer C: User Story 4 (OAuth setup)
   - Developer D: User Story 3 (Trading - after US1/US2 context available)
3. Stories complete and integrate independently

---

## Task Summary

**Total Tasks**: 84 tasks across 8 phases
**MVP Scope**: Phase 1-3 (User Story 1) = 34 tasks
**Full Feature**: All phases = 84 tasks

**Task Distribution**:
- Setup: 7 tasks
- Foundational: 15 tasks (CRITICAL - blocks everything)
- User Story 1 (P1): 12 tasks (MVP)
- User Story 2 (P2): 10 tasks
- User Story 3 (P3): 13 tasks
- User Story 4 (P4): 11 tasks
- History & Analytics: 6 tasks
- Polish & Cross-cutting: 10 tasks

**Parallel Opportunities**: 47 tasks marked [P] can run in parallel when dependencies allow

**Independent Test Criteria**:
- **US1**: 24-hour token setup → portfolio query → receive test mode warnings
- **US2**: Portfolio monitoring → market research → comprehensive data display
- **US3**: Order preview → confirmation → execution (live mode only)
- **US4**: OAuth setup → mode switching → automatic token refresh

**Mode-Specific Features**:
- Test mode: 24-hour tokens, delayed data warnings, 5-minute setup
- Live mode: OAuth 2.0, real-time data, automatic refresh, 30-minute setup
- Both modes: Complete portfolio monitoring, market research, mode indicators

This task breakdown ensures each user story can be implemented and tested independently while building toward a complete dual-mode trading system that meets all constitutional requirements.