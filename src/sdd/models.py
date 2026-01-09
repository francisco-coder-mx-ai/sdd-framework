"""
SDD Framework - Data Models

This module contains all enums, dataclasses, and type definitions used
throughout the SDD Framework.
"""

import os
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Any
from datetime import datetime


# =============================================================================
# ENUMS
# =============================================================================

class SpecType(Enum):
    """Types of specification files."""
    MODEL = "model"
    API = "api"
    FEATURE = "feature"
    TASKS = "tasks"


class TaskStatus(Enum):
    """Status of a task in the execution pipeline."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


class LogLevel(Enum):
    """Log levels for the execution logger."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    SUCCESS = "SUCCESS"


class ExitCode(Enum):
    """Standard exit codes for CI/CD integration."""
    SUCCESS = 0
    GENERAL_ERROR = 1
    LINT_FAILED = 2
    COVERAGE_BELOW_THRESHOLD = 3
    CIRCULAR_DEPENDENCY = 4
    SPEC_INVALID = 5
    ORPHAN_CODE_FOUND = 6
    MISSING_SPEC = 7
    TEST_FAILED = 8
    CONFIG_ERROR = 9


# =============================================================================
# CI/CD CONFIGURATION
# =============================================================================

@dataclass
class CIConfig:
    """Configuration for CI/CD mode."""
    enabled: bool = False
    no_color: bool = False
    quiet: bool = False  # Minimal output
    fail_fast: bool = False  # Exit on first failure
    output_format: str = "text"  # text, json, junit
    lint_threshold: int = 70  # Min lint score to pass
    coverage_threshold: int = 80  # Min coverage to pass
    allow_orphans: bool = False  # Allow orphan code
    allow_circular: bool = False  # Allow circular dependencies

    @classmethod
    def from_env(cls) -> 'CIConfig':
        """Create config from environment variables."""
        return cls(
            enabled=os.environ.get('CI', '').lower() in ('true', '1', 'yes') or
                    os.environ.get('SDD_CI', '').lower() in ('true', '1', 'yes'),
            no_color=os.environ.get('NO_COLOR', '') != '' or
                     os.environ.get('SDD_NO_COLOR', '').lower() in ('true', '1', 'yes'),
            quiet=os.environ.get('SDD_QUIET', '').lower() in ('true', '1', 'yes'),
            fail_fast=os.environ.get('SDD_FAIL_FAST', '').lower() in ('true', '1', 'yes'),
            output_format=os.environ.get('SDD_OUTPUT_FORMAT', 'text'),
            lint_threshold=int(os.environ.get('SDD_LINT_THRESHOLD', '70')),
            coverage_threshold=int(os.environ.get('SDD_COVERAGE_THRESHOLD', '80')),
            allow_orphans=os.environ.get('SDD_ALLOW_ORPHANS', '').lower() in ('true', '1', 'yes'),
            allow_circular=os.environ.get('SDD_ALLOW_CIRCULAR', '').lower() in ('true', '1', 'yes'),
        )


# =============================================================================
# CI CHECK RESULTS
# =============================================================================

@dataclass
class CICheckResult:
    """Result of a single CI check."""
    name: str
    passed: bool
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    duration_ms: int = 0


# =============================================================================
# FILE WATCHING
# =============================================================================

@dataclass
class FileChange:
    """Represents a file system change event."""
    path: str
    event_type: str  # created, modified, deleted
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class WatchConfig:
    """Configuration for watch mode."""
    debounce_ms: int = 500
    lint_only: bool = False
    deps_only: bool = False
    trace_only: bool = False
    auto_open: bool = False
    watch_patterns: List[str] = field(default_factory=lambda: ["*.md"])
    ignore_patterns: List[str] = field(default_factory=lambda: ["node_modules", ".git", ".sdd"])


@dataclass
class WatchResult:
    """Result of a watch cycle."""
    changes: List[FileChange]
    lint_results: Optional[Dict] = None
    dep_results: Optional[Dict] = None
    trace_results: Optional[Dict] = None
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


# =============================================================================
# EXECUTION METRICS
# =============================================================================

@dataclass
class LogEntry:
    """A single log entry in the execution."""
    timestamp: datetime
    level: LogLevel
    message: str
    task_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TaskMetrics:
    """Metrics for a single task execution."""
    task_id: str
    spec_path: str
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    status: TaskStatus = TaskStatus.PENDING
    attempts: int = 0
    error: Optional[str] = None
    output_files: List[str] = field(default_factory=list)


@dataclass
class WaveMetrics:
    """Metrics for a single wave of tasks."""
    wave_number: int
    tasks: List[TaskMetrics] = field(default_factory=list)
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None


@dataclass
class ExecutionMetrics:
    """Overall execution metrics."""
    execution_id: str
    spec_file: str
    start_time: datetime
    end_time: Optional[datetime] = None
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    waves: List[WaveMetrics] = field(default_factory=list)


@dataclass
class ExecutionState:
    """Persistent state for an execution."""
    execution_id: str
    spec_file: str
    current_wave: int = 0
    current_task_index: int = 0
    completed_tasks: List[str] = field(default_factory=list)
    failed_tasks: List[str] = field(default_factory=list)
    metrics: Optional[ExecutionMetrics] = None


# =============================================================================
# TASK MANAGEMENT
# =============================================================================

@dataclass
class Task:
    """A single task in the execution plan."""
    id: str
    name: str
    spec_path: str
    task_type: str  # model, api, feature, test
    dependencies: List[str] = field(default_factory=list)
    estimated_complexity: str = "M"  # S, M, L, XL
    parallelizable: bool = True
    description: str = ""
    acceptance_criteria: List[str] = field(default_factory=list)
    output_files: List[str] = field(default_factory=list)


@dataclass
class ExecutionWave:
    """A wave of parallelizable tasks."""
    wave_number: int
    tasks: List[Task]
    max_parallel: int = 4


@dataclass
class ExecutionPlan:
    """Complete execution plan with waves."""
    spec_file: str
    total_tasks: int
    waves: List[ExecutionWave]
    dependency_graph: Dict[str, List[str]] = field(default_factory=dict)
    estimated_duration: str = ""

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "spec_file": self.spec_file,
            "total_tasks": self.total_tasks,
            "waves": [
                {
                    "wave_number": w.wave_number,
                    "tasks": [t.__dict__ for t in w.tasks],
                    "max_parallel": w.max_parallel
                }
                for w in self.waves
            ],
            "dependency_graph": self.dependency_graph,
            "estimated_duration": self.estimated_duration
        }


@dataclass
class Requirement:
    """A requirement extracted from a spec."""
    id: str
    description: str
    priority: str = "medium"  # low, medium, high, critical


@dataclass
class SpecValidationResult:
    """Result of validating a spec."""
    valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    requirements: List[Requirement] = field(default_factory=list)


@dataclass
class GenerationResult:
    """Result of generating code from a spec."""
    success: bool
    output_file: Optional[str] = None
    content: Optional[str] = None
    error: Optional[str] = None


# =============================================================================
# SPEC LINTING
# =============================================================================

@dataclass
class LintIssue:
    """A single lint issue found in a spec."""
    rule_id: str
    message: str
    severity: str  # error, warning, info
    line: Optional[int] = None
    column: Optional[int] = None
    suggestion: Optional[str] = None


@dataclass
class LintResult:
    """Result of linting a spec file."""
    file_path: str
    valid: bool
    score: int  # 0-100
    issues: List[LintIssue] = field(default_factory=list)

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "file_path": self.file_path,
            "valid": self.valid,
            "score": self.score,
            "issues": [
                {
                    "rule_id": i.rule_id,
                    "message": i.message,
                    "severity": i.severity,
                    "line": i.line,
                    "column": i.column,
                    "suggestion": i.suggestion
                }
                for i in self.issues
            ]
        }


# =============================================================================
# DEPENDENCY GRAPH
# =============================================================================

@dataclass
class SpecNode:
    """A node in the dependency graph representing a spec."""
    path: str
    name: str
    spec_type: SpecType
    requirements: List[str] = field(default_factory=list)
    dependencies: List[str] = field(default_factory=list)  # Paths of specs this depends on
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __hash__(self):
        return hash(self.path)

    def __eq__(self, other):
        if isinstance(other, SpecNode):
            return self.path == other.path
        return False


@dataclass
class DependencyEdge:
    """An edge in the dependency graph."""
    source: str  # Path of dependent spec
    target: str  # Path of dependency
    edge_type: str = "depends_on"  # depends_on, implements, extends


# =============================================================================
# REQUIREMENT TRACING
# =============================================================================

@dataclass
class SpecRequirement:
    """A requirement from a spec file."""
    id: str
    description: str
    spec_file: str
    line_number: int
    priority: str = "medium"
    status: str = "pending"  # pending, covered, partial
    tags: List[str] = field(default_factory=list)


@dataclass
class TestReference:
    """A test file that references a requirement."""
    file_path: str
    line_number: int
    test_name: str
    requirement_ids: List[str] = field(default_factory=list)
    spec_refs: List[str] = field(default_factory=list)


@dataclass
class ImplementationReference:
    """An implementation file that references a requirement."""
    file_path: str
    line_number: int
    function_name: str
    requirement_ids: List[str] = field(default_factory=list)
    spec_refs: List[str] = field(default_factory=list)


@dataclass
class TraceabilityEntry:
    """A single entry in the traceability matrix."""
    requirement: SpecRequirement
    tests: List[TestReference] = field(default_factory=list)
    implementations: List[ImplementationReference] = field(default_factory=list)

    @property
    def coverage_status(self) -> str:
        """Get the coverage status of this requirement."""
        has_tests = len(self.tests) > 0
        has_impl = len(self.implementations) > 0

        if has_tests and has_impl:
            return "covered"
        elif has_tests or has_impl:
            return "partial"
        return "uncovered"

    @property
    def test_count(self) -> int:
        return len(self.tests)

    @property
    def impl_count(self) -> int:
        return len(self.implementations)


@dataclass
class OrphanCode:
    """Code that doesn't trace back to any requirement."""
    file_path: str
    line_number: int
    code_type: str  # test, implementation
    name: str
    reason: str = "no_spec_reference"


# =============================================================================
# TRACEABILITY MATRIX
# =============================================================================

@dataclass
class TraceabilityMatrix:
    """Full traceability matrix for a spec or project."""
    spec_path: Optional[str]
    entries: List[TraceabilityEntry] = field(default_factory=list)
    orphan_tests: List[OrphanCode] = field(default_factory=list)
    orphan_implementations: List[OrphanCode] = field(default_factory=list)
    generated_at: datetime = field(default_factory=datetime.now)

    @property
    def total_requirements(self) -> int:
        return len(self.entries)

    @property
    def covered_requirements(self) -> int:
        return sum(1 for e in self.entries if e.coverage_status == "covered")

    @property
    def partial_requirements(self) -> int:
        return sum(1 for e in self.entries if e.coverage_status == "partial")

    @property
    def uncovered_requirements(self) -> int:
        return sum(1 for e in self.entries if e.coverage_status == "uncovered")

    @property
    def coverage_percent(self) -> float:
        if self.total_requirements == 0:
            return 0.0
        return (self.covered_requirements / self.total_requirements) * 100

    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        return {
            "spec_path": self.spec_path,
            "total_requirements": self.total_requirements,
            "covered": self.covered_requirements,
            "partial": self.partial_requirements,
            "uncovered": self.uncovered_requirements,
            "coverage_percent": self.coverage_percent,
            "entries": [
                {
                    "requirement": {
                        "id": e.requirement.id,
                        "description": e.requirement.description,
                        "spec_file": e.requirement.spec_file,
                        "line_number": e.requirement.line_number,
                        "priority": e.requirement.priority,
                        "status": e.requirement.status,
                    },
                    "tests": [
                        {
                            "file": t.file_path,
                            "line": t.line_number,
                            "name": t.test_name,
                        }
                        for t in e.tests
                    ],
                    "implementations": [
                        {
                            "file": i.file_path,
                            "line": i.line_number,
                            "name": i.function_name,
                        }
                        for i in e.implementations
                    ],
                    "coverage_status": e.coverage_status,
                }
                for e in self.entries
            ],
            "orphan_tests": [
                {"file": o.file_path, "line": o.line_number, "name": o.name}
                for o in self.orphan_tests
            ],
            "orphan_implementations": [
                {"file": o.file_path, "line": o.line_number, "name": o.name}
                for o in self.orphan_implementations
            ],
            "generated_at": self.generated_at.isoformat(),
        }
