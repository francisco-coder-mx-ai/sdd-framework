#!/usr/bin/env python3
"""
End-to-End MCP Integration Test: URL Shortener Project

This test simulates what Claude would do when building a complete project
using the MCP server. It exercises the full SDD workflow:

1. Initialize project
2. Create specs (model, API, feature)
3. Lint all specs
4. Analyze dependencies
5. Calculate execution waves
6. Check impact analysis
7. Trace requirements
8. Generate test prompts
9. Generate implementation prompts
10. Run CI checks
11. Validate implementations

This is the ultimate integration test for the MCP server.
"""

import os
import sys
import json
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Any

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


class IntegrationTestResult:
    """Tracks integration test results with phases."""

    def __init__(self):
        self.phases: List[Dict[str, Any]] = []
        self.current_phase = None
        self.total_checks = 0
        self.passed_checks = 0
        self.failed_checks = 0
        self.warnings = []

    def start_phase(self, name: str):
        self.current_phase = {
            "name": name,
            "checks": [],
            "passed": 0,
            "failed": 0,
            "start_time": datetime.now().isoformat()
        }
        print(f"\n{'='*70}")
        print(f"  PHASE: {name}")
        print(f"{'='*70}")

    def end_phase(self):
        if self.current_phase:
            self.current_phase["end_time"] = datetime.now().isoformat()
            self.phases.append(self.current_phase)
            status = "PASS" if self.current_phase["failed"] == 0 else "FAIL"
            print(f"\n  Phase Result: {status} ({self.current_phase['passed']}/{self.current_phase['passed'] + self.current_phase['failed']} checks)")
            self.current_phase = None

    def check(self, name: str, condition: bool, details: str = ""):
        self.total_checks += 1
        if condition:
            self.passed_checks += 1
            if self.current_phase:
                self.current_phase["passed"] += 1
                self.current_phase["checks"].append({"name": name, "passed": True})
            print(f"    [PASS] {name}")
        else:
            self.failed_checks += 1
            if self.current_phase:
                self.current_phase["failed"] += 1
                self.current_phase["checks"].append({"name": name, "passed": False, "details": details})
            print(f"    [FAIL] {name}: {details}")

    def warn(self, message: str):
        self.warnings.append(message)
        print(f"    [WARN] {message}")

    def info(self, message: str):
        print(f"    [INFO] {message}")

    def summary(self) -> bool:
        print(f"\n{'='*70}")
        print(f"  INTEGRATION TEST SUMMARY")
        print(f"{'='*70}")
        print(f"\n  Phases: {len(self.phases)}")
        for phase in self.phases:
            status = "PASS" if phase["failed"] == 0 else "FAIL"
            print(f"    - {phase['name']}: {status}")

        print(f"\n  Total Checks: {self.total_checks}")
        print(f"  Passed: {self.passed_checks}")
        print(f"  Failed: {self.failed_checks}")

        if self.warnings:
            print(f"\n  Warnings ({len(self.warnings)}):")
            for w in self.warnings:
                print(f"    - {w}")

        success = self.failed_checks == 0
        print(f"\n  OVERALL: {'SUCCESS' if success else 'FAILURE'}")
        print(f"{'='*70}")
        return success


# =============================================================================
# URL SHORTENER SPECS
# =============================================================================

URL_MODEL_SPEC = """# Short URL Model

> Spec ID: `MODEL-SHORT-URL`
> Version: 1.0.0
> Status: Draft

## Overview

Data model for shortened URLs. Each short URL maps a short code to a long URL
with optional analytics tracking.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Short URL has unique short code (6 chars) | Must |
| REQ-002 | Short URL stores original long URL | Must |
| REQ-003 | Short URL tracks creation timestamp | Must |
| REQ-004 | Short URL tracks click count | Should |
| REQ-005 | Short URL has optional expiration date | Could |

## Schema

```json
{
  "id": "string (UUID)",
  "short_code": "string (6 chars, alphanumeric)",
  "long_url": "string (valid URL)",
  "created_at": "datetime",
  "expires_at": "datetime | null",
  "click_count": "integer (default 0)"
}
```

## Validation Rules

- `short_code`: 6 alphanumeric characters, unique
- `long_url`: Valid URL format (http/https)
- `expires_at`: Must be in future if set

## Examples

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "short_code": "abc123",
  "long_url": "https://example.com/very/long/url/here",
  "created_at": "2026-01-09T12:00:00Z",
  "expires_at": null,
  "click_count": 42
}
```

## Acceptance Criteria

- [ ] REQ-001: Short codes are unique and 6 chars
- [ ] REQ-002: Long URLs are validated and stored
- [ ] REQ-003: Creation timestamp auto-generated
- [ ] REQ-004: Click count increments on access
- [ ] REQ-005: Expiration checked before redirect
"""

URLS_API_SPEC = """# URLs API

> Spec ID: `API-URLS`
> Version: 1.0.0
> Status: Draft

## Overview

REST API for creating and managing shortened URLs.

## Dependencies

- specs/models/short-url.md

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | POST /api/urls creates short URL | Must |
| REQ-002 | GET /api/urls/:code returns URL info | Must |
| REQ-003 | GET /:code redirects to long URL | Must |
| REQ-004 | DELETE /api/urls/:code removes URL | Should |
| REQ-005 | GET /api/urls lists user's URLs | Could |

## Endpoints

### POST /api/urls

Create a new short URL.

**Request:**
```json
{
  "long_url": "https://example.com/page",
  "expires_at": "2026-12-31T23:59:59Z"
}
```

**Response 201:**
```json
{
  "id": "uuid",
  "short_code": "abc123",
  "short_url": "https://short.url/abc123",
  "long_url": "https://example.com/page",
  "created_at": "2026-01-09T12:00:00Z"
}
```

**Response 400:**
```json
{
  "error": "Invalid URL format"
}
```

### GET /api/urls/:code

Get URL information.

**Response 200:**
```json
{
  "short_code": "abc123",
  "long_url": "https://example.com/page",
  "click_count": 42,
  "created_at": "2026-01-09T12:00:00Z"
}
```

**Response 404:**
```json
{
  "error": "URL not found"
}
```

### GET /:code

Redirect to long URL (increments click count).

**Response 302:** Redirect to long URL
**Response 404:** URL not found
**Response 410:** URL expired

## Error Handling

- Invalid URL: 400 Bad Request
- Not found: 404 Not Found
- Expired: 410 Gone
- Rate limited: 429 Too Many Requests

## Examples

```bash
# Create short URL
curl -X POST /api/urls -d '{"long_url": "https://example.com"}'

# Get info
curl /api/urls/abc123

# Redirect
curl -L /abc123
```

## Acceptance Criteria

- [ ] REQ-001: POST creates and returns short URL
- [ ] REQ-002: GET returns URL details with stats
- [ ] REQ-003: Redirect works and increments count
- [ ] REQ-004: DELETE removes URL
- [ ] REQ-005: List returns paginated results
"""

ANALYTICS_FEATURE_SPEC = """# Analytics Feature

> Spec ID: `FEATURE-ANALYTICS`
> Version: 1.0.0
> Status: Draft

## Overview

Analytics tracking for URL clicks including geographic data,
referrer information, and temporal patterns.

## Dependencies

- specs/models/short-url.md
- specs/api/urls.md

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Track click timestamp | Must |
| REQ-002 | Track referrer URL | Should |
| REQ-003 | Track user agent | Should |
| REQ-004 | Aggregate hourly stats | Could |
| REQ-005 | Export analytics data | Could |

## Behavior

### Click Tracking

When a short URL is accessed:
1. Record click event with timestamp
2. Extract referrer from request headers
3. Parse user agent for browser/OS info
4. Increment total click count on URL

### Aggregation

Hourly job aggregates:
- Clicks per hour
- Top referrers
- Browser/OS breakdown

## Edge Cases

- Missing referrer: Record as "direct"
- Bot traffic: Detect and flag via user agent
- High volume: Queue clicks for batch processing

## Examples

```json
{
  "click_id": "uuid",
  "short_code": "abc123",
  "timestamp": "2026-01-09T12:34:56Z",
  "referrer": "https://twitter.com",
  "user_agent": "Mozilla/5.0...",
  "country": "US"
}
```

## Acceptance Criteria

- [ ] REQ-001: Click events recorded with timestamp
- [ ] REQ-002: Referrer captured when available
- [ ] REQ-003: User agent parsed correctly
- [ ] REQ-004: Hourly aggregation runs
- [ ] REQ-005: CSV/JSON export available
"""


# =============================================================================
# TEST PHASES
# =============================================================================

def phase_1_init(project: Path, result: IntegrationTestResult):
    """Phase 1: Initialize Project"""
    result.start_phase("1. Project Initialization")

    # Initialize project
    init_result = sdd_init(str(project))
    result.check("sdd_init returns success message",
                "initialized" in init_result.lower() or "created" in init_result.lower(),
                init_result)

    # Verify structure created
    result.check("specs/ directory exists", (project / "specs").exists())
    result.check("specs/models/ exists", (project / "specs" / "models").exists())
    result.check("specs/api/ exists", (project / "specs" / "api").exists())
    result.check("specs/features/ exists", (project / "specs" / "features").exists())
    result.check(".sdd/ directory exists", (project / ".sdd").exists())
    result.check("OVERVIEW.md created", (project / "specs" / "OVERVIEW.md").exists())

    # Check status
    status = sdd_status(str(project))
    result.check("sdd_status returns SDDStatus", hasattr(status, 'specs_count'))
    result.check("Project root correct", status.project_root == str(project))
    result.info(f"Initial specs count: {status.specs_count}")

    result.end_phase()


def phase_2_create_specs(project: Path, result: IntegrationTestResult):
    """Phase 2: Create All Specs"""
    result.start_phase("2. Create Specs (Model, API, Feature)")

    # Create model spec
    model_result = sdd_new_spec(str(project), "model", "short-url")
    result.check("Model spec created", "created" in model_result.lower() or "short-url" in model_result.lower(),
                model_result)

    # Overwrite with our detailed spec
    model_path = project / "specs" / "models" / "short-url.md"
    model_path.write_text(URL_MODEL_SPEC)
    result.check("Model spec file exists", model_path.exists())

    # Create API spec
    api_result = sdd_new_spec(str(project), "api", "urls")
    result.check("API spec created", "created" in api_result.lower() or "urls" in api_result.lower(),
                api_result)

    # Overwrite with our detailed spec
    api_path = project / "specs" / "api" / "urls.md"
    api_path.write_text(URLS_API_SPEC)
    result.check("API spec file exists", api_path.exists())

    # Create feature spec
    feature_result = sdd_new_spec(str(project), "feature", "analytics")
    result.check("Feature spec created", "created" in feature_result.lower() or "analytics" in feature_result.lower(),
                feature_result)

    # Overwrite with our detailed spec
    feature_path = project / "specs" / "features" / "analytics.md"
    feature_path.write_text(ANALYTICS_FEATURE_SPEC)
    result.check("Feature spec file exists", feature_path.exists())

    # Verify status updated
    status = sdd_status(str(project))
    result.check("Status shows 4 specs (3 + OVERVIEW)",
                status.specs_count >= 4,
                f"Got {status.specs_count}")
    result.info(f"Specs by type: {status.specs_by_type}")

    result.end_phase()


def phase_3_lint_specs(project: Path, result: IntegrationTestResult):
    """Phase 3: Lint All Specs"""
    result.start_phase("3. Lint Specs")

    # Lint model spec
    model_lint = sdd_lint(str(project), "specs/models/short-url.md")
    result.check("Model spec lint returns result", hasattr(model_lint, 'score'))
    result.check("Model spec has score > 0", model_lint.score > 0, f"Score: {model_lint.score}")
    result.info(f"Model spec score: {model_lint.score}, valid: {model_lint.valid}")
    if model_lint.warnings:
        for w in model_lint.warnings[:3]:
            result.info(f"  Warning: {w.code} - {w.message}")

    # Lint API spec
    api_lint = sdd_lint(str(project), "specs/api/urls.md")
    result.check("API spec lint returns result", hasattr(api_lint, 'score'))
    result.check("API spec has score > 0", api_lint.score > 0, f"Score: {api_lint.score}")
    result.info(f"API spec score: {api_lint.score}, valid: {api_lint.valid}")

    # Lint all
    lint_all = sdd_lint_all(str(project))
    result.check("Lint all returns summary", hasattr(lint_all, 'total_specs'))
    result.check("Lint all found 4+ specs", lint_all.total_specs >= 4, f"Found {lint_all.total_specs}")
    result.check("Average score > 50", lint_all.average_score > 50, f"Average: {lint_all.average_score}")
    result.info(f"Lint summary: {lint_all.passed}/{lint_all.total_specs} passed, avg score: {lint_all.average_score}")

    result.end_phase()


def phase_4_dependencies(project: Path, result: IntegrationTestResult):
    """Phase 4: Analyze Dependencies"""
    result.start_phase("4. Dependency Analysis")

    # Get dependency graph
    deps = sdd_deps(str(project))
    result.check("Deps returns nodes", len(deps.nodes) > 0, f"Found {len(deps.nodes)} nodes")
    result.check("No circular dependencies", not deps.has_circular,
                f"Circular deps found: {deps.circular_deps}")

    # Check dependency structure
    # Analytics depends on both short-url and urls
    analytics_node = next((n for n in deps.nodes if "analytics" in n.name.lower()), None)
    if analytics_node:
        result.check("Analytics has dependencies", len(analytics_node.depends_on) >= 1,
                    f"Depends on: {analytics_node.depends_on}")
        result.info(f"Analytics depends on: {analytics_node.depends_on}")
    else:
        result.warn("Analytics node not found in graph")

    # URLs should depend on short-url
    urls_node = next((n for n in deps.nodes if "urls" in n.name.lower()), None)
    if urls_node:
        result.info(f"URLs depends on: {urls_node.depends_on}")

    # Model should have no dependencies
    model_node = next((n for n in deps.nodes if "short-url" in n.name.lower()), None)
    if model_node:
        result.check("Model has no dependencies", len(model_node.depends_on) == 0,
                    f"Model depends on: {model_node.depends_on}")
        result.check("Model is referenced by others", len(model_node.referenced_by) >= 1,
                    f"Referenced by: {model_node.referenced_by}")

    result.end_phase()


def phase_5_waves(project: Path, result: IntegrationTestResult):
    """Phase 5: Calculate Execution Waves"""
    result.start_phase("5. Execution Waves")

    waves = sdd_waves(str(project))
    result.check("Waves returns result", hasattr(waves, 'total_waves'))
    result.check("Has at least 2 waves", waves.total_waves >= 2,
                f"Got {waves.total_waves} waves")
    result.check("Total specs counted", waves.total_specs >= 3,
                f"Total specs: {waves.total_specs}")
    result.check("No circular deps in waves", not waves.has_circular)

    result.info(f"Execution plan: {waves.total_waves} waves, max parallelism: {waves.max_parallelism}")
    for wave in waves.waves:
        result.info(f"  Wave {wave.wave_number}: {wave.specs} (parallelism: {wave.parallelism})")

    # Wave 1 should contain model (no deps)
    if waves.waves:
        wave1_specs = waves.waves[0].specs
        has_model_first = any("short-url" in s.lower() or "url" in s.lower() for s in wave1_specs)
        result.check("Model in first wave (no deps)",
                    has_model_first or "OVERVIEW" in str(wave1_specs),
                    f"Wave 1: {wave1_specs}")

    result.end_phase()


def phase_6_impact(project: Path, result: IntegrationTestResult):
    """Phase 6: Impact Analysis"""
    result.start_phase("6. Impact Analysis")

    # Impact of changing the model (should affect API and analytics)
    model_impact = sdd_impact(str(project), "specs/models/short-url.md")
    result.check("Impact returns result", hasattr(model_impact, 'impact_level'))
    result.info(f"Model impact level: {model_impact.impact_level}")
    result.info(f"Direct dependents: {model_impact.direct_dependents}")
    result.info(f"Transitive dependents: {model_impact.transitive_dependents}")

    # Model should have high impact (multiple dependents)
    total_affected = len(model_impact.transitive_dependents)
    result.check("Model has dependents", total_affected >= 1,
                f"Found {total_affected} transitive dependents")

    # Impact of changing analytics (leaf node, low impact)
    analytics_impact = sdd_impact(str(project), "specs/features/analytics.md")
    result.check("Analytics impact is low/medium",
                analytics_impact.impact_level in ["low", "medium", "unknown"],
                f"Got: {analytics_impact.impact_level}")
    result.info(f"Analytics impact: {analytics_impact.impact_level}")

    result.end_phase()


def phase_7_trace(project: Path, result: IntegrationTestResult):
    """Phase 7: Requirement Traceability"""
    result.start_phase("7. Requirement Traceability")

    # Create test and impl files to trace
    tests_dir = project / "tests"
    src_dir = project / "src"
    tests_dir.mkdir(exist_ok=True)
    src_dir.mkdir(exist_ok=True)

    # Create test file with requirement references
    (tests_dir / "test_short_url.py").write_text('''
# @spec specs/models/short-url.md

def test_create_short_code():
    """Test REQ-001: Short code generation"""
    pass

def test_store_long_url():
    """Test REQ-002: Long URL storage"""
    pass
''')

    # Create impl file with requirement references
    (src_dir / "short_url.py").write_text('''
# @implements specs/models/short-url.md

def create_short_url(long_url: str) -> dict:
    """Implements REQ-001, REQ-002"""
    pass

def get_click_count(short_code: str) -> int:
    """Implements REQ-004"""
    pass
''')

    # Trace model spec
    trace = sdd_trace(str(project), "specs/models/short-url.md")
    result.check("Trace returns requirements", len(trace.requirements) > 0,
                f"Found {len(trace.requirements)} requirements")
    result.info(f"Requirements: {trace.requirements}")
    result.info(f"Coverage: {trace.coverage_percent}%")

    # Check test coverage mapping
    covered_reqs = [r for r, tests in trace.test_coverage.items() if tests]
    result.check("Some requirements have test coverage", len(covered_reqs) > 0,
                f"Covered: {covered_reqs}")
    result.info(f"Test coverage: {trace.test_coverage}")

    # Check impl coverage
    impl_covered = [r for r, impls in trace.impl_coverage.items() if impls]
    result.info(f"Impl coverage: {trace.impl_coverage}")

    result.end_phase()


def phase_8_generate_prompts(project: Path, result: IntegrationTestResult):
    """Phase 8: Generate Test and Implementation Prompts"""
    result.start_phase("8. Generate Prompts")

    # Generate test prompt for API
    test_prompt = sdd_generate_tests(str(project), "specs/api/urls.md")
    result.check("Test prompt generated", len(test_prompt.prompt) > 100,
                f"Prompt length: {len(test_prompt.prompt)}")
    result.check("Test prompt mentions spec", "urls" in test_prompt.prompt.lower() or "api" in test_prompt.prompt.lower(),
                "Spec not mentioned")
    result.check("Prompt type is tests", test_prompt.prompt_type == "tests")
    result.info(f"Test prompt length: {len(test_prompt.prompt)} chars")

    # Generate impl prompt for model
    impl_prompt = sdd_generate_impl(str(project), "specs/models/short-url.md")
    result.check("Impl prompt generated", len(impl_prompt.prompt) > 100,
                f"Prompt length: {len(impl_prompt.prompt)}")
    result.check("Impl prompt type is implementation", impl_prompt.prompt_type == "implementation")
    result.info(f"Impl prompt length: {len(impl_prompt.prompt)} chars")

    # Decompose feature spec into tasks
    decompose = sdd_decompose(str(project), "specs/features/analytics.md")
    result.check("Decompose extracts feature name", len(decompose.feature_name) > 0,
                f"Feature name: {decompose.feature_name}")
    result.check("Decompose creates prompt file",
                decompose.prompt_file and Path(decompose.prompt_file).exists(),
                f"Prompt file: {decompose.prompt_file}")
    result.info(f"Feature: {decompose.feature_name}")
    result.info(f"Prompt file: {decompose.prompt_file}")

    result.end_phase()


def phase_9_ci_check(project: Path, result: IntegrationTestResult):
    """Phase 9: CI/CD Checks"""
    result.start_phase("9. CI/CD Checks")

    # Run standard CI check
    ci = sdd_ci_check(str(project), strict=False)
    result.check("CI check returns result", hasattr(ci, 'passed'))
    result.check("CI has checks list", len(ci.checks) > 0, f"Checks: {ci.checks}")
    result.info(f"CI passed: {ci.passed}, exit_code: {ci.exit_code}")

    for check in ci.checks:
        status = "PASS" if check.get("passed") else "FAIL"
        result.info(f"  {check.get('name')}: {status} - {check.get('message')}")

    # Run strict CI check
    ci_strict = sdd_ci_check(str(project), strict=True)
    result.info(f"Strict CI passed: {ci_strict.passed}")

    # Check that lint check exists
    lint_check = next((c for c in ci.checks if c.get("name") == "lint"), None)
    result.check("Lint check included", lint_check is not None)

    # Check that deps check exists
    deps_check = next((c for c in ci.checks if c.get("name") == "dependencies"), None)
    result.check("Deps check included", deps_check is not None)

    result.end_phase()


def phase_10_validate(project: Path, result: IntegrationTestResult):
    """Phase 10: Validate Implementation"""
    result.start_phase("10. Validation")

    # Validate model implementation
    validation = sdd_validate(str(project), "specs/models/short-url.md")
    result.check("Validation returns dict", isinstance(validation, dict))

    if "spec_valid" in validation:
        result.info(f"Spec valid: {validation['spec_valid']}")
    if "requirements_total" in validation:
        result.info(f"Total requirements: {validation['requirements_total']}")
    if "errors" in validation:
        for err in validation.get("errors", [])[:3]:
            result.info(f"  Error: {err}")

    # The validation might fail (no real implementation) but should return structure
    result.check("Validation has expected structure",
                "spec_valid" in validation or "error" in validation,
                f"Keys: {list(validation.keys())}")

    result.end_phase()


def phase_11_final_status(project: Path, result: IntegrationTestResult):
    """Phase 11: Final Project Status"""
    result.start_phase("11. Final Status")

    status = sdd_status(str(project))

    result.check("Final specs count >= 4", status.specs_count >= 4,
                f"Found {status.specs_count}")
    result.check("Has model specs", status.specs_by_type.get("models", 0) >= 1)
    result.check("Has api specs", status.specs_by_type.get("api", 0) >= 1)
    result.check("Has feature specs", status.specs_by_type.get("features", 0) >= 1)
    result.check("Has config check", hasattr(status, 'has_config'))

    result.info(f"Final status:")
    result.info(f"  Specs: {status.specs_count}")
    result.info(f"  By type: {status.specs_by_type}")
    result.info(f"  Tests: {status.tests_count}")
    result.info(f"  Has config: {status.has_config}")

    result.end_phase()


# =============================================================================
# MAIN
# =============================================================================

def main():
    print("="*70)
    print("  SDD MCP SERVER - END-TO-END INTEGRATION TEST")
    print("  Project: URL Shortener")
    print("="*70)
    print(f"\nStarted: {datetime.now().isoformat()}")

    result = IntegrationTestResult()
    original_cwd = os.getcwd()

    with tempfile.TemporaryDirectory() as tmpdir:
        project = Path(tmpdir) / "url-shortener"
        project.mkdir()

        print(f"\nTest project: {project}")

        try:
            # Run all phases
            phase_1_init(project, result)
            phase_2_create_specs(project, result)
            phase_3_lint_specs(project, result)
            phase_4_dependencies(project, result)
            phase_5_waves(project, result)
            phase_6_impact(project, result)
            phase_7_trace(project, result)
            phase_8_generate_prompts(project, result)
            phase_9_ci_check(project, result)
            phase_10_validate(project, result)
            phase_11_final_status(project, result)

        finally:
            os.chdir(original_cwd)

    success = result.summary()
    print(f"\nFinished: {datetime.now().isoformat()}")

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
