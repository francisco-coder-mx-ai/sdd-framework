#!/usr/bin/env python3
"""
SDD Framework - Spec-Driven Development Automation

This script automates the SDD workflow:
1. Validate specs
2. Generate tests from specs
3. Generate implementation
4. Validate implementation against specs
"""

import os
import sys
import json
import re
import subprocess
import argparse
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum


class SpecType(Enum):
    MODEL = "model"
    API = "api"
    FEATURE = "feature"


@dataclass
class Requirement:
    id: str
    text: str
    priority: str
    status: str = "pending"


@dataclass
class SpecValidationResult:
    valid: bool
    errors: List[str]
    warnings: List[str]
    requirements: List[Requirement]


@dataclass
class GenerationResult:
    success: bool
    files_created: List[str]
    errors: List[str]


class SDDFramework:
    """Main SDD automation framework."""

    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root).resolve()
        self.config = self._load_config()
        self.specs_dir = self.project_root / self.config.get("paths", {}).get("specs", "specs")
        self.src_dir = self.project_root / self.config.get("paths", {}).get("src", "src")
        self.tests_dir = self.project_root / self.config.get("paths", {}).get("tests", "tests")

    def _load_config(self) -> Dict:
        """Load SDD configuration."""
        config_path = self.project_root / "sdd.config.json"
        if config_path.exists():
            with open(config_path) as f:
                return json.load(f)
        return {
            "paths": {"specs": "specs", "src": "src", "tests": "tests"},
            "validation": {"coverageThreshold": 80, "strictMode": True}
        }

    # =========================================================================
    # SPEC VALIDATION
    # =========================================================================

    def validate_spec(self, spec_path: str) -> SpecValidationResult:
        """Validate a spec file for completeness and correctness."""
        path = Path(spec_path)
        if not path.exists():
            return SpecValidationResult(
                valid=False,
                errors=[f"Spec file not found: {spec_path}"],
                warnings=[],
                requirements=[]
            )

        with open(path) as f:
            content = f.read()

        errors = []
        warnings = []
        requirements = []

        # Check required sections
        required_sections = ["## Overview", "## Requirements"]
        for section in required_sections:
            if section not in content:
                errors.append(f"Missing required section: {section}")

        # Extract requirements
        req_pattern = r'\|\s*(REQ-\d+)\s*\|\s*([^|]+)\s*\|\s*(\w+)\s*\|'
        for match in re.finditer(req_pattern, content):
            requirements.append(Requirement(
                id=match.group(1).strip(),
                text=match.group(2).strip(),
                priority=match.group(3).strip()
            ))

        if not requirements:
            warnings.append("No requirements found in spec. Add REQ-001, REQ-002, etc.")

        # Check for examples
        if "## Examples" not in content and "```json" not in content:
            warnings.append("No examples found. Consider adding concrete examples.")

        # Check for acceptance criteria
        if "## Acceptance Criteria" not in content:
            warnings.append("No acceptance criteria found.")

        valid = len(errors) == 0
        return SpecValidationResult(
            valid=valid,
            errors=errors,
            warnings=warnings,
            requirements=requirements
        )

    def validate_all_specs(self) -> Dict[str, SpecValidationResult]:
        """Validate all specs in the project."""
        results = {}
        for spec_file in self.specs_dir.rglob("*.md"):
            if "_templates" not in str(spec_file):
                rel_path = spec_file.relative_to(self.project_root)
                results[str(rel_path)] = self.validate_spec(str(spec_file))
        return results

    # =========================================================================
    # TEST GENERATION
    # =========================================================================

    def generate_test_prompt(self, spec_path: str) -> str:
        """Generate a Claude Code prompt for test generation."""
        with open(spec_path) as f:
            spec_content = f.read()

        validation = self.validate_spec(spec_path)
        requirements_list = "\n".join([
            f"- {r.id}: {r.text}" for r in validation.requirements
        ])

        prompt = f"""
# Generate Tests from Spec

Read this specification and generate comprehensive tests.

## Spec Content

{spec_content}

## Requirements to Cover

{requirements_list}

## Instructions

1. Create test file in {self.tests_dir}
2. One describe block per requirement
3. Include:
   - Happy path tests
   - Edge case tests
   - Error scenario tests
   - Validation tests (if applicable)

4. Use this format for traceability:

```typescript
/**
 * @spec {spec_path}
 * @requirement REQ-XXX
 */
describe('Requirement description', () => {{
  it('should ...', () => {{
    // test
  }});
}});
```

5. Generate tests ONLY - no implementation yet

## Output

Create the test file and report which requirements are covered.
"""
        return prompt

    def generate_tests(self, spec_path: str) -> GenerationResult:
        """Generate tests from a spec file."""
        validation = self.validate_spec(spec_path)
        if not validation.valid:
            return GenerationResult(
                success=False,
                files_created=[],
                errors=validation.errors
            )

        prompt = self.generate_test_prompt(spec_path)

        # Write prompt to file for Claude Code
        prompt_file = self.project_root / ".sdd" / "prompts" / "generate-tests.md"
        prompt_file.parent.mkdir(parents=True, exist_ok=True)
        with open(prompt_file, "w") as f:
            f.write(prompt)

        print(f"\n{'='*60}")
        print("TEST GENERATION PROMPT")
        print(f"{'='*60}")
        print(f"Spec: {spec_path}")
        print(f"Requirements: {len(validation.requirements)}")
        print(f"\nPrompt saved to: {prompt_file}")
        print(f"\nRun with Claude Code:")
        print(f"  claude 'Read {prompt_file} and execute the instructions'")
        print(f"{'='*60}\n")

        return GenerationResult(
            success=True,
            files_created=[str(prompt_file)],
            errors=[]
        )

    # =========================================================================
    # IMPLEMENTATION GENERATION
    # =========================================================================

    def generate_impl_prompt(self, spec_path: str, test_path: str) -> str:
        """Generate a Claude Code prompt for implementation."""
        with open(spec_path) as f:
            spec_content = f.read()

        test_content = ""
        if Path(test_path).exists():
            with open(test_path) as f:
                test_content = f.read()

        prompt = f"""
# Generate Implementation from Spec

Read this specification and the existing tests, then implement the code.

## Spec Content

{spec_content}

## Existing Tests

```typescript
{test_content}
```

## Instructions

1. Implement code in {self.src_dir}
2. Make ALL tests pass
3. Follow the spec EXACTLY
4. Use this format for traceability:

```typescript
/**
 * @implements {spec_path}
 */
export function/class ... {{
  // implementation
}}
```

5. After implementation, run tests:
   npm test

6. If tests fail, fix implementation (NOT tests)

## Output

Create the implementation files and confirm all tests pass.
"""
        return prompt

    def generate_implementation(self, spec_path: str) -> GenerationResult:
        """Generate implementation from spec + tests."""
        validation = self.validate_spec(spec_path)
        if not validation.valid:
            return GenerationResult(
                success=False,
                files_created=[],
                errors=validation.errors
            )

        # Find corresponding test file
        spec_name = Path(spec_path).stem
        test_patterns = [
            self.tests_dir / f"**/{spec_name}.test.ts",
            self.tests_dir / f"**/{spec_name}.spec.ts",
        ]

        test_path = ""
        for pattern in test_patterns:
            matches = list(self.tests_dir.rglob(f"{spec_name}*.ts"))
            if matches:
                test_path = str(matches[0])
                break

        if not test_path:
            return GenerationResult(
                success=False,
                files_created=[],
                errors=["No test file found. Generate tests first with: sdd generate-tests"]
            )

        prompt = self.generate_impl_prompt(spec_path, test_path)

        # Write prompt to file
        prompt_file = self.project_root / ".sdd" / "prompts" / "generate-impl.md"
        prompt_file.parent.mkdir(parents=True, exist_ok=True)
        with open(prompt_file, "w") as f:
            f.write(prompt)

        print(f"\n{'='*60}")
        print("IMPLEMENTATION GENERATION PROMPT")
        print(f"{'='*60}")
        print(f"Spec: {spec_path}")
        print(f"Tests: {test_path}")
        print(f"\nPrompt saved to: {prompt_file}")
        print(f"\nRun with Claude Code:")
        print(f"  claude 'Read {prompt_file} and execute the instructions'")
        print(f"{'='*60}\n")

        return GenerationResult(
            success=True,
            files_created=[str(prompt_file)],
            errors=[]
        )

    # =========================================================================
    # VALIDATION
    # =========================================================================

    def validate_implementation(self, spec_path: str) -> Dict:
        """Validate that implementation matches spec."""
        validation = self.validate_spec(spec_path)

        results = {
            "spec_valid": validation.valid,
            "requirements_total": len(validation.requirements),
            "requirements_covered": 0,
            "tests_pass": False,
            "coverage": 0,
            "errors": validation.errors.copy(),
            "warnings": validation.warnings.copy()
        }

        # Run tests
        try:
            result = subprocess.run(
                ["npm", "test", "--", "--coverage", "--json"],
                capture_output=True,
                text=True,
                cwd=self.project_root
            )
            results["tests_pass"] = result.returncode == 0
        except Exception as e:
            results["errors"].append(f"Failed to run tests: {e}")

        return results

    def full_validation(self) -> Dict:
        """Run full project validation."""
        results = {
            "timestamp": datetime.now().isoformat(),
            "specs": {},
            "summary": {
                "total_specs": 0,
                "valid_specs": 0,
                "total_requirements": 0,
                "covered_requirements": 0,
                "all_tests_pass": True
            }
        }

        # Validate all specs
        spec_results = self.validate_all_specs()
        for spec_path, validation in spec_results.items():
            results["specs"][spec_path] = {
                "valid": validation.valid,
                "errors": validation.errors,
                "warnings": validation.warnings,
                "requirements": len(validation.requirements)
            }
            results["summary"]["total_specs"] += 1
            if validation.valid:
                results["summary"]["valid_specs"] += 1
            results["summary"]["total_requirements"] += len(validation.requirements)

        return results

    # =========================================================================
    # NEW SPEC CREATION
    # =========================================================================

    def new_spec(self, spec_type: str, name: str) -> str:
        """Create a new spec from template."""
        template_map = {
            "model": "model.template.md",
            "api": "api.template.md",
            "feature": "feature.template.md"
        }

        if spec_type not in template_map:
            raise ValueError(f"Invalid spec type: {spec_type}. Use: model, api, feature")

        template_path = self.specs_dir / "_templates" / template_map[spec_type]

        # Check project templates first, then framework templates
        if not template_path.exists():
            framework_templates = Path(__file__).parent.parent / "templates" / "specs"
            template_path = framework_templates / template_map[spec_type]

        if not template_path.exists():
            raise FileNotFoundError(f"Template not found: {template_path}")

        with open(template_path) as f:
            template = f.read()

        # Replace placeholders
        today = datetime.now().strftime("%Y-%m-%d")
        replacements = {
            "{{MODEL_NAME}}": name.title().replace("-", "").replace("_", ""),
            "{{MODEL_ID}}": name.upper().replace("-", "_"),
            "{{RESOURCE_NAME}}": name.title().replace("-", " ").replace("_", " "),
            "{{API_ID}}": name.upper().replace("-", "_"),
            "{{FEATURE_NAME}}": name.title().replace("-", " ").replace("_", " "),
            "{{FEATURE_ID}}": name.upper().replace("-", "_"),
            "{{resource_path}}": name.lower().replace("_", "-"),
            "{{DATE}}": today,
        }

        content = template
        for placeholder, value in replacements.items():
            content = content.replace(placeholder, value)

        # Determine output path
        type_dirs = {
            "model": "models",
            "api": "api",
            "feature": "features"
        }
        output_dir = self.specs_dir / type_dirs[spec_type]
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{name.lower()}.md"

        with open(output_path, "w") as f:
            f.write(content)

        return str(output_path)

    # =========================================================================
    # COVERAGE REPORT
    # =========================================================================

    def coverage_report(self) -> Dict:
        """Generate spec-to-code coverage report."""
        report = {
            "specs": {},
            "orphaned_tests": [],
            "orphaned_implementations": [],
            "summary": {
                "specs_with_tests": 0,
                "specs_with_impl": 0,
                "total_specs": 0
            }
        }

        # Find all specs
        for spec_file in self.specs_dir.rglob("*.md"):
            if "_templates" not in str(spec_file):
                spec_name = spec_file.stem
                rel_path = str(spec_file.relative_to(self.project_root))

                # Find related tests
                test_files = list(self.tests_dir.rglob(f"*{spec_name}*"))

                # Find related implementations
                impl_files = list(self.src_dir.rglob(f"*{spec_name}*"))

                report["specs"][rel_path] = {
                    "tests": [str(f.relative_to(self.project_root)) for f in test_files],
                    "implementations": [str(f.relative_to(self.project_root)) for f in impl_files],
                    "has_tests": len(test_files) > 0,
                    "has_impl": len(impl_files) > 0
                }

                report["summary"]["total_specs"] += 1
                if test_files:
                    report["summary"]["specs_with_tests"] += 1
                if impl_files:
                    report["summary"]["specs_with_impl"] += 1

        return report


# =============================================================================
# CLI
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="SDD Framework - Spec-Driven Development Automation"
    )
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # new-spec command
    new_parser = subparsers.add_parser("new-spec", help="Create new spec from template")
    new_parser.add_argument("type", choices=["model", "api", "feature"])
    new_parser.add_argument("name", help="Name of the spec")

    # validate-spec command
    val_parser = subparsers.add_parser("validate-spec", help="Validate a spec file")
    val_parser.add_argument("path", help="Path to spec file")

    # validate-all command
    subparsers.add_parser("validate-all", help="Validate all specs")

    # generate-tests command
    gen_tests = subparsers.add_parser("generate-tests", help="Generate tests from spec")
    gen_tests.add_argument("spec", help="Path to spec file")

    # generate-impl command
    gen_impl = subparsers.add_parser("generate-impl", help="Generate implementation from spec")
    gen_impl.add_argument("spec", help="Path to spec file")

    # validate command
    validate = subparsers.add_parser("validate", help="Validate implementation against spec")
    validate.add_argument("spec", help="Path to spec file")

    # coverage command
    subparsers.add_parser("coverage", help="Show spec coverage report")

    # full-check command
    subparsers.add_parser("full-check", help="Run full project validation")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    sdd = SDDFramework()

    if args.command == "new-spec":
        try:
            path = sdd.new_spec(args.type, args.name)
            print(f"Created spec: {path}")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    elif args.command == "validate-spec":
        result = sdd.validate_spec(args.path)
        print(f"\nSpec: {args.path}")
        print(f"Valid: {result.valid}")
        if result.errors:
            print(f"\nErrors:")
            for e in result.errors:
                print(f"  - {e}")
        if result.warnings:
            print(f"\nWarnings:")
            for w in result.warnings:
                print(f"  - {w}")
        if result.requirements:
            print(f"\nRequirements ({len(result.requirements)}):")
            for r in result.requirements:
                print(f"  - {r.id}: {r.text[:50]}...")

    elif args.command == "validate-all":
        results = sdd.validate_all_specs()
        print("\nSpec Validation Report")
        print("=" * 60)
        for path, result in results.items():
            status = "PASS" if result.valid else "FAIL"
            print(f"[{status}] {path} ({len(result.requirements)} requirements)")
            if result.errors:
                for e in result.errors:
                    print(f"       ERROR: {e}")

    elif args.command == "generate-tests":
        result = sdd.generate_tests(args.spec)
        if not result.success:
            print("Failed to generate tests:")
            for e in result.errors:
                print(f"  - {e}")
            sys.exit(1)

    elif args.command == "generate-impl":
        result = sdd.generate_implementation(args.spec)
        if not result.success:
            print("Failed to generate implementation:")
            for e in result.errors:
                print(f"  - {e}")
            sys.exit(1)

    elif args.command == "validate":
        result = sdd.validate_implementation(args.spec)
        print(json.dumps(result, indent=2))

    elif args.command == "coverage":
        report = sdd.coverage_report()
        print("\nSpec Coverage Report")
        print("=" * 60)
        print(json.dumps(report, indent=2))

    elif args.command == "full-check":
        result = sdd.full_validation()
        print("\nFull Validation Report")
        print("=" * 60)
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
