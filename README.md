# SDD Framework - Spec-Driven Development with Claude Code

A fully automated framework for Spec-Driven Development that integrates with Claude Code.

## What is Spec-Driven Development?

```
Traditional:  Idea → Code → Tests → Docs (chaos)
SDD:          Spec → Tests → Code → Validate (order)
```

**The SDD Contract:**
1. NO code without a SPEC
2. NO implementation without TESTS
3. NO merge without VALIDATION

## Quick Start

### 1. Create a New Project

```bash
# Clone or download the framework
cd sdd-framework

# Bootstrap a new project
./bootstrap.sh my-api --type typescript --with-example

# Enter project
cd my-api

# Install dependencies
npm install
```

### 2. Write a Spec

```bash
# Create new spec from template
python sdd.py new-spec model user
python sdd.py new-spec api users
python sdd.py new-spec feature authentication
```

Edit the generated spec in `specs/models/user.md`

### 3. Generate Tests (with Claude Code)

```bash
# Generate test prompt
python sdd.py generate-tests specs/models/user.md

# Then run with Claude Code
claude "Read .sdd/prompts/generate-tests.md and execute"
```

### 4. Generate Implementation (with Claude Code)

```bash
# Generate implementation prompt
python sdd.py generate-impl specs/models/user.md

# Then run with Claude Code
claude "Read .sdd/prompts/generate-impl.md and execute"
```

### 5. Validate

```bash
# Run tests
npm test

# Full SDD validation
python sdd.py full-check
```

## Project Structure

```
my-project/
├── CLAUDE.md              # Claude Code instructions (READ THIS)
├── sdd.config.json        # SDD configuration
├── sdd.py                 # Automation script
├── specs/                 # All specifications
│   ├── OVERVIEW.md        # Project overview
│   ├── models/            # Data model specs
│   ├── api/               # API endpoint specs
│   ├── features/          # Feature specs
│   └── _templates/        # Spec templates
├── tests/                 # Generated tests
│   ├── unit/
│   ├── integration/
│   └── e2e/
├── src/                   # Generated implementation
│   ├── models/
│   ├── services/
│   └── api/
└── .sdd/                  # SDD working directory
    ├── prompts/           # Generated prompts for Claude
    └── reports/           # Validation reports
```

## Commands

| Command | Description |
|---------|-------------|
| `python sdd.py new-spec <type> <name>` | Create spec from template |
| `python sdd.py validate-spec <path>` | Validate single spec |
| `python sdd.py validate-all` | Validate all specs |
| `python sdd.py generate-tests <spec>` | Generate test prompt |
| `python sdd.py generate-impl <spec>` | Generate implementation prompt |
| `python sdd.py coverage` | Show spec coverage report |
| `python sdd.py full-check` | Full project validation |

## Spec Templates

### Model Spec (`specs/models/`)
- Schema definition with types
- Validation rules
- State transitions
- Examples

### API Spec (`specs/api/`)
- Endpoints with HTTP methods
- Request/response schemas
- Error codes
- Rate limiting

### Feature Spec (`specs/features/`)
- User stories
- Business rules
- Edge cases
- Acceptance criteria

## Workflow with Claude Code

### Automatic Mode

Just tell Claude Code what you want to build:

```
"I want to add a feature for user registration"
```

Claude will:
1. Check if spec exists
2. Create spec if needed (ask for approval)
3. Generate tests from spec
4. Generate implementation
5. Run validation

### Manual Mode

Control each step:

```bash
# 1. Create spec manually
vim specs/features/registration.md

# 2. Validate spec
python sdd.py validate-spec specs/features/registration.md

# 3. Generate tests
python sdd.py generate-tests specs/features/registration.md
claude "Execute .sdd/prompts/generate-tests.md"

# 4. Generate implementation
python sdd.py generate-impl specs/features/registration.md
claude "Execute .sdd/prompts/generate-impl.md"

# 5. Validate
npm test
python sdd.py full-check
```

## Configuration

Edit `sdd.config.json`:

```json
{
  "validation": {
    "requireSpecForCode": true,    // Block code without specs
    "requireTestsBeforeImpl": true, // Tests must exist first
    "coverageThreshold": 80,        // Minimum test coverage
    "strictMode": true              // Strict validation
  }
}
```

## Traceability

All generated code includes traceability comments:

```typescript
/**
 * @spec specs/models/user.md
 * @requirement REQ-001: User must have valid email
 */
describe('User email validation', () => {
  // tests
});
```

```typescript
/**
 * @implements specs/models/user.md
 */
export class User {
  // implementation
}
```

## Error Recovery

If something goes wrong:

1. **Tests fail after implementation**
   - Re-read the spec
   - Fix implementation (NOT tests)
   - Run validation again

2. **Spec is ambiguous**
   - Stop implementation
   - Update spec with clarification
   - Continue

3. **Coverage drops**
   - Check which requirements lack tests
   - Add missing tests
   - Run validation

## Best Practices

1. **Write specs first** - Always start with a spec
2. **Keep specs small** - One concept per spec
3. **Use examples** - Concrete examples prevent ambiguity
4. **Review specs** - Get approval before implementation
5. **Don't skip validation** - Run full-check before merge

## Integration with CI/CD

Add to your CI pipeline:

```yaml
# .github/workflows/sdd.yml
name: SDD Validation

on: [push, pull_request]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-node@v3
      - run: npm install
      - run: python sdd.py validate-all
      - run: npm test
      - run: python sdd.py full-check
```

## License

MIT
