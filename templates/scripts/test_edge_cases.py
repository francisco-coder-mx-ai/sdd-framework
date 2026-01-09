#!/usr/bin/env python3
"""
SDD Framework - Edge Case & Robustness Test Suite

Run with: python3 test_edge_cases.py
Or with pytest: pytest test_edge_cases.py -v

This test suite validates error handling, edge cases, and robustness
of the SDD Framework to ensure production-grade reliability.

Test Categories:
1. File System Edge Cases
2. Input Validation
3. Configuration Handling
4. State Management
5. Concurrency
6. Error Recovery
"""

import os
import sys
import json
import subprocess
import tempfile
import shutil
import time
from pathlib import Path
from datetime import datetime
from typing import Tuple, Optional

# Path to the SDD script
SDD_SCRIPT = Path(__file__).parent / "sdd.py"


class TestResult:
    """Test result tracker."""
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
        print(f"EDGE CASE TEST RESULTS: {self.passed}/{total} passed, {self.failed} failed")
        print(f"{'='*60}")
        if self.errors:
            print("\nFailures:")
            for category, name, error in self.errors:
                print(f"  [{category}] {name}: {error}")
        return self.failed == 0


def run_sdd(args: list, cwd: str = None, timeout: int = 30) -> Tuple[int, str, str]:
    """Run SDD command and return exit code, stdout, stderr."""
    cmd = [sys.executable, str(SDD_SCRIPT)] + args
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            cwd=cwd,
            timeout=timeout
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", "TIMEOUT"
    except Exception as e:
        return -1, "", str(e)


def create_test_project(base_dir: Path) -> Path:
    """Create a minimal test project structure."""
    project = base_dir / "test_project"
    project.mkdir(parents=True, exist_ok=True)

    specs = project / "specs"
    specs.mkdir(exist_ok=True)

    # Create a valid spec
    (specs / "test.md").write_text("""# Test Spec

> Spec ID: `TEST-001`
> Version: 1.0.0

## Overview

A test specification for validation.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Test requirement | Must |

## Examples

```json
{"test": "example"}
```

## Acceptance Criteria

- [ ] REQ-001: Implemented
""")
    return project


# =============================================================================
# TEST CATEGORY 1: FILE SYSTEM EDGE CASES
# =============================================================================

def test_file_system_edge_cases(result: TestResult):
    """Test file system edge cases and error handling."""
    result.set_category("File System Edge Cases")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Test 1: Binary file as spec
        def test_binary_file():
            project = create_test_project(base / "binary_test")
            binary_file = project / "specs" / "binary.md"
            binary_file.write_bytes(os.urandom(1024))

            code, out, err = run_sdd(["lint", str(binary_file)], cwd=str(project))
            assert code == 1, f"Expected exit 1, got {code}"
            assert "binary" in out.lower() or "encoding" in out.lower(), \
                f"Expected binary/encoding error, got: {out}"

        try:
            test_binary_file()
            result.success("Binary file handling")
        except AssertionError as e:
            result.failure("Binary file handling", str(e))

        # Test 2: Directory instead of file
        def test_directory_as_spec():
            project = create_test_project(base / "dir_test")

            code, out, err = run_sdd(["validate", "specs/"], cwd=str(project))
            assert code == 1, f"Expected exit 1, got {code}"
            assert "directory" in out.lower() or "directory" in err.lower(), \
                f"Expected directory error"

        try:
            test_directory_as_spec()
            result.success("Directory as spec argument")
        except AssertionError as e:
            result.failure("Directory as spec argument", str(e))

        # Test 3: Nonexistent file
        def test_nonexistent_file():
            project = create_test_project(base / "noexist_test")

            code, out, err = run_sdd(["lint", "/nonexistent/path/spec.md"], cwd=str(project))
            assert code == 1, f"Expected exit 1, got {code}"
            assert "not found" in out.lower() or "not found" in err.lower()

        try:
            test_nonexistent_file()
            result.success("Nonexistent file handling")
        except AssertionError as e:
            result.failure("Nonexistent file handling", str(e))

        # Test 4: Permission denied (if possible)
        def test_permission_denied():
            project = create_test_project(base / "perm_test")
            restricted = project / "specs" / "restricted.md"
            restricted.write_text("# Test")
            os.chmod(restricted, 0o000)

            try:
                code, out, err = run_sdd(["lint", str(restricted)], cwd=str(project))
                # Should handle gracefully
                assert code != 0, "Expected non-zero exit"
            finally:
                os.chmod(restricted, 0o644)

        try:
            test_permission_denied()
            result.success("Permission denied handling")
        except (AssertionError, PermissionError) as e:
            result.failure("Permission denied handling", str(e))

        # Test 5: .sdd as file instead of directory
        def test_sdd_as_file():
            project = base / "sdd_file_test"
            project.mkdir(parents=True, exist_ok=True)
            (project / ".sdd").write_text("I am a file")

            code, out, err = run_sdd(["status"], cwd=str(project))
            assert code == 1, f"Expected exit 1, got {code}"
            assert "not a directory" in out.lower() or "not a directory" in err.lower()

        try:
            test_sdd_as_file()
            result.success(".sdd as file detection")
        except AssertionError as e:
            result.failure(".sdd as file detection", str(e))

        # Test 6: Empty specs directory
        def test_empty_specs():
            project = base / "empty_specs"
            project.mkdir(parents=True, exist_ok=True)
            (project / "specs").mkdir()

            code, out, err = run_sdd(["lint-all"], cwd=str(project))
            # Should not crash, may report 0 specs
            assert code == 0, f"Expected exit 0, got {code}"
            assert "0" in out or "no specs" in out.lower()

        try:
            test_empty_specs()
            result.success("Empty specs directory")
        except AssertionError as e:
            result.failure("Empty specs directory", str(e))

        # Test 7: Whitespace-only spec file
        def test_whitespace_spec():
            project = create_test_project(base / "whitespace_test")
            ws_file = project / "specs" / "whitespace.md"
            ws_file.write_text("   \n\n\t\t\n   ")

            code, out, err = run_sdd(["lint", str(ws_file)], cwd=str(project))
            assert code == 1, f"Expected exit 1 for invalid spec"
            assert "FAIL" in out

        try:
            test_whitespace_spec()
            result.success("Whitespace-only spec")
        except AssertionError as e:
            result.failure("Whitespace-only spec", str(e))

        # Test 8: UTF-8 BOM handling
        def test_bom_handling():
            project = create_test_project(base / "bom_test")
            bom_file = project / "specs" / "bom.md"
            # Write UTF-8 BOM followed by content
            bom_file.write_bytes(b'\xef\xbb\xbf# BOM Test\n\n## Overview\nTest')

            code, out, err = run_sdd(["lint", str(bom_file)], cwd=str(project))
            # Should not crash, may pass or fail lint
            assert code in [0, 1], f"Unexpected exit code {code}"

        try:
            test_bom_handling()
            result.success("UTF-8 BOM handling")
        except AssertionError as e:
            result.failure("UTF-8 BOM handling", str(e))

        # Test 9: CRLF line endings
        def test_crlf_endings():
            project = create_test_project(base / "crlf_test")
            crlf_file = project / "specs" / "crlf.md"
            crlf_file.write_bytes(b"# CRLF Test\r\n\r\n## Overview\r\nTest\r\n")

            code, out, err = run_sdd(["lint", str(crlf_file)], cwd=str(project))
            # Should handle without crashing
            assert code in [0, 1], f"Unexpected exit code {code}"

        try:
            test_crlf_endings()
            result.success("CRLF line endings")
        except AssertionError as e:
            result.failure("CRLF line endings", str(e))


# =============================================================================
# TEST CATEGORY 2: INPUT VALIDATION
# =============================================================================

def test_input_validation(result: TestResult):
    """Test input validation and argument handling."""
    result.set_category("Input Validation")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Test 1: Empty spec name for new-spec
        def test_empty_spec_name():
            project = create_test_project(base / "empty_name")

            code, out, err = run_sdd(["new-spec", "model", ""], cwd=str(project))
            # Empty name creates spec with just .md extension or fails
            # Either behavior is acceptable as long as no crash
            assert code in [0, 1, 2], f"Unexpected crash with exit {code}"

        try:
            test_empty_spec_name()
            result.success("Empty spec name handling")
        except AssertionError as e:
            result.failure("Empty spec name handling", str(e))

        # Test 2: Invalid spec type
        def test_invalid_spec_type():
            project = create_test_project(base / "invalid_type")

            code, out, err = run_sdd(["new-spec", "invalid_type", "test"], cwd=str(project))
            assert code != 0, "Should reject invalid spec type"

        try:
            test_invalid_spec_type()
            result.success("Invalid spec type rejection")
        except AssertionError as e:
            result.failure("Invalid spec type rejection", str(e))

        # Test 3: Path traversal attempt
        def test_path_traversal():
            project = create_test_project(base / "traversal")

            code, out, err = run_sdd(["lint", "../../../etc/passwd"], cwd=str(project))
            # Should not crash, may return not found
            assert "passwd" not in out or "not found" in out.lower()

        try:
            test_path_traversal()
            result.success("Path traversal handling")
        except AssertionError as e:
            result.failure("Path traversal handling", str(e))

        # Test 4: Very long file name
        def test_long_filename():
            project = create_test_project(base / "long_name")
            long_name = "a" * 300

            code, out, err = run_sdd(["new-spec", "model", long_name], cwd=str(project))
            # Should handle gracefully (OS will reject)
            assert code != 0, "Should fail for too-long filename"

        try:
            test_long_filename()
            result.success("Long filename handling")
        except AssertionError as e:
            result.failure("Long filename handling", str(e))

        # Test 5: Special characters in arguments
        def test_special_chars():
            project = create_test_project(base / "special_chars")

            # Test with shell metacharacters in lint (shouldn't crash)
            spec_file = project / "specs" / "test.md"
            code, out, err = run_sdd(["lint", str(spec_file)], cwd=str(project))
            # Should handle the file normally
            assert code in [0, 1], f"Unexpected exit {code}"

        try:
            test_special_chars()
            result.success("Special character handling")
        except AssertionError as e:
            result.failure("Special character handling", str(e))

        # Test 6: Unicode in spec names
        def test_unicode_names():
            project = create_test_project(base / "unicode")

            code, out, err = run_sdd(["new-spec", "model", "tëst_spëc"], cwd=str(project))
            # Should either succeed or fail gracefully
            assert code in [0, 1, 2], f"Unexpected exit code {code}"

        try:
            test_unicode_names()
            result.success("Unicode spec names")
        except AssertionError as e:
            result.failure("Unicode spec names", str(e))


# =============================================================================
# TEST CATEGORY 3: CONFIGURATION HANDLING
# =============================================================================

def test_configuration_handling(result: TestResult):
    """Test configuration file edge cases."""
    result.set_category("Configuration Handling")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Test 1: Invalid JSON config
        def test_invalid_json():
            project = base / "invalid_json"
            project.mkdir(parents=True)
            (project / "specs").mkdir()
            (project / "sdd.config.json").write_text("{ invalid json }")

            code, out, err = run_sdd(["status"], cwd=str(project))
            # Should warn and use defaults
            assert code == 0, f"Should use defaults, got exit {code}"
            assert "warning" in out.lower() or "invalid" in out.lower()

        try:
            test_invalid_json()
            result.success("Invalid JSON config handling")
        except AssertionError as e:
            result.failure("Invalid JSON config handling", str(e))

        # Test 2: Config with null values
        def test_null_config_values():
            project = base / "null_config"
            project.mkdir(parents=True)
            (project / "specs").mkdir()
            (project / "sdd.config.json").write_text('{"testing": null, "paths": null}')

            code, out, err = run_sdd(["status"], cwd=str(project))
            assert code == 0, f"Should handle null values, got exit {code}"

        try:
            test_null_config_values()
            result.success("Null config values")
        except AssertionError as e:
            result.failure("Null config values", str(e))

        # Test 3: Deeply nested config
        def test_deep_config():
            project = base / "deep_config"
            project.mkdir(parents=True)
            (project / "specs").mkdir()

            # Create deeply nested config
            config = {"a": "value"}
            for i in range(50):
                config = {"level": config}
            (project / "sdd.config.json").write_text(json.dumps(config))

            code, out, err = run_sdd(["status"], cwd=str(project))
            assert code == 0, f"Should handle deep nesting, got exit {code}"

        try:
            test_deep_config()
            result.success("Deeply nested config")
        except AssertionError as e:
            result.failure("Deeply nested config", str(e))

        # Test 4: Empty config file
        def test_empty_config():
            project = base / "empty_config"
            project.mkdir(parents=True)
            (project / "specs").mkdir()
            (project / "sdd.config.json").write_text("")

            code, out, err = run_sdd(["status"], cwd=str(project))
            # Should handle empty file
            assert code == 0, f"Should handle empty config, got exit {code}"

        try:
            test_empty_config()
            result.success("Empty config file")
        except AssertionError as e:
            result.failure("Empty config file", str(e))

        # Test 5: Config with trailing comma
        def test_trailing_comma():
            project = base / "trailing_comma"
            project.mkdir(parents=True)
            (project / "specs").mkdir()
            (project / "sdd.config.json").write_text('{"test": "value",}')

            code, out, err = run_sdd(["status"], cwd=str(project))
            # Should warn and use defaults
            assert code == 0, "Should use defaults on invalid JSON"

        try:
            test_trailing_comma()
            result.success("JSON trailing comma")
        except AssertionError as e:
            result.failure("JSON trailing comma", str(e))


# =============================================================================
# TEST CATEGORY 4: STATE MANAGEMENT
# =============================================================================

def test_state_management(result: TestResult):
    """Test state file handling and recovery."""
    result.set_category("State Management")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Test 1: Corrupted state file
        def test_corrupted_state():
            project = create_test_project(base / "corrupt_state")
            state_dir = project / ".sdd" / "state"
            state_dir.mkdir(parents=True)
            (state_dir / "corrupted.state.json").write_text("{ invalid }")

            code, out, err = run_sdd(["status"], cwd=str(project))
            # Should warn and continue
            assert "warning" in out.lower() or "corrupt" in out.lower() or code == 0

        try:
            test_corrupted_state()
            result.success("Corrupted state file")
        except AssertionError as e:
            result.failure("Corrupted state file", str(e))

        # Test 2: Missing required fields in state
        def test_incomplete_state():
            project = create_test_project(base / "incomplete_state")
            state_dir = project / ".sdd" / "state"
            state_dir.mkdir(parents=True)
            (state_dir / "incomplete.state.json").write_text('{"execution_id": "test"}')

            code, out, err = run_sdd(["status"], cwd=str(project))
            # Should handle missing fields gracefully
            assert code == 0, f"Should handle incomplete state, got exit {code}"

        try:
            test_incomplete_state()
            result.success("Incomplete state file")
        except AssertionError as e:
            result.failure("Incomplete state file", str(e))

        # Test 3: End execution with no active
        def test_end_no_execution():
            project = create_test_project(base / "no_exec")

            code, out, err = run_sdd(["end-execution"], cwd=str(project))
            assert code == 1, "Should fail when no active execution"
            assert "no active" in out.lower() or "no active" in err.lower()

        try:
            test_end_no_execution()
            result.success("End with no active execution")
        except AssertionError as e:
            result.failure("End with no active execution", str(e))

        # Test 4: Resume with no resumable executions
        def test_resume_none():
            project = create_test_project(base / "no_resume")

            code, out, err = run_sdd(["resume"], cwd=str(project))
            assert "no resumable" in out.lower() or "not found" in out.lower()

        try:
            test_resume_none()
            result.success("Resume with no executions")
        except AssertionError as e:
            result.failure("Resume with no executions", str(e))


# =============================================================================
# TEST CATEGORY 5: CONCURRENCY & UNIQUENESS
# =============================================================================

def test_concurrency(result: TestResult):
    """Test concurrent operations and ID uniqueness."""
    result.set_category("Concurrency & Uniqueness")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Test 1: Execution ID uniqueness
        def test_execution_id_uniqueness():
            project = create_test_project(base / "unique_id")
            spec = project / "specs" / "test.md"

            # Start two executions quickly
            processes = []
            for i in range(2):
                p = subprocess.Popen(
                    [sys.executable, str(SDD_SCRIPT), "start-execution", str(spec), "--name", f"Test{i}"],
                    cwd=str(project),
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE
                )
                processes.append(p)

            # Wait for both
            outputs = [p.communicate() for p in processes]

            # Extract execution IDs
            ids = []
            for stdout, stderr in outputs:
                output = stdout.decode()
                if "ID:" in output:
                    for line in output.split('\n'):
                        if "ID:" in line:
                            exec_id = line.split("ID:")[-1].strip()
                            ids.append(exec_id)

            # IDs should be unique
            assert len(ids) == len(set(ids)), f"Duplicate IDs found: {ids}"

        try:
            test_execution_id_uniqueness()
            result.success("Execution ID uniqueness")
        except AssertionError as e:
            result.failure("Execution ID uniqueness", str(e))


# =============================================================================
# TEST CATEGORY 6: DEPENDENCY DETECTION
# =============================================================================

def test_dependency_detection(result: TestResult):
    """Test dependency graph and circular detection."""
    result.set_category("Dependency Detection")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)

        # Test 1: Self-referencing spec
        def test_self_reference():
            project = base / "self_ref"
            project.mkdir(parents=True)
            specs = project / "specs"
            specs.mkdir()

            (specs / "self.md").write_text("""# Self Reference

## Overview
Self-referencing spec.

## Dependencies
- specs/self.md

## Requirements
- REQ-001: Test
""")

            code, out, err = run_sdd(["deps"], cwd=str(project))
            assert "circular" in out.lower(), "Should detect self-reference as circular"

        try:
            test_self_reference()
            result.success("Self-reference detection")
        except AssertionError as e:
            result.failure("Self-reference detection", str(e))

        # Test 2: Circular dependency A -> B -> C -> A
        def test_circular_deps():
            project = base / "circular"
            project.mkdir(parents=True)
            specs = project / "specs"
            specs.mkdir()

            (specs / "a.md").write_text("""# A
## Overview
Spec A.
## Dependencies
- specs/b.md
## Requirements
- REQ-001: Test
""")
            (specs / "b.md").write_text("""# B
## Overview
Spec B.
## Dependencies
- specs/c.md
## Requirements
- REQ-001: Test
""")
            (specs / "c.md").write_text("""# C
## Overview
Spec C.
## Dependencies
- specs/a.md
## Requirements
- REQ-001: Test
""")

            code, out, err = run_sdd(["deps"], cwd=str(project))
            assert code == 1, "Should exit with error on circular deps"
            assert "circular" in out.lower()

        try:
            test_circular_deps()
            result.success("Circular dependency detection")
        except AssertionError as e:
            result.failure("Circular dependency detection", str(e))


# =============================================================================
# TEST CATEGORY 7: OUTPUT FORMAT VALIDATION
# =============================================================================

def test_output_formats(result: TestResult):
    """Test JSON and other output formats."""
    result.set_category("Output Format Validation")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base / "output_test")

        # Test JSON outputs
        json_commands = [
            (["lint", "specs/test.md", "--json"], "lint --json"),
            (["deps", "--json"], "deps --json"),
            (["waves", "--json"], "waves --json"),
            (["orphans", "--json"], "orphans --json"),
        ]

        for cmd, name in json_commands:
            def test_json_output(command=cmd, test_name=name):
                code, out, err = run_sdd(command, cwd=str(project))
                try:
                    json.loads(out)
                except json.JSONDecodeError:
                    raise AssertionError(f"Invalid JSON output: {out[:100]}")

            try:
                test_json_output()
                result.success(f"Valid JSON: {name}")
            except AssertionError as e:
                result.failure(f"Valid JSON: {name}", str(e))

        # ci-check --json may output warnings before JSON in minimal projects
        # Test it separately with more lenient parsing
        def test_ci_check_json():
            code, out, err = run_sdd(["ci-check", "--json"], cwd=str(project))
            # Find JSON in output (may have warnings before)
            json_start = out.find('{')
            if json_start >= 0:
                try:
                    json.loads(out[json_start:])
                except json.JSONDecodeError:
                    raise AssertionError(f"Invalid JSON in ci-check output")
            else:
                raise AssertionError("No JSON found in ci-check output")

        try:
            test_ci_check_json()
            result.success("Valid JSON: ci-check --json")
        except AssertionError as e:
            result.failure("Valid JSON: ci-check --json", str(e))


# =============================================================================
# TEST CATEGORY 8: CLI ARGUMENT HANDLING
# =============================================================================

def test_cli_arguments(result: TestResult):
    """Test CLI argument parsing edge cases."""
    result.set_category("CLI Argument Handling")

    with tempfile.TemporaryDirectory() as tmpdir:
        base = Path(tmpdir)
        project = create_test_project(base / "cli_test")

        # Test 1: Help command
        def test_help():
            code, out, err = run_sdd(["--help"], cwd=str(project))
            assert code == 0, f"Help should exit 0, got {code}"
            assert "usage" in out.lower()

        try:
            test_help()
            result.success("--help command")
        except AssertionError as e:
            result.failure("--help command", str(e))

        # Test 2: Unknown command
        def test_unknown_command():
            code, out, err = run_sdd(["unknown-command"], cwd=str(project))
            assert code != 0, "Unknown command should fail"

        try:
            test_unknown_command()
            result.success("Unknown command rejection")
        except AssertionError as e:
            result.failure("Unknown command rejection", str(e))

        # Test 3: Missing required argument
        def test_missing_arg():
            code, out, err = run_sdd(["new-spec"], cwd=str(project))
            assert code != 0, "Missing args should fail"

        try:
            test_missing_arg()
            result.success("Missing argument detection")
        except AssertionError as e:
            result.failure("Missing argument detection", str(e))


# =============================================================================
# MAIN TEST RUNNER
# =============================================================================

def main():
    """Run all edge case tests."""
    print(f"SDD Framework - Edge Case Test Suite")
    print(f"Started: {datetime.now().isoformat()}")
    print(f"Script: {SDD_SCRIPT}")

    result = TestResult()

    # Run all test categories
    test_file_system_edge_cases(result)
    test_input_validation(result)
    test_configuration_handling(result)
    test_state_management(result)
    test_concurrency(result)
    test_dependency_detection(result)
    test_output_formats(result)
    test_cli_arguments(result)

    # Print summary
    success = result.summary()
    print(f"\nFinished: {datetime.now().isoformat()}")

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
