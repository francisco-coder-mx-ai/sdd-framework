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

**Remember: The spec is the source of truth. When in doubt, read the spec.**
