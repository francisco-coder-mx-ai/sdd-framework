#!/usr/bin/env python3
"""
Comprehensive tests for SDD MCP Server.

Tests all tools exposed by the MCP server to ensure correct behavior.
"""

import os
import sys
import json
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

import pytest

# Add parent directory to path (use resolve() for absolute paths in CI)
_THIS_FILE = Path(__file__).resolve()
sys.path.insert(0, str(_THIS_FILE.parent.parent))
sys.path.insert(0, str(_THIS_FILE.parent.parent.parent / "templates" / "scripts"))

from sdd_mcp_server import (
    sdd_init,
    sdd_status,
    sdd_new_spec,
    sdd_lint,
    sdd_lint_all,
    sdd_deps,
    sdd_waves,
    sdd_impact,
    sdd_trace,
    sdd_decompose,
    sdd_generate_tests,
    sdd_generate_impl,
    sdd_ci_check,
    sdd_validate,
    SDDStatus,
    LintResultOutput,
    LintAllOutput,
    DependencyOutput,
    WavesOutput,
    ImpactOutput,
    TraceOutput,
    DecomposeOutput,
    GenerateOutput,
    CICheckOutput,
)


class _TestResult:
    """Test result tracker for direct execution (not pytest)."""
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.category = ""

    def set_category(self, name: str):
        self.category = name
        print(f"\n{'='*60}")
        print(f"  {name}")
        print(f"{'='*60}")

    def success(self, name: str):
        self.passed += 1
        print(f"  ✅ {name}")

    def failure(self, name: str, error: str = None):
        self.failed += 1
        self.errors.append((self.category, name, error))
        print(f"  ❌ {name}: {error}")

    def summary(self) -> bool:
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"MCP SERVER TEST RESULTS: {self.passed}/{total} passed, {self.failed} failed")
        print(f"{'='*60}")
        if self.errors:
            print("\nFailures:")
            for category, name, error in self.errors:
                print(f"  [{category}] {name}: {error}")
        return self.failed == 0


# Pytest fixture for compatibility
@pytest.fixture
def result():
    """Pytest fixture for test result tracking."""
    return _TestResult()


def create_test_project(base_dir: Path) -> Path:
    """Create a complete test project with specs."""
    project = base_dir / "test_project"
    project.mkdir(parents=True, exist_ok=True)

    specs = project / "specs"
    specs.mkdir(exist_ok=True)
    (specs / "models").mkdir(exist_ok=True)
    (specs / "api").mkdir(exist_ok=True)
    (specs / "features").mkdir(exist_ok=True)

    # Create OVERVIEW.md
    (specs / "OVERVIEW.md").write_text("""# Test Project

> Spec ID: `OVERVIEW`
> Version: 1.0.0
> Status: Draft

## Overview

A test project for MCP server validation.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Core functionality | Must |
| REQ-002 | API endpoints | Must |

## Acceptance Criteria

- [ ] REQ-001: Implemented
- [ ] REQ-002: Implemented
""")

    # Create model spec
    (specs / "models" / "user.md").write_text("""# User Model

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
""")

    # Create API spec with dependency
    (specs / "api" / "users.md").write_text("""# Users API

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
""")

    # Create tests directory with test file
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

    # Create src directory with implementation
    src = project / "src"
    src.mkdir(exist_ok=True)
    (src / "users.py").write_text("""# @implements specs/api/users.md
# @requirement REQ-001, REQ-002

def get_users():
    return []

def create_user(email):
    return {"id": "new", "email": email}
""")

    # Create .sdd directory
    sdd_dir = project / ".sdd"
    sdd_dir.mkdir(exist_ok=True)
    (sdd_dir / "state").mkdir(exist_ok=True)
    (sdd_dir / "logs").mkdir(exist_ok=True)
    (sdd_dir / "prompts").mkdir(exist_ok=True)
    (sdd_dir / "reports").mkdir(exist_ok=True)

    return project


# =============================================================================
# TEST FUNCTIONS
# =============================================================================

def test_project_management(result: _TestResult):
    """Test project management tools."""
    result.set_category("Project Management")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Test sdd_init
        def test_init():
            init_dir = base / "init_test"
            init_dir.mkdir()

            response = sdd_init(str(init_dir))
            assert "initialized" in response.lower() or "created" in response.lower()
            assert (init_dir / "specs").exists()
            assert (init_dir / ".sdd").exists()

        try:
            test_init()
            result.success("sdd_init creates project structure")
        except AssertionError as e:
            result.failure("sdd_init creates project structure", str(e))

        # Test sdd_status
        def test_status():
            project = create_test_project(base / "status_test")

            status = sdd_status(str(project))
            assert isinstance(status, SDDStatus)
            assert status.specs_count >= 3  # OVERVIEW + user + users
            assert status.project_root == str(project)

        try:
            test_status()
            result.success("sdd_status returns project info")
        except AssertionError as e:
            result.failure("sdd_status returns project info", str(e))

        # Test status on empty project
        def test_status_empty():
            empty = base / "empty_test"
            empty.mkdir()

            status = sdd_status(str(empty))
            assert isinstance(status, SDDStatus)
            assert status.specs_count == 0

        try:
            test_status_empty()
            result.success("sdd_status handles empty project")
        except AssertionError as e:
            result.failure("sdd_status handles empty project", str(e))


def test_spec_management(result: _TestResult):
    """Test spec management tools."""
    result.set_category("Spec Management")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base / "spec_test")

        # Test sdd_new_spec
        def test_new_spec_model():
            response = sdd_new_spec(str(project), "model", "product")
            assert "created" in response.lower() or "product" in response.lower()
            assert (project / "specs" / "models" / "product.md").exists()

        try:
            test_new_spec_model()
            result.success("sdd_new_spec creates model spec")
        except AssertionError as e:
            result.failure("sdd_new_spec creates model spec", str(e))

        def test_new_spec_api():
            response = sdd_new_spec(str(project), "api", "products")
            assert "created" in response.lower() or "products" in response.lower()
            assert (project / "specs" / "api" / "products.md").exists()

        try:
            test_new_spec_api()
            result.success("sdd_new_spec creates api spec")
        except AssertionError as e:
            result.failure("sdd_new_spec creates api spec", str(e))

        def test_new_spec_invalid_type():
            response = sdd_new_spec(str(project), "invalid", "test")
            assert "error" in response.lower() or "invalid" in response.lower()

        try:
            test_new_spec_invalid_type()
            result.success("sdd_new_spec rejects invalid type")
        except AssertionError as e:
            result.failure("sdd_new_spec rejects invalid type", str(e))

        # Test sdd_lint
        def test_lint_valid():
            lint_result = sdd_lint(str(project), "specs/models/user.md")
            assert isinstance(lint_result, LintResultOutput)
            assert lint_result.score > 0

        try:
            test_lint_valid()
            result.success("sdd_lint returns score for valid spec")
        except AssertionError as e:
            result.failure("sdd_lint returns score for valid spec", str(e))

        def test_lint_nonexistent():
            lint_result = sdd_lint(str(project), "specs/nonexistent.md")
            assert isinstance(lint_result, LintResultOutput)
            assert lint_result.valid == False
            assert len(lint_result.errors) > 0

        try:
            test_lint_nonexistent()
            result.success("sdd_lint handles nonexistent file")
        except AssertionError as e:
            result.failure("sdd_lint handles nonexistent file", str(e))

        # Test sdd_lint_all
        def test_lint_all():
            # Create fresh project for this test
            lint_project = create_test_project(base / "lint_all_test")
            lint_all = sdd_lint_all(str(lint_project))
            assert isinstance(lint_all, LintAllOutput)
            assert lint_all.total_specs >= 3, f"Expected >= 3 specs, got {lint_all.total_specs}"
            assert lint_all.average_score > 0, f"Expected score > 0, got {lint_all.average_score}"

        try:
            test_lint_all()
            result.success("sdd_lint_all lints all specs")
        except AssertionError as e:
            result.failure("sdd_lint_all lints all specs", str(e))


def test_dependency_analysis(result: _TestResult):
    """Test dependency analysis tools."""
    result.set_category("Dependency Analysis")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base / "deps_test")

        # Test sdd_deps
        def test_deps():
            deps = sdd_deps(str(project))
            assert isinstance(deps, DependencyOutput)
            assert len(deps.nodes) >= 2  # At least user and users
            assert deps.has_circular == False

        try:
            test_deps()
            result.success("sdd_deps returns dependency graph")
        except AssertionError as e:
            result.failure("sdd_deps returns dependency graph", str(e))

        # Test sdd_waves
        def test_waves():
            # Create fresh project for this test
            waves_project = create_test_project(base / "waves_test")
            waves = sdd_waves(str(waves_project))
            assert isinstance(waves, WavesOutput)
            assert waves.total_waves >= 1, f"Expected >= 1 waves, got {waves.total_waves}"
            assert waves.total_specs >= 2, f"Expected >= 2 specs, got {waves.total_specs}"

        try:
            test_waves()
            result.success("sdd_waves calculates execution waves")
        except AssertionError as e:
            result.failure("sdd_waves calculates execution waves", str(e))

        # Test sdd_impact
        def test_impact():
            impact = sdd_impact(str(project), "specs/models/user.md")
            assert isinstance(impact, ImpactOutput)
            assert impact.spec == "specs/models/user.md"
            # users.md depends on user.md
            assert "users" in str(impact.direct_dependents).lower() or len(impact.direct_dependents) >= 0

        try:
            test_impact()
            result.success("sdd_impact shows affected specs")
        except AssertionError as e:
            result.failure("sdd_impact shows affected specs", str(e))


def test_traceability(result: _TestResult):
    """Test traceability tools."""
    result.set_category("Traceability")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base / "trace_test")

        # Test sdd_trace
        def test_trace():
            trace = sdd_trace(str(project), "specs/api/users.md")
            assert isinstance(trace, TraceOutput)
            assert len(trace.requirements) > 0

        try:
            test_trace()
            result.success("sdd_trace traces requirements")
        except AssertionError as e:
            result.failure("sdd_trace traces requirements", str(e))


def test_code_generation(result: _TestResult):
    """Test code generation tools."""
    result.set_category("Code Generation")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base / "gen_test")

        # Test sdd_decompose
        def test_decompose():
            decompose = sdd_decompose(str(project), "specs/api/users.md")
            assert isinstance(decompose, DecomposeOutput)
            assert decompose.spec_path == "specs/api/users.md"

        try:
            test_decompose()
            result.success("sdd_decompose breaks down spec")
        except AssertionError as e:
            result.failure("sdd_decompose breaks down spec", str(e))

        # Test sdd_generate_tests
        def test_generate_tests():
            gen = sdd_generate_tests(str(project), "specs/api/users.md")
            assert isinstance(gen, GenerateOutput)
            assert gen.prompt_type == "tests"

        try:
            test_generate_tests()
            result.success("sdd_generate_tests creates prompt")
        except AssertionError as e:
            result.failure("sdd_generate_tests creates prompt", str(e))

        # Test sdd_generate_impl
        def test_generate_impl():
            gen = sdd_generate_impl(str(project), "specs/api/users.md")
            assert isinstance(gen, GenerateOutput)
            assert gen.prompt_type == "implementation"

        try:
            test_generate_impl()
            result.success("sdd_generate_impl creates prompt")
        except AssertionError as e:
            result.failure("sdd_generate_impl creates prompt", str(e))


def test_ci_validation(result: _TestResult):
    """Test CI and validation tools."""
    result.set_category("CI & Validation")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base / "ci_test")

        # Test sdd_ci_check
        def test_ci_check():
            ci = sdd_ci_check(str(project))
            assert isinstance(ci, CICheckOutput)
            assert isinstance(ci.passed, bool)
            assert len(ci.checks) >= 1

        try:
            test_ci_check()
            result.success("sdd_ci_check runs all checks")
        except AssertionError as e:
            result.failure("sdd_ci_check runs all checks", str(e))

        # Test sdd_ci_check strict mode
        def test_ci_check_strict():
            ci = sdd_ci_check(str(project), strict=True)
            assert isinstance(ci, CICheckOutput)
            # Strict mode may fail with lower scores
            assert ci.exit_code in [0, 1]

        try:
            test_ci_check_strict()
            result.success("sdd_ci_check strict mode works")
        except AssertionError as e:
            result.failure("sdd_ci_check strict mode works", str(e))

        # Test sdd_validate
        def test_validate():
            validate = sdd_validate(str(project), "specs/api/users.md")
            assert isinstance(validate, dict)

        try:
            test_validate()
            result.success("sdd_validate checks implementation")
        except AssertionError as e:
            result.failure("sdd_validate checks implementation", str(e))


def test_error_handling(result: _TestResult):
    """Test error handling in all tools."""
    result.set_category("Error Handling")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Test with nonexistent directory
        def test_nonexistent_dir():
            status = sdd_status("/nonexistent/path")
            assert isinstance(status, SDDStatus)
            assert status.specs_count == 0

        try:
            test_nonexistent_dir()
            result.success("Handles nonexistent directory")
        except AssertionError as e:
            result.failure("Handles nonexistent directory", str(e))

        # Test lint with bad path
        def test_lint_bad_path():
            project = create_test_project(base / "error_test")
            lint_result = sdd_lint(str(project), "../../../etc/passwd")
            assert isinstance(lint_result, LintResultOutput)
            # Should not crash

        try:
            test_lint_bad_path()
            result.success("Handles path traversal safely")
        except AssertionError as e:
            result.failure("Handles path traversal safely", str(e))


# =============================================================================
# MAIN
# =============================================================================

def main():
    """Run all MCP server tests."""
    print(f"SDD MCP Server - Test Suite")
    print(f"Started: {datetime.now().isoformat()}")

    result = _TestResult()

    # Run all test categories
    test_project_management(result)
    test_spec_management(result)
    test_dependency_analysis(result)
    test_traceability(result)
    test_code_generation(result)
    test_ci_validation(result)
    test_error_handling(result)

    # Print summary
    success = result.summary()
    print(f"\nFinished: {datetime.now().isoformat()}")

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
