# SDD Framework - User Manual

> Complete documentation for the Spec-Driven Development Framework

## Table of Contents

1. [Introduction](#introduction)
2. [Core Concepts](#core-concepts)
3. [Installation](#installation)
4. [Project Setup](#project-setup)
5. [Writing Specs](#writing-specs)
6. [Spec Linting](#spec-linting)
7. [Dependency Analysis](#dependency-analysis)
8. [Task Decomposition](#task-decomposition)
9. [Code Generation](#code-generation)
10. [Validation & Coverage](#validation--coverage)
11. [Requirement Traceability](#requirement-traceability)
12. [CI/CD Integration](#cicd-integration)
13. [Watch Mode](#watch-mode)
14. [Integration with AI Assistants](#integration-with-ai-assistants)
15. [Configuration](#configuration)
16. [Troubleshooting](#troubleshooting)
17. [Best Practices](#best-practices)

---

## Introduction

### What is Spec-Driven Development?

Spec-Driven Development (SDD) is a methodology that places specifications at the center of the development process. Instead of jumping straight into code, you first define what you're building in a structured, machine-readable specification.

**The SDD Contract:**
```
1. NO code without a SPEC
2. NO implementation without TESTS
3. NO merge without VALIDATION
```

### Why SDD?

| Traditional Development | SDD |
|------------------------|-----|
| Idea → Code → Tests → Docs | Spec → Tests → Code → Validate |
| Documentation gets outdated | Spec IS the documentation |
| Requirements scattered | Single source of truth |
| AI assistants guess intent | AI follows explicit spec |
| Integration issues discovered late | Dependencies analyzed upfront |

### Key Benefits

1. **Clarity** - Everyone knows exactly what to build
2. **Consistency** - All code follows the same patterns
3. **Traceability** - Every line of code links to a requirement
4. **AI Optimization** - AI assistants work more effectively with specs
5. **Quality** - Linting catches issues before implementation

---

## Core Concepts

### Specs

A **spec** is a markdown document that defines a component of your system. There are three main types:

| Type | Location | Purpose |
|------|----------|---------|
| Model | `specs/models/` | Data structures, schemas, validation |
| API | `specs/api/` | REST endpoints, request/response formats |
| Feature | `specs/features/` | Business logic, user flows |

### Requirements

Every spec contains numbered requirements:

```markdown
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Users must have a valid email | Must |
| REQ-002 | Passwords must be 8+ characters | Must |
| REQ-003 | Users can have a profile picture | Should |
```

Priorities follow MoSCoW:
- **Must** - Critical, must be implemented
- **Should** - Important, high priority
- **Could** - Nice to have
- **Won't** - Out of scope (document why)

### Acceptance Criteria

Checkboxes that define "done":

```markdown
## Acceptance Criteria
- [ ] REQ-001: Email validation works
- [ ] REQ-002: Password length enforced
- [ ] All tests pass
- [ ] Coverage >= 80%
```

### Dependencies

Specs can reference other specs:

```markdown
## Dependencies
- specs/models/user.md - User data model
- specs/api/auth.md - Authentication endpoints
```

The framework automatically detects these relationships.

---

## Installation

### Prerequisites

- Python 3.8 or higher
- Git

### Method 1: Clone Repository

```bash
git clone https://gitlab.com/fprez/sdd-framework.git
cd sdd-framework
```

### Method 2: Download Script Only

```bash
curl -O https://gitlab.com/fprez/sdd-framework/-/raw/main/templates/scripts/sdd.py
```

### Verify Installation

```bash
python3 sdd.py --help
```

---

## Project Setup

### Initialize a New Project

```bash
cd your-project
python3 sdd.py init
```

This creates:

```
your-project/
├── sdd.py              # Automation script
├── CLAUDE.md           # AI assistant instructions
├── specs/
│   ├── OVERVIEW.md     # Project overview
│   ├── api/            # API specs
│   ├── models/         # Model specs
│   ├── features/       # Feature specs
│   ├── tasks/          # Task breakdowns
│   └── _templates/     # Templates
└── .sdd/
    ├── state.json      # Execution state
    ├── metrics.json    # Metrics
    ├── logs/           # Execution logs
    └── reports/        # Generated reports
```

### Project Overview

Edit `specs/OVERVIEW.md` first:

```markdown
# My Project - Specification Overview

> Version: 1.0.0
> Last Updated: 2025-01-09

## Overview
Brief description of what this project does.

## Architecture
```
┌─────────┐     ┌─────────────┐
│ Client  │────▶│   API       │
└─────────┘     └─────────────┘
```

## Tech Stack
- Language: TypeScript
- Framework: Express.js
- Database: PostgreSQL

## Requirements
| ID | Requirement | Spec |
|----|-------------|------|
| REQ-001 | User authentication | specs/features/auth.md |
| REQ-002 | User management | specs/api/users.md |
```

---

## Writing Specs

### Create from Template

```bash
# API spec
python3 sdd.py new-spec api users

# Model spec
python3 sdd.py new-spec model user

# Feature spec
python3 sdd.py new-spec feature authentication
```

### API Spec Structure

```markdown
# Users API Specification

> Spec ID: `API-001`
> Version: 1.0.0
> Status: Draft

## Overview
Brief description of this API.

## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Create user | Must |

## Endpoints

### POST /api/users
Create a new user.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "secure123"
}
```

**Response 201:**
```json
{
  "id": "usr_123",
  "email": "user@example.com"
}
```

**Response 400:**
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid email format"
  }
}
```

## Request/Response
Content-Type: application/json

## Error Handling
| Code | Status | Description |
|------|--------|-------------|
| VALIDATION_ERROR | 400 | Invalid input |
| NOT_FOUND | 404 | Resource not found |

## Behavior
- Emails must be unique
- Passwords are hashed before storage

## Examples
### Example 1: Successful creation
```bash
curl -X POST /api/users -d '{"email":"test@example.com"}'
```

## Acceptance Criteria
- [ ] REQ-001: User creation works
```

### Model Spec Structure

```markdown
# User Model Specification

> Spec ID: `MODEL-001`
> Version: 1.0.0

## Overview
User entity representing an account in the system.

## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | User has unique ID | Must |
| REQ-002 | Email must be valid format | Must |

## Schema

```typescript
interface User {
  id: string;           // UUID v4
  email: string;        // Valid email format
  passwordHash: string; // bcrypt hash
  createdAt: Date;
  updatedAt: Date;
}
```

## Validation Rules
| Field | Rule |
|-------|------|
| email | Required, valid email format, max 255 chars |
| password | Required, min 8 chars, 1 number, 1 special |

## Behavior
- ID is auto-generated on creation
- Timestamps auto-updated

## Examples
### Valid User
```json
{
  "id": "usr_abc123",
  "email": "user@example.com",
  "createdAt": "2025-01-09T10:00:00Z"
}
```

## Acceptance Criteria
- [ ] REQ-001: ID generation works
- [ ] REQ-002: Email validation works
```

### Feature Spec Structure

```markdown
# Authentication Feature Specification

> Spec ID: `FEAT-001`
> Version: 1.0.0

## Overview
User authentication flow including login, logout, and session management.

## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | User can log in with email/password | Must |
| REQ-002 | Invalid credentials return error | Must |
| REQ-003 | Sessions expire after 24 hours | Should |

## User Stories

### As a user, I want to log in so that I can access my account

**Given** I am on the login page
**When** I enter valid credentials
**Then** I am redirected to the dashboard

## Behavior

### Login Flow
1. User submits email and password
2. System validates credentials
3. If valid: create session, return token
4. If invalid: return 401 error

### Session Management
- Tokens are JWT with 24h expiry
- Refresh tokens valid for 7 days

## Error Handling
| Scenario | Response |
|----------|----------|
| Invalid credentials | 401 UNAUTHORIZED |
| Account locked | 403 FORBIDDEN |
| Server error | 500 INTERNAL_ERROR |

## Examples
### Successful Login
```json
Request: POST /api/auth/login
Body: {"email": "user@example.com", "password": "secret"}
Response: {"token": "eyJ..."}
```

## Acceptance Criteria
- [ ] REQ-001: Login works with valid credentials
- [ ] REQ-002: Error returned for invalid credentials
- [ ] REQ-003: Sessions expire correctly
```

---

## Spec Linting

### Lint a Single Spec

```bash
python3 sdd.py lint specs/api/users.md
```

Output:
```
============================================================
SPEC LINT REPORT
============================================================

Spec: specs/api/users.md
Score: 78/100
Status: ✅ PASSED

Issues (3):
├── SPEC-003: warning - Line 45: Ambiguous word 'should'
├── SPEC-007: warning - Missing ## Examples section
└── SPEC-012: info - Consider documenting edge cases

Suggestions:
├── Add ## Examples section with concrete examples
└── Add ## Edge Cases section
```

### Lint All Specs

```bash
# Summary only
python3 sdd.py lint-all

# With full details
python3 sdd.py lint-all --verbose
```

### Lint Rules Reference

| Rule | Severity | Description | Fix |
|------|----------|-------------|-----|
| SPEC-001 | error | Missing required section | Add the section |
| SPEC-002 | error | Empty section | Add content or remove |
| SPEC-003 | warning | Ambiguous language | Use specific terms |
| SPEC-004 | warning | Requirement without ID | Add REQ-XXX prefix |
| SPEC-005 | warning | Missing acceptance criteria | Add checklist |
| SPEC-006 | error | Broken spec reference | Fix path or remove |
| SPEC-007 | warning | Missing examples | Add concrete examples |
| SPEC-008 | info | Invalid version format | Use semver (X.Y.Z) |
| SPEC-009 | warning | Empty table | Add rows or remove |
| SPEC-010 | error | Duplicate requirement ID | Renumber requirements |
| SPEC-011 | info | Criteria without REQ ref | Link to requirements |
| SPEC-012 | info | Missing edge cases | Document edge cases |
| SPEC-013 | warning | Missing error handling | Add error section |
| SPEC-014 | info | Outdated changelog | Update changelog |
| SPEC-015 | warning | Inconsistent terminology | Standardize terms |

### Scoring

Specs are scored 0-100:
- **90-100**: Excellent
- **70-89**: Good (passes)
- **50-69**: Needs work (fails)
- **0-49**: Poor (fails)

Passing threshold: **70**

---

## Dependency Analysis

### View Dependency Graph

```bash
# ASCII format (terminal)
python3 sdd.py deps

# Interactive HTML
python3 sdd.py deps --html

# Mermaid diagram syntax
python3 sdd.py deps --mermaid

# JSON for programmatic use
python3 sdd.py deps --json
```

### Understanding the Graph

```
┌─ API SPECS ─────────────────────
│
├── users
│   ├─ Requirements: 6
│   ├─ Depends on: 2 specs
│   │   → user (model)
│   │   → auth (feature)
│   └─ Referenced by: 1 specs

EXECUTION ORDER (by wave):
  Wave 1: user, config
  Wave 2: users, auth
```

- **Depends on**: Specs this spec needs
- **Referenced by**: Specs that depend on this one
- **Waves**: Parallel execution groups

### Impact Analysis

Before changing a spec, understand the ripple effects:

```bash
python3 sdd.py impact specs/models/user.md
```

Output:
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

Risk Levels:
- **LOW**: 0-2 affected specs
- **MEDIUM**: 3-5 affected specs
- **HIGH**: 6+ affected specs

### Execution Waves

Get optimal parallel execution order:

```bash
python3 sdd.py waves
```

Output:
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

### Circular Dependency Detection

The framework automatically detects circular dependencies:

```
⚠️  CIRCULAR DEPENDENCY DETECTED!

Cycle 1:
  users.md → auth.md → permissions.md → users.md

Please break these cycles before proceeding.
```

---

## Task Decomposition

### Generate Tasks from Spec

```bash
python3 sdd.py decompose specs/api/users.md
```

This creates `specs/tasks/users.tasks.md`:

```markdown
# Users API - Task Breakdown

## Task Graph

┌─────────────┐     ┌─────────────┐
│  TASK-001   │     │  TASK-002   │
│ User Model  │     │  Validators │
└──────┬──────┘     └──────┬──────┘
       └────────┬──────────┘
                ▼
       ┌─────────────┐
       │  TASK-003   │
       │ User Service│
       └──────┬──────┘
              ▼
       ┌─────────────┐
       │  TASK-004   │
       │  API Routes │
       └─────────────┘

## Execution Plan

| Wave | Tasks | Parallelism |
|------|-------|-------------|
| 1 | TASK-001, TASK-002 | 2 agents |
| 2 | TASK-003 | 1 agent |
| 3 | TASK-004 | 1 agent |

## Tasks

### TASK-001: User Model
| Property | Value |
|----------|-------|
| **Type** | model |
| **Spec** | specs/models/user.md |
| **Dependencies** | none |
| **Complexity** | S |

**Description**: Create User interface and in-memory storage.

**Acceptance Criteria**:
- [ ] Interface matches spec
- [ ] Unit tests pass

**Output Files**:
- `src/models/user.ts`
- `tests/unit/user.test.ts`
```

### Task Properties

| Property | Description |
|----------|-------------|
| Type | model, service, api, utility, test |
| Spec | Source spec for this task |
| Dependencies | Tasks that must complete first |
| Complexity | S (small), M (medium), L (large) |
| Parallelizable | Can run with other tasks |

---

## Code Generation

### Auto-Execute a Spec

```bash
# Preview what will be generated
python3 sdd.py auto-execute specs/api/users.md --dry-run

# Execute full implementation
python3 sdd.py auto-execute specs/api/users.md

# Force re-implementation
python3 sdd.py auto-execute specs/api/users.md --force
```

### What Auto-Execute Does

1. **Analyzes spec** - Extracts requirements, models, endpoints
2. **Finds dependencies** - Identifies related specs
3. **Generates tasks** - Creates parallel execution plan
4. **Creates prompts** - Writes implementation prompts
5. **Executes waves** - Runs tasks in optimal order

### Manual Generation

```bash
# Generate test prompt
python3 sdd.py generate-tests specs/api/users.md

# Generate implementation prompt
python3 sdd.py generate-impl specs/api/users.md
```

Prompts are saved to `.sdd/prompts/`.

---

## Validation & Coverage

### Coverage Report

```bash
python3 sdd.py coverage
```

Output:
```
============================================================
SPEC COVERAGE REPORT
============================================================

Spec: specs/api/users.md
├── REQ-001: ✓ Implemented, ✓ Tested
├── REQ-002: ✓ Implemented, ✗ No test
├── REQ-003: ✗ Not implemented
└── Coverage: 67% (2/3 requirements)

Overall Coverage: 78%
Specs with 100%: 5/8
Specs below 80%: 2/8
```

### Full Validation

```bash
python3 sdd.py full-check
```

Checks:
- All specs pass linting
- All tests pass
- Coverage meets threshold
- No spec-code mismatches
- No circular dependencies

### Project Status

```bash
python3 sdd.py status
```

Shows:
- Spec count by type
- Implementation progress
- Test coverage
- Recent changes

---

## Requirement Traceability

The Requirement Traceability feature tracks every requirement from its definition in a spec through to its tests and implementation. This creates a complete audit trail answering:

- "Is REQ-001 implemented?"
- "Is REQ-001 tested?"
- "Which requirements have no tests?"
- "What code has no spec reference?"

### Tracing a Single Spec

```bash
python3 sdd.py trace specs/api/users.md
```

Output:
```
============================================================
REQUIREMENT TRACEABILITY: users.md
============================================================

Summary:
   Total Requirements: 6
   Fully Traced: 5 (83.3%)
   Has Tests: 6 (100.0%)
   Has Implementation: 5 (83.3%)

Requirements:
┌─────────┬──────────────────────────────┬──────────┬────────────────┬───────┬──────┐
│ ID      │ Description                  │ Priority │ Status         │ Tests │ Impl │
├─────────┼──────────────────────────────┼──────────┼────────────────┼───────┼──────┤
│ REQ-001 │ POST /api/users creates user │ Must     │ ✅ complete    │ 3     │ 2    │
│ REQ-002 │ GET /api/users/:id returns   │ Must     │ ✅ complete    │ 2     │ 1    │
│ REQ-003 │ PUT /api/users/:id updates   │ Should   │ ⚠️ missing_impl │ 2     │ 0    │
│ REQ-004 │ DELETE /api/users/:id        │ Should   │ ✅ complete    │ 1     │ 1    │
│ REQ-005 │ GET /api/users lists users   │ Could    │ ✅ complete    │ 2     │ 2    │
│ REQ-006 │ All endpoints return errors  │ Must     │ ✅ complete    │ 4     │ 2    │
└─────────┴──────────────────────────────┴──────────┴────────────────┴───────┴──────┘
```

### Status Meanings

| Status | Description |
|--------|-------------|
| ✅ complete | Has both tests AND implementation |
| ⚠️ missing_test | Has implementation but no tests |
| ⚠️ missing_impl | Has tests but no implementation |
| ❌ not_started | No tests or implementation found |

### Output Formats

The trace command supports multiple output formats:

```bash
# ASCII table (default)
python3 sdd.py trace specs/api/users.md

# HTML report (interactive)
python3 sdd.py trace specs/api/users.md --html
# Saves to: .sdd/reports/trace-users.html

# JSON (for CI/CD integration)
python3 sdd.py trace specs/api/users.md --json

# Markdown table
python3 sdd.py trace specs/api/users.md --md
```

### Project-Wide Traceability

```bash
python3 sdd.py trace-all
```

Output:
```
======================================================================
PROJECT REQUIREMENT TRACEABILITY
======================================================================

📊 Summary:
   Specs analyzed: 8
   Total requirements: 52
   Fully traced: 48 (92.3%)
   Has tests: 50 (96.2%)
   Has implementation: 48 (92.3%)

✅ user.md - 7/7 traced (100.0%)
✅ authentication.md - 11/11 traced (100.0%)
⚠️ users.md - 5/6 traced (83.3%)
✅ orders.md - 9/9 traced (100.0%)
⚠️ products.md - 8/10 traced (80.0%)
✅ config.md - 5/5 traced (100.0%)
✅ errors.md - 3/3 traced (100.0%)

Overall Health: 🟡 Warning (92.3% average coverage)
======================================================================
```

```bash
# Generate project-wide HTML report
python3 sdd.py trace-all --html
# Saves to: .sdd/reports/trace-all.html
```

### Finding Orphan Code

Orphan code is code that exists without any spec reference. This indicates either:
- Code that should be removed
- Code that needs a spec
- Missing traceability annotations

```bash
python3 sdd.py orphans
```

Output:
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

The tracer recognizes several annotation formats in code:

#### Test Files

```typescript
/**
 * @spec specs/api/users.md
 * @requirement REQ-001
 * @requirement REQ-002
 */
describe('User API', () => {
  it('REQ-001: creates user with valid email', () => {
    // test code
  });
});
```

```python
"""
@spec specs/models/user.md
@requirement REQ-001
"""
class TestUserModel:
    def test_req_001_valid_email(self):
        # test code
        pass
```

#### Implementation Files

```typescript
/**
 * @implements REQ-001
 * @spec specs/api/users.md
 */
export async function createUser(data: CreateUserDTO): Promise<User> {
  // implementation
}
```

```python
def create_user(email: str, password: str) -> User:
    """
    @implements REQ-001
    @spec specs/api/users.md
    """
    # implementation
```

### Integration with CI/CD

Use the `--json` output for CI/CD gates:

```bash
# In your CI pipeline
result=$(python3 sdd.py trace-all --json)
coverage=$(echo "$result" | jq '.summary.coverage_percent')

if (( $(echo "$coverage < 80" | bc -l) )); then
  echo "Traceability coverage below 80%"
  exit 1
fi
```

Example GitHub Actions workflow:

```yaml
- name: Check Requirement Traceability
  run: |
    python3 sdd.py trace-all --json > trace.json
    coverage=$(jq '.summary.coverage_percent' trace.json)
    if [ $(echo "$coverage < 80" | bc) -eq 1 ]; then
      echo "::error::Traceability coverage is ${coverage}%, minimum is 80%"
      exit 1
    fi
```

---

## CI/CD Integration

The SDD Framework provides comprehensive CI/CD integration to enforce quality gates automatically.

### Quick Setup

```bash
# Generate all CI configuration files
python3 sdd.py ci-setup --platform both --pre-commit
```

This creates:
- `.github/workflows/sdd-check.yml` - GitHub Actions workflow
- `.gitlab-ci-sdd.yml` - GitLab CI configuration
- `.pre-commit-config.yaml` - Pre-commit hooks

### The ci-check Command

Run all quality checks in one command:

```bash
python3 sdd.py ci-check
```

This runs:
1. **Spec Linting** - All specs pass quality rules
2. **Dependency Analysis** - No circular dependencies
3. **Requirement Traceability** - Coverage meets threshold
4. **Orphan Detection** - No untraced code

### Output Formats

```bash
# Default ASCII output
python3 sdd.py ci-check

# JSON for programmatic use
python3 sdd.py ci-check --json

# JUnit XML for test reporters
python3 sdd.py ci-check --junit
```

Example JSON output:
```json
{
  "passed": true,
  "exit_code": 0,
  "checks": [
    {
      "name": "lint",
      "passed": true,
      "message": "5/5 specs passed (avg score: 85)",
      "details": {"total": 5, "passed": 5, "avg_score": 85}
    },
    ...
  ]
}
```

### Configuring Thresholds

```bash
# Custom lint threshold (default: 70)
python3 sdd.py ci-check --lint-threshold 80

# Custom coverage threshold (default: 80)
python3 sdd.py ci-check --coverage-threshold 90

# Allow orphan code (not recommended)
python3 sdd.py ci-check --allow-orphans

# Allow circular dependencies (not recommended)
python3 sdd.py ci-check --allow-circular
```

### Exit Codes

| Code | Name | When |
|------|------|------|
| 0 | SUCCESS | All checks passed |
| 1 | GENERAL_ERROR | Unexpected error occurred |
| 2 | LINT_FAILED | Lint score below threshold |
| 3 | COVERAGE_BELOW_THRESHOLD | Traceability coverage too low |
| 4 | CIRCULAR_DEPENDENCY | Circular dependencies found |
| 5 | SPEC_INVALID | Invalid spec format |
| 6 | ORPHAN_CODE_FOUND | Code without spec references |

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `CI` | - | Auto-enables CI mode when set to any value |
| `SDD_CI` | - | Explicitly enable CI mode |
| `SDD_LINT_THRESHOLD` | 70 | Default lint score threshold |
| `SDD_COVERAGE_THRESHOLD` | 80 | Default coverage threshold |
| `NO_COLOR` | - | Disable colored output |
| `SDD_NO_COLOR` | - | Disable colored output |
| `SDD_QUIET` | - | Minimal output (errors/warnings only) |
| `SDD_FAIL_FAST` | - | Exit on first failure |

### Global CLI Flags

```bash
# Enable CI mode explicitly
python3 sdd.py --ci ci-check

# Disable colors
python3 sdd.py --no-color ci-check

# Minimal output
python3 sdd.py --quiet ci-check
```

### GitHub Actions

The generated workflow (`.github/workflows/sdd-check.yml`):
- Runs on push/PR to main branches
- Checks only when specs/src/tests change
- Comments on PRs with results
- Sets outputs for downstream jobs

Example customization:
```yaml
- name: Run SDD Checks
  id: sdd
  run: |
    python3 sdd.py ci-check \
      --lint-threshold 80 \
      --coverage-threshold 90
  continue-on-error: true

- name: Fail on SDD issues
  if: steps.sdd.outcome == 'failure'
  run: exit 1
```

### GitLab CI

The generated config (`.gitlab-ci-sdd.yml`):
- Separate jobs for lint, trace, deps
- Configurable via CI variables
- Runs on merge requests

Include in your `.gitlab-ci.yml`:
```yaml
include: '.gitlab-ci-sdd.yml'

variables:
  SDD_LINT_THRESHOLD: "80"
  SDD_COVERAGE_THRESHOLD: "90"
```

### Pre-commit Hooks

The generated config (`.pre-commit-config.yaml`):
- Lints changed spec files
- Checks dependencies
- Traces requirements

Install:
```bash
pip install pre-commit
pre-commit install
```

### CI Output Features

**GitHub Actions:**
- Uses `::error::` and `::warning::` annotations
- Creates collapsible groups with `::group::`
- Sets step outputs via `$GITHUB_OUTPUT`
- Writes job summary to `$GITHUB_STEP_SUMMARY`

**GitLab CI:**
- Uses section markers for collapsible logs
- ANSI color codes for status

### Best Practices

1. **Start with low thresholds** - Set `--lint-threshold 50` initially, increase over time
2. **Run on PRs** - Block merges that fail checks
3. **Use pre-commit** - Catch issues before push
4. **Monitor trends** - Track scores over time
5. **Fix root causes** - Don't just increase thresholds

---

## Watch Mode

Watch mode provides real-time monitoring of spec files with automatic validation on changes.

### Starting Watch Mode

```bash
# Start with all checks (lint, deps, trace)
python3 sdd.py watch

# Watch with specific checks only
python3 sdd.py watch --lint-only     # Only lint checks
python3 sdd.py watch --deps-only     # Only dependency checks
python3 sdd.py watch --trace-only    # Only traceability checks

# Disable specific checks
python3 sdd.py watch --no-lint       # Skip lint
python3 sdd.py watch --no-deps       # Skip dependencies
python3 sdd.py watch --no-trace      # Skip traceability
```

### Watch Options

| Option | Description |
|--------|-------------|
| `--lint-only` | Only run lint checks |
| `--deps-only` | Only run dependency checks |
| `--trace-only` | Only run traceability checks |
| `--no-lint` | Disable lint checks |
| `--no-deps` | Disable dependency checks |
| `--no-trace` | Disable traceability checks |
| `--open` | Auto-open HTML reports on failures |
| `--debounce <ms>` | Set debounce time (default: 500ms) |
| `--poll` | Force polling instead of native file watching |
| `--no-clear` | Don't clear screen on changes |

### How It Works

1. **Initial Scan**: On startup, watch mode runs all configured checks on existing specs
2. **File Monitoring**: Uses native file system events (with polling fallback)
3. **Debouncing**: Multiple rapid changes are batched (default 500ms)
4. **Automatic Validation**: On file change, runs configured checks
5. **Real-time Feedback**: Results displayed immediately with colors and status

### Watch Output

```
============================================================
  SDD WATCH MODE
============================================================

  Watching: /path/to/project/specs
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

### Auto-Open Reports

When using `--open`, HTML reports are automatically opened in your browser when checks fail:

```bash
python3 sdd.py watch --open
```

Reports opened on failure:
- Dependency graph: `.sdd/reports/dependency-graph.html`
- Traceability report: `.sdd/reports/trace-all.html`

### Performance Tips

1. **Use specific checks**: Run `--lint-only` for faster feedback during spec writing
2. **Adjust debounce**: Increase `--debounce 1000` for slower systems
3. **Use polling**: If native watching causes issues, use `--poll`
4. **Keep terminal visible**: Watch mode is most useful in a split terminal

### Use Cases

1. **Spec Development**: Run `watch --lint-only` while writing specs
2. **Implementation**: Run `watch --trace-only` while implementing features
3. **Full Validation**: Run `watch` before commits to catch all issues
4. **Code Review**: Run `watch --open` to auto-open reports for review

---

## Integration with AI Assistants

### CLAUDE.md

The `CLAUDE.md` file provides instructions for AI assistants:

```markdown
## The SDD Contract

1. NO CODE without a SPEC
2. NO IMPLEMENTATION without TESTS
3. NO MERGE without VALIDATION

## Workflow

1. Check if spec exists
2. Generate tests from spec
3. Implement to pass tests
4. Run validation
```

### Working with Claude Code

**Automatic Mode:**
```
"Implement the users API"
```

Claude will:
1. Check for `specs/api/users.md`
2. Generate tests first
3. Implement to pass tests
4. Run validation

**Manual Mode:**
```
"Read specs/api/users.md and generate tests"
"Read specs/api/users.md and implement"
"Run sdd.py full-check"
```

### Parallel Execution with Agents

For complex specs, use multiple agents:

```
"Execute specs/tasks/analytics.tasks.md with parallel agents"
```

Claude launches multiple Task agents for each wave:
- Wave 1: 3 agents in parallel
- Wave 2: 2 agents in parallel
- Wave 3: 1 agent

---

## Configuration

### sdd.config.json

Create in project root:

```json
{
  "specsDir": "specs",
  "srcDir": "src",
  "testsDir": "tests",

  "validation": {
    "requireSpecForCode": true,
    "requireTestsBeforeImpl": true,
    "coverageThreshold": 80,
    "strictMode": true
  },

  "linting": {
    "errorOnWarning": false,
    "minScore": 70,
    "ignoredRules": []
  },

  "generation": {
    "testFramework": "jest",
    "language": "typescript"
  }
}
```

### Environment Variables

| Variable | Description |
|----------|-------------|
| `SDD_SPECS_DIR` | Custom specs directory |
| `SDD_STRICT` | Enable strict mode |
| `SDD_DEBUG` | Enable debug output |

---

## Troubleshooting

### Common Issues

**"No spec found"**
```
Solution: Create spec first with `python3 sdd.py new-spec <type> <name>`
```

**"Lint score too low"**
```
Solution: Run `python3 sdd.py lint <spec>` and fix issues
```

**"Circular dependency"**
```
Solution: Refactor specs to break the cycle
```

**"Import error: no module named X"**
```
Solution: Ensure Python 3.8+ is installed
```

### Debug Mode

```bash
SDD_DEBUG=1 python3 sdd.py lint-all
```

### Logs

Check `.sdd/logs/` for execution logs.

---

## Best Practices

### Spec Writing

1. **Be specific** - Avoid ambiguous words (should, might, could)
2. **Use examples** - Concrete examples prevent misunderstanding
3. **Number requirements** - REQ-XXX for traceability
4. **Define errors** - Document all error scenarios
5. **Keep specs small** - One concept per spec

### Organization

1. **Use folders** - api/, models/, features/
2. **Consistent naming** - kebab-case for files
3. **Version specs** - Use semver
4. **Update changelog** - Track changes

### Workflow

1. **Spec first** - Always start with spec
2. **Lint before implement** - Fix issues early
3. **Check impact** - Before modifying existing specs
4. **Use waves** - Parallelize when possible
5. **Validate often** - Run full-check regularly

### AI Collaboration

1. **Provide spec paths** - Be explicit about which spec
2. **Use auto-execute** - For complex features
3. **Review generated code** - Verify spec compliance
4. **Keep CLAUDE.md updated** - Adjust instructions as needed

---

## Appendix

### Command Reference

```bash
# Initialization
python3 sdd.py init                    # Initialize SDD
python3 sdd.py new-spec <type> <name>  # Create spec

# Linting
python3 sdd.py lint <spec>             # Lint single spec
python3 sdd.py lint-all               # Lint all specs
python3 sdd.py lint-all --verbose     # With details

# Dependencies
python3 sdd.py deps                    # ASCII graph
python3 sdd.py deps --html            # HTML visualization
python3 sdd.py deps --mermaid         # Mermaid syntax
python3 sdd.py deps --json            # JSON output
python3 sdd.py impact <spec>          # Impact analysis
python3 sdd.py waves                  # Execution waves

# Code Generation
python3 sdd.py decompose <spec>        # Generate tasks
python3 sdd.py auto-execute <spec>     # Full implementation
python3 sdd.py generate-tests <spec>   # Test prompt
python3 sdd.py generate-impl <spec>    # Impl prompt

# Validation
python3 sdd.py validate <spec>         # Validate spec
python3 sdd.py validate-all           # Validate all
python3 sdd.py coverage               # Coverage report
python3 sdd.py full-check             # Full validation
python3 sdd.py status                 # Project status
python3 sdd.py history                # Execution history
```

### File Locations

| File | Purpose |
|------|---------|
| `sdd.py` | Main automation script |
| `CLAUDE.md` | AI assistant instructions |
| `sdd.config.json` | Configuration (optional) |
| `specs/OVERVIEW.md` | Project overview |
| `specs/api/*.md` | API specs |
| `specs/models/*.md` | Model specs |
| `specs/features/*.md` | Feature specs |
| `specs/tasks/*.md` | Task breakdowns |
| `.sdd/state.json` | Execution state |
| `.sdd/metrics.json` | Performance metrics |
| `.sdd/logs/` | Execution logs |
| `.sdd/reports/` | Generated reports |
| `.sdd/prompts/` | Generated prompts |

---

**Remember: The spec is the source of truth. When in doubt, read the spec.**
