#!/usr/bin/env python3
"""
Shared test utilities for SDD MCP Server tests.

This module provides common utilities used across all test files:
- TestResult: Unified test result tracking with categories
- Project creation helpers: Flexible test project scaffolding
- Common spec templates: Reusable spec content for tests
"""

import os
import sys
from pathlib import Path
from typing import Dict, Optional, List, Tuple

# Ensure proper imports work in CI
_THIS_FILE = Path(__file__).resolve()
sys.path.insert(0, str(_THIS_FILE.parent.parent))
sys.path.insert(0, str(_THIS_FILE.parent.parent.parent / "templates" / "scripts"))


# =============================================================================
# TEST RESULT TRACKER
# =============================================================================

class TestResult:
    """
    Unified test result tracker with category and warning support.

    This class consolidates the various result trackers used across test files
    into a single, consistent implementation.

    Usage:
        result = TestResult("My Test Suite")
        result.set_category("Category Name")
        result.success("Test passed")
        result.failure("Test failed", "Error details")
        result.warning("Potential issue", "Warning message")
        success = result.summary()
    """

    def __init__(self, suite_name: str = "Test Suite"):
        self.suite_name = suite_name
        self.passed = 0
        self.failed = 0
        self.errors: List[Tuple[str, str, Optional[str]]] = []
        self.warnings: List[Tuple[str, str, str]] = []
        self.category = ""

    def set_category(self, name: str):
        """Set the current test category (prints a header)."""
        self.category = name
        print(f"\n{'='*70}")
        print(f"  {name}")
        print(f"{'='*70}")

    def success(self, name: str, note: Optional[str] = None):
        """Record a successful test."""
        self.passed += 1
        msg = f"  [PASS] {name}"
        if note:
            msg += f" ({note})"
        print(msg)

    def failure(self, name: str, error: Optional[str] = None):
        """Record a failed test."""
        self.failed += 1
        self.errors.append((self.category, name, error))
        if error:
            print(f"  [FAIL] {name}: {error}")
        else:
            print(f"  [FAIL] {name}")

    def warning(self, name: str, msg: str):
        """Record a warning (test passed but with concerns)."""
        self.warnings.append((self.category, name, msg))
        print(f"  [WARN] {name}: {msg}")

    def check(self, name: str, condition: bool, details: Optional[str] = None):
        """
        Check a condition and record success/failure.

        Args:
            name: Test name
            condition: Boolean condition to check
            details: Optional details to show on failure
        """
        if condition:
            self.success(name)
        else:
            self.failure(name, details)

    def summary(self) -> bool:
        """
        Print summary and return True if all tests passed.

        Returns:
            True if no failures, False otherwise
        """
        total = self.passed + self.failed
        print(f"\n{'='*70}")
        print(f"{self.suite_name.upper()}: {self.passed}/{total} passed, {self.failed} failed")
        print(f"{'='*70}")

        if self.warnings:
            print("\nWarnings (potential issues):")
            for category, name, msg in self.warnings:
                if category:
                    print(f"  [{category}] {name}: {msg}")
                else:
                    print(f"  {name}: {msg}")

        if self.errors:
            print("\nFailures:")
            for category, name, error in self.errors:
                if category:
                    print(f"  [{category}] {name}: {error}")
                else:
                    print(f"  {name}: {error}")

        return self.failed == 0


# =============================================================================
# SPEC TEMPLATES
# =============================================================================

# Standard OVERVIEW.md template
OVERVIEW_TEMPLATE = """# {project_name}

> Spec ID: `OVERVIEW`
> Version: 1.0.0
> Status: Draft

## Overview

{description}

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Core functionality | Must |

## Acceptance Criteria

- [ ] REQ-001: Implemented
"""

# Standard model spec template
MODEL_TEMPLATE = """# {name} Model

> Spec ID: `MODEL-{id}`
> Version: 1.0.0
> Status: Draft

## Overview

{description}

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
{requirements}

## Schema

```json
{schema}
```

## Examples

{examples}

## Acceptance Criteria

{acceptance_criteria}
"""

# Standard API spec template
API_TEMPLATE = """# {name} API

> Spec ID: `API-{id}`
> Version: 1.0.0
> Status: Draft

## Overview

{description}

{dependencies}

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
{requirements}

## Endpoints

{endpoints}

## Examples

{examples}

## Acceptance Criteria

{acceptance_criteria}
"""

# Simple user model spec (commonly used)
USER_MODEL_SPEC = """# User Model

> Spec ID: `MODEL-USER`
> Version: 1.0.0
> Status: Draft

## Overview

User data model.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | User has id | Must |
| REQ-002 | User has email | Must |

## Schema

```json
{"id": "string", "email": "string"}
```

## Examples

Example user.

## Acceptance Criteria

- [ ] REQ-001: Implemented
- [ ] REQ-002: Implemented
"""

# User model with more detail
USER_MODEL_SPEC_FULL = """# User Model

> Spec ID: `MODEL-USER`
> Version: 1.0.0
> Status: Draft

## Overview

User data model for the application.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | User has id field | Must |
| REQ-002 | User has email field | Must |
| REQ-003 | Email must be valid | Must |

## Schema

```json
{
  "id": "string",
  "email": "string",
  "created_at": "datetime"
}
```

## Validation Rules

- `id`: Required, unique identifier
- `email`: Required, valid email format
- `created_at`: Auto-generated

## Examples

```json
{
  "id": "user-123",
  "email": "test@example.com",
  "created_at": "2024-01-01T00:00:00Z"
}
```

## Acceptance Criteria

- [ ] REQ-001: id field exists
- [ ] REQ-002: email field exists
- [ ] REQ-003: email validation works
"""

# Users API spec (depends on user model)
USERS_API_SPEC = """# Users API

> Spec ID: `API-USERS`
> Version: 1.0.0
> Status: Draft

## Overview

REST API for user management.

## Dependencies

- specs/models/user.md

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | GET /users returns list | Must |
| REQ-002 | POST /users creates user | Must |
| REQ-003 | GET /users/:id returns user | Must |

## Endpoints

### GET /api/users

**Response 200:**
```json
{
  "users": [
    {"id": "user-123", "email": "test@example.com"}
  ]
}
```

### POST /api/users

**Request:**
```json
{
  "email": "new@example.com"
}
```

**Response 201:**
```json
{
  "id": "user-456",
  "email": "new@example.com"
}
```

### GET /api/users/:id

**Response 200:**
```json
{
  "id": "user-123",
  "email": "test@example.com"
}
```

## Examples

See endpoint examples above.

## Acceptance Criteria

- [ ] REQ-001: List endpoint works
- [ ] REQ-002: Create endpoint works
- [ ] REQ-003: Get by ID works
"""


# =============================================================================
# PROJECT CREATION HELPERS
# =============================================================================

def create_test_project(
    base_dir: Path,
    name: str = "test_project",
    *,
    include_api: bool = False,
    include_tests: bool = False,
    include_src: bool = False,
    full_structure: bool = False,
    custom_specs: Optional[Dict[str, str]] = None
) -> Path:
    """
    Create a test project with configurable structure.

    This is the unified project creation helper that supports all test scenarios:
    - Simple projects with just OVERVIEW and a model spec
    - Full projects with API specs, tests, and source files
    - Custom projects with arbitrary specs

    Args:
        base_dir: Base directory to create project in
        name: Project directory name (default: "test_project")
        include_api: Include users API spec with dependency on user model
        include_tests: Include tests directory with sample test file
        include_src: Include src directory with sample implementation
        full_structure: Shortcut for include_api=True, include_tests=True, include_src=True
        custom_specs: Dictionary of {path: content} for custom specs

    Returns:
        Path to the created project directory

    Examples:
        # Simple project
        project = create_test_project(base_dir)

        # Full project with all components
        project = create_test_project(base_dir, full_structure=True)

        # Custom specs
        project = create_test_project(base_dir, custom_specs={
            "specs/models/custom.md": "# Custom Model\\n..."
        })
    """
    if full_structure:
        include_api = True
        include_tests = True
        include_src = True

    project = base_dir / name
    project.mkdir(parents=True, exist_ok=True)

    # Create directory structure
    specs = project / "specs"
    specs.mkdir(exist_ok=True)
    (specs / "models").mkdir(exist_ok=True)
    (specs / "api").mkdir(exist_ok=True)
    (specs / "features").mkdir(exist_ok=True)

    sdd_dir = project / ".sdd"
    sdd_dir.mkdir(exist_ok=True)
    (sdd_dir / "state").mkdir(exist_ok=True)

    # Create OVERVIEW.md
    (specs / "OVERVIEW.md").write_text(
        OVERVIEW_TEMPLATE.format(
            project_name="Test Project",
            description="Test project for MCP server validation."
        )
    )

    # Create user model spec (always included)
    if include_api or include_tests or include_src:
        (specs / "models" / "user.md").write_text(USER_MODEL_SPEC_FULL)
    else:
        (specs / "models" / "user.md").write_text(USER_MODEL_SPEC)

    # Create API spec with dependency
    if include_api:
        (specs / "api" / "users.md").write_text(USERS_API_SPEC)

    # Create tests directory
    if include_tests:
        tests = project / "tests"
        tests.mkdir(exist_ok=True)
        (tests / "test_users.py").write_text("""# @spec specs/api/users.md
# @requirement REQ-001

def test_get_users():
    pass

# @requirement REQ-002
def test_create_user():
    pass
""")

    # Create src directory
    if include_src:
        src = project / "src"
        src.mkdir(exist_ok=True)
        (src / "users.py").write_text("""# @implements specs/api/users.md
# @requirement REQ-001, REQ-002

def get_users():
    return []

def create_user(email):
    return {"id": "new", "email": email}
""")

    # Add full .sdd structure if needed
    if full_structure:
        (sdd_dir / "logs").mkdir(exist_ok=True)
        (sdd_dir / "prompts").mkdir(exist_ok=True)
        (sdd_dir / "reports").mkdir(exist_ok=True)

    # Create custom specs
    if custom_specs:
        for spec_path, content in custom_specs.items():
            full_path = project / spec_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            full_path.write_text(content)

    return project


def create_project_with_specs(base_dir: Path, specs_config: Dict[str, str]) -> Path:
    """
    Create a test project with custom specs only.

    This is a convenience wrapper around create_test_project for tests
    that need complete control over spec content.

    Args:
        base_dir: Base directory to create project in
        specs_config: Dictionary mapping spec paths to content

    Returns:
        Path to the created project directory

    Example:
        project = create_project_with_specs(tmpdir, {
            "specs/models/a.md": "# Model A\\n...",
            "specs/models/b.md": "# Model B\\n..."
        })
    """
    project = base_dir / "project"
    project.mkdir(parents=True, exist_ok=True)

    # Create minimal structure
    (project / "specs" / "models").mkdir(parents=True, exist_ok=True)
    (project / "specs" / "api").mkdir(parents=True, exist_ok=True)
    (project / "specs" / "features").mkdir(parents=True, exist_ok=True)
    (project / ".sdd" / "state").mkdir(parents=True, exist_ok=True)
    (project / "tests").mkdir(exist_ok=True)
    (project / "src").mkdir(exist_ok=True)

    # Create specs from config
    for spec_path, content in specs_config.items():
        full_path = project / spec_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content)

    return project


def create_circular_deps_project(base_dir: Path) -> Path:
    """
    Create a project with circular dependencies for testing.

    Creates specs A -> B -> C -> A to form a cycle.

    Args:
        base_dir: Base directory to create project in

    Returns:
        Path to the created project directory
    """
    return create_project_with_specs(base_dir, {
        "specs/OVERVIEW.md": OVERVIEW_TEMPLATE.format(
            project_name="Circular Deps Test",
            description="Project with circular dependencies for testing."
        ),
        "specs/models/a.md": """# Model A

> Spec ID: `MODEL-A`

## Dependencies

- specs/models/b.md

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Test | Must |
""",
        "specs/models/b.md": """# Model B

> Spec ID: `MODEL-B`

## Dependencies

- specs/models/c.md

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Test | Must |
""",
        "specs/models/c.md": """# Model C

> Spec ID: `MODEL-C`

## Dependencies

- specs/models/a.md

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Test | Must |
"""
    })
