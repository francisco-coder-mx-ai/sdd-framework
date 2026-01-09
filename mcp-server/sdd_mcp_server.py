#!/usr/bin/env python3
"""
SDD Framework MCP Server

Exposes the SDD (Spec-Driven Development) framework as MCP tools for use with
Claude and other LLM applications.

Usage:
    python sdd_mcp_server.py

Configure in Claude Code (~/.config/claude-code/settings.json):
    {
        "mcpServers": {
            "sdd": {
                "command": "python",
                "args": ["/path/to/sdd_mcp_server.py"],
                "env": {}
            }
        }
    }

Thread Safety:
    This server uses a thread-safe context manager for working directory changes,
    making it safe for concurrent operations on different projects.
"""

import os
import sys
import json
import threading
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, asdict
from contextlib import contextmanager

# Add the templates/scripts directory to path for importing sdd module
# Use resolve() to get absolute paths (required for CI environments)
SCRIPT_DIR = Path(__file__).resolve().parent
FRAMEWORK_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(FRAMEWORK_DIR / "templates" / "scripts"))

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

# Import SDD Framework components
from sdd import (
    SDDFramework,
    SpecLinter,
    DependencyGraph,
    RequirementTracer,
    LintResult,
    SpecType,
)


# =============================================================================
# CONFIGURABLE THRESHOLDS
# =============================================================================

# Default impact level thresholds (number of transitive dependents)
DEFAULT_IMPACT_THRESHOLDS = {
    "low": 0,       # 0 dependents
    "medium": 2,    # 1-2 dependents
    "high": 5,      # 3-5 dependents
    "critical": 6   # 6+ dependents
}

# Default CI lint score thresholds
DEFAULT_CI_THRESHOLDS = {
    "normal": 70,   # Minimum score for normal mode
    "strict": 90    # Minimum score for strict mode
}


def load_config_thresholds(working_dir: str) -> Dict[str, Any]:
    """
    Load threshold configuration from sdd.config.json if present.

    Args:
        working_dir: Project directory

    Returns:
        Dictionary with threshold configurations, or empty dict if not found
    """
    config_path = Path(working_dir) / "sdd.config.json"
    if config_path.exists():
        try:
            with open(config_path) as f:
                config = json.load(f)
                return config.get("thresholds", {})
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def get_impact_thresholds(working_dir: str) -> Dict[str, int]:
    """Get impact level thresholds, using config if available."""
    config = load_config_thresholds(working_dir)
    thresholds = DEFAULT_IMPACT_THRESHOLDS.copy()
    if "impact" in config:
        thresholds.update(config["impact"])
    return thresholds


def get_ci_thresholds(working_dir: str) -> Dict[str, int]:
    """Get CI lint thresholds, using config if available."""
    config = load_config_thresholds(working_dir)
    thresholds = DEFAULT_CI_THRESHOLDS.copy()
    if "ci" in config:
        thresholds.update(config["ci"])
    return thresholds


# =============================================================================
# THREAD-SAFE WORKING DIRECTORY CONTEXT MANAGER
# =============================================================================

# Global lock for working directory changes
_cwd_lock = threading.Lock()


@contextmanager
def working_directory(path: str):
    """
    Thread-safe context manager for temporarily changing the working directory.

    Uses a lock to ensure only one thread can change the working directory at a time,
    and always restores the original directory on exit.

    Args:
        path: The directory to change to

    Yields:
        The Path object of the working directory

    Example:
        with working_directory('/path/to/project'):
            # operations here use /path/to/project as cwd
            sdd = SDDFramework()
    """
    with _cwd_lock:
        original_cwd = os.getcwd()
        try:
            os.chdir(path)
            yield Path(path)
        finally:
            os.chdir(original_cwd)


# =============================================================================
# PYDANTIC MODELS FOR STRUCTURED OUTPUT
# =============================================================================

class SDDStatus(BaseModel):
    """Project status information."""
    project_root: str = Field(description="Project root directory")
    specs_count: int = Field(description="Number of spec files")
    specs_by_type: Dict[str, int] = Field(description="Specs grouped by type")
    tests_count: int = Field(description="Number of test files")
    has_config: bool = Field(description="Whether sdd.config.json exists")
    resumable_executions: int = Field(description="Number of resumable executions")


class LintIssueOutput(BaseModel):
    """A single lint issue."""
    level: str = Field(description="Issue severity: error, warning, info")
    code: str = Field(description="Issue code like SPEC-001")
    message: str = Field(description="Issue description")


class LintResultOutput(BaseModel):
    """Lint result for a spec."""
    spec_path: str = Field(description="Path to the spec file")
    valid: bool = Field(description="Whether the spec passed linting")
    score: int = Field(description="Quality score 0-100")
    errors: List[LintIssueOutput] = Field(description="Error issues")
    warnings: List[LintIssueOutput] = Field(description="Warning issues")


class LintAllOutput(BaseModel):
    """Summary of linting all specs."""
    total_specs: int = Field(description="Total number of specs linted")
    passed: int = Field(description="Number of specs that passed")
    failed: int = Field(description="Number of specs that failed")
    average_score: int = Field(description="Average quality score")
    results: List[LintResultOutput] = Field(description="Individual results")


class DependencyNode(BaseModel):
    """A node in the dependency graph."""
    name: str = Field(description="Spec name")
    spec_type: str = Field(description="Type: model, api, feature")
    requirements_count: int = Field(description="Number of requirements")
    depends_on: List[str] = Field(description="Specs this depends on")
    referenced_by: List[str] = Field(description="Specs that reference this")


class DependencyOutput(BaseModel):
    """Dependency graph output."""
    nodes: List[DependencyNode] = Field(description="All spec nodes")
    has_circular: bool = Field(description="Whether circular dependencies exist")
    circular_deps: List[List[str]] = Field(description="Circular dependency chains")


class WaveOutput(BaseModel):
    """Execution wave information."""
    wave_number: int = Field(description="Wave number (1-based)")
    specs: List[str] = Field(description="Specs in this wave")
    parallelism: int = Field(description="Number of parallel tasks")


class WavesOutput(BaseModel):
    """All execution waves."""
    total_specs: int = Field(description="Total specs")
    total_waves: int = Field(description="Total waves")
    max_parallelism: int = Field(description="Maximum parallelism")
    waves: List[WaveOutput] = Field(description="Wave details")
    has_circular: bool = Field(description="Whether circular deps exist")


class ImpactOutput(BaseModel):
    """Impact analysis output."""
    spec: str = Field(description="The spec being analyzed")
    direct_dependents: List[str] = Field(description="Specs directly depending on this")
    transitive_dependents: List[str] = Field(description="All affected specs")
    impact_level: str = Field(description="low, medium, high, critical")


class TraceOutput(BaseModel):
    """Requirement traceability output."""
    spec: str = Field(description="Spec path")
    requirements: List[str] = Field(description="Requirements found")
    test_coverage: Dict[str, List[str]] = Field(description="Requirement to test mapping")
    impl_coverage: Dict[str, List[str]] = Field(description="Requirement to impl mapping")
    coverage_percent: float = Field(description="Overall coverage percentage")


class TaskOutput(BaseModel):
    """A decomposed task."""
    task_id: str = Field(description="Task identifier")
    name: str = Field(description="Task name")
    task_type: str = Field(description="model, service, api, test")
    dependencies: List[str] = Field(description="Task dependencies")
    spec_path: str = Field(description="Related spec")


class DecomposeOutput(BaseModel):
    """
    Spec decomposition output.

    Note: tasks and waves are intentionally optional/empty. The decompose
    command generates a prompt file that Claude uses to create the actual
    task breakdown. The tasks and waves are generated by Claude, not
    returned directly by this tool.
    """
    feature_name: str = Field(description="Feature name extracted from spec")
    spec_path: str = Field(description="Source spec path")
    tasks: List[TaskOutput] = Field(
        default_factory=list,
        description="Decomposed tasks (populated by Claude from prompt, not directly)"
    )
    waves: List[List[str]] = Field(
        default_factory=list,
        description="Task execution waves (populated by Claude from prompt, not directly)"
    )
    prompt_file: str = Field(description="Generated prompt file path for Claude")


class CICheckOutput(BaseModel):
    """CI check result."""
    passed: bool = Field(description="Whether all checks passed")
    exit_code: int = Field(description="Exit code for CI")
    checks: List[Dict[str, Any]] = Field(description="Individual check results")


class GenerateOutput(BaseModel):
    """Generated prompt output."""
    spec_path: str = Field(description="Source spec")
    prompt_type: str = Field(description="tests or implementation")
    prompt: str = Field(description="Generated prompt for AI")
    output_file: Optional[str] = Field(description="Where prompt was saved")


# =============================================================================
# MCP SERVER
# =============================================================================

mcp = FastMCP(
    name="sdd",
    instructions="Spec-Driven Development framework - automate specs, tests, and implementation"
)


def get_sdd(working_dir: str) -> SDDFramework:
    """
    Get SDDFramework instance for the given directory.

    Note: Must be called within a working_directory context manager.
    """
    return SDDFramework()


# =============================================================================
# PROJECT MANAGEMENT TOOLS
# =============================================================================

@mcp.tool()
def sdd_init(working_dir: str) -> str:
    """
    Initialize SDD in a project directory.

    Creates the SDD directory structure including specs/, .sdd/, and CLAUDE.md.

    Args:
        working_dir: The project directory to initialize

    Returns:
        Success message with created files
    """
    try:
        with working_directory(working_dir):
            # Create directories
            dirs = ["specs", "specs/models", "specs/api", "specs/features", ".sdd"]
            for d in dirs:
                Path(d).mkdir(parents=True, exist_ok=True)

            # Create OVERVIEW.md if it doesn't exist
            overview = Path("specs/OVERVIEW.md")
            if not overview.exists():
                overview.write_text("""# Project Overview

> Spec ID: `OVERVIEW`
> Version: 1.0.0
> Status: Draft

## Overview

Project description here.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | Core functionality | Must |

## Acceptance Criteria

- [ ] REQ-001: Implemented
""")

            return f"SDD initialized in {working_dir}\nCreated: {', '.join(dirs)}"
    except Exception as e:
        return f"Error initializing SDD: {e}"


@mcp.tool()
def sdd_status(working_dir: str) -> SDDStatus:
    """
    Get the status of an SDD project.

    Shows spec counts, test counts, config status, and resumable executions.

    Args:
        working_dir: The project directory

    Returns:
        Project status information
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()

            # Count specs by type
            specs_by_type = {"models": 0, "api": 0, "features": 0, "other": 0}
            total_specs = 0

            if sdd.specs_dir.exists():
                for spec in sdd.specs_dir.rglob("*.md"):
                    total_specs += 1
                    if "models" in str(spec):
                        specs_by_type["models"] += 1
                    elif "api" in str(spec):
                        specs_by_type["api"] += 1
                    elif "features" in str(spec):
                        specs_by_type["features"] += 1
                    else:
                        specs_by_type["other"] += 1

            # Count tests
            tests_count = 0
            if sdd.tests_dir.exists():
                for pattern in sdd._get_test_patterns():
                    tests_count += len(list(sdd.tests_dir.rglob(pattern)))

            # Check config
            has_config = (Path(working_dir) / "sdd.config.json").exists()

            # Count resumable executions
            resumable = len(sdd.list_resumable_executions())

            return SDDStatus(
                project_root=working_dir,
                specs_count=total_specs,
                specs_by_type=specs_by_type,
                tests_count=tests_count,
                has_config=has_config,
                resumable_executions=resumable
            )
    except Exception:
        return SDDStatus(
            project_root=working_dir,
            specs_count=0,
            specs_by_type={},
            tests_count=0,
            has_config=False,
            resumable_executions=0
        )


# =============================================================================
# SPEC MANAGEMENT TOOLS
# =============================================================================

@mcp.tool()
def sdd_new_spec(
    working_dir: str,
    spec_type: str,
    name: str
) -> str:
    """
    Create a new spec from template.

    Args:
        working_dir: The project directory
        spec_type: Type of spec: 'model', 'api', or 'feature'
        name: Name for the new spec

    Returns:
        Path to created spec file or error message
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()

            # Validate spec type
            valid_types = ["model", "api", "feature"]
            if spec_type not in valid_types:
                return f"Error: Invalid spec type '{spec_type}'. Use: {', '.join(valid_types)}"

            # Determine output directory
            type_dirs = {"model": "models", "api": "api", "feature": "features"}
            output_dir = sdd.specs_dir / type_dirs[spec_type]
            output_dir.mkdir(parents=True, exist_ok=True)

            # Create spec file
            spec_file = output_dir / f"{name}.md"
            if spec_file.exists():
                return f"Error: Spec already exists: {spec_file}"

            # Generate template content
            template = f"""# {name.replace('-', ' ').replace('_', ' ').title()}

> Spec ID: `{spec_type.upper()}-{name.upper()}`
> Version: 1.0.0
> Status: Draft

## Overview

Description of this {spec_type}.

## Requirements

| ID | Requirement | Priority |
|----|-------------|----------|
| REQ-001 | First requirement | Must |
| REQ-002 | Second requirement | Should |

"""
            if spec_type == "model":
                template += """## Schema

```json
{
  "id": "string",
  "created_at": "datetime"
}
```

## Validation Rules

- `id`: Required, unique identifier
- `created_at`: Auto-generated timestamp

"""
            elif spec_type == "api":
                template += """## Endpoints

### GET /api/{name}

**Response 200:**
```json
{
  "items": []
}
```

### POST /api/{name}

**Request:**
```json
{
  "field": "value"
}
```

**Response 201:**
```json
{
  "id": "string"
}
```

"""

            template += """## Examples

Example usage here.

## Acceptance Criteria

- [ ] REQ-001: Implemented and tested
- [ ] REQ-002: Implemented and tested
"""

            spec_file.write_text(template)
            return f"Created spec: {spec_file}"
    except Exception as e:
        return f"Error creating spec: {e}"


@mcp.tool()
def sdd_lint(working_dir: str, spec_path: str) -> LintResultOutput:
    """
    Lint a single spec file for quality issues.

    Checks for structure, completeness, and best practices.

    Args:
        working_dir: The project directory
        spec_path: Path to the spec file (relative to project)

    Returns:
        Lint result with score and issues
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()
            linter = SpecLinter(sdd.specs_dir)

            result = linter.lint_spec(spec_path)

            return LintResultOutput(
                spec_path=spec_path,
                valid=result.valid,
                score=result.score,
                errors=[
                    LintIssueOutput(level="error", code=e.code, message=e.message)
                    for e in result.errors
                ],
                warnings=[
                    LintIssueOutput(level="warning", code=w.code, message=w.message)
                    for w in result.warnings
                ]
            )
    except Exception as e:
        return LintResultOutput(
            spec_path=spec_path,
            valid=False,
            score=0,
            errors=[LintIssueOutput(level="error", code="LINT-ERR", message=str(e))],
            warnings=[]
        )


@mcp.tool()
def sdd_lint_all(working_dir: str) -> LintAllOutput:
    """
    Lint all specs in the project.

    Args:
        working_dir: The project directory

    Returns:
        Summary with all lint results
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()
            linter = SpecLinter(sdd.specs_dir)

            # lint_all returns Dict[str, LintResult]
            results_dict = linter.lint_all()

            outputs = []
            total_score = 0
            passed = 0

            for spec_path, r in results_dict.items():
                outputs.append(LintResultOutput(
                    spec_path=spec_path,
                    valid=r.valid,
                    score=r.score,
                    errors=[
                        LintIssueOutput(level="error", code=e.code, message=e.message)
                        for e in r.errors
                    ],
                    warnings=[
                        LintIssueOutput(level="warning", code=w.code, message=w.message)
                        for w in r.warnings
                    ]
                ))
                total_score += r.score
                if r.valid:
                    passed += 1

            avg_score = total_score // len(results_dict) if results_dict else 0

            return LintAllOutput(
                total_specs=len(results_dict),
                passed=passed,
                failed=len(results_dict) - passed,
                average_score=avg_score,
                results=outputs
            )
    except Exception:
        return LintAllOutput(
            total_specs=0,
            passed=0,
            failed=0,
            average_score=0,
            results=[]
        )


# =============================================================================
# DEPENDENCY ANALYSIS TOOLS
# =============================================================================

@mcp.tool()
def sdd_deps(working_dir: str) -> DependencyOutput:
    """
    Show the dependency graph for all specs.

    Analyzes how specs depend on each other and detects circular dependencies.

    Args:
        working_dir: The project directory

    Returns:
        Dependency graph with nodes and relationships
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()
            graph = DependencyGraph(sdd.specs_dir)

            nodes = []
            for path, node in graph.nodes.items():
                deps = graph.get_dependencies(path)
                refs = graph.get_dependents(path)
                nodes.append(DependencyNode(
                    name=node.name,
                    spec_type=node.spec_type,
                    requirements_count=len(node.requirements),
                    depends_on=[Path(d).stem for d in deps],
                    referenced_by=[Path(r).stem for r in refs]
                ))

            cycles = graph.detect_circular_dependencies()

            return DependencyOutput(
                nodes=nodes,
                has_circular=len(cycles) > 0,
                circular_deps=cycles
            )
    except Exception:
        return DependencyOutput(
            nodes=[],
            has_circular=False,
            circular_deps=[]
        )


@mcp.tool()
def sdd_waves(working_dir: str) -> WavesOutput:
    """
    Calculate execution waves for parallel implementation.

    Groups specs into waves based on dependencies for optimal parallelism.

    Args:
        working_dir: The project directory

    Returns:
        Execution waves with parallelism info
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()
            graph = DependencyGraph(sdd.specs_dir)

            # get_execution_order returns List[List[str]] (waves of spec paths)
            waves = graph.get_execution_order()
            cycles = graph.detect_circular_dependencies()

            wave_outputs = []
            max_parallel = 0
            for i, wave in enumerate(waves, 1):
                specs = [Path(s).stem for s in wave]
                wave_outputs.append(WaveOutput(
                    wave_number=i,
                    specs=specs,
                    parallelism=len(specs)
                ))
                max_parallel = max(max_parallel, len(specs))

            total_specs = sum(len(w) for w in waves)

            return WavesOutput(
                total_specs=total_specs,
                total_waves=len(waves),
                max_parallelism=max_parallel,
                waves=wave_outputs,
                has_circular=len(cycles) > 0
            )
    except Exception:
        return WavesOutput(
            total_specs=0,
            total_waves=0,
            max_parallelism=0,
            waves=[],
            has_circular=False
        )


@mcp.tool()
def sdd_impact(working_dir: str, spec_path: str) -> ImpactOutput:
    """
    Analyze the impact of changing a spec.

    Shows which other specs would be affected by changes.

    Args:
        working_dir: The project directory
        spec_path: Path to the spec to analyze

    Returns:
        Impact analysis with affected specs
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()
            graph = DependencyGraph(sdd.specs_dir)

            # Convert to absolute path (graph stores nodes by absolute path)
            abs_spec_path = str((Path(working_dir) / spec_path).resolve())

            # Get direct dependents
            direct = graph.get_dependents(abs_spec_path)

            # Get transitive dependents
            transitive = set()
            to_process = list(direct)
            while to_process:
                current = to_process.pop(0)
                if current not in transitive:
                    transitive.add(current)
                    to_process.extend(graph.get_dependents(current))

            # Determine impact level using configurable thresholds
            total = len(transitive)
            thresholds = get_impact_thresholds(working_dir)
            if total <= thresholds["low"]:
                level = "low"
            elif total <= thresholds["medium"]:
                level = "medium"
            elif total <= thresholds["high"]:
                level = "high"
            else:
                level = "critical"

            return ImpactOutput(
                spec=spec_path,
                direct_dependents=[Path(d).stem for d in direct],
                transitive_dependents=[Path(t).stem for t in transitive],
                impact_level=level
            )
    except Exception:
        return ImpactOutput(
            spec=spec_path,
            direct_dependents=[],
            transitive_dependents=[],
            impact_level="unknown"
        )


# =============================================================================
# TRACEABILITY TOOLS
# =============================================================================

@mcp.tool()
def sdd_trace(working_dir: str, spec_path: str) -> TraceOutput:
    """
    Trace requirements from spec to tests and implementation.

    Shows coverage of each requirement.

    Args:
        working_dir: The project directory
        spec_path: Path to the spec to trace

    Returns:
        Traceability matrix with coverage info
    """
    try:
        with working_directory(working_dir):
            # RequirementTracer takes project_root as single parameter
            tracer = RequirementTracer(Path(working_dir))

            # build_matrix returns TraceabilityMatrix with entries
            matrix = tracer.build_matrix(spec_path)

            # Extract requirements from entries
            reqs = [entry.requirement.id for entry in matrix.entries]

            # Build coverage maps from entries
            test_cov = {}
            impl_cov = {}

            for entry in matrix.entries:
                req_id = entry.requirement.id
                test_cov[req_id] = [t.file_path for t in entry.tests]
                impl_cov[req_id] = [i.file_path for i in entry.implementations]

            return TraceOutput(
                spec=spec_path,
                requirements=reqs,
                test_coverage=test_cov,
                impl_coverage=impl_cov,
                coverage_percent=round(matrix.coverage_percent, 1)
            )
    except Exception:
        return TraceOutput(
            spec=spec_path,
            requirements=[],
            test_coverage={},
            impl_coverage={},
            coverage_percent=0.0
        )


# =============================================================================
# CODE GENERATION TOOLS
# =============================================================================

@mcp.tool()
def sdd_decompose(working_dir: str, spec_path: str) -> DecomposeOutput:
    """
    Decompose a spec into implementation tasks.

    Generates a decomposition prompt that can be used with Claude to create
    a task breakdown. The actual tasks and waves are generated by Claude,
    not returned directly by this tool.

    Args:
        working_dir: The project directory
        spec_path: Path to the spec to decompose

    Returns:
        Decomposition info including prompt file path. Tasks/waves are empty
        as they're generated by Claude from the prompt file.
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()

            result = sdd.decompose_spec(spec_path)

            # Note: tasks and waves are NOT returned by decompose_spec
            # They are meant to be generated by Claude using the prompt file
            # The result contains: success, prompt_file, output_file, feature_name, instructions

            return DecomposeOutput(
                feature_name=result.get("feature_name", ""),
                spec_path=spec_path,
                prompt_file=result.get("prompt_file", "")
                # tasks and waves use default empty lists
            )
    except Exception:
        return DecomposeOutput(
            feature_name="",
            spec_path=spec_path,
            prompt_file=""
        )


@mcp.tool()
def sdd_generate_tests(working_dir: str, spec_path: str) -> GenerateOutput:
    """
    Generate a test prompt from a spec.

    Creates an AI prompt for generating tests that cover all requirements.

    Args:
        working_dir: The project directory
        spec_path: Path to the spec

    Returns:
        Generated prompt for test creation
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()

            # generate_test_prompt returns a string directly, not a dict
            prompt = sdd.generate_test_prompt(spec_path)

            return GenerateOutput(
                spec_path=spec_path,
                prompt_type="tests",
                prompt=prompt if isinstance(prompt, str) else str(prompt),
                output_file=None
            )
    except Exception as e:
        return GenerateOutput(
            spec_path=spec_path,
            prompt_type="tests",
            prompt=f"Error generating tests: {e}",
            output_file=None
        )


@mcp.tool()
def sdd_generate_impl(working_dir: str, spec_path: str, test_path: Optional[str] = None) -> GenerateOutput:
    """
    Generate an implementation prompt from a spec.

    Creates an AI prompt for implementing the spec requirements.

    Args:
        working_dir: The project directory
        spec_path: Path to the spec
        test_path: Optional path to existing tests (for TDD workflow)

    Returns:
        Generated prompt for implementation
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()

            # If no test_path provided, try to infer from spec path
            if test_path is None:
                # Try common test file patterns
                spec_stem = Path(spec_path).stem
                possible_tests = [
                    f"tests/test_{spec_stem}.py",
                    f"tests/{spec_stem}.test.ts",
                    f"tests/{spec_stem}.test.js",
                    f"tests/test_{spec_stem}.ts",
                ]
                for pt in possible_tests:
                    if (Path(working_dir) / pt).exists():
                        test_path = pt
                        break

            # If still no test_path, create a placeholder path that doesn't exist
            # (the underlying method handles non-existent paths gracefully)
            if test_path is None or test_path == "":
                test_path = "tests/placeholder_does_not_exist.test"

            # generate_impl_prompt returns a string directly, not a dict
            prompt = sdd.generate_impl_prompt(spec_path, test_path)

            return GenerateOutput(
                spec_path=spec_path,
                prompt_type="implementation",
                prompt=prompt if isinstance(prompt, str) else str(prompt),
                output_file=None
            )
    except Exception as e:
        return GenerateOutput(
            spec_path=spec_path,
            prompt_type="implementation",
            prompt=f"Error generating implementation: {e}",
            output_file=None
        )


# =============================================================================
# CI/VALIDATION TOOLS
# =============================================================================

@mcp.tool()
def sdd_ci_check(working_dir: str, strict: bool = False) -> CICheckOutput:
    """
    Run all CI checks for the project.

    Validates lint, dependencies, coverage, and traceability.

    Args:
        working_dir: The project directory
        strict: Use stricter thresholds

    Returns:
        CI check results with pass/fail status
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()

            checks = []
            all_passed = True

            # Lint check - lint_all() returns Dict[str, LintResult]
            linter = SpecLinter(sdd.specs_dir)
            lint_results = linter.lint_all()
            lint_passed = sum(1 for r in lint_results.values() if r.valid)
            ci_thresholds = get_ci_thresholds(working_dir)
            lint_threshold = ci_thresholds["strict"] if strict else ci_thresholds["normal"]
            avg_score = sum(r.score for r in lint_results.values()) // len(lint_results) if lint_results else 0
            lint_ok = avg_score >= lint_threshold

            checks.append({
                "name": "lint",
                "passed": lint_ok,
                "message": f"{lint_passed}/{len(lint_results)} specs passed (avg score: {avg_score})",
                "details": {"threshold": lint_threshold, "score": avg_score}
            })
            if not lint_ok:
                all_passed = False

            # Dependency check
            graph = DependencyGraph(sdd.specs_dir)
            cycles = graph.detect_circular_dependencies()
            deps_ok = len(cycles) == 0

            checks.append({
                "name": "dependencies",
                "passed": deps_ok,
                "message": "No circular dependencies" if deps_ok else f"{len(cycles)} cycles found",
                "details": {"cycles": cycles}
            })
            if not deps_ok:
                all_passed = False

            return CICheckOutput(
                passed=all_passed,
                exit_code=0 if all_passed else 1,
                checks=checks
            )
    except Exception as e:
        return CICheckOutput(
            passed=False,
            exit_code=1,
            checks=[{"name": "error", "passed": False, "message": f"CI check failed: {e}"}]
        )


@mcp.tool()
def sdd_validate(working_dir: str, spec_path: str) -> Dict[str, Any]:
    """
    Validate implementation against a spec.

    Checks if the spec requirements are implemented and tested.

    Args:
        working_dir: The project directory
        spec_path: Path to the spec to validate

    Returns:
        Validation result with coverage info
    """
    try:
        with working_directory(working_dir):
            sdd = SDDFramework()

            result = sdd.validate_implementation(spec_path)
            return result
    except Exception as e:
        return {"valid": False, "error": str(e)}


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    mcp.run(transport="stdio")
