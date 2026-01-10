# SDD Framework

> **Spec-Driven Development** - A methodology and toolset for AI-assisted software development where specifications are the source of truth.

[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.8+-green.svg)](https://python.org)
[![GitLab CI](https://gitlab.com/akercito/sdd-framework/badges/main/pipeline.svg)](https://gitlab.com/akercito/sdd-framework/-/pipelines)

## Installation

### Via pip from GitLab (Recommended)

```bash
# Install latest version
pip install git+https://gitlab.com/akercito/sdd-framework.git

# Install specific version
pip install git+https://gitlab.com/akercito/sdd-framework.git@v1.7.0

# Install with MCP server support (Python 3.10+)
pip install "sdd-framework[mcp] @ git+https://gitlab.com/akercito/sdd-framework.git"
```

### From Source

```bash
git clone https://gitlab.com/akercito/sdd-framework.git
cd sdd-framework
pip install -e .

# With MCP support
pip install -e ".[mcp]"
```

## What is Spec-Driven Development?

```
Traditional:  Idea → Code → Tests → Docs (chaos)
SDD:          Spec → Tests → Code → Validate (order)
```

**The SDD Contract:**
1. NO code without a SPEC
2. NO implementation without TESTS
3. NO merge without VALIDATION

## Key Features

| Feature | Description |
|---------|-------------|
| **Spec Templates** | Consistent markdown templates for APIs, models, and features |
| **Spec Linting** | 15 rules for validating spec quality, structure, and consistency |
| **Dependency Graph** | Visualizes relationships between specs (ASCII, HTML, Mermaid) |
| **Impact Analysis** | Shows cascade effects when changing a spec |
| **Wave Execution** | Optimal parallel execution ordering using topological sort |
| **Task Decomposition** | Breaks specs into parallelizable implementation tasks |
| **Coverage Tracking** | Maps requirements to tests and implementation |
| **Requirement Traceability** | Tracks requirements from spec → tests → code with full matrix |
| **Orphan Detection** | Finds code without spec references |
| **Metrics & Logging** | Execution tracking and reporting |

## Quick Start

```bash
# Install the framework
pip install sdd-framework

# Initialize SDD in your project
cd /path/to/your/project
sdd init

# Create a new spec
sdd new-spec api users

# Validate all specs
sdd lint-all

# View dependency graph
sdd deps

# Generate task breakdown
sdd decompose specs/api/users.md
```

### Alternative: Direct Script Usage

```bash
# Clone the framework
git clone https://github.com/akercito/sdd-framework.git
cd sdd-framework

# Copy to your project
cp templates/scripts/sdd.py /path/to/your/project/
cp -r templates/specs /path/to/your/project/

# Use directly
python3 sdd.py init
```

## Project Structure

```
your-project/
├── sdd.py                  # Main SDD automation script
├── CLAUDE.md               # AI assistant instructions
├── specs/
│   ├── OVERVIEW.md         # Project overview spec
│   ├── api/                # API endpoint specs
│   ├── models/             # Data model specs
│   ├── features/           # Feature/business logic specs
│   ├── tasks/              # Task breakdown files
│   └── _templates/         # Spec templates
└── .sdd/
    ├── state.json          # Execution state
    ├── metrics.json        # Performance metrics
    ├── logs/               # Execution logs
    └── reports/            # Generated reports (HTML graphs, coverage)
```

## Shell Completion

Enable tab completion for sdd commands:

**Bash** (add to `~/.bashrc`):
```bash
eval "$(sdd completion bash)"
```

**Zsh** (add to `~/.zshrc`):
```bash
eval "$(sdd completion zsh)"
```

**Fish** (save to `~/.config/fish/completions/sdd.fish`):
```bash
sdd completion fish > ~/.config/fish/completions/sdd.fish
```

Features:
- Command name completion
- Option completion for each command
- File path completion for spec files
- Spec type completion for `new-spec` (model, api, feature, tasks)

## Commands Reference

### Spec Management

| Command | Description |
|---------|-------------|
| `init` | Initialize SDD in current directory |
| `new-spec <type> <name>` | Create spec from template (api/model/feature) |
| `validate-spec <spec>` | Validate a single spec structure |
| `validate-all` | Validate all specs |

### Spec Linting

| Command | Description |
|---------|-------------|
| `lint <spec>` | Lint a single spec for quality issues |
| `lint-all` | Lint all specs with summary report |
| `lint-all --verbose` | Show all issues for all specs |

### Dependency Analysis

| Command | Description |
|---------|-------------|
| `deps` | Show ASCII dependency graph |
| `deps --html` | Generate interactive HTML visualization |
| `deps --mermaid` | Output Mermaid diagram syntax |
| `deps --json` | Output JSON for programmatic use |
| `impact <spec>` | Analyze impact of changing a spec |
| `waves` | Show optimal execution order by waves |

### Requirement Traceability

| Command | Description |
|---------|-------------|
| `trace <spec>` | Trace requirements from spec to tests and implementation |
| `trace <spec> --html` | Generate interactive HTML traceability report |
| `trace <spec> --json` | Output JSON for programmatic use |
| `trace <spec> --md` | Output markdown table format |
| `trace-all` | Trace all specs in project with summary |
| `trace-all --html` | Generate project-wide HTML traceability report |
| `orphans` | Find code files without spec traceability |

### Code Generation

| Command | Description |
|---------|-------------|
| `decompose <spec>` | Generate task breakdown file |
| `auto-execute <spec>` | Full automatic implementation |
| `auto-execute <spec> --dry-run` | Preview without generating |
| `generate-tests <spec>` | Generate test prompt |
| `generate-impl <spec>` | Generate implementation prompt |

### Validation & Coverage

| Command | Description |
|---------|-------------|
| `coverage` | Show spec-to-code coverage |
| `full-check` | Full project validation |
| `status` | Show project status |
| `logs` | View execution logs |
| `report` | Generate or view execution reports |

### CI/CD Integration

| Command | Description |
|---------|-------------|
| `ci-check` | Run all CI checks (lint, deps, trace, orphans) |
| `ci-check --lint-threshold 80` | Set minimum lint score |
| `ci-check --coverage-threshold 90` | Set minimum coverage |
| `ci-check --json` | Output as JSON for CI systems |
| `ci-check --junit` | Output as JUnit XML for test reporters |
| `ci-setup` | Generate CI/CD configuration files |
| `ci-setup --platform github` | GitHub Actions only |
| `ci-setup --platform gitlab` | GitLab CI only |
| `ci-setup --pre-commit` | Include pre-commit hooks |

### Watch Mode

| Command | Description |
|---------|-------------|
| `watch` | Watch specs for changes and auto-validate |
| `watch --lint-only` | Only run lint checks |
| `watch --deps-only` | Only run dependency checks |
| `watch --trace-only` | Only run traceability checks |
| `watch --no-lint` | Disable lint checks |
| `watch --open` | Auto-open HTML reports on failures |
| `watch --debounce 1000` | Set debounce time (ms) |
| `watch --poll` | Force polling instead of native watching |
| `watch --no-clear` | Don't clear screen on changes |

### Global Flags

| Flag | Description |
|------|-------------|
| `--ci` | Enable CI mode (auto-detected from CI env var) |
| `--no-color` | Disable colored output |
| `--quiet` | Minimal output (errors and warnings only) |

## Spec Linting

The linter checks specs against 15 quality rules:

| Rule | Category | Description |
|------|----------|-------------|
| SPEC-001 | Structure | Missing required sections |
| SPEC-002 | Structure | Empty sections |
| SPEC-003 | Language | Ambiguous words (might, could, maybe) |
| SPEC-004 | Requirements | Requirements without IDs |
| SPEC-005 | Completion | Missing acceptance criteria |
| SPEC-006 | References | Broken spec references |
| SPEC-007 | Examples | Missing examples section |
| SPEC-008 | Metadata | Invalid version format |
| SPEC-009 | Tables | Empty or malformed tables |
| SPEC-010 | Requirements | Duplicate requirement IDs |
| SPEC-011 | Traceability | Acceptance criteria without REQ refs |
| SPEC-012 | Edge Cases | Missing edge case documentation |
| SPEC-013 | Errors | Missing error handling docs |
| SPEC-014 | Metadata | Outdated changelog |
| SPEC-015 | Consistency | Inconsistent terminology |

Example output:
```
============================================================
SPEC LINT REPORT
============================================================

Spec: specs/api/users.md
Score: 84/100
Status: ✅ PASSED

Issues (2):
├── SPEC-003: warning - Line 45: Ambiguous word 'should'
└── SPEC-012: info - Consider documenting edge cases

Suggestions:
└── Add ## Edge Cases section
```

## Dependency Graph

Analyze and visualize spec relationships:

```bash
# ASCII visualization (default)
python3 sdd.py deps
```
```
┌─ API SPECS ─────────────────────
│
├── users
│   ├─ Requirements: 6
│   ├─ Depends on: 1 specs
│   │   → user (model)
│   └─ Referenced by: 2 specs

EXECUTION ORDER (by wave):
  Wave 1: user, config
  Wave 2: users, auth
  Wave 3: api-gateway
```

```bash
# Interactive HTML with Mermaid diagrams
python3 sdd.py deps --html
# Saves to: .sdd/reports/dependency-graph.html
```

## Impact Analysis

Understand the ripple effects before changing a spec:

```bash
python3 sdd.py impact specs/models/user.md
```
```
============================================================
IMPACT ANALYSIS
============================================================

Spec: user.md
Risk Level: HIGH
Total Affected: 5 specs

Direct Dependents:
├── users.md (API)
└── authentication.md (feature)

All Affected (cascade):
├── users.md
├── authentication.md
├── registration.md
├── admin-api.md
└── user-service.md

⚠️  HIGH RISK: Many specs depend on this
```

## Wave-Based Execution

Get optimal parallel execution order:

```bash
python3 sdd.py waves
```
```
============================================================
EXECUTION WAVES
============================================================

Total Specs: 8
Total Waves: 3
Max Parallelism: 4 specs

Wave 1 (4 parallel):
  • user-model
  • config
  • errors
  • constants

Wave 2 (3 parallel):
  • user-service
  • auth-service
  • logger

Wave 3 (1 serial):
  • api-gateway

✓ No circular dependencies
```

## Requirement Traceability

Track requirements from specification through tests to implementation:

```bash
# Trace a single spec
python3 sdd.py trace specs/api/users.md
```
```
============================================================
REQUIREMENT TRACEABILITY: users.md
============================================================

Summary:
   Total Requirements: 6
   Fully Traced: 6 (100.0%)
   Has Tests: 6 (100.0%)
   Has Implementation: 6 (100.0%)

Requirements:
┌─────────┬──────────────────────────────┬──────────┬────────────┬───────┬──────┐
│ ID      │ Description                  │ Priority │ Status     │ Tests │ Impl │
├─────────┼──────────────────────────────┼──────────┼────────────┼───────┼──────┤
│ REQ-001 │ POST /api/users creates user │ Must     │ ✅ complete │ 3     │ 2    │
│ REQ-002 │ GET /api/users/:id returns   │ Must     │ ✅ complete │ 2     │ 1    │
│ REQ-003 │ PUT /api/users/:id updates   │ Should   │ ⚠️ missing_test │ 0  │ 1    │
└─────────┴──────────────────────────────┴──────────┴────────────┴───────┴──────┘
```

```bash
# Generate HTML report
python3 sdd.py trace specs/api/users.md --html
# Saves to: .sdd/reports/trace-users.html
```

```bash
# Trace all specs in project
python3 sdd.py trace-all
```
```
======================================================================
PROJECT REQUIREMENT TRACEABILITY
======================================================================

📊 Summary:
   Specs analyzed: 5
   Total requirements: 44
   Fully traced: 44 (100.0%)
   Has tests: 44 (100.0%)
   Has implementation: 44 (100.0%)

✅ OVERVIEW.md - 9/9 traced (100.0%)
✅ analytics.md - 11/11 traced (100.0%)
✅ short-url.md - 7/7 traced (100.0%)
✅ urls.md - 6/6 traced (100.0%)

Overall Health: 🟢 Healthy (100.0% average coverage)
======================================================================
```

```bash
# Find orphan code (no spec references)
python3 sdd.py orphans
```
```
============================================================
ORPHAN CODE DETECTION
============================================================

⚠️  Found orphan code files:

Tests without spec references:
├── tests/unit/utils.test.ts
│   └── Lines: 15, 42, 78
└── tests/e2e/helpers.test.ts
    └── Lines: 23

Source without spec references:
├── src/utils/helpers.ts
│   └── Lines: 10, 45
└── src/services/legacy.ts
    └── Lines: 8, 22, 56

Suggestion: Add @spec annotations to link to relevant specs
============================================================
```

### Annotation Formats

The tracer recognizes these annotation formats:

**In test files:**
```typescript
/**
 * @spec specs/api/users.md
 * @requirement REQ-001
 */
describe('User creation', () => { ... });

// Or in describe names
describe('REQ-001: User creation works', () => { ... });
```

**In implementation files:**
```typescript
/**
 * @implements REQ-001
 * @spec specs/api/users.md
 */
export function createUser() { ... }
```

## CI/CD Integration

Automatic quality gates for your CI/CD pipeline.

### Quick Setup

```bash
# Generate CI configuration files
python3 sdd.py ci-setup --platform both --pre-commit
```

This creates:
- `.github/workflows/sdd-check.yml` - GitHub Actions workflow
- `.gitlab-ci-sdd.yml` - GitLab CI configuration
- `.pre-commit-config.yaml` - Pre-commit hooks

### Running CI Checks

```bash
# Run all checks
python3 sdd.py ci-check

# With custom thresholds
python3 sdd.py ci-check --lint-threshold 80 --coverage-threshold 90

# JSON output for CI systems
python3 sdd.py ci-check --json

# JUnit XML for test reporters
python3 sdd.py ci-check --junit
```

### Exit Codes

| Code | Name | Description |
|------|------|-------------|
| 0 | SUCCESS | All checks passed |
| 1 | GENERAL_ERROR | Unexpected error |
| 2 | LINT_FAILED | Spec lint score below threshold |
| 3 | COVERAGE_BELOW_THRESHOLD | Traceability coverage too low |
| 4 | CIRCULAR_DEPENDENCY | Circular dependencies detected |
| 5 | SPEC_INVALID | Invalid spec format |
| 6 | ORPHAN_CODE_FOUND | Code without spec references |

### Environment Variables

| Variable | Description |
|----------|-------------|
| `CI` | Auto-enables CI mode when set |
| `SDD_LINT_THRESHOLD` | Default lint threshold (70) |
| `SDD_COVERAGE_THRESHOLD` | Default coverage threshold (80) |
| `NO_COLOR` | Disable colored output |
| `SDD_QUIET` | Minimal output |

### GitHub Actions Example

```yaml
- name: Run SDD Checks
  run: python3 sdd.py ci-check --lint-threshold 70 --coverage-threshold 80
```

### GitLab CI Example

```yaml
include: '.gitlab-ci-sdd.yml'

variables:
  SDD_LINT_THRESHOLD: "80"
  SDD_COVERAGE_THRESHOLD: "90"
```

## Watch Mode

Real-time monitoring of spec files with automatic validation on changes:

```bash
# Start watch mode (all checks)
python3 sdd.py watch

# Watch with specific checks only
python3 sdd.py watch --lint-only
python3 sdd.py watch --deps-only
python3 sdd.py watch --trace-only

# Disable specific checks
python3 sdd.py watch --no-lint --no-deps

# Auto-open HTML reports on failures
python3 sdd.py watch --open

# Custom debounce interval
python3 sdd.py watch --debounce 1000

# Force polling (instead of native file watching)
python3 sdd.py watch --poll

# Don't clear screen on changes
python3 sdd.py watch --no-clear
```

Watch mode output:
```
============================================================
  SDD WATCH MODE
============================================================

  Watching: /path/to/specs
  Checks: lint, deps, trace
  Debounce: 500ms

  Press Ctrl+C to stop

------------------------------------------------------------

[12:34:56] Changes detected:
  • OVERVIEW.md
  • users.md

Results: (took 125ms)

  ✅ Lint: score 85/100
  ✅ Dependencies: OK
  ✅ Traceability: 95.5% coverage

------------------------------------------------------------
  ✅ ALL CHECKS PASSED
------------------------------------------------------------

  Watching for changes...
```

## Spec Format

Every spec follows this structure:

```markdown
# [Name] Specification

> Spec ID: `TYPE-001`
> Version: 1.0.0
> Status: Draft | Approved | Implemented

## Overview
Brief description of what this spec defines.

## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Description | Must/Should/Could |

## Schema/Interface
Data structures with types.

## Behavior
Expected behavior for normal and edge cases.

## Error Handling
How errors are handled.

## Examples
Concrete input/output examples.

## Acceptance Criteria
- [ ] REQ-001: Checklist item
- [ ] REQ-002: Another item

## Changelog
| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | 2025-01-09 | Initial |
```

## Integration with Claude Code

The `CLAUDE.md` file instructs AI assistants to:

1. **Check specs first** - Verifies spec exists before implementing
2. **Generate tests first** - Creates tests before code (TDD)
3. **Follow specs exactly** - Implementation matches spec precisely
4. **Add traceability** - Links code to requirements
5. **Run validation** - Full check before completion

## MCP Server for AI Integration

The SDD Framework includes an MCP (Model Context Protocol) server that exposes all SDD tools for use with Claude and other AI assistants.

### Quick Setup

```bash
# Install dependencies
pip install mcp pydantic

# Configure Claude Code (~/.config/claude-code/settings.json):
{
  "mcpServers": {
    "sdd": {
      "command": "python3",
      "args": ["/path/to/sdd-framework/mcp-server/sdd_mcp_server.py"]
    }
  }
}
```

### Available MCP Tools

| Tool | Description |
|------|-------------|
| `sdd_init` | Initialize SDD in a project |
| `sdd_status` | Get project status |
| `sdd_new_spec` | Create spec from template |
| `sdd_lint` | Lint a single spec |
| `sdd_lint_all` | Lint all specs |
| `sdd_deps` | Show dependency graph |
| `sdd_waves` | Calculate execution waves |
| `sdd_impact` | Analyze change impact |
| `sdd_trace` | Trace requirements |
| `sdd_decompose` | Decompose spec to tasks |
| `sdd_generate_tests` | Generate test prompt |
| `sdd_generate_impl` | Generate implementation prompt |
| `sdd_ci_check` | Run CI checks |
| `sdd_validate` | Validate implementation |

See [mcp-server/README.md](mcp-server/README.md) for detailed documentation.

## Workflow Example

```bash
# 1. Create spec
python3 sdd.py new-spec api orders

# 2. Edit with your requirements
vim specs/api/orders.md

# 3. Lint the spec
python3 sdd.py lint specs/api/orders.md

# 4. Check impact
python3 sdd.py impact specs/api/orders.md

# 5. Check execution order
python3 sdd.py waves

# 6. Generate tasks for parallel execution
python3 sdd.py decompose specs/api/orders.md

# 7. Auto-execute with Claude Code
python3 sdd.py auto-execute specs/api/orders.md

# 8. Verify coverage
python3 sdd.py coverage
```

## Documentation

- [Quick Start Guide](QUICK_START.md) - Get started in 5 minutes
- [User Manual](USER_MANUAL.md) - Complete documentation
- [Spec Templates](templates/specs/_templates/) - Template reference

## Configuration

Create `sdd.config.json` in your project:

```json
{
  "validation": {
    "requireSpecForCode": true,
    "requireTestsBeforeImpl": true,
    "coverageThreshold": 80,
    "strictMode": true
  },
  "linting": {
    "errorOnWarning": false,
    "minScore": 70
  },
  "testing": {
    "runner": "pytest",
    "patterns": ["tests/**/*.py", "test_*.py"]
  }
}
```

### Test Runner Auto-Detection

SDD automatically detects your test runner based on project files:

| File Present | Runner Used |
|--------------|-------------|
| `package.json` | npm (Jest) |
| `pytest.ini` / `pyproject.toml` | pytest |
| `go.mod` | go test |
| `Cargo.toml` | cargo test |

Override with `testing.runner` in config.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Write specs for new features (SDD applies here too!)
4. Submit a pull request

## License

MIT License

## Changelog

| Version | Date | Changes |
|---------|------|---------|
| 1.7.0 | 2026-01-09 | Shell completion (bash/zsh/fish), installable package, GitLab CI/CD pipeline, thread-safe MCP server |
| 1.6.1 | 2026-01-09 | URL Shortener E2E integration test (11 phases, 56 checks) |
| 1.6.0 | 2026-01-09 | Added MCP Server for Claude integration (14 tools), structured Pydantic responses |
| 1.5.1 | 2026-01-09 | Bug fixes for state corruption, config handling, concurrent operations |
| 1.5.0 | 2026-01-09 | Added `init` command, configurable test runners (npm/pytest/go/cargo), comprehensive regression tests |
| 1.4.0 | 2026-01-09 | Added Watch Mode with real-time spec monitoring, file watching with polling fallback, debouncing |
| 1.3.0 | 2026-01-09 | Added CI/CD Integration Kit (ci-check, ci-setup), GitHub/GitLab templates, pre-commit hooks |
| 1.2.0 | 2026-01-09 | Added requirement traceability matrix (trace, trace-all, orphans), multi-format output |
| 1.1.0 | 2025-01-09 | Added spec linting (15 rules), dependency graph, impact analysis, wave execution |
| 1.0.0 | 2025-01-09 | Initial release with task decomposition, auto-execute, coverage tracking |

See [CHANGELOG.md](CHANGELOG.md) for detailed release notes.

---

**Remember: The spec is the source of truth. When in doubt, read the spec.**
