"""
SDD Framework - Spec-Driven Development

A comprehensive framework for spec-driven development that automates
the workflow from specifications to tested implementations.

Usage:
    from sdd import SDDFramework, SpecLinter, DependencyGraph

    # Initialize framework
    framework = SDDFramework(project_root='/path/to/project')

    # Lint specs
    linter = SpecLinter(framework.specs_dir)
    result = linter.lint_spec('specs/api/users.md')

    # Analyze dependencies
    graph = DependencyGraph(framework.specs_dir)
    waves = graph.calculate_execution_waves()

For more information, see: https://github.com/akercito/sdd-framework
"""

__version__ = "1.7.0"
__author__ = "SDD Framework Contributors"

import sys
from pathlib import Path

# Add the templates/scripts directory to the path for importing the main module
_FRAMEWORK_DIR = Path(__file__).parent.parent.parent
_SCRIPTS_DIR = _FRAMEWORK_DIR / "templates" / "scripts"

if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

# Import core classes from the main sdd module
from sdd import (
    # Enums
    SpecType,
    TaskStatus,
    LogLevel,
    ExitCode,

    # Configuration
    CIConfig,
    CIOutput,
    CICheckResult,

    # Watch Mode
    FileChange,
    WatchConfig,
    WatchResult,
    FileWatcher,
    WatchMode,

    # Execution State
    LogEntry,
    TaskMetrics,
    WaveMetrics,
    ExecutionMetrics,
    ExecutionState,
    ExecutionLogger,

    # Task Management
    Task,
    ExecutionWave,
    ExecutionPlan,
    Requirement,
    SpecValidationResult,
    GenerationResult,

    # Linting
    LintIssue,
    LintResult,
    SpecLinter,

    # Dependency Graph
    SpecNode,
    DependencyEdge,
    DependencyGraph,

    # Requirement Tracing
    SpecRequirement,
    TestReference,
    ImplementationReference,
    TraceabilityEntry,
    TraceabilityMatrix,
    OrphanCode,
    RequirementTracer,

    # Core Framework
    SDDFramework,
)

# Public API
__all__ = [
    # Version
    "__version__",

    # Enums
    "SpecType",
    "TaskStatus",
    "LogLevel",
    "ExitCode",

    # Configuration
    "CIConfig",
    "CIOutput",
    "CICheckResult",

    # Watch Mode
    "FileChange",
    "WatchConfig",
    "WatchResult",
    "FileWatcher",
    "WatchMode",

    # Execution State
    "LogEntry",
    "TaskMetrics",
    "WaveMetrics",
    "ExecutionMetrics",
    "ExecutionState",
    "ExecutionLogger",

    # Task Management
    "Task",
    "ExecutionWave",
    "ExecutionPlan",
    "Requirement",
    "SpecValidationResult",
    "GenerationResult",

    # Linting
    "LintIssue",
    "LintResult",
    "SpecLinter",

    # Dependency Graph
    "SpecNode",
    "DependencyEdge",
    "DependencyGraph",

    # Requirement Tracing
    "SpecRequirement",
    "TestReference",
    "ImplementationReference",
    "TraceabilityEntry",
    "TraceabilityMatrix",
    "OrphanCode",
    "RequirementTracer",

    # Core Framework
    "SDDFramework",
]
