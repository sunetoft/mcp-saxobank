xz½½z<!--
Sync Impact Report:
- Version change: N/A → 1.0.0 (Initial constitution)
- Modified principles: N/A (New constitution)
- Added sections: Core Values (4 principles), Development Standards (4 areas), Architecture Principles (3 areas)
- Removed sections: N/A
- Templates requiring updates:
  ✅ Updated: plan-template.md (Constitution Check section references this file)
  ✅ Updated: spec-template.md (Requirements align with security and testing standards)
  ✅ Updated: tasks-template.md (Task organization supports dual-mode architecture)
- Follow-up TODOs: None
-->

# MCP Saxo Constitution

## Core Values

### I. Security First (NON-NEGOTIABLE)
- All authentication credentials MUST be stored securely with appropriate file permissions (chmod 600)
- Never log sensitive data (tokens, API keys, account details)
- Implement defense-in-depth: validation at multiple layers
- All trading operations MUST require explicit user confirmation
- Fail securely: default to read-only on ambiguous permissions
- Test mode uses separate, limited-privilege tokens that expire in 24 hours
- Live mode credentials MUST be isolated from test mode credentials

**Rationale**: Financial data and trading operations require the highest security standards to protect user assets and comply with financial regulations.

### II. Reliability & Resilience
- Graceful degradation when external services fail
- Automatic retry with exponential backoff for transient failures
- Clear, actionable error messages for all failure modes
- Token refresh MUST work seamlessly without user intervention in live mode
- Test mode gracefully handles token expiry with clear re-authentication prompts
- No data loss on crashes or network interruptions
- Mode indicator MUST be present in all trading confirmations

**Rationale**: Financial systems require high availability and clear error handling to maintain user trust and prevent financial losses.

### III. Simplicity & Maintainability (NON-NEGOTIABLE)
- Single-user, local-only architecture (no premature generalization)
- Leverage existing libraries (saxo_openapi) over custom implementations
- Each MCP tool does one thing well
- Clear separation between test mode and live mode configurations
- Code MUST be readable by someone unfamiliar with the codebase
- Configuration over code for environment-specific values
- Maximum cyclomatic complexity: 10 per function

**Rationale**: Financial software must be maintainable and auditable, with clear separation of concerns to reduce risk of bugs in trading logic.

### IV. User Experience Excellence
- Natural language interaction: tools MUST understand conversational input
- Response times under 2 seconds for 95% of operations (live mode), under 20 seconds for test mode with delayed data
- Helpful error messages that suggest solutions
- Easy toggle between test and live modes without code changes
- Test mode MUST clearly indicate when using delayed data (15-20 minute delay)
- Setup process completable in under 30 minutes (test mode: under 5 minutes)
- Zero learning curve: if you can talk to Claude, you can use this system

**Rationale**: Complex financial operations must be accessible through intuitive interfaces to prevent user errors and improve adoption.

## Development Standards

### Code Quality Requirements
- Python 3.9+ with type hints for all function signatures
- Follow PEP 8 style guide with 100-character line length
- Docstrings for all public functions (Google style)
- No code duplication: extract reusable components
- Mode-specific logic MUST be clearly isolated and documented
- All configuration MUST use environment variables for sensitive data
- Input validation MUST be implemented on all user-provided data

### Testing Requirements (NON-NEGOTIABLE)
- Minimum 80% code coverage
- Unit tests MUST cover all authentication logic (both modes)
- Integration tests MUST exist for each MCP tool (both modes)
- Test mode testing using actual 24-hour tokens
- Live mode testing in simulation environment only
- Mock external API calls in unit tests
- Test error paths as thoroughly as happy paths
- Test mode-switching functionality MUST be verified

### Documentation Standards
- README with quick start achievable in under 5 minutes of reading
- Separate quick start for test mode (under 2 minutes)
- Inline comments for non-obvious logic only
- API reference auto-generated from docstrings
- Step-by-step setup guide with screenshots (both modes)
- Clear warnings about test mode limitations (delayed data, 24-hour expiry)
- Troubleshooting section with common issues
- Keep documentation next to code (avoid drift)

### Performance Requirements
- API response time: < 2 seconds (p95) for live mode
- API response time: < 20 seconds (p95) for test mode with delayed data
- Token refresh: < 1 second (live mode only)
- Memory footprint: < 100MB
- Startup time: < 500ms
- Cache hit rate: > 60% for instrument lookups (both modes)
- Rate limiting MUST prevent API abuse

## Architecture Principles

### Local-Only Deployment (NON-NEGOTIABLE)
- stdio protocol (no network exposure)
- All data stays on user's machine
- No cloud dependencies
- No telemetry or external reporting
- Audit log for all trading operations stored locally

**Rationale**: Financial data privacy and security require local-only processing to minimize attack surface and maintain user control.

### Separation of Concerns
- Authentication layer separate from API logic
- Mode management isolated in configuration layer
- MCP tool definitions separate from implementation
- Configuration management isolated
- Clear boundaries between components
- Error handling philosophy: never crash, catch all exceptions, log with context

### Mode-Specific Behaviors
**Test Mode MUST**:
- Use 24-hour access token (no refresh capability)
- Accept 15-20 minute data delays
- Clearly label all responses as "TEST MODE"
- Warn user before token expiration
- Use simplified setup (no OAuth flow)

**Live Mode MUST**:
- Implement full OAuth 2.0 with refresh tokens
- Provide real-time data
- Include production-grade error handling
- Handle automatic token management
- Require complete setup with authorization flow

## Governance

This constitution supersedes all other development practices and decisions. All implementation plans, code reviews, and feature development MUST verify compliance with these principles.

**Amendment Process**: Amendments require documentation of impact, approval rationale, and migration plan for existing code. Breaking changes to core security or reliability principles require major version increment.

**Compliance Review**: All pull requests MUST include a constitution compliance checklist. Any complexity that violates simplicity principles MUST be explicitly justified with alternatives considered.

**Quality Gates**: 
- No deployment without passing all security requirements
- No live mode deployment without comprehensive test mode validation
- Performance requirements MUST be verified before release

**Version**: 1.0.0 | **Ratified**: 2025-10-31 | **Last Amended**: 2025-10-31
