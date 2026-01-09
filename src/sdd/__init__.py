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

import importlib.util
import sys
from pathlib import Path

# Determine where the sdd.py module is located
# When installed via pip, templates are at sdd/templates/scripts/sdd.py
# When running from source, they're at templates/scripts/sdd.py
_PACKAGE_DIR = Path(__file__).parent
_INSTALLED_SDD_PATH = _PACKAGE_DIR / "templates" / "scripts" / "sdd.py"
_SOURCE_SDD_PATH = _PACKAGE_DIR.parent.parent / "templates" / "scripts" / "sdd.py"

# Find the actual sdd.py location
if _INSTALLED_SDD_PATH.exists():
    _SDD_MODULE_PATH = _INSTALLED_SDD_PATH
elif _SOURCE_SDD_PATH.exists():
    _SDD_MODULE_PATH = _SOURCE_SDD_PATH
else:
    raise ImportError(
        "Cannot find sdd.py module. Checked:\n"
        f"  - {_INSTALLED_SDD_PATH}\n"
        f"  - {_SOURCE_SDD_PATH}"
    )

# Load the sdd.py module using importlib to avoid circular import
# We use a unique module name to avoid conflicts
_spec = importlib.util.spec_from_file_location("_sdd_core", _SDD_MODULE_PATH)
_sdd_module = importlib.util.module_from_spec(_spec)
sys.modules["_sdd_core"] = _sdd_module
_spec.loader.exec_module(_sdd_module)

# Import core classes from the loaded module
# Enums
SpecType = _sdd_module.SpecType
TaskStatus = _sdd_module.TaskStatus
LogLevel = _sdd_module.LogLevel
ExitCode = _sdd_module.ExitCode

# Configuration
CIConfig = _sdd_module.CIConfig
CIOutput = _sdd_module.CIOutput
CICheckResult = _sdd_module.CICheckResult

# Watch Mode
FileChange = _sdd_module.FileChange
WatchConfig = _sdd_module.WatchConfig
WatchResult = _sdd_module.WatchResult
FileWatcher = _sdd_module.FileWatcher
WatchMode = _sdd_module.WatchMode

# Execution State
LogEntry = _sdd_module.LogEntry
TaskMetrics = _sdd_module.TaskMetrics
WaveMetrics = _sdd_module.WaveMetrics
ExecutionMetrics = _sdd_module.ExecutionMetrics
ExecutionState = _sdd_module.ExecutionState
ExecutionLogger = _sdd_module.ExecutionLogger

# Task Management
Task = _sdd_module.Task
ExecutionWave = _sdd_module.ExecutionWave
ExecutionPlan = _sdd_module.ExecutionPlan
Requirement = _sdd_module.Requirement
SpecValidationResult = _sdd_module.SpecValidationResult
GenerationResult = _sdd_module.GenerationResult

# Linting
LintIssue = _sdd_module.LintIssue
LintResult = _sdd_module.LintResult
SpecLinter = _sdd_module.SpecLinter

# Dependency Graph
SpecNode = _sdd_module.SpecNode
DependencyEdge = _sdd_module.DependencyEdge
DependencyGraph = _sdd_module.DependencyGraph

# Requirement Tracing
SpecRequirement = _sdd_module.SpecRequirement
TestReference = _sdd_module.TestReference
ImplementationReference = _sdd_module.ImplementationReference
TraceabilityEntry = _sdd_module.TraceabilityEntry
TraceabilityMatrix = _sdd_module.TraceabilityMatrix
OrphanCode = _sdd_module.OrphanCode
RequirementTracer = _sdd_module.RequirementTracer

# Core Framework
SDDFramework = _sdd_module.SDDFramework

# Main function for CLI entry point
main = _sdd_module.main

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

    # CLI entry point
    "main",
]
