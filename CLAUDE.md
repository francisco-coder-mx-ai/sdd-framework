# SDD Framework - Claude Code Master Instructions

## CRITICAL: Read This First

This project uses **Spec-Driven Development (SDD)**. You MUST follow this workflow for ALL code changes.

## The SDD Contract

```
1. NO CODE without a SPEC
2. NO IMPLEMENTATION without TESTS
3. NO MERGE without VALIDATION
```

## Automated Workflow

When asked to implement any feature, follow this EXACT sequence:

### Phase 1: Spec Verification
```bash
# First, check if spec exists
cat specs/features/<feature>.md 2>/dev/null || echo "STOP: No spec found"
```

If no spec exists, STOP and ask: "No spec found for this feature. Please provide a spec or should I help create one?"

### Phase 2: Generate Tests (BEFORE Code)
```bash
# Generate tests based on spec
npm run sdd:generate-tests -- --spec=<feature>
```

Create tests that validate EVERY requirement in the spec:
- One test per requirement
- Edge cases for each validation rule
- Error scenarios explicitly mentioned
- Happy path for each endpoint/function

### Phase 3: Generate Implementation
```bash
# Implement to pass tests
npm run sdd:implement -- --spec=<feature>
```

Write minimal code to pass all tests. Follow the spec EXACTLY.

### Phase 4: Validate
```bash
# Run full validation
npm run sdd:validate -- --spec=<feature>
```

This checks:
- All tests pass
- Coverage meets threshold (80%+)
- Spec requirements are covered
- No regressions

## Spec File Locations

```
specs/
├── OVERVIEW.md              # Project overview (READ FIRST)
├── models/                  # Data model specs
│   └── <model>.md
├── api/                     # API endpoint specs
│   └── <resource>.md
├── features/                # Feature/business logic specs
│   └── <feature>.md
└── _templates/              # Spec templates
    ├── model.template.md
    ├── api.template.md
    └── feature.template.md
```

## Spec Format Requirements

Every spec MUST have these sections:

```markdown
# [Name] Specification

## Overview
Brief description of what this spec defines.

## Requirements
Numbered list of requirements (REQ-001, REQ-002, etc.)

## Schema/Interface (if applicable)
Data structures with types and validation rules.

## Behavior
Expected behavior, edge cases, error handling.

## Examples
Concrete examples of inputs and outputs.

## Acceptance Criteria
Checklist of what "done" means.
```

## Commands Available

| Command | Description |
|---------|-------------|
| `npm run sdd:new-spec <type> <name>` | Create new spec from template |
| `npm run sdd:validate-spec <path>` | Validate spec format |
| `npm run sdd:generate-tests <spec>` | Generate tests from spec |
| `npm run sdd:implement <spec>` | Generate implementation |
| `npm run sdd:validate <spec>` | Full validation cycle |
| `npm run sdd:coverage-report` | Show spec coverage |
| `npm run sdd:check-all` | Validate entire project |

## Error Recovery

If tests fail after implementation:

1. **DO NOT** modify tests to pass (unless spec is wrong)
2. **DO** re-read the spec
3. **DO** fix the implementation to match spec
4. **DO** run validation again

If spec is ambiguous:

1. **STOP** implementation
2. **ASK** for clarification
3. **UPDATE** spec with clarification
4. **CONTINUE** implementation

## Quality Gates

Before considering any feature "done":

- [ ] Spec exists and is validated
- [ ] Tests exist for ALL requirements
- [ ] All tests pass
- [ ] Coverage >= 80%
- [ ] No TypeScript/lint errors
- [ ] Spec-to-code traceability documented

## Traceability Format

Every test file should reference spec requirements:

```typescript
/**
 * @spec specs/models/user.md
 * @requirement REQ-001: User must have valid email
 */
describe('User email validation', () => {
  // tests here
});
```

Every implementation should reference spec:

```typescript
/**
 * @implements specs/api/users.md#POST-/users
 */
export async function createUser(data: CreateUserDTO): Promise<User> {
  // implementation
}
```

## Self-Healing Mode

If you detect inconsistencies:

1. Run `npm run sdd:check-all`
2. Report all spec-code mismatches
3. Propose fixes (spec update OR code update)
4. Wait for approval before changing

## Project-Specific Overrides

Check for `sdd.config.json` in project root for:
- Custom spec locations
- Coverage thresholds
- Validation rules
- Ignored paths

---

## Parallel Task Execution

For complex features, break them into parallelizable tasks using task breakdown files.

### Automatic Task Decomposition

**You can automatically generate task breakdowns from any spec!**

```bash
# Generate tasks from a spec (creates decomposition prompt)
npm run sdd:decompose specs/api/users.md

# Or fully automatic: decompose AND execute
npm run sdd:auto-execute specs/api/users.md
```

The AI will analyze the spec and automatically:
1. Identify all components (models, services, APIs, tests)
2. Determine dependencies between them
3. Group into waves for parallel execution
4. Generate task prompts for each component

### When to Use Parallel Tasks

Use parallel execution when:
- Feature has multiple independent components
- Tasks can be completed by different "developers"
- You want maximum efficiency through parallelism

### Task Breakdown File Format

Create a task file at `specs/tasks/<feature>.tasks.md`:

```markdown
# Feature Name - Task Breakdown

## Task Graph

┌─────────────┐     ┌─────────────┐
│  TASK-001   │     │  TASK-002   │
│   Models    │     │   Config    │
└──────┬──────┘     └──────┬──────┘
       └────────┬──────────┘
                ▼
       ┌─────────────┐
       │  TASK-003   │
       │  Services   │
       └─────────────┘

## Tasks

### TASK-001: Create User Model
| Property | Value |
|----------|-------|
| **Type** | model |
| **Spec** | specs/models/user.md |
| **Dependencies** | none |
| **Estimated Complexity** | M |
| **Parallelizable** | yes |

**Description**: Implement the User model with validation.

**Acceptance Criteria**:
- [ ] Model passes all unit tests
- [ ] Validation rules enforced

**Output Files**:
- `src/models/user.ts`
- `tests/unit/user.test.ts`
```

### Orchestration Commands

| Command | Description |
|---------|-------------|
| `npm run sdd:decompose <spec>` | Auto-generate task breakdown from spec |
| `npm run sdd:auto-execute <spec>` | Fully automatic: decompose + execute in parallel |
| `npm run sdd:orchestrate <task-file>` | Generate parallel execution plan |
| `npm run sdd:show-plan <task-file>` | Display task dependency graph |

### Auto-Execute Flags

| Flag | Description |
|------|-------------|
| `--dry-run` | Preview without generating (shows related specs, existing files) |
| `--force` | Execute even if implementation files already exist |

```bash
# Preview what auto-execute will do
python3 sdd.py auto-execute specs/api/users.md --dry-run

# Force re-implementation
python3 sdd.py auto-execute specs/api/users.md --force
```

Auto-execute automatically detects:
- **Related specs** — model specs for API specs, etc.
- **Existing files** — searches models/, services/, api/, routes/
- **Name variations** — handles camelCase, kebab-case, singular/plural

### Parallel Execution Workflow

1. **Parse Tasks**: Run `npm run sdd:orchestrate specs/tasks/feature.tasks.md`
2. **Review Plan**: Check `.sdd/plans/<feature>-plan.json`
3. **Execute Waves**: For each wave, launch ALL tasks in parallel

### Wave-Based Execution

Tasks are organized into waves based on dependencies:

```
Wave 1: [TASK-001, TASK-002]  <- No dependencies, run in parallel
         ↓
Wave 2: [TASK-003]            <- Depends on Wave 1
         ↓
Wave 3: [TASK-004, TASK-005]  <- Depends on Wave 2, run in parallel
```

### Launching Parallel Agents

When executing a wave, launch ALL tasks simultaneously using multiple Task tool calls in a SINGLE message:

```
Execute Wave 1 with 2 parallel agents:

<Task tool for TASK-001>
<Task tool for TASK-002>
```

### Critical Rules for Parallel Execution

1. **NEVER** start a wave until the previous wave completes
2. **ALWAYS** launch all tasks in a wave simultaneously (single message)
3. **WAIT** for all agents to return before proceeding
4. **FAIL FAST**: If any task fails, do NOT proceed with dependent tasks
5. **REPORT**: After each wave, report progress

### Agent Prompt Files

Each task gets its own prompt file at `.sdd/prompts/task-xxx.md`:
- Contains the task specification
- Includes acceptance criteria
- Lists expected output files
- Provides traceability headers

### Progress Tracking

After each wave, report:
```
Wave 1 Complete
├── TASK-001: ✓ Completed
├── TASK-002: ✓ Completed
└── Progress: 2/5 tasks (40%)

Starting Wave 2...
```

### Failure Handling

If a task fails:
1. Mark task as FAILED
2. Identify all dependent tasks
3. Mark dependent tasks as BLOCKED
4. Report failure details
5. Ask user how to proceed

---

**Remember: The spec is the source of truth. When in doubt, read the spec.**
