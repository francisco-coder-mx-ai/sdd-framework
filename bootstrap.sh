#!/bin/bash

# =============================================================================
# SDD Framework - Project Bootstrapper
# Creates a new SDD project with all necessary structure and configurations
# =============================================================================

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEMPLATES_DIR="$SCRIPT_DIR/templates"

# Usage
usage() {
    echo "Usage: $0 <project-name> [options]"
    echo ""
    echo "Options:"
    echo "  --type <typescript|python>  Project type (default: typescript)"
    echo "  --dir <directory>           Target directory (default: current)"
    echo "  --with-example              Include example spec and implementation"
    echo "  --help                      Show this help message"
    echo ""
    echo "Example:"
    echo "  $0 my-api --type typescript --with-example"
}

# Parse arguments
PROJECT_NAME=""
PROJECT_TYPE="typescript"
TARGET_DIR="."
WITH_EXAMPLE=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --type)
            PROJECT_TYPE="$2"
            shift 2
            ;;
        --dir)
            TARGET_DIR="$2"
            shift 2
            ;;
        --with-example)
            WITH_EXAMPLE=true
            shift
            ;;
        --help)
            usage
            exit 0
            ;;
        *)
            if [[ -z "$PROJECT_NAME" ]]; then
                PROJECT_NAME="$1"
            fi
            shift
            ;;
    esac
done

if [[ -z "$PROJECT_NAME" ]]; then
    echo -e "${RED}Error: Project name is required${NC}"
    usage
    exit 1
fi

# Create project directory
PROJECT_DIR="$TARGET_DIR/$PROJECT_NAME"
echo -e "${BLUE}Creating SDD project: ${GREEN}$PROJECT_NAME${NC}"
echo -e "${BLUE}Project type: ${GREEN}$PROJECT_TYPE${NC}"
echo -e "${BLUE}Location: ${GREEN}$PROJECT_DIR${NC}"
echo ""

mkdir -p "$PROJECT_DIR"
cd "$PROJECT_DIR"

# Create directory structure
echo -e "${YELLOW}Creating directory structure...${NC}"
mkdir -p specs/{models,api,features,_templates}
mkdir -p src/{models,services,api,utils}
mkdir -p tests/{unit,integration,e2e}
mkdir -p .sdd/{prompts,reports,cache}

# Copy CLAUDE.md
echo -e "${YELLOW}Setting up Claude Code instructions...${NC}"
cp "$SCRIPT_DIR/CLAUDE.md" ./CLAUDE.md

# Copy spec templates
echo -e "${YELLOW}Copying spec templates...${NC}"
cp "$TEMPLATES_DIR/specs/"*.md ./specs/_templates/

# Copy and configure sdd.config.json
echo -e "${YELLOW}Configuring SDD...${NC}"
sed "s/{{PROJECT_NAME}}/$PROJECT_NAME/g; s/{{PROJECT_DESCRIPTION}}/SDD-powered $PROJECT_NAME project/g" \
    "$TEMPLATES_DIR/sdd.config.json" > ./sdd.config.json

# Copy SDD automation script
cp "$TEMPLATES_DIR/scripts/sdd.py" ./sdd.py
chmod +x ./sdd.py

# Create project-specific files based on type
if [[ "$PROJECT_TYPE" == "typescript" ]]; then
    echo -e "${YELLOW}Setting up TypeScript project...${NC}"

    # package.json
    cat > package.json << 'EOF'
{
  "name": "PROJECT_NAME",
  "version": "1.0.0",
  "description": "SDD-powered PROJECT_NAME",
  "main": "dist/index.js",
  "scripts": {
    "build": "tsc",
    "dev": "ts-node src/index.ts",
    "test": "jest",
    "test:watch": "jest --watch",
    "test:coverage": "jest --coverage",
    "lint": "eslint src tests --ext .ts",
    "lint:fix": "eslint src tests --ext .ts --fix",
    "sdd:new-spec": "python3 sdd.py new-spec",
    "sdd:validate-spec": "python3 sdd.py validate-spec",
    "sdd:validate-all": "python3 sdd.py validate-all",
    "sdd:generate-tests": "python3 sdd.py generate-tests",
    "sdd:generate-impl": "python3 sdd.py generate-impl",
    "sdd:validate": "python3 sdd.py validate",
    "sdd:coverage": "python3 sdd.py coverage",
    "sdd:check-all": "python3 sdd.py full-check"
  },
  "devDependencies": {
    "@types/jest": "^29.5.0",
    "@types/node": "^20.0.0",
    "@typescript-eslint/eslint-plugin": "^6.0.0",
    "@typescript-eslint/parser": "^6.0.0",
    "eslint": "^8.0.0",
    "jest": "^29.5.0",
    "ts-jest": "^29.1.0",
    "ts-node": "^10.9.0",
    "typescript": "^5.0.0"
  },
  "dependencies": {}
}
EOF
    sed -i '' "s/PROJECT_NAME/$PROJECT_NAME/g" package.json 2>/dev/null || \
    sed -i "s/PROJECT_NAME/$PROJECT_NAME/g" package.json

    # tsconfig.json
    cat > tsconfig.json << 'EOF'
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "commonjs",
    "lib": ["ES2022"],
    "outDir": "./dist",
    "rootDir": "./src",
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true,
    "resolveJsonModule": true,
    "declaration": true,
    "declarationMap": true,
    "sourceMap": true
  },
  "include": ["src/**/*"],
  "exclude": ["node_modules", "dist", "tests"]
}
EOF

    # jest.config.js
    cat > jest.config.js << 'EOF'
module.exports = {
  preset: 'ts-jest',
  testEnvironment: 'node',
  roots: ['<rootDir>/tests'],
  testMatch: ['**/*.test.ts', '**/*.spec.ts'],
  collectCoverageFrom: [
    'src/**/*.ts',
    '!src/**/*.d.ts',
  ],
  coverageThreshold: {
    global: {
      branches: 80,
      functions: 80,
      lines: 80,
      statements: 80,
    },
  },
  coverageReporters: ['text', 'lcov', 'html'],
  verbose: true,
};
EOF

    # .eslintrc.js
    cat > .eslintrc.js << 'EOF'
module.exports = {
  parser: '@typescript-eslint/parser',
  plugins: ['@typescript-eslint'],
  extends: [
    'eslint:recommended',
    'plugin:@typescript-eslint/recommended',
  ],
  env: {
    node: true,
    jest: true,
  },
  rules: {
    '@typescript-eslint/explicit-function-return-type': 'warn',
    '@typescript-eslint/no-unused-vars': ['error', { argsIgnorePattern: '^_' }],
  },
};
EOF

    # Create placeholder files
    echo "// Entry point - implement based on specs" > src/index.ts
    echo "// Add utility functions here" > src/utils/index.ts

elif [[ "$PROJECT_TYPE" == "python" ]]; then
    echo -e "${YELLOW}Setting up Python project...${NC}"

    # pyproject.toml
    cat > pyproject.toml << EOF
[build-system]
requires = ["setuptools>=61.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "$PROJECT_NAME"
version = "1.0.0"
description = "SDD-powered $PROJECT_NAME"
requires-python = ">=3.9"
dependencies = [
    "pydantic>=2.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0",
    "pytest-cov>=4.0",
    "pytest-asyncio>=0.21",
    "black>=23.0",
    "ruff>=0.1.0",
    "mypy>=1.0",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py", "*_test.py"]
addopts = "-v --cov=src --cov-report=term-missing"

[tool.black]
line-length = 100
target-version = ["py39", "py310", "py311"]

[tool.ruff]
line-length = 100
select = ["E", "F", "I", "N", "W"]

[tool.mypy]
python_version = "3.11"
strict = true
EOF

    # Create __init__.py files
    touch src/__init__.py
    touch src/models/__init__.py
    touch src/services/__init__.py
    touch src/api/__init__.py
    touch src/utils/__init__.py
    touch tests/__init__.py
    touch tests/unit/__init__.py
    touch tests/integration/__init__.py

    # Create Makefile
    cat > Makefile << 'EOF'
.PHONY: install test lint format check sdd-validate

install:
	pip install -e ".[dev]"

test:
	pytest

test-cov:
	pytest --cov=src --cov-report=html

lint:
	ruff check src tests
	mypy src

format:
	black src tests
	ruff check --fix src tests

check: lint test

# SDD commands
sdd-new-spec:
	python sdd.py new-spec $(TYPE) $(NAME)

sdd-validate-all:
	python sdd.py validate-all

sdd-generate-tests:
	python sdd.py generate-tests $(SPEC)

sdd-generate-impl:
	python sdd.py generate-impl $(SPEC)

sdd-check-all:
	python sdd.py full-check
EOF
fi

# Create OVERVIEW.md spec
echo -e "${YELLOW}Creating project overview spec...${NC}"
cat > specs/OVERVIEW.md << EOF
# $PROJECT_NAME - Project Specification

> Version: 1.0.0
> Last Updated: $(date +%Y-%m-%d)
> Status: Draft

## Overview

Brief description of $PROJECT_NAME and its purpose.

## Goals

1. Goal 1
2. Goal 2
3. Goal 3

## Architecture

\`\`\`
[Component 1] --> [Component 2] --> [Component 3]
\`\`\`

## Tech Stack

- Language: $PROJECT_TYPE
- Framework: TBD
- Database: TBD
- Testing: Jest/Pytest

## Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| Response Time | < 200ms (p95) |
| Availability | 99.9% |
| Test Coverage | >= 80% |

## Success Criteria

- [ ] All specs approved
- [ ] All tests passing
- [ ] Coverage >= 80%
- [ ] Documentation complete

## Changelog

| Version | Date | Changes |
|---------|------|---------|
| 1.0.0 | $(date +%Y-%m-%d) | Initial project setup |
EOF

# Create .gitignore
cat > .gitignore << 'EOF'
# Dependencies
node_modules/
__pycache__/
*.pyc
.venv/
venv/

# Build
dist/
build/
*.egg-info/

# Test
coverage/
.coverage
htmlcov/
.pytest_cache/

# IDE
.idea/
.vscode/
*.swp

# SDD
.sdd/cache/

# OS
.DS_Store
EOF

# Create example if requested
if [[ "$WITH_EXAMPLE" == true ]]; then
    echo -e "${YELLOW}Creating example spec...${NC}"

    cat > specs/models/user.md << 'EOF'
# User Model Specification

> Spec ID: `MODEL-001`
> Version: 1.0.0
> Status: Approved

## Overview

The User model represents a registered user in the system.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | User must have a unique email | Must |
| REQ-002 | User must have a valid password (min 8 chars) | Must |
| REQ-003 | User email must be validated format | Must |
| REQ-004 | User can have optional display name | Should |

## Schema

```typescript
interface User {
  id: string;           // UUID, auto-generated
  email: string;        // Unique, valid email format
  passwordHash: string; // Hashed password, never exposed
  displayName?: string; // Optional, 1-100 chars
  createdAt: Date;
  updatedAt: Date;
}
```

## Validation Rules

### VAL-001: Email Format
- **Field**: email
- **Rule**: Must be valid email format (RFC 5322)
- **Error**: "Invalid email format"
- **Example Valid**: "user@example.com"
- **Example Invalid**: "not-an-email"

### VAL-002: Password Strength
- **Field**: password
- **Rule**: Minimum 8 characters, at least 1 number
- **Error**: "Password must be at least 8 characters with 1 number"
- **Example Valid**: "password123"
- **Example Invalid**: "short"

## Examples

### Valid User

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "displayName": "John Doe",
  "createdAt": "2025-01-09T10:00:00Z",
  "updatedAt": "2025-01-09T10:00:00Z"
}
```

## Acceptance Criteria

- [x] REQ-001: Email uniqueness enforced
- [x] REQ-002: Password validation implemented
- [x] REQ-003: Email format validation
- [x] REQ-004: Optional display name supported
EOF
fi

# Final message
echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  SDD Project Created Successfully!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "Next steps:"
echo -e "  1. ${BLUE}cd $PROJECT_NAME${NC}"
if [[ "$PROJECT_TYPE" == "typescript" ]]; then
    echo -e "  2. ${BLUE}npm install${NC}"
else
    echo -e "  2. ${BLUE}pip install -e '.[dev]'${NC}"
fi
echo -e "  3. ${BLUE}Edit specs/OVERVIEW.md${NC} with your project details"
echo -e "  4. ${BLUE}python sdd.py new-spec model user${NC} to create a new spec"
echo -e "  5. ${BLUE}python sdd.py generate-tests specs/models/user.md${NC}"
echo ""
echo -e "SDD Commands:"
echo -e "  ${YELLOW}python sdd.py new-spec <type> <name>${NC}  - Create new spec"
echo -e "  ${YELLOW}python sdd.py validate-all${NC}            - Validate all specs"
echo -e "  ${YELLOW}python sdd.py generate-tests <spec>${NC}   - Generate tests"
echo -e "  ${YELLOW}python sdd.py generate-impl <spec>${NC}    - Generate code"
echo -e "  ${YELLOW}python sdd.py full-check${NC}              - Full validation"
echo ""
echo -e "Happy coding with SDD!"
