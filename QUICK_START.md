# SDD Framework - Quick Start Guide

Get up and running with Spec-Driven Development in 5 minutes.

## Step 1: Install the Framework

```bash
# Clone the repository
git clone https://gitlab.com/fprez/sdd-framework.git

# Or download just the essentials
curl -O https://gitlab.com/fprez/sdd-framework/-/raw/main/templates/scripts/sdd.py
```

## Step 2: Set Up Your Project

```bash
# Navigate to your project
cd your-project

# Copy the SDD script
cp /path/to/sdd-framework/templates/scripts/sdd.py .

# Initialize SDD
python3 sdd.py init
```

This creates:
```
your-project/
├── sdd.py
├── CLAUDE.md
├── specs/
│   ├── OVERVIEW.md
│   ├── api/
│   ├── models/
│   ├── features/
│   └── _templates/
└── .sdd/
```

## Step 3: Create Your First Spec

```bash
# Create an API spec
python3 sdd.py new-spec api users

# Or a model spec
python3 sdd.py new-spec model user

# Or a feature spec
python3 sdd.py new-spec feature authentication
```

This generates a template at `specs/<type>/<name>.md`.

## Step 4: Edit the Spec

Open the generated spec and fill in the details:

```markdown
# Users API Specification

> Spec ID: `API-001`
> Version: 1.0.0
> Status: Draft

## Overview
REST API for user management.

## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Create user with email and password | Must |
| REQ-002 | Get user by ID | Must |
| REQ-003 | Update user profile | Should |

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

## Examples
[Add concrete examples]

## Acceptance Criteria
- [ ] REQ-001: User creation works
- [ ] REQ-002: User retrieval works
- [ ] REQ-003: Profile update works
```

## Step 5: Validate Your Spec

```bash
# Lint the spec for quality issues
python3 sdd.py lint specs/api/users.md
```

Output:
```
Spec: specs/api/users.md
Score: 78/100
Status: ✅ PASSED

Issues (1):
└── SPEC-007: warning - Missing ## Examples section
```

## Step 6: Check All Specs

```bash
# Lint all specs at once
python3 sdd.py lint-all
```

Output:
```
============================================================
SPEC LINT SUMMARY
============================================================
Total: 3 specs
Passed: 3 (100%)
Failed: 0
Average Score: 85/100

Overall Health: 🟢 Healthy
```

## Step 7: View Dependencies

```bash
# See how specs relate to each other
python3 sdd.py deps
```

```bash
# Generate interactive HTML visualization
python3 sdd.py deps --html
# Opens: .sdd/reports/dependency-graph.html
```

## Step 8: Get Execution Order

```bash
# See optimal parallel execution waves
python3 sdd.py waves
```

Output:
```
Wave 1 (2 parallel):
  • user (model)
  • config

Wave 2 (1 serial):
  • users (api)
```

## Step 9: Generate Implementation Tasks

```bash
# Break down spec into parallelizable tasks
python3 sdd.py decompose specs/api/users.md
```

This creates `specs/tasks/users.tasks.md` with:
- Task dependency graph
- Wave-based execution plan
- Individual task prompts

## Step 10: Auto-Execute (with Claude Code)

```bash
# Preview what will be generated
python3 sdd.py auto-execute specs/api/users.md --dry-run

# Execute full implementation
python3 sdd.py auto-execute specs/api/users.md
```

## Common Commands Cheat Sheet

| Task | Command |
|------|---------|
| Initialize project | `python3 sdd.py init` |
| Create spec | `python3 sdd.py new-spec <type> <name>` |
| Lint one spec | `python3 sdd.py lint <spec>` |
| Lint all specs | `python3 sdd.py lint-all` |
| View dependencies | `python3 sdd.py deps` |
| HTML dependency graph | `python3 sdd.py deps --html` |
| Impact analysis | `python3 sdd.py impact <spec>` |
| Execution waves | `python3 sdd.py waves` |
| Generate tasks | `python3 sdd.py decompose <spec>` |
| Auto implement | `python3 sdd.py auto-execute <spec>` |
| Trace requirements | `python3 sdd.py trace <spec>` |
| Trace all specs | `python3 sdd.py trace-all` |
| Find orphan code | `python3 sdd.py orphans` |
| CI/CD checks | `python3 sdd.py ci-check` |
| Setup CI/CD | `python3 sdd.py ci-setup --platform both` |
| Watch mode | `python3 sdd.py watch` |
| Watch lint only | `python3 sdd.py watch --lint-only` |
| Check coverage | `python3 sdd.py coverage` |
| Full validation | `python3 sdd.py full-check` |

## Next Steps

1. Read the [User Manual](USER_MANUAL.md) for detailed documentation
2. Check [Spec Templates](templates/specs/_templates/) for reference
3. Explore the example project in `examples/`

---

**Remember: The spec is the source of truth. When in doubt, read the spec.**
