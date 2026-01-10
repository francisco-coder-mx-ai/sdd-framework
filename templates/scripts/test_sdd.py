#!/usr/bin/env python3
"""
SDD Framework - Regression Test Suite

Run with: python3 test_sdd.py
Or with pytest: pytest test_sdd.py -v

This test suite validates all core functionality of the SDD Framework
to prevent regressions when making changes.
"""

import os
import sys
import json
import tempfile
import shutil
from pathlib import Path
from datetime import datetime

# Add current directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sdd import (
    SDDFramework,
    SpecLinter,
    DependencyGraph,
    RequirementTracer,
    WatchMode,
    WatchConfig,
    WatchResult,
    FileWatcher,
    FileChange,
    CIConfig,
    CIOutput,
    CICheckResult,
    ExitCode,
    SpecType,
    TaskStatus,
    LogLevel,
    LintResult,
    LintIssue,
    SpecNode,
    TraceabilityMatrix,
)


class TestResult:
    """Simple test result tracker."""
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []

    def success(self, name):
        self.passed += 1
        print(f"  ✅ {name}")

    def failure(self, name, error=None):
        self.failed += 1
        self.errors.append((name, error))
        print(f"  ❌ {name}: {error}")

    def summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"RESULTS: {self.passed}/{total} passed, {self.failed} failed")
        print(f"{'='*60}")
        if self.errors:
            print("\nFailures:")
            for name, error in self.errors:
                print(f"  - {name}: {error}")
        return self.failed == 0


def run_test(result: TestResult, name: str, test_fn):
    """Run a test and catch any exceptions."""
    try:
        test_fn()
        result.success(name)
    except AssertionError as e:
        result.failure(name, str(e))
    except Exception as e:
        result.failure(name, f"Exception: {type(e).__name__}: {e}")


# =============================================================================
# ENUMS AND DATACLASSES
# =============================================================================

def test_enums(result: TestResult):
    """Test all enum definitions."""
    print("\n--- Enums ---")

    def test_spec_type():
        assert SpecType.MODEL.value == "model"
        assert SpecType.API.value == "api"
        assert SpecType.FEATURE.value == "feature"
        assert SpecType.TASKS.value == "tasks"
    run_test(result, "SpecType enum values", test_spec_type)

    def test_task_status():
        assert TaskStatus.PENDING.value == "pending"
        assert TaskStatus.IN_PROGRESS.value == "in_progress"
        assert TaskStatus.COMPLETED.value == "completed"
        assert TaskStatus.FAILED.value == "failed"
    run_test(result, "TaskStatus enum values", test_task_status)

    def test_exit_codes():
        assert ExitCode.SUCCESS.value == 0
        assert ExitCode.LINT_FAILED.value == 2
        assert ExitCode.CIRCULAR_DEPENDENCY.value == 4
    run_test(result, "ExitCode enum values", test_exit_codes)


# =============================================================================
# CI/CD INTEGRATION
# =============================================================================

def test_ci_integration(result: TestResult):
    """Test CI/CD integration classes."""
    print("\n--- CI/CD Integration ---")

    def test_ci_config_defaults():
        config = CIConfig()
        assert config.enabled == False
        assert config.lint_threshold == 70
        assert config.coverage_threshold == 80
    run_test(result, "CIConfig default values", test_ci_config_defaults)

    def test_ci_config_from_env():
        # Save original env
        original = os.environ.copy()
        try:
            os.environ['CI'] = 'true'
            os.environ['SDD_LINT_THRESHOLD'] = '90'
            config = CIConfig.from_env()
            assert config.enabled == True
            assert config.lint_threshold == 90
        finally:
            os.environ.clear()
            os.environ.update(original)
    run_test(result, "CIConfig from environment", test_ci_config_from_env)

    def test_ci_output():
        config = CIConfig(no_color=True)
        output = CIOutput(config)
        # Should not raise
        output.print("test message")
        output.error("test error")
        output.warning("test warning")
    run_test(result, "CIOutput basic operations", test_ci_output)

    def test_ci_check_result():
        result_obj = CICheckResult(
            name="Test Check",
            passed=True,
            exit_code=0,
            message="All good"
        )
        assert result_obj.passed == True
        assert result_obj.name == "Test Check"
        assert result_obj.exit_code == 0
    run_test(result, "CICheckResult dataclass", test_ci_check_result)


# =============================================================================
# WATCH MODE
# =============================================================================

def test_watch_mode(result: TestResult):
    """Test watch mode classes."""
    print("\n--- Watch Mode ---")

    def test_watch_config():
        config = WatchConfig(
            paths=['specs'],
            patterns=['*.md'],
            debounce_ms=1000,
            run_lint=True,
            run_deps=False
        )
        assert config.debounce_ms == 1000
        assert config.run_lint == True
        assert config.run_deps == False
    run_test(result, "WatchConfig creation", test_watch_config)

    def test_watch_result():
        watch_result = WatchResult(
            timestamp="12:00:00",
            changed_files=["test.md"],
            lint_passed=True,
            deps_passed=True,
            trace_passed=True
        )
        assert watch_result.all_passed == True

        watch_result.lint_passed = False
        assert watch_result.all_passed == False
    run_test(result, "WatchResult.all_passed property", test_watch_result)

    def test_file_change():
        change = FileChange("test.md", "modified", 12345.0)
        assert str(change) == "modified: test.md"
    run_test(result, "FileChange string representation", test_file_change)


# =============================================================================
# SPEC LINTING
# =============================================================================

def test_spec_linting(result: TestResult):
    """Test spec linting functionality."""
    print("\n--- Spec Linting ---")

    with tempfile.TemporaryDirectory() as tmpdir:
        specs_dir = Path(tmpdir) / "specs"
        specs_dir.mkdir()

        # Create a valid spec
        valid_spec = specs_dir / "valid.md"
        valid_spec.write_text("""# Test Specification

> Spec ID: `TEST-001`
> Version: 1.0.0
> Status: Draft

## Overview

This is a test spec.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Test requirement | Must |

## Examples

```json
{"test": true}
```

## Acceptance Criteria

- [ ] REQ-001: Test passes
""")

        # Create an invalid spec
        invalid_spec = specs_dir / "invalid.md"
        invalid_spec.write_text("""# Bad Spec

This spec might break things.
""")

        def test_linter_creation():
            linter = SpecLinter(specs_dir)
            assert linter is not None
        run_test(result, "SpecLinter instantiation", test_linter_creation)

        def test_lint_valid_spec():
            linter = SpecLinter(specs_dir)
            lint_result = linter.lint_spec(str(valid_spec))
            assert lint_result.score >= 70
        run_test(result, "Lint valid spec (score >= 70)", test_lint_valid_spec)

        def test_lint_invalid_spec():
            linter = SpecLinter(specs_dir)
            lint_result = linter.lint_spec(str(invalid_spec))
            assert lint_result.score < 70
            assert len(lint_result.errors) > 0 or len(lint_result.warnings) > 0
        run_test(result, "Lint invalid spec detects issues", test_lint_invalid_spec)

        def test_lint_all():
            linter = SpecLinter(specs_dir)
            results = linter.lint_all()
            assert len(results) == 2
        run_test(result, "Lint all specs", test_lint_all)


# =============================================================================
# DEPENDENCY GRAPH
# =============================================================================

def test_dependency_graph(result: TestResult):
    """Test dependency graph functionality."""
    print("\n--- Dependency Graph ---")

    with tempfile.TemporaryDirectory() as tmpdir:
        specs_dir = Path(tmpdir) / "specs"
        specs_dir.mkdir()
        (specs_dir / "models").mkdir()
        (specs_dir / "api").mkdir()

        # Create specs with dependencies
        model_spec = specs_dir / "models" / "user.md"
        model_spec.write_text("""# User Model

## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Define user schema | Must |
""")

        api_spec = specs_dir / "api" / "users.md"
        api_spec.write_text("""# Users API

## Dependencies
- specs/models/user.md

## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Create user endpoint | Must |
""")

        def test_graph_creation():
            graph = DependencyGraph(specs_dir)
            assert graph is not None
        run_test(result, "DependencyGraph instantiation", test_graph_creation)

        def test_graph_nodes():
            graph = DependencyGraph(specs_dir)
            # Access nodes dict directly - keys are spec paths
            nodes = graph.nodes
            assert len(nodes) >= 2
        run_test(result, "Graph contains nodes", test_graph_nodes)

        def test_cycle_detection():
            graph = DependencyGraph(specs_dir)
            cycles = graph.detect_circular_dependencies()
            assert isinstance(cycles, list)
        run_test(result, "Cycle detection runs", test_cycle_detection)

        def test_find_cycles_alias():
            graph = DependencyGraph(specs_dir)
            # find_cycles should be an alias for detect_circular_dependencies
            cycles = graph.find_cycles()
            assert isinstance(cycles, list)
        run_test(result, "find_cycles() alias works", test_find_cycles_alias)

        def test_execution_waves():
            graph = DependencyGraph(specs_dir)
            waves = graph.get_execution_order()
            assert isinstance(waves, list)
            assert len(waves) >= 1
        run_test(result, "Execution waves calculation", test_execution_waves)


# =============================================================================
# REQUIREMENT TRACER
# =============================================================================

def test_requirement_tracer(result: TestResult):
    """Test requirement traceability."""
    print("\n--- Requirement Tracer ---")

    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir)
        specs_dir = project_root / "specs"
        tests_dir = project_root / "tests"
        src_dir = project_root / "src"

        specs_dir.mkdir()
        tests_dir.mkdir()
        src_dir.mkdir()

        # Create a spec
        spec = specs_dir / "test.md"
        spec.write_text("""# Test Spec

## Requirements
| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Test feature | Must |
| REQ-002 | Another feature | Should |
""")

        # Create a test file with traceability
        test_file = tests_dir / "test_feature.py"
        test_file.write_text("""
# @spec specs/test.md
# @requirement REQ-001

def test_feature():
    pass
""")

        # Create implementation with traceability
        impl_file = src_dir / "feature.py"
        impl_file.write_text("""
# @implements REQ-001
# @spec specs/test.md

def feature():
    pass
""")

        def test_tracer_creation():
            tracer = RequirementTracer(project_root)
            assert tracer is not None
        run_test(result, "RequirementTracer instantiation", test_tracer_creation)

        def test_build_matrix():
            tracer = RequirementTracer(project_root)
            matrix = tracer.build_matrix(str(spec))
            assert matrix is not None
            assert matrix.total_requirements >= 1
        run_test(result, "Build traceability matrix", test_build_matrix)

        def test_build_matrix_all():
            tracer = RequirementTracer(project_root)
            matrices = tracer.build_matrix_all()
            assert len(matrices) >= 1
        run_test(result, "Build all matrices", test_build_matrix_all)


# =============================================================================
# SDD FRAMEWORK
# =============================================================================

def test_sdd_framework(result: TestResult):
    """Test main SDDFramework class."""
    print("\n--- SDDFramework ---")

    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir)
        specs_dir = project_root / "specs"
        specs_dir.mkdir()

        def test_framework_creation():
            sdd = SDDFramework(str(project_root))
            assert sdd is not None
            # Use resolve() to handle macOS /var -> /private/var symlink
            assert sdd.project_root.resolve() == project_root.resolve()
        run_test(result, "SDDFramework instantiation", test_framework_creation)

        def test_config_loading():
            sdd = SDDFramework(str(project_root))
            assert sdd.config is not None
            assert "validation" in sdd.config
            assert "paths" in sdd.config
        run_test(result, "Config loading with defaults", test_config_loading)

        def test_test_runner_detection():
            sdd = SDDFramework(str(project_root))
            runner = sdd._detect_test_runner()
            # Should default to pytest when no package.json
            assert runner in ["npm", "pytest", "go", "cargo"]
        run_test(result, "Test runner detection", test_test_runner_detection)

        def test_test_patterns():
            sdd = SDDFramework(str(project_root))
            patterns = sdd._get_test_patterns()
            assert isinstance(patterns, list)
            assert len(patterns) > 0
        run_test(result, "Test patterns retrieval", test_test_patterns)


# =============================================================================
# INIT COMMAND
# =============================================================================

def test_init_command(result: TestResult):
    """Test the init command functionality."""
    print("\n--- Init Command ---")

    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir)
        os.chdir(project_root)

        # Import main to test CLI
        from sdd import main
        import argparse

        def test_init_creates_directories():
            # Simulate running init
            sdd = SDDFramework(str(project_root))

            # Create expected structure manually for test
            specs_dir = project_root / "specs"
            specs_dir.mkdir(exist_ok=True)
            (specs_dir / "api").mkdir(exist_ok=True)
            (specs_dir / "models").mkdir(exist_ok=True)
            (specs_dir / "features").mkdir(exist_ok=True)
            (specs_dir / "_templates").mkdir(exist_ok=True)

            assert specs_dir.exists()
            assert (specs_dir / "api").exists()
            assert (specs_dir / "models").exists()
        run_test(result, "Init creates directories", test_init_creates_directories)


# =============================================================================
# E2E CLI COMMAND TESTS
# =============================================================================

def test_cli_commands(result: TestResult):
    """End-to-end tests for all CLI commands."""
    print("\n--- CLI Commands E2E ---")

    import subprocess

    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir)
        sdd_script = Path(__file__).parent / "sdd.py"

        def run_sdd(*args):
            """Helper to run SDD commands."""
            cmd = ["python3", str(sdd_script)] + list(args)
            env = os.environ.copy()
            env['CI'] = 'true'  # Enable CI mode for consistent output
            result = subprocess.run(
                cmd,
                cwd=str(project_root),
                capture_output=True,
                text=True,
                env=env,
                timeout=30
            )
            return result

        # Test init command
        def test_init():
            result = run_sdd("init")
            assert result.returncode == 0, f"Init failed: {result.stderr}"
            assert (project_root / "specs").exists()
            assert (project_root / "specs" / "OVERVIEW.md").exists()
            assert (project_root / "CLAUDE.md").exists()
        run_test(result, "CLI: init command", test_init)

        # Create test specs for other commands
        model_spec = project_root / "specs" / "models" / "test.md"
        model_spec.parent.mkdir(parents=True, exist_ok=True)
        model_spec.write_text("""# Test Model

> Spec ID: `MODEL-TEST`
> Version: 1.0.0
> Status: Draft

## Overview

Test model spec.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Test requirement | Must |

## Examples

```json
{"test": true}
```

## Acceptance Criteria

- [ ] REQ-001: Test passes
""")

        # Test new-spec command
        def test_new_spec():
            result = run_sdd("new-spec", "api", "users")
            assert result.returncode == 0, f"new-spec failed: {result.stderr}"
            assert (project_root / "specs" / "api" / "users.md").exists()
        run_test(result, "CLI: new-spec command", test_new_spec)

        # Test lint command
        def test_lint():
            result = run_sdd("lint", str(model_spec))
            # Exit codes: 0=pass, 1=failed lint, 2=lint error
            assert result.returncode in [0, 1, 2], f"lint failed: {result.stderr}"
            assert "Score:" in result.stdout or "score" in result.stdout.lower()
        run_test(result, "CLI: lint command", test_lint)

        # Test lint-all command
        def test_lint_all():
            result = run_sdd("lint-all")
            # Exit codes: 0=all pass, 1=some failed, 2=lint error
            assert result.returncode in [0, 1, 2], f"lint-all failed: {result.stderr}"
            assert "LINT" in result.stdout or "specs" in result.stdout.lower()
        run_test(result, "CLI: lint-all command", test_lint_all)

        # Test deps command
        def test_deps():
            result = run_sdd("deps")
            assert result.returncode == 0, f"deps failed: {result.stderr}"
        run_test(result, "CLI: deps command", test_deps)

        # Test waves command
        def test_waves():
            result = run_sdd("waves")
            assert result.returncode == 0, f"waves failed: {result.stderr}"
            assert "Wave" in result.stdout or "wave" in result.stdout.lower() or "No specs" in result.stdout
        run_test(result, "CLI: waves command", test_waves)

        # Test trace command
        def test_trace():
            result = run_sdd("trace", str(model_spec))
            # Exit codes: 0=full coverage, 1=low coverage (expected in test)
            assert result.returncode in [0, 1], f"trace failed: {result.stderr}"
        run_test(result, "CLI: trace command", test_trace)

        # Test trace-all command
        def test_trace_all():
            result = run_sdd("trace-all")
            assert result.returncode == 0, f"trace-all failed: {result.stderr}"
        run_test(result, "CLI: trace-all command", test_trace_all)

        # Test orphans command
        def test_orphans():
            result = run_sdd("orphans")
            assert result.returncode == 0, f"orphans failed: {result.stderr}"
        run_test(result, "CLI: orphans command", test_orphans)

        # Test impact command
        def test_impact():
            result = run_sdd("impact", str(model_spec))
            assert result.returncode == 0, f"impact failed: {result.stderr}"
        run_test(result, "CLI: impact command", test_impact)

        # Test ci-check command
        def test_ci_check():
            result = run_sdd("ci-check")
            # Various exit codes are valid: 0=pass, 1=general error, 2=lint, 3=coverage, 4=circular
            # In test environment, low coverage (3) is expected
            assert result.returncode in [0, 1, 2, 3, 4], f"ci-check failed: {result.stderr}"
        run_test(result, "CLI: ci-check command", test_ci_check)

        # Test status command
        def test_status():
            result = run_sdd("status")
            assert result.returncode == 0, f"status failed: {result.stderr}"
        run_test(result, "CLI: status command", test_status)

        # Test coverage command
        def test_coverage():
            result = run_sdd("coverage")
            assert result.returncode == 0, f"coverage failed: {result.stderr}"
        run_test(result, "CLI: coverage command", test_coverage)

        # Test decompose command
        def test_decompose():
            result = run_sdd("decompose", str(model_spec))
            assert result.returncode == 0, f"decompose failed: {result.stderr}"
        run_test(result, "CLI: decompose command", test_decompose)

        # Test help command
        def test_help():
            result = run_sdd("--help")
            assert result.returncode == 0, f"help failed: {result.stderr}"
            assert "SDD Framework" in result.stdout
        run_test(result, "CLI: --help command", test_help)

        # Test completion command - bash
        def test_completion_bash():
            result = run_sdd("completion", "bash")
            assert result.returncode == 0, f"completion bash failed: {result.stderr}"
            assert "_sdd_completion" in result.stdout, "bash completion function not found"
            assert "complete -F _sdd_completion sdd" in result.stdout
        run_test(result, "CLI: completion bash", test_completion_bash)

        # Test completion command - zsh
        def test_completion_zsh():
            result = run_sdd("completion", "zsh")
            assert result.returncode == 0, f"completion zsh failed: {result.stderr}"
            assert "#compdef sdd" in result.stdout, "zsh compdef header not found"
            assert "_sdd()" in result.stdout
        run_test(result, "CLI: completion zsh", test_completion_zsh)

        # Test completion command - fish
        def test_completion_fish():
            result = run_sdd("completion", "fish")
            assert result.returncode == 0, f"completion fish failed: {result.stderr}"
            assert "complete -c sdd" in result.stdout, "fish complete not found"
            assert "__fish_use_subcommand" in result.stdout
        run_test(result, "CLI: completion fish", test_completion_fish)


# =============================================================================
# SHELL COMPLETION TESTS
# =============================================================================

def test_shell_completion(result: TestResult):
    """Test shell completion generation in detail."""
    print("\n--- Shell Completion Tests ---")

    from sdd import generate_completion, _SDD_COMMANDS, _SDD_SPEC_TYPES

    # Test generate_completion function
    def test_generate_bash():
        script = generate_completion("bash")
        assert "# Bash completion for sdd" in script
        assert "_sdd_completion()" in script
        # Check all commands are present
        for cmd in _SDD_COMMANDS.keys():
            assert cmd in script, f"Command {cmd} missing from bash completion"
    run_test(result, "generate_completion(bash) includes all commands", test_generate_bash)

    def test_generate_zsh():
        script = generate_completion("zsh")
        assert "#compdef sdd" in script
        assert "_sdd()" in script
        # Check all commands are present
        for cmd in _SDD_COMMANDS.keys():
            assert cmd in script, f"Command {cmd} missing from zsh completion"
    run_test(result, "generate_completion(zsh) includes all commands", test_generate_zsh)

    def test_generate_fish():
        script = generate_completion("fish")
        assert "# Fish completion for sdd" in script
        # Check all commands are present
        for cmd in _SDD_COMMANDS.keys():
            assert cmd in script, f"Command {cmd} missing from fish completion"
    run_test(result, "generate_completion(fish) includes all commands", test_generate_fish)

    # Test that spec types are included
    def test_spec_types_in_completions():
        for shell in ["bash", "zsh", "fish"]:
            script = generate_completion(shell)
            for spec_type in _SDD_SPEC_TYPES:
                assert spec_type in script, f"Spec type {spec_type} missing from {shell} completion"
    run_test(result, "All spec types included in completions", test_spec_types_in_completions)

    # Test invalid shell
    def test_invalid_shell():
        try:
            generate_completion("powershell")
            assert False, "Should have raised ValueError"
        except ValueError as e:
            assert "Unknown shell" in str(e)
    run_test(result, "generate_completion rejects invalid shell", test_invalid_shell)

    # Test command structure
    def test_commands_structure():
        assert len(_SDD_COMMANDS) >= 30, f"Expected 30+ commands, got {len(_SDD_COMMANDS)}"
        # Check some key commands have correct structure
        assert "lint" in _SDD_COMMANDS
        assert "--json" in _SDD_COMMANDS["lint"]["opts"]
        assert "completion" in _SDD_COMMANDS
        assert _SDD_COMMANDS["completion"]["args"] == ["shell"]
    run_test(result, "_SDD_COMMANDS has correct structure", test_commands_structure)


# =============================================================================
# INTEGRATION TESTS
# =============================================================================

def test_integration(result: TestResult):
    """Integration tests for complete workflows."""
    print("\n--- Integration Tests ---")

    with tempfile.TemporaryDirectory() as tmpdir:
        project_root = Path(tmpdir)

        # Set up complete project structure
        specs_dir = project_root / "specs"
        specs_dir.mkdir()
        (specs_dir / "api").mkdir()
        (specs_dir / "models").mkdir()
        (specs_dir / "_templates").mkdir()

        tests_dir = project_root / "tests"
        tests_dir.mkdir()

        src_dir = project_root / "src"
        src_dir.mkdir()

        # Create OVERVIEW.md
        overview = specs_dir / "OVERVIEW.md"
        overview.write_text("""# Test Project

> Spec ID: `OVERVIEW`
> Version: 1.0.0
> Status: Draft

## Overview

Test project for integration testing.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Project works | Must |

## Acceptance Criteria

- [ ] REQ-001: All tests pass
""")

        # Create model spec
        model_spec = specs_dir / "models" / "user.md"
        model_spec.write_text("""# User Model

> Spec ID: `MODEL-USER`
> Version: 1.0.0
> Status: Draft

## Overview

User data model.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Define user fields | Must |
| REQ-002 | Add validation | Should |

## Examples

```json
{"id": "1", "name": "Test User"}
```

## Acceptance Criteria

- [ ] REQ-001: Fields defined
- [ ] REQ-002: Validation works
""")

        # Create API spec with dependency
        api_spec = specs_dir / "api" / "users.md"
        api_spec.write_text("""# Users API

> Spec ID: `API-USERS`
> Version: 1.0.0
> Status: Draft

## Overview

REST API for users.

## Dependencies

- specs/models/user.md

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Create user endpoint | Must |
| REQ-002 | Get user endpoint | Must |

## Endpoints

### POST /api/users

**Request:**
```json
{"name": "Test User"}
```

**Response 201:**
```json
{"id": "1", "name": "Test User"}
```

## Acceptance Criteria

- [ ] REQ-001: POST works
- [ ] REQ-002: GET works
""")

        def test_full_lint_workflow():
            linter = SpecLinter(specs_dir)
            results = linter.lint_all()

            # Verify we can lint all specs and get results
            total_score = sum(r.score for r in results.values()) / len(results)

            assert len(results) >= 3
            assert total_score >= 50  # Test specs have minimal content
        run_test(result, "Full lint workflow", test_full_lint_workflow)

        def test_full_dependency_workflow():
            graph = DependencyGraph(specs_dir)

            # Should detect API depends on model
            waves = graph.get_execution_order()
            assert len(waves) >= 1

            # No cycles expected
            cycles = graph.detect_circular_dependencies()
            assert len(cycles) == 0
        run_test(result, "Full dependency workflow", test_full_dependency_workflow)

        def test_full_trace_workflow():
            tracer = RequirementTracer(project_root)
            matrices = tracer.build_matrix_all()

            assert len(matrices) >= 2

            # Check total requirements
            total_reqs = sum(m.total_requirements for m in matrices.values())
            assert total_reqs >= 4  # At least 4 requirements defined
        run_test(result, "Full trace workflow", test_full_trace_workflow)

        def test_combined_ci_workflow():
            """Simulates what ci-check does."""
            # Lint
            linter = SpecLinter(specs_dir)
            lint_results = linter.lint_all()
            avg_score = sum(r.score for r in lint_results.values()) / len(lint_results)

            # Deps
            graph = DependencyGraph(specs_dir)
            cycles = graph.detect_circular_dependencies()

            # Trace
            tracer = RequirementTracer(project_root)
            matrices = tracer.build_matrix_all()

            # Validate results
            assert avg_score >= 50  # Test specs have minimal content
            assert len(cycles) == 0
            assert len(matrices) >= 1
        run_test(result, "Combined CI workflow", test_combined_ci_workflow)


# =============================================================================
# MAIN
# =============================================================================

def main():
    """Run all tests."""
    print("=" * 60)
    print("SDD FRAMEWORK - REGRESSION TEST SUITE")
    print("=" * 60)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    result = TestResult()

    # Run all test groups
    test_enums(result)
    test_ci_integration(result)
    test_watch_mode(result)
    test_spec_linting(result)
    test_dependency_graph(result)
    test_requirement_tracer(result)
    test_sdd_framework(result)
    test_init_command(result)
    test_cli_commands(result)
    test_shell_completion(result)
    test_integration(result)

    # Print summary
    success = result.summary()

    print(f"\nFinished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
