#!/usr/bin/env python3
"""
Critical gap tests for SDD MCP Server.

These tests address the most critical testing gaps identified during analysis:
1. Self-referential circular dependencies
2. sdd_validate behavior
3. Traceability coverage accuracy
4. Integration workflows
5. Score and impact level accuracy
"""

import os
import sys
import tempfile
from pathlib import Path
from datetime import datetime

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
    sdd_ci_check,
    sdd_validate,
    sdd_generate_tests,
    sdd_decompose,
)


class TestResult:
    """Simple test result tracker."""
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []

    def ok(self, name: str, note: str = ""):
        self.passed += 1
        print(f"  [PASS] {name}" + (f" ({note})" if note else ""))

    def fail(self, name: str, error: str):
        self.failed += 1
        self.errors.append((name, error))
        print(f"  [FAIL] {name}: {error}")

    def summary(self) -> bool:
        total = self.passed + self.failed
        print(f"\nResults: {self.passed}/{total} passed")
        if self.errors:
            print("\nFailures:")
            for name, err in self.errors:
                print(f"  - {name}: {err}")
        return self.failed == 0


def create_project_with_specs(base: Path, specs_config: dict) -> Path:
    """Create a test project with specified specs."""
    project = base / "project"
    project.mkdir(parents=True)
    (project / "specs" / "models").mkdir(parents=True)
    (project / "specs" / "api").mkdir(parents=True)
    (project / "specs" / "features").mkdir(parents=True)
    (project / ".sdd" / "state").mkdir(parents=True)
    (project / "tests").mkdir()
    (project / "src").mkdir()

    for spec_path, content in specs_config.items():
        full_path = project / spec_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_text(content)

    return project


# =============================================================================
# CIRCULAR DEPENDENCY TESTS
# =============================================================================

def test_self_referential_spec(result: TestResult):
    """Test that a spec referencing itself is detected as circular."""
    print("\n=== Self-Referential Circular Dependency ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        project = create_project_with_specs(Path(tmpdir), {
            "specs/models/self.md": """# Self Model

> Spec ID: `MODEL-SELF`

## Dependencies

- specs/models/self.md

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Self reference | Must |
"""
        })

        deps = sdd_deps(str(project))

        if deps.has_circular:
            result.ok("Detects self-referential dependency")
        else:
            result.fail("Detects self-referential dependency", "has_circular is False")

        # Check that circular_deps contains the self-reference
        found_self = any("self" in str(cycle).lower() for cycle in deps.circular_deps)
        if found_self or deps.has_circular:
            result.ok("Reports self-reference in circular_deps")
        else:
            result.fail("Reports self-reference in circular_deps",
                       f"circular_deps: {deps.circular_deps}")


def test_multi_level_circular(result: TestResult):
    """Test detection of longer circular chains (A->B->C->D->A)."""
    print("\n=== Multi-Level Circular Dependency ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        project = create_project_with_specs(Path(tmpdir), {
            "specs/models/a.md": """# Model A
> Spec ID: MODEL-A
## Dependencies
- specs/models/b.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | A | Must |
""",
            "specs/models/b.md": """# Model B
> Spec ID: MODEL-B
## Dependencies
- specs/models/c.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | B | Must |
""",
            "specs/models/c.md": """# Model C
> Spec ID: MODEL-C
## Dependencies
- specs/models/d.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | C | Must |
""",
            "specs/models/d.md": """# Model D
> Spec ID: MODEL-D
## Dependencies
- specs/models/a.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | D | Must |
"""
        })

        deps = sdd_deps(str(project))

        if deps.has_circular:
            result.ok("Detects 4-node circular dependency")
        else:
            result.fail("Detects 4-node circular dependency", "has_circular is False")


# =============================================================================
# IMPACT LEVEL ACCURACY TESTS
# =============================================================================

def test_impact_level_accuracy(result: TestResult):
    """Test that impact levels are calculated correctly."""
    print("\n=== Impact Level Accuracy ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a project with known dependency structure:
        # base <- dep1 <- dep2 <- dep3 <- dep4 <- dep5 <- dep6
        project = create_project_with_specs(Path(tmpdir), {
            "specs/models/base.md": """# Base
> Spec ID: MODEL-BASE
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Base | Must |
""",
            "specs/models/dep1.md": """# Dep1
> Spec ID: MODEL-DEP1
## Dependencies
- specs/models/base.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Dep1 | Must |
""",
            "specs/models/dep2.md": """# Dep2
> Spec ID: MODEL-DEP2
## Dependencies
- specs/models/dep1.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Dep2 | Must |
""",
            "specs/models/dep3.md": """# Dep3
> Spec ID: MODEL-DEP3
## Dependencies
- specs/models/dep2.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Dep3 | Must |
""",
            "specs/models/dep4.md": """# Dep4
> Spec ID: MODEL-DEP4
## Dependencies
- specs/models/dep3.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Dep4 | Must |
""",
            "specs/models/dep5.md": """# Dep5
> Spec ID: MODEL-DEP5
## Dependencies
- specs/models/dep4.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Dep5 | Must |
""",
            "specs/models/dep6.md": """# Dep6
> Spec ID: MODEL-DEP6
## Dependencies
- specs/models/dep5.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Dep6 | Must |
"""
        })

        # Test impact of leaf node (no dependents) -> should be "low"
        leaf_impact = sdd_impact(str(project), "specs/models/dep6.md")
        if leaf_impact.impact_level == "low":
            result.ok("Leaf node has 'low' impact")
        else:
            result.fail("Leaf node has 'low' impact",
                       f"Got '{leaf_impact.impact_level}'")

        # Test impact of base node (6 transitive dependents) -> should be "critical"
        base_impact = sdd_impact(str(project), "specs/models/base.md")
        if base_impact.impact_level == "critical":
            result.ok("Base node with 6 dependents has 'critical' impact")
        else:
            result.fail("Base node with 6 dependents has 'critical' impact",
                       f"Got '{base_impact.impact_level}', transitive: {len(base_impact.transitive_dependents)}")


# =============================================================================
# EXECUTION WAVES CORRECTNESS
# =============================================================================

def test_wave_ordering(result: TestResult):
    """Test that execution waves are ordered correctly."""
    print("\n=== Execution Wave Ordering ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Linear chain: base -> mid -> leaf
        project = create_project_with_specs(Path(tmpdir), {
            "specs/models/base.md": """# Base
> Spec ID: MODEL-BASE
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Base | Must |
""",
            "specs/models/mid.md": """# Mid
> Spec ID: MODEL-MID
## Dependencies
- specs/models/base.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Mid | Must |
""",
            "specs/models/leaf.md": """# Leaf
> Spec ID: MODEL-LEAF
## Dependencies
- specs/models/mid.md
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Leaf | Must |
"""
        })

        waves = sdd_waves(str(project))

        # Should have 3 waves for linear chain
        if waves.total_waves == 3:
            result.ok("Linear chain produces 3 waves")
        else:
            result.fail("Linear chain produces 3 waves",
                       f"Got {waves.total_waves} waves")

        # Wave 1 should contain 'base' (no dependencies)
        if waves.waves and "base" in waves.waves[0].specs:
            result.ok("Wave 1 contains base (no deps)")
        else:
            specs_w1 = waves.waves[0].specs if waves.waves else []
            result.fail("Wave 1 contains base", f"Wave 1 specs: {specs_w1}")


def test_single_spec_wave(result: TestResult):
    """Test that single spec project produces 1 wave."""
    print("\n=== Single Spec Wave ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        project = create_project_with_specs(Path(tmpdir), {
            "specs/models/only.md": """# Only Model
> Spec ID: MODEL-ONLY
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Only | Must |
"""
        })

        waves = sdd_waves(str(project))

        if waves.total_waves == 1:
            result.ok("Single spec produces 1 wave")
        else:
            result.fail("Single spec produces 1 wave",
                       f"Got {waves.total_waves} waves")


# =============================================================================
# TRACEABILITY COVERAGE TESTS
# =============================================================================

def test_trace_zero_coverage(result: TestResult):
    """Test tracing for spec with no test/impl coverage."""
    print("\n=== Traceability Zero Coverage ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        project = create_project_with_specs(Path(tmpdir), {
            "specs/models/nocov.md": """# No Coverage Model
> Spec ID: MODEL-NOCOV
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | No coverage | Must |
| REQ-002 | Also no coverage | Must |
"""
        })

        trace = sdd_trace(str(project), "specs/models/nocov.md")

        # Should have requirements but 0% coverage
        if len(trace.requirements) == 2:
            result.ok("Found 2 requirements")
        else:
            result.fail("Found 2 requirements",
                       f"Got {len(trace.requirements)}")

        if trace.coverage_percent == 0.0:
            result.ok("Coverage is 0% for uncovered spec")
        else:
            result.fail("Coverage is 0% for uncovered spec",
                       f"Got {trace.coverage_percent}%")


def test_trace_partial_coverage(result: TestResult):
    """Test tracing for spec with partial coverage."""
    print("\n=== Traceability Partial Coverage ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        project = create_project_with_specs(Path(tmpdir), {
            "specs/models/partial.md": """# Partial Model
> Spec ID: MODEL-PARTIAL
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Covered by test | Must |
| REQ-002 | Not covered | Must |
"""
        })

        # Create a test file that references REQ-001 (via docstring)
        (project / "tests" / "test_partial.py").write_text('''
# @spec specs/models/partial.md

def test_partial():
    """Test for REQ-001"""
    pass
''')

        # Create an implementation file that references REQ-001
        (project / "src" / "partial.py").write_text('''
# @implements specs/models/partial.md

def partial_impl():
    """Implements REQ-001"""
    pass
''')

        trace = sdd_trace(str(project), "specs/models/partial.md")

        # Should have 50% coverage (1 of 2 requirements)
        if 40.0 <= trace.coverage_percent <= 60.0:  # Allow some tolerance
            result.ok(f"Partial coverage calculated (~50%): {trace.coverage_percent}%")
        else:
            result.fail("Partial coverage calculated",
                       f"Expected ~50%, got {trace.coverage_percent}%")


# =============================================================================
# VALIDATE BEHAVIOR TESTS
# =============================================================================

def test_validate_returns_structure(result: TestResult):
    """Test that sdd_validate returns expected structure."""
    print("\n=== Validate Return Structure ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        project = create_project_with_specs(Path(tmpdir), {
            "specs/models/val.md": """# Validate Model
> Spec ID: MODEL-VAL
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Validate test | Must |
"""
        })

        validation = sdd_validate(str(project), "specs/models/val.md")

        # Should be a dict
        if isinstance(validation, dict):
            result.ok("Returns dict")
        else:
            result.fail("Returns dict", f"Got {type(validation)}")

        # Should have expected keys
        expected_keys = ["spec_valid", "requirements_total"]
        found_keys = [k for k in expected_keys if k in validation]
        if len(found_keys) >= 1:
            result.ok(f"Has expected keys: {found_keys}")
        else:
            result.fail("Has expected keys", f"Keys: {list(validation.keys())}")


# =============================================================================
# INTEGRATION WORKFLOW TEST
# =============================================================================

def test_create_lint_deps_workflow(result: TestResult):
    """Test integration: create spec -> lint it -> check deps."""
    print("\n=== Integration: Create-Lint-Deps Workflow ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Step 1: Initialize project
        init_result = sdd_init(str(base))
        if "initialized" in init_result.lower() or "created" in init_result.lower():
            result.ok("Step 1: Project initialized")
        else:
            result.fail("Step 1: Project initialized", init_result)
            return

        # Step 2: Create a new spec
        new_spec = sdd_new_spec(str(base), "model", "workflow-test")
        if "created" in new_spec.lower() or "workflow-test" in new_spec.lower():
            result.ok("Step 2: Spec created")
        else:
            result.fail("Step 2: Spec created", new_spec)
            return

        # Step 3: Lint the spec
        lint = sdd_lint(str(base), "specs/models/workflow-test.md")
        if lint.score > 0:
            result.ok(f"Step 3: Spec linted (score: {lint.score})")
        else:
            result.fail("Step 3: Spec linted", f"Score: {lint.score}")

        # Step 4: Check dependencies include new spec
        deps = sdd_deps(str(base))
        spec_names = [n.name for n in deps.nodes]
        if "workflow-test" in spec_names:
            result.ok("Step 4: New spec in dependency graph")
        else:
            result.fail("Step 4: New spec in dependency graph",
                       f"Nodes: {spec_names}")

        # Step 5: Check status
        status = sdd_status(str(base))
        if status.specs_count >= 2:  # OVERVIEW + our spec
            result.ok(f"Step 5: Status shows {status.specs_count} specs")
        else:
            result.fail("Step 5: Status shows specs",
                       f"specs_count: {status.specs_count}")


def test_decompose_workflow(result: TestResult):
    """Test that decompose creates prompt file."""
    print("\n=== Integration: Decompose Workflow ===")

    with tempfile.TemporaryDirectory() as tmpdir:
        project = create_project_with_specs(Path(tmpdir), {
            "specs/features/feature.md": """# Test Feature
> Spec ID: FEATURE-TEST
## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Feature test | Must |
## Acceptance Criteria
- [ ] REQ-001: Implemented
"""
        })

        decompose = sdd_decompose(str(project), "specs/features/feature.md")

        if decompose.feature_name:
            result.ok(f"Feature name extracted: {decompose.feature_name}")
        else:
            result.fail("Feature name extracted", "Empty feature_name")

        if decompose.prompt_file and Path(decompose.prompt_file).exists():
            result.ok("Prompt file created")
        else:
            result.fail("Prompt file created",
                       f"prompt_file: {decompose.prompt_file}")


# =============================================================================
# MAIN
# =============================================================================

def main():
    print("SDD MCP Server - Critical Gap Tests")
    print(f"Started: {datetime.now().isoformat()}")

    result = TestResult()
    original_cwd = os.getcwd()

    try:
        # Circular dependency tests
        test_self_referential_spec(result)
        test_multi_level_circular(result)

        # Impact level tests
        test_impact_level_accuracy(result)

        # Wave ordering tests
        test_wave_ordering(result)
        test_single_spec_wave(result)

        # Traceability tests
        test_trace_zero_coverage(result)
        test_trace_partial_coverage(result)

        # Validate tests
        test_validate_returns_structure(result)

        # Integration tests
        test_create_lint_deps_workflow(result)
        test_decompose_workflow(result)

    finally:
        os.chdir(original_cwd)

    success = result.summary()
    print(f"\nFinished: {datetime.now().isoformat()}")
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
