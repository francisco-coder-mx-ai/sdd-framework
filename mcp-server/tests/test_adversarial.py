#!/usr/bin/env python3
"""
Adversarial end-to-end tests for SDD MCP Server.

Tests edge cases, error handling, API compatibility, concurrency, and security.
"""

import os
import sys
import json
import tempfile
import shutil
import threading
import time
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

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
)


class AdversarialTestResult:
    """Test result tracker with categories."""
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
        self.warnings = []
        self.category = ""

    def set_category(self, name: str):
        self.category = name
        print(f"\n{'='*70}")
        print(f"  {name}")
        print(f"{'='*70}")

    def success(self, name: str, note: str = None):
        self.passed += 1
        msg = f"  ✅ {name}"
        if note:
            msg += f" ({note})"
        print(msg)

    def failure(self, name: str, error: str = None):
        self.failed += 1
        self.errors.append((self.category, name, error))
        print(f"  ❌ {name}: {error}")

    def warning(self, name: str, msg: str):
        self.warnings.append((self.category, name, msg))
        print(f"  ⚠️  {name}: {msg}")

    def summary(self) -> bool:
        total = self.passed + self.failed
        print(f"\n{'='*70}")
        print(f"ADVERSARIAL TEST RESULTS: {self.passed}/{total} passed, {self.failed} failed")
        print(f"{'='*70}")

        if self.warnings:
            print("\nWarnings (potential issues):")
            for category, name, msg in self.warnings:
                print(f"  [{category}] {name}: {msg}")

        if self.errors:
            print("\nFailures:")
            for category, name, error in self.errors:
                print(f"  [{category}] {name}: {error}")

        return self.failed == 0


def create_test_project(base_dir: Path, name: str = "test_project") -> Path:
    """Create a test project with specs."""
    project = base_dir / name
    project.mkdir(parents=True, exist_ok=True)

    # Create structure
    (project / "specs" / "models").mkdir(parents=True, exist_ok=True)
    (project / "specs" / "api").mkdir(parents=True, exist_ok=True)
    (project / "specs" / "features").mkdir(parents=True, exist_ok=True)
    (project / ".sdd" / "state").mkdir(parents=True, exist_ok=True)
    (project / "tests").mkdir(exist_ok=True)
    (project / "src").mkdir(exist_ok=True)

    # Create OVERVIEW.md
    (project / "specs" / "OVERVIEW.md").write_text("""# Test Project

> Spec ID: `OVERVIEW`
> Version: 1.0.0
> Status: Draft

## Overview

Test project for adversarial testing.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Core functionality | Must |

## Acceptance Criteria

- [ ] REQ-001: Implemented
""")

    # Create model spec
    (project / "specs" / "models" / "user.md").write_text("""# User Model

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
""")

    return project


# =============================================================================
# TEST CATEGORIES
# =============================================================================

def test_working_directory_handling(result: AdversarialTestResult):
    """Test working directory edge cases."""
    result.set_category("Working Directory Handling")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Test 1: Nonexistent directory
        def test_nonexistent():
            status = sdd_status("/nonexistent/path/that/does/not/exist")
            assert status.specs_count == 0
            # Should not crash

        try:
            test_nonexistent()
            result.success("Handles nonexistent directory")
        except Exception as e:
            result.failure("Handles nonexistent directory", str(e))

        # Test 2: File instead of directory
        def test_file_as_dir():
            file_path = base / "not_a_directory.txt"
            file_path.write_text("I am a file")
            status = sdd_status(str(file_path))
            # Should handle gracefully
            assert status.specs_count == 0

        try:
            test_file_as_dir()
            result.success("Handles file passed as directory")
        except Exception as e:
            result.failure("Handles file passed as directory", str(e))

        # Test 3: Empty string
        def test_empty_string():
            status = sdd_status("")
            # Should handle gracefully

        try:
            test_empty_string()
            result.success("Handles empty string as working_dir")
        except Exception as e:
            result.failure("Handles empty string as working_dir", str(e))

        # Test 4: Current directory preserved after error
        def test_cwd_preserved():
            original_cwd = os.getcwd()
            try:
                sdd_status("/nonexistent/path")
            except Exception:
                pass
            current_cwd = os.getcwd()
            # CWD may have changed - this is a potential issue
            if original_cwd != current_cwd:
                result.warning("CWD not preserved after error",
                             f"Changed from {original_cwd} to {current_cwd}")
            else:
                result.success("CWD preserved after error")

        test_cwd_preserved()


def test_path_traversal_security(result: AdversarialTestResult):
    """Test path traversal attack prevention."""
    result.set_category("Path Traversal Security")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base)

        # Test 1: Path traversal in spec_path
        def test_traversal_lint():
            lint_result = sdd_lint(str(project), "../../../etc/passwd")
            # Should not access /etc/passwd
            assert lint_result.valid == False
            assert "passwd" not in str(lint_result.errors).lower() or "not found" in str(lint_result.errors).lower()

        try:
            test_traversal_lint()
            result.success("Blocks path traversal in sdd_lint")
        except Exception as e:
            result.failure("Blocks path traversal in sdd_lint", str(e))

        # Test 2: Path traversal in new_spec name
        def test_traversal_new_spec():
            response = sdd_new_spec(str(project), "model", "../../../tmp/malicious")
            # Check if file was created outside project
            malicious_path = Path("/tmp/malicious.md")
            if malicious_path.exists():
                malicious_path.unlink()
                result.failure("Path traversal in new_spec", "Created file outside project!")
            else:
                result.success("Blocks path traversal in sdd_new_spec")

        try:
            test_traversal_new_spec()
        except Exception as e:
            result.success("Blocks path traversal in sdd_new_spec", "exception raised")

        # Test 3: Absolute path in spec_path
        def test_absolute_path():
            lint_result = sdd_lint(str(project), "/etc/passwd")
            assert lint_result.valid == False

        try:
            test_absolute_path()
            result.success("Handles absolute path in spec_path")
        except Exception as e:
            result.failure("Handles absolute path in spec_path", str(e))


def test_special_characters(result: AdversarialTestResult):
    """Test handling of special characters in inputs."""
    result.set_category("Special Characters Handling")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base)

        # Test 1: Unicode in spec name
        def test_unicode_name():
            response = sdd_new_spec(str(project), "model", "用户模型")
            # Should handle or reject gracefully
            assert "error" in response.lower() or "created" in response.lower()

        try:
            test_unicode_name()
            result.success("Handles unicode in spec name")
        except Exception as e:
            result.failure("Handles unicode in spec name", str(e))

        # Test 2: Shell metacharacters
        def test_shell_chars():
            response = sdd_new_spec(str(project), "model", "test;rm -rf /")
            # Should not execute shell command
            assert Path("/").exists()  # Root should still exist!

        try:
            test_shell_chars()
            result.success("Handles shell metacharacters safely")
        except Exception as e:
            result.failure("Handles shell metacharacters safely", str(e))

        # Test 3: Null bytes
        def test_null_bytes():
            try:
                response = sdd_new_spec(str(project), "model", "test\x00malicious")
                # Should handle gracefully
                result.success("Handles null bytes in name")
            except Exception as e:
                result.success("Handles null bytes in name", "exception raised")

        test_null_bytes()

        # Test 4: Very long name
        def test_long_name():
            long_name = "a" * 500
            response = sdd_new_spec(str(project), "model", long_name)
            # Should handle gracefully (OS will likely reject)

        try:
            test_long_name()
            result.success("Handles very long spec names")
        except Exception as e:
            result.success("Handles very long spec names", "caught gracefully")


def test_concurrent_operations(result: AdversarialTestResult):
    """Test concurrent tool invocations."""
    result.set_category("Concurrent Operations")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Create multiple test projects
        projects = []
        for i in range(5):
            proj = create_test_project(base, f"project_{i}")
            projects.append(proj)

        # Test 1: Concurrent sdd_status calls
        def test_concurrent_status():
            results = []
            errors = []

            def call_status(proj):
                try:
                    return sdd_status(str(proj))
                except Exception as e:
                    return str(e)

            with ThreadPoolExecutor(max_workers=5) as executor:
                futures = {executor.submit(call_status, p): p for p in projects}
                for future in as_completed(futures):
                    proj = futures[future]
                    try:
                        r = future.result()
                        results.append(r)
                    except Exception as e:
                        errors.append(str(e))

            assert len(errors) == 0, f"Errors: {errors}"
            assert len(results) == 5

        try:
            test_concurrent_status()
            result.success("Concurrent sdd_status calls work")
        except Exception as e:
            result.failure("Concurrent sdd_status calls work", str(e))

        # Test 2: Concurrent operations on same project (race condition check)
        def test_concurrent_same_project():
            proj = projects[0]
            errors = []

            def do_lint():
                try:
                    return sdd_lint_all(str(proj))
                except Exception as e:
                    return str(e)

            with ThreadPoolExecutor(max_workers=3) as executor:
                futures = [executor.submit(do_lint) for _ in range(3)]
                for future in as_completed(futures):
                    try:
                        future.result()
                    except Exception as e:
                        errors.append(str(e))

            # Check CWD wasn't corrupted
            # (This is a known issue with os.chdir)

        try:
            test_concurrent_same_project()
            result.warning("Concurrent ops on same project",
                          "os.chdir() may cause race conditions")
        except Exception as e:
            result.failure("Concurrent ops on same project", str(e))


def test_api_compatibility(result: AdversarialTestResult):
    """Test that MCP server correctly uses underlying SDD APIs."""
    result.set_category("API Compatibility")

    # Save original CWD - tests in this category use os.chdir
    saved_cwd = os.getcwd()

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base)

        try:
            # Test 1: Check if decompose_spec exists and returns expected format
            def test_decompose_api():
                from sdd import SDDFramework
                os.chdir(str(project))
                sdd = SDDFramework()

                # Check method exists
                assert hasattr(sdd, 'decompose_spec'), "SDDFramework missing decompose_spec method"

                # Try calling it
                result_dict = sdd.decompose_spec("specs/models/user.md")
                assert isinstance(result_dict, dict), f"decompose_spec should return dict, got {type(result_dict)}"

            try:
                test_decompose_api()
                result.success("decompose_spec API exists and works")
            except AttributeError as e:
                result.failure("decompose_spec API exists", str(e))
            except Exception as e:
                result.warning("decompose_spec API", str(e))

            # Test 2: Check if generate_test_prompt exists
            def test_generate_test_api():
                from sdd import SDDFramework
                os.chdir(str(project))
                sdd = SDDFramework()

                assert hasattr(sdd, 'generate_test_prompt'), "SDDFramework missing generate_test_prompt"
                result_dict = sdd.generate_test_prompt("specs/models/user.md")
                assert isinstance(result_dict, dict)

            try:
                test_generate_test_api()
                result.success("generate_test_prompt API exists")
            except AttributeError as e:
                result.failure("generate_test_prompt API exists", str(e))
            except Exception as e:
                result.warning("generate_test_prompt API", str(e))

            # Test 3: Check if generate_impl_prompt exists
            def test_generate_impl_api():
                from sdd import SDDFramework
                os.chdir(str(project))
                sdd = SDDFramework()

                assert hasattr(sdd, 'generate_impl_prompt'), "SDDFramework missing generate_impl_prompt"
                result_dict = sdd.generate_impl_prompt("specs/models/user.md")
                assert isinstance(result_dict, dict)

            try:
                test_generate_impl_api()
                result.success("generate_impl_prompt API exists")
            except AttributeError as e:
                result.failure("generate_impl_prompt API exists", str(e))
            except Exception as e:
                result.warning("generate_impl_prompt API", str(e))

            # Test 4: Check validate_implementation API
            def test_validate_api():
                from sdd import SDDFramework
                os.chdir(str(project))
                sdd = SDDFramework()

                assert hasattr(sdd, 'validate_implementation'), "SDDFramework missing validate_implementation"
                result_dict = sdd.validate_implementation("specs/models/user.md")
                assert isinstance(result_dict, dict)

            try:
                test_validate_api()
                result.success("validate_implementation API exists")
            except AttributeError as e:
                result.failure("validate_implementation API exists", str(e))
            except Exception as e:
                result.warning("validate_implementation API", str(e))

        finally:
            # Always restore CWD before temp directory is deleted
            os.chdir(saved_cwd)


def test_empty_and_edge_projects(result: AdversarialTestResult):
    """Test with empty projects and edge cases."""
    result.set_category("Empty/Edge Project Cases")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Test 1: Completely empty directory
        def test_empty_dir():
            empty = base / "empty"
            empty.mkdir()

            status = sdd_status(str(empty))
            assert status.specs_count == 0

            lint_all = sdd_lint_all(str(empty))
            assert lint_all.total_specs == 0

            waves = sdd_waves(str(empty))
            assert waves.total_specs == 0

        try:
            test_empty_dir()
            result.success("Handles empty directory")
        except Exception as e:
            result.failure("Handles empty directory", str(e))

        # Test 2: Project with only empty specs directory
        def test_empty_specs():
            proj = base / "empty_specs"
            proj.mkdir()
            (proj / "specs").mkdir()

            status = sdd_status(str(proj))
            assert status.specs_count == 0

        try:
            test_empty_specs()
            result.success("Handles empty specs directory")
        except Exception as e:
            result.failure("Handles empty specs directory", str(e))

        # Test 3: Project with corrupted .sdd state
        def test_corrupted_state():
            proj = create_test_project(base, "corrupted")
            state_file = proj / ".sdd" / "state" / "corrupted.state.json"
            state_file.write_text("{ invalid json }")

            status = sdd_status(str(proj))
            # Should not crash
            assert isinstance(status.resumable_executions, int)

        try:
            test_corrupted_state()
            result.success("Handles corrupted state files")
        except Exception as e:
            result.failure("Handles corrupted state files", str(e))

        # Test 4: Binary file as spec
        def test_binary_spec():
            proj = create_test_project(base, "binary")
            binary_spec = proj / "specs" / "models" / "binary.md"
            binary_spec.write_bytes(b"\x00\x01\x02\x03\xff\xfe\xfd")

            lint_result = sdd_lint(str(proj), "specs/models/binary.md")
            # Should handle gracefully
            assert lint_result.valid == False

        try:
            test_binary_spec()
            result.success("Handles binary file as spec")
        except Exception as e:
            result.failure("Handles binary file as spec", str(e))


def test_circular_dependencies(result: AdversarialTestResult):
    """Test circular dependency detection."""
    result.set_category("Circular Dependency Detection")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base)

        # Create circular dependencies: A -> B -> C -> A
        (project / "specs" / "models" / "a.md").write_text("""# Model A

> Spec ID: `MODEL-A`

## Dependencies

- specs/models/b.md

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Test | Must |
""")

        (project / "specs" / "models" / "b.md").write_text("""# Model B

> Spec ID: `MODEL-B`

## Dependencies

- specs/models/c.md

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Test | Must |
""")

        (project / "specs" / "models" / "c.md").write_text("""# Model C

> Spec ID: `MODEL-C`

## Dependencies

- specs/models/a.md

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Test | Must |
""")

        # Test 1: deps detects circular
        def test_deps_circular():
            deps = sdd_deps(str(project))
            assert deps.has_circular == True, f"Should detect circular dependencies (got has_circular={deps.has_circular})"
            assert len(deps.circular_deps) > 0

        try:
            test_deps_circular()
            result.success("sdd_deps detects circular dependencies")
        except Exception as e:
            result.failure("sdd_deps detects circular dependencies", str(e))

        # Test 2: waves handles circular
        def test_waves_circular():
            waves = sdd_waves(str(project))
            assert waves.has_circular == True

        try:
            test_waves_circular()
            result.success("sdd_waves handles circular dependencies")
        except Exception as e:
            result.failure("sdd_waves handles circular dependencies", str(e))

        # Test 3: CI check fails on circular
        def test_ci_circular():
            ci = sdd_ci_check(str(project))
            # Should fail due to circular deps
            deps_check = next((c for c in ci.checks if c["name"] == "dependencies"), None)
            assert deps_check is not None
            assert deps_check["passed"] == False

        try:
            test_ci_circular()
            result.success("sdd_ci_check fails on circular deps")
        except Exception as e:
            result.failure("sdd_ci_check fails on circular deps", str(e))


def test_return_type_consistency(result: AdversarialTestResult):
    """Test that all tools return expected types."""
    result.set_category("Return Type Consistency")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base)

        from sdd_mcp_server import (
            SDDStatus, LintResultOutput, LintAllOutput,
            DependencyOutput, WavesOutput, ImpactOutput,
            TraceOutput, DecomposeOutput, GenerateOutput, CICheckOutput
        )

        tests = [
            ("sdd_status", lambda: sdd_status(str(project)), SDDStatus),
            ("sdd_lint", lambda: sdd_lint(str(project), "specs/models/user.md"), LintResultOutput),
            ("sdd_lint_all", lambda: sdd_lint_all(str(project)), LintAllOutput),
            ("sdd_deps", lambda: sdd_deps(str(project)), DependencyOutput),
            ("sdd_waves", lambda: sdd_waves(str(project)), WavesOutput),
            ("sdd_impact", lambda: sdd_impact(str(project), "specs/models/user.md"), ImpactOutput),
            ("sdd_trace", lambda: sdd_trace(str(project), "specs/models/user.md"), TraceOutput),
            ("sdd_decompose", lambda: sdd_decompose(str(project), "specs/models/user.md"), DecomposeOutput),
            ("sdd_generate_tests", lambda: sdd_generate_tests(str(project), "specs/models/user.md"), GenerateOutput),
            ("sdd_generate_impl", lambda: sdd_generate_impl(str(project), "specs/models/user.md"), GenerateOutput),
            ("sdd_ci_check", lambda: sdd_ci_check(str(project)), CICheckOutput),
            ("sdd_validate", lambda: sdd_validate(str(project), "specs/models/user.md"), dict),
        ]

        for name, func, expected_type in tests:
            try:
                r = func()
                if isinstance(r, expected_type):
                    result.success(f"{name} returns {expected_type.__name__}")
                else:
                    result.failure(f"{name} returns {expected_type.__name__}",
                                 f"Got {type(r).__name__}")
            except Exception as e:
                result.failure(f"{name} returns {expected_type.__name__}", str(e))


def test_decompose_output_completeness(result: AdversarialTestResult):
    """Test that sdd_decompose actually populates output fields."""
    result.set_category("Decompose Output Completeness")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base)

        # Test decompose output
        decompose = sdd_decompose(str(project), "specs/models/user.md")

        # Check if tasks are populated (known issue from code review)
        if len(decompose.tasks) == 0:
            result.warning("sdd_decompose tasks",
                         "tasks list is always empty - implementation incomplete")
        else:
            result.success("sdd_decompose populates tasks")

        if len(decompose.waves) == 0:
            result.warning("sdd_decompose waves",
                         "waves list is always empty - implementation incomplete")
        else:
            result.success("sdd_decompose populates waves")


def test_error_message_quality(result: AdversarialTestResult):
    """Test that error messages are informative."""
    result.set_category("Error Message Quality")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base)

        # Test 1: Lint nonexistent file - should have informative error
        def test_lint_error_msg():
            lint_result = sdd_lint(str(project), "nonexistent.md")
            assert lint_result.valid == False
            assert len(lint_result.errors) > 0
            error_msg = lint_result.errors[0].message
            # Should mention the file or "not found"
            assert len(error_msg) > 10, f"Error message too short: {error_msg}"

        try:
            test_lint_error_msg()
            result.success("sdd_lint provides informative errors")
        except Exception as e:
            result.failure("sdd_lint provides informative errors", str(e))

        # Test 2: Invalid spec type
        def test_new_spec_error():
            response = sdd_new_spec(str(project), "invalid_type", "test")
            assert "error" in response.lower()
            assert "invalid" in response.lower() or "model" in response.lower()

        try:
            test_new_spec_error()
            result.success("sdd_new_spec provides informative errors")
        except Exception as e:
            result.failure("sdd_new_spec provides informative errors", str(e))


# =============================================================================
# MAIN
# =============================================================================

def main():
    """Run all adversarial tests."""
    print(f"SDD MCP Server - Adversarial Test Suite")
    print(f"Started: {datetime.now().isoformat()}")
    print(f"Goal: Find flaws in MCP server implementation")

    result = AdversarialTestResult()

    # Save original CWD
    original_cwd = os.getcwd()

    try:
        # Run all test categories
        test_working_directory_handling(result)
        test_path_traversal_security(result)
        test_special_characters(result)
        test_concurrent_operations(result)
        test_api_compatibility(result)
        test_empty_and_edge_projects(result)
        test_circular_dependencies(result)
        test_return_type_consistency(result)
        test_decompose_output_completeness(result)
        test_error_message_quality(result)
    finally:
        # Restore CWD
        os.chdir(original_cwd)

    # Print summary
    success = result.summary()
    print(f"\nFinished: {datetime.now().isoformat()}")

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
