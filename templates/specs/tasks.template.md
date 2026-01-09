# [Feature Name] - Task Breakdown

> Feature ID: `FEATURE-XXX`
> Version: 1.0.0
> Last Updated: YYYY-MM-DD
> Status: Draft

## Overview

Brief description of the feature and its task decomposition.

## Task Graph

```
┌─────────────┐     ┌─────────────┐
│  TASK-001   │     │  TASK-002   │
│   Models    │     │   Config    │
└──────┬──────┘     └──────┬──────┘
       │                   │
       └────────┬──────────┘
                │
                ▼
       ┌─────────────┐
       │  TASK-003   │
       │  Services   │
       └──────┬──────┘
              │
              ▼
       ┌─────────────┐
       │  TASK-004   │
       │    API      │
       └──────┬──────┘
              │
              ▼
       ┌─────────────┐
       │  TASK-005   │
       │Integration  │
       └─────────────┘
```

## Tasks

### TASK-001: [Task Name]
| Property | Value |
|----------|-------|
| **Type** | model / service / api / feature / test |
| **Spec** | specs/models/xxx.md |
| **Dependencies** | none |
| **Estimated Complexity** | S / M / L |
| **Parallelizable** | yes |

**Description**: What this task accomplishes.

**Acceptance Criteria**:
- [ ] Criterion 1
- [ ] Criterion 2

**Output Files**:
- `src/models/xxx.ts`
- `tests/unit/xxx.test.ts`

---

### TASK-002: [Task Name]
| Property | Value |
|----------|-------|
| **Type** | config |
| **Spec** | specs/config/xxx.md |
| **Dependencies** | none |
| **Estimated Complexity** | S |
| **Parallelizable** | yes |

**Description**: What this task accomplishes.

**Acceptance Criteria**:
- [ ] Criterion 1

**Output Files**:
- `src/config/xxx.ts`

---

### TASK-003: [Task Name]
| Property | Value |
|----------|-------|
| **Type** | service |
| **Spec** | specs/services/xxx.md |
| **Dependencies** | TASK-001, TASK-002 |
| **Estimated Complexity** | M |
| **Parallelizable** | yes (after dependencies) |

**Description**: What this task accomplishes.

**Acceptance Criteria**:
- [ ] Criterion 1
- [ ] Criterion 2

**Output Files**:
- `src/services/xxx.ts`
- `tests/unit/xxx.test.ts`

---

### TASK-004: [Task Name]
| Property | Value |
|----------|-------|
| **Type** | api |
| **Spec** | specs/api/xxx.md |
| **Dependencies** | TASK-003 |
| **Estimated Complexity** | M |
| **Parallelizable** | yes (after dependencies) |

**Description**: What this task accomplishes.

**Acceptance Criteria**:
- [ ] Criterion 1
- [ ] Criterion 2

**Output Files**:
- `src/routes/xxx.ts`
- `tests/integration/xxx.test.ts`

---

### TASK-005: [Task Name]
| Property | Value |
|----------|-------|
| **Type** | integration |
| **Spec** | specs/features/xxx.md |
| **Dependencies** | TASK-004 |
| **Estimated Complexity** | L |
| **Parallelizable** | no (final integration) |

**Description**: Final integration and validation.

**Acceptance Criteria**:
- [ ] All tests pass
- [ ] Integration tests pass
- [ ] Full validation succeeds

**Output Files**:
- `tests/e2e/xxx.test.ts`

---

## Execution Plan

### Wave 1 (Parallel)
Tasks with no dependencies - can run simultaneously:
- TASK-001: Models
- TASK-002: Config

### Wave 2 (Parallel after Wave 1)
Tasks depending only on Wave 1:
- TASK-003: Services

### Wave 3 (Parallel after Wave 2)
Tasks depending on Wave 2:
- TASK-004: API

### Wave 4 (Sequential)
Final integration:
- TASK-005: Integration

## Agent Assignment

| Task | Agent Type | Prompt Summary |
|------|------------|----------------|
| TASK-001 | model-agent | "Implement model based on specs/models/xxx.md" |
| TASK-002 | config-agent | "Create config based on specs/config/xxx.md" |
| TASK-003 | service-agent | "Implement service based on specs/services/xxx.md" |
| TASK-004 | api-agent | "Create API endpoints based on specs/api/xxx.md" |
| TASK-005 | integration-agent | "Run full validation and integration tests" |

## Rollback Plan

If any task fails:
1. Identify failed task and its dependents
2. Roll back changes from failed task
3. Do not proceed with dependent tasks
4. Report failure with details

## Notes

- Additional context or considerations
- Known risks or blockers
- Communication points between tasks
