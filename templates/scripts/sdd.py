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
import time
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
from contextlib import contextmanager


class SpecType(Enum):
    MODEL = "model"
    API = "api"
    FEATURE = "feature"
    TASKS = "tasks"


class TaskStatus(Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


class LogLevel(Enum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARN = "WARN"
    ERROR = "ERROR"
    SUCCESS = "SUCCESS"


# =============================================================================
# EXECUTION LOGGING & METRICS
# =============================================================================

@dataclass
class LogEntry:
    """A single log entry with timestamp and metadata."""
    timestamp: str
    level: str
    message: str
    context: Dict = field(default_factory=dict)
    duration_ms: Optional[int] = None


@dataclass
class TaskMetrics:
    """Metrics for a single task execution."""
    task_id: str
    task_name: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    duration_seconds: float = 0.0
    status: str = "pending"
    files_created: List[str] = field(default_factory=list)
    tests_added: int = 0
    lines_of_code: int = 0
    error_message: Optional[str] = None


@dataclass
class WaveMetrics:
    """Metrics for a wave of parallel tasks."""
    wave_number: int
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    duration_seconds: float = 0.0
    tasks: List[TaskMetrics] = field(default_factory=list)
    tests_before: int = 0
    tests_after: int = 0
    validation_passed: bool = False


@dataclass
class ExecutionMetrics:
    """Complete execution metrics for a feature."""
    feature_name: str
    spec_path: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    total_duration_seconds: float = 0.0
    waves: List[WaveMetrics] = field(default_factory=list)
    total_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    total_tests_added: int = 0
    total_files_created: int = 0
    total_lines_of_code: int = 0
    final_validation_passed: bool = False


@dataclass
class ExecutionState:
    """Persistent state for resumable execution."""
    execution_id: str
    feature_name: str
    spec_path: str
    current_wave: int = 0
    status: str = "pending"  # pending, in_progress, completed, failed, paused
    waves_completed: List[int] = field(default_factory=list)
    task_states: Dict[str, str] = field(default_factory=dict)  # task_id -> status
    created_at: str = ""
    updated_at: str = ""
    can_resume: bool = True
    last_error: Optional[str] = None


class ExecutionLogger:
    """Logger for SDD execution with file persistence."""

    def __init__(self, log_dir: Path, execution_id: str):
        self.log_dir = log_dir
        self.execution_id = execution_id
        self.log_file = log_dir / f"execution-{execution_id}.log"
        self.json_log = log_dir / f"execution-{execution_id}.json"
        self.entries: List[LogEntry] = []
        self._start_time = time.time()
        self._ensure_dir()

    def _ensure_dir(self):
        self.log_dir.mkdir(parents=True, exist_ok=True)

    def _timestamp(self) -> str:
        return datetime.now().isoformat()

    def _elapsed_ms(self) -> int:
        return int((time.time() - self._start_time) * 1000)

    def log(self, level: LogLevel, message: str, context: Dict = None):
        """Add a log entry."""
        entry = LogEntry(
            timestamp=self._timestamp(),
            level=level.value,
            message=message,
            context=context or {},
            duration_ms=self._elapsed_ms()
        )
        self.entries.append(entry)
        self._write_entry(entry)

    def info(self, message: str, **context):
        self.log(LogLevel.INFO, message, context)

    def debug(self, message: str, **context):
        self.log(LogLevel.DEBUG, message, context)

    def warn(self, message: str, **context):
        self.log(LogLevel.WARN, message, context)

    def error(self, message: str, **context):
        self.log(LogLevel.ERROR, message, context)

    def success(self, message: str, **context):
        self.log(LogLevel.SUCCESS, message, context)

    def _write_entry(self, entry: LogEntry):
        """Append entry to log file."""
        with open(self.log_file, "a") as f:
            prefix = f"[{entry.timestamp}] [{entry.level:7}] [{entry.duration_ms:>6}ms]"
            f.write(f"{prefix} {entry.message}\n")
            if entry.context:
                for k, v in entry.context.items():
                    f.write(f"    {k}: {v}\n")

    def save_json(self):
        """Save complete log as JSON."""
        with open(self.json_log, "w") as f:
            json.dump([asdict(e) for e in self.entries], f, indent=2)

    @contextmanager
    def timed_operation(self, operation: str, **context):
        """Context manager for timing operations."""
        start = time.time()
        self.info(f"Starting: {operation}", **context)
        try:
            yield
            duration = time.time() - start
            self.success(f"Completed: {operation}", duration_s=round(duration, 2), **context)
        except Exception as e:
            duration = time.time() - start
            self.error(f"Failed: {operation}", error=str(e), duration_s=round(duration, 2), **context)
            raise


# =============================================================================
# TASK PROMPT TEMPLATES
# =============================================================================

TASK_TEMPLATES = {
    "model": '''## {task_id}: {task_name}

You are implementing a data model for the {feature_name} feature.

### Spec Reference
Read: `{spec_path}`
Focus on the Data Models section.

### Your Task
Create the following interfaces/types as defined in the spec:
{model_list}

Also create:
- In-memory storage if needed
- Factory/create functions
- Type exports

### Output Files
- `src/models/{file_name}.ts` - Model definitions
- `tests/unit/{file_name}.test.ts` - Unit tests

### Rules
- Write tests FIRST (TDD)
- Export all types
- Add JSDoc with @spec reference
- Follow existing patterns in src/models/
''',

    "utility": '''## {task_id}: {task_name}

You are implementing a utility function for the {feature_name} feature.

### Spec Reference
Read: `{spec_path}`

### Your Task
{description}

### Output Files
- `src/utils/{file_name}.ts` - Utility function(s)
- `tests/unit/{file_name}.test.ts` - Unit tests covering all cases

### Rules
- Write tests FIRST (TDD)
- Handle edge cases gracefully
- Export all functions
- Add JSDoc with @spec reference
''',

    "service": '''## {task_id}: {task_name}

You are implementing a service for the {feature_name} feature.

### Context - Dependencies
Use these existing modules (already implemented):
{dependencies}

### Spec Reference
Read: `{spec_path}`

### Your Task
{description}

Implement the interface:
```typescript
{interface}
```

### Output Files
- `src/services/{file_name}.ts` - Service implementation
- `tests/unit/{file_name}.test.ts` - Unit tests

### Rules
- Write tests FIRST (TDD)
- Import and USE existing dependencies
- Export the service
- Add JSDoc with @spec reference
''',

    "api": '''## {task_id}: {task_name}

You are implementing API endpoints for the {feature_name} feature.

### Context - Dependencies
Use these existing services:
{dependencies}

### Spec Reference
Read: `{spec_path}`
Focus on the API Endpoints section.

### Your Task
Add these endpoints to the Express app:
{endpoints}

### Implementation
Edit: `{main_file}`

### Output Files
- Edit `{main_file}` - Add the routes
- Create `tests/integration/{file_name}.test.ts` - Integration tests

### Rules
- Write tests FIRST (TDD)
- Check resource exists before operations
- Return proper error format (code, message)
- Add JSDoc with @spec reference
''',

    "test": '''## {task_id}: {task_name}

You are implementing tests for the {feature_name} feature.

### Spec Reference
Read: `{spec_path}`

### Your Task
{description}

### Output Files
- `tests/{test_type}/{file_name}.test.ts`

### Rules
- Test all requirements from spec
- Test edge cases
- Test error scenarios
- Add @spec and @requirement JSDoc comments
'''
}


@dataclass
class Task:
    """Represents a parallelizable task in the execution plan."""
    id: str
    name: str
    task_type: str
    spec_path: str
    dependencies: List[str]
    complexity: str
    description: str
    acceptance_criteria: List[str]
    output_files: List[str]
    status: TaskStatus = TaskStatus.PENDING
    agent_prompt: str = ""
    result: str = ""


@dataclass
class ExecutionWave:
    """A wave of tasks that can be executed in parallel."""
    wave_number: int
    tasks: List[Task]

    def get_pending_tasks(self) -> List[Task]:
        return [t for t in self.tasks if t.status == TaskStatus.PENDING]

    def is_complete(self) -> bool:
        return all(t.status in [TaskStatus.COMPLETED, TaskStatus.FAILED] for t in self.tasks)


@dataclass
class ExecutionPlan:
    """Complete execution plan with waves of parallel tasks."""
    feature_name: str
    waves: List[ExecutionWave]
    total_tasks: int

    def get_current_wave(self) -> Optional[ExecutionWave]:
        for wave in self.waves:
            if not wave.is_complete():
                return wave
        return None

    def get_progress(self) -> Dict:
        completed = sum(1 for w in self.waves for t in w.tasks if t.status == TaskStatus.COMPLETED)
        failed = sum(1 for w in self.waves for t in w.tasks if t.status == TaskStatus.FAILED)
        return {
            "total": self.total_tasks,
            "completed": completed,
            "failed": failed,
            "remaining": self.total_tasks - completed - failed,
            "percent": round((completed / self.total_tasks) * 100, 1) if self.total_tasks > 0 else 0
        }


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


# =============================================================================
# SPEC LINTING ENGINE
# =============================================================================

@dataclass
class LintIssue:
    """A single lint issue found in a spec."""
    severity: str  # "error", "warning", "info"
    code: str      # e.g., "SPEC-001"
    message: str
    line: Optional[int] = None
    suggestion: Optional[str] = None


@dataclass
class LintResult:
    """Complete lint result for a spec file."""
    spec_path: str
    valid: bool
    errors: List[LintIssue]
    warnings: List[LintIssue]
    info: List[LintIssue]
    score: int  # 0-100 quality score

    def to_dict(self) -> Dict:
        return {
            "spec_path": self.spec_path,
            "valid": self.valid,
            "errors": [asdict(e) for e in self.errors],
            "warnings": [asdict(w) for w in self.warnings],
            "info": [asdict(i) for i in self.info],
            "score": self.score
        }


class SpecLinter:
    """
    Comprehensive spec linting engine.

    Validates spec structure, content quality, and consistency.
    """

    # Required sections for each spec type
    REQUIRED_SECTIONS = {
        "model": ["Overview", "Schema", "Validation Rules", "Examples"],
        "api": ["Overview", "Endpoints", "Request/Response", "Error Handling"],
        "feature": ["Overview", "Requirements", "Behavior", "Acceptance Criteria"],
        "default": ["Overview", "Requirements", "Examples"]
    }

    # Ambiguous words that should be flagged
    AMBIGUOUS_WORDS = [
        "should", "might", "could", "may", "possibly", "probably",
        "sometimes", "often", "usually", "generally", "typically",
        "appropriate", "reasonable", "adequate", "sufficient",
        "fast", "slow", "quick", "soon", "later", "eventually"
    ]

    # Lint rules with codes
    RULES = {
        "SPEC-001": "Missing required section",
        "SPEC-002": "Empty section",
        "SPEC-003": "No requirements defined",
        "SPEC-004": "Requirement missing ID (REQ-XXX format)",
        "SPEC-005": "Duplicate requirement ID",
        "SPEC-006": "Ambiguous language detected",
        "SPEC-007": "Missing examples section",
        "SPEC-008": "No acceptance criteria",
        "SPEC-009": "Broken cross-reference",
        "SPEC-010": "Inconsistent requirement numbering",
        "SPEC-011": "Missing schema types",
        "SPEC-012": "No error handling defined",
        "SPEC-013": "Spec file too short (< 20 lines)",
        "SPEC-014": "Missing validation rules",
        "SPEC-015": "Untestable requirement (no measurable outcome)",
    }

    def __init__(self, specs_dir: Path):
        self.specs_dir = specs_dir
        self.all_specs: Dict[str, str] = {}  # path -> content cache
        self._load_all_specs()

    def _load_all_specs(self):
        """Load all specs into cache for cross-reference validation."""
        for spec_file in self.specs_dir.rglob("*.md"):
            if "_templates" not in str(spec_file):
                try:
                    self.all_specs[str(spec_file)] = spec_file.read_text()
                except Exception:
                    pass

    def lint_spec(self, spec_path: str) -> LintResult:
        """Lint a single spec file and return detailed results."""
        path = Path(spec_path)
        if not path.exists():
            return LintResult(
                spec_path=spec_path,
                valid=False,
                errors=[LintIssue("error", "SPEC-000", f"Spec file not found: {spec_path}")],
                warnings=[],
                info=[],
                score=0
            )

        content = path.read_text()
        lines = content.split("\n")

        errors: List[LintIssue] = []
        warnings: List[LintIssue] = []
        info: List[LintIssue] = []

        # Determine spec type from path
        spec_type = self._detect_spec_type(spec_path)

        # Run all lint checks
        self._check_file_length(lines, errors, warnings)
        self._check_required_sections(content, spec_type, errors, warnings)
        self._check_requirements(content, lines, errors, warnings, info)
        self._check_ambiguous_language(content, lines, warnings)
        self._check_examples(content, errors, warnings)
        self._check_acceptance_criteria(content, spec_type, errors, warnings)
        self._check_cross_references(content, errors, warnings)
        self._check_schema_types(content, spec_type, warnings, info)
        self._check_error_handling(content, spec_type, warnings)
        self._check_testability(content, lines, warnings, info)

        # Calculate quality score
        score = self._calculate_score(errors, warnings, info, len(lines))

        return LintResult(
            spec_path=spec_path,
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            info=info,
            score=score
        )

    def lint_all(self) -> Dict[str, LintResult]:
        """Lint all specs in the project."""
        results = {}
        for spec_path in self.all_specs.keys():
            results[spec_path] = self.lint_spec(spec_path)
        return results

    def _detect_spec_type(self, spec_path: str) -> str:
        """Detect spec type from path."""
        path_lower = spec_path.lower()
        if "/models/" in path_lower:
            return "model"
        elif "/api/" in path_lower:
            return "api"
        elif "/features/" in path_lower:
            return "feature"
        return "default"

    def _check_file_length(self, lines: List[str], errors: List[LintIssue], warnings: List[LintIssue]):
        """Check if spec is too short."""
        non_empty = [l for l in lines if l.strip()]
        if len(non_empty) < 10:
            errors.append(LintIssue(
                "error", "SPEC-013",
                f"Spec file too short ({len(non_empty)} non-empty lines). Minimum 10 lines expected.",
                suggestion="Add more detail to your spec including examples and edge cases."
            ))
        elif len(non_empty) < 20:
            warnings.append(LintIssue(
                "warning", "SPEC-013",
                f"Spec file is brief ({len(non_empty)} lines). Consider adding more detail.",
                suggestion="Include more examples, edge cases, and acceptance criteria."
            ))

    def _check_required_sections(self, content: str, spec_type: str, errors: List[LintIssue], warnings: List[LintIssue]):
        """Check for required sections based on spec type."""
        required = self.REQUIRED_SECTIONS.get(spec_type, self.REQUIRED_SECTIONS["default"])

        for section in required:
            # Look for markdown headers
            pattern = rf"^#+\s*{re.escape(section)}"
            if not re.search(pattern, content, re.MULTILINE | re.IGNORECASE):
                errors.append(LintIssue(
                    "error", "SPEC-001",
                    f"Missing required section: '{section}'",
                    suggestion=f"Add a '## {section}' section to your spec."
                ))

        # Check for empty sections
        sections = re.findall(r"^(#+)\s*(.+)$", content, re.MULTILINE)
        for i, (level, title) in enumerate(sections):
            # Find content between this header and next
            start = content.find(f"{level} {title}")
            if i + 1 < len(sections):
                next_level, next_title = sections[i + 1]
                end = content.find(f"{next_level} {next_title}", start + 1)
            else:
                end = len(content)

            section_content = content[start:end].split("\n", 1)
            if len(section_content) > 1:
                body = section_content[1].strip()
                if len(body) < 10:
                    warnings.append(LintIssue(
                        "warning", "SPEC-002",
                        f"Section '{title}' appears to be empty or very brief.",
                        suggestion=f"Add content to the '{title}' section."
                    ))

    def _check_requirements(self, content: str, lines: List[str], errors: List[LintIssue], warnings: List[LintIssue], info: List[LintIssue]):
        """Check requirements format and consistency."""
        # Find requirement DEFINITIONS (start of line or after bullet)
        # Pattern: "- REQ-001:" or "* REQ-001:" or "REQ-001:" at line start
        def_pattern = r"^[-*]?\s*\*?\*?REQ-(\d+)\*?\*?[:\s]"
        requirement_defs = re.findall(def_pattern, content, re.MULTILINE)

        # Also find all mentions for reference counting
        all_pattern = r"REQ-(\d+)"
        all_mentions = re.findall(all_pattern, content)

        if not requirement_defs and not all_mentions:
            # Check if there are bullet points that look like requirements
            if re.search(r"^[-*]\s+.{20,}", content, re.MULTILINE):
                warnings.append(LintIssue(
                    "warning", "SPEC-004",
                    "Found bullet points that may be requirements but lack REQ-XXX IDs.",
                    suggestion="Add requirement IDs like 'REQ-001: Requirement text' for traceability."
                ))
            else:
                errors.append(LintIssue(
                    "error", "SPEC-003",
                    "No requirements (REQ-XXX) found in spec.",
                    suggestion="Add numbered requirements with format 'REQ-001: Description'"
                ))
            return

        # Use definitions if found, otherwise fall back to all mentions
        requirements = requirement_defs if requirement_defs else all_mentions

        # Check for duplicate DEFINITIONS only
        if requirement_defs:
            seen = set()
            for req_num in requirement_defs:
                if req_num in seen:
                    errors.append(LintIssue(
                        "error", "SPEC-005",
                        f"Duplicate requirement definition: REQ-{req_num}",
                        suggestion="Each requirement must have a unique ID."
                    ))
                seen.add(req_num)

        # Get unique requirements for sequential check
        unique_reqs = sorted(set(int(r) for r in requirements))

        # Check for sequential numbering (info only)
        expected = list(range(1, len(unique_reqs) + 1))
        if unique_reqs != expected:
            info.append(LintIssue(
                "info", "SPEC-010",
                f"Requirement IDs are not sequential. Found: {unique_reqs}, Expected: {expected}",
                suggestion="Consider renumbering requirements sequentially."
            ))

        # Track for info
        info.append(LintIssue(
            "info", "REQ-COUNT",
            f"Found {len(unique_reqs)} unique requirements."
        ))

    def _check_ambiguous_language(self, content: str, lines: List[str], warnings: List[LintIssue]):
        """Check for ambiguous language that makes requirements untestable."""
        content_lower = content.lower()
        found_ambiguous = []

        for word in self.AMBIGUOUS_WORDS:
            # Look for word boundaries
            pattern = rf"\b{word}\b"
            matches = list(re.finditer(pattern, content_lower))
            if matches:
                # Find line numbers
                for match in matches[:3]:  # Report max 3 occurrences per word
                    pos = match.start()
                    line_num = content[:pos].count("\n") + 1
                    found_ambiguous.append((word, line_num))

        if found_ambiguous:
            # Group by word
            by_word = {}
            for word, line in found_ambiguous:
                if word not in by_word:
                    by_word[word] = []
                by_word[word].append(line)

            for word, line_nums in list(by_word.items())[:5]:  # Report max 5 words
                warnings.append(LintIssue(
                    "warning", "SPEC-006",
                    f"Ambiguous word '{word}' found at line(s) {line_nums[:3]}.",
                    line=line_nums[0],
                    suggestion=f"Replace '{word}' with specific, measurable criteria."
                ))

    def _check_examples(self, content: str, errors: List[LintIssue], warnings: List[LintIssue]):
        """Check for examples section."""
        has_examples = bool(re.search(r"^#+\s*examples?", content, re.MULTILINE | re.IGNORECASE))
        has_code_blocks = "```" in content

        if not has_examples and not has_code_blocks:
            errors.append(LintIssue(
                "error", "SPEC-007",
                "No examples found in spec.",
                suggestion="Add an '## Examples' section with concrete input/output examples."
            ))
        elif not has_examples and has_code_blocks:
            warnings.append(LintIssue(
                "warning", "SPEC-007",
                "Found code blocks but no dedicated Examples section.",
                suggestion="Organize examples under a '## Examples' header."
            ))

    def _check_acceptance_criteria(self, content: str, spec_type: str, errors: List[LintIssue], warnings: List[LintIssue]):
        """Check for acceptance criteria."""
        has_ac = bool(re.search(r"^#+\s*acceptance\s*criteria", content, re.MULTILINE | re.IGNORECASE))
        has_checkboxes = bool(re.search(r"^[-*]\s*\[[ x]\]", content, re.MULTILINE))

        if spec_type == "feature" and not has_ac:
            errors.append(LintIssue(
                "error", "SPEC-008",
                "Feature spec missing Acceptance Criteria section.",
                suggestion="Add '## Acceptance Criteria' with checkboxes: '- [ ] Criteria'"
            ))
        elif not has_ac and not has_checkboxes:
            warnings.append(LintIssue(
                "warning", "SPEC-008",
                "No acceptance criteria or checkboxes found.",
                suggestion="Add measurable acceptance criteria."
            ))

    def _check_cross_references(self, content: str, errors: List[LintIssue], warnings: List[LintIssue]):
        """Check that cross-references to other specs are valid."""
        # Find references like specs/models/user.md or @see specs/api/users.md
        ref_pattern = r"specs/[\w/-]+\.md"
        references = re.findall(ref_pattern, content)

        for ref in references:
            ref_path = self.specs_dir.parent / ref
            if not ref_path.exists() and str(ref_path) not in self.all_specs:
                warnings.append(LintIssue(
                    "warning", "SPEC-009",
                    f"Cross-reference to non-existent spec: {ref}",
                    suggestion="Verify the spec path exists or create the referenced spec."
                ))

    def _check_schema_types(self, content: str, spec_type: str, warnings: List[LintIssue], info: List[LintIssue]):
        """Check for proper type definitions in schemas."""
        if spec_type != "model":
            return

        # Look for TypeScript/JSON schema type definitions
        has_types = bool(re.search(r":\s*(string|number|boolean|array|object|Date|null)", content, re.IGNORECASE))
        has_interface = bool(re.search(r"interface\s+\w+", content))
        has_type_block = bool(re.search(r"```(?:typescript|ts|json)", content))

        if not has_types and not has_interface and not has_type_block:
            warnings.append(LintIssue(
                "warning", "SPEC-011",
                "Model spec missing explicit type definitions.",
                suggestion="Add TypeScript interface or JSON schema with types."
            ))

    def _check_error_handling(self, content: str, spec_type: str, warnings: List[LintIssue]):
        """Check for error handling documentation."""
        if spec_type not in ["api", "feature"]:
            return

        has_errors = bool(re.search(r"^#+\s*(error|exception|failure)", content, re.MULTILINE | re.IGNORECASE))
        has_error_codes = bool(re.search(r"(400|401|403|404|500|4\d{2}|5\d{2})", content))

        if not has_errors and not has_error_codes:
            warnings.append(LintIssue(
                "warning", "SPEC-012",
                "No error handling documentation found.",
                suggestion="Add error scenarios and expected responses/behavior."
            ))

    def _check_testability(self, content: str, lines: List[str], warnings: List[LintIssue], info: List[LintIssue]):
        """Check if requirements are testable (have measurable outcomes)."""
        # Find requirements
        req_pattern = r"REQ-\d+[:\s]+(.+?)(?=REQ-\d+|$|\n\n)"
        requirements = re.findall(req_pattern, content, re.DOTALL)

        untestable_keywords = ["understand", "feel", "intuitive", "user-friendly", "easy", "nice", "good"]

        for i, req_text in enumerate(requirements[:10]):  # Check first 10
            req_lower = req_text.lower()
            for keyword in untestable_keywords:
                if keyword in req_lower:
                    warnings.append(LintIssue(
                        "warning", "SPEC-015",
                        f"Requirement may be untestable (contains '{keyword}').",
                        suggestion="Rephrase with specific, measurable criteria."
                    ))
                    break

    def _calculate_score(self, errors: List[LintIssue], warnings: List[LintIssue], info: List[LintIssue], line_count: int) -> int:
        """Calculate a quality score 0-100."""
        score = 100

        # Deductions
        score -= len(errors) * 15  # -15 per error
        score -= len(warnings) * 5  # -5 per warning
        score -= len(info) * 1     # -1 per info

        # Bonus for length (up to +10)
        if line_count > 50:
            score += min(10, (line_count - 50) // 10)

        return max(0, min(100, score))

    def format_report(self, result: LintResult, verbose: bool = False) -> str:
        """Format lint result as a readable report."""
        lines = [
            "=" * 60,
            f"SPEC LINT REPORT: {Path(result.spec_path).name}",
            "=" * 60,
            "",
            f"Status: {'PASS' if result.valid else 'FAIL'}",
            f"Quality Score: {result.score}/100",
            "",
        ]

        if result.errors:
            lines.append(f"ERRORS ({len(result.errors)}):")
            for e in result.errors:
                lines.append(f"  ✗ [{e.code}] {e.message}")
                if e.suggestion and verbose:
                    lines.append(f"    → {e.suggestion}")
            lines.append("")

        if result.warnings:
            lines.append(f"WARNINGS ({len(result.warnings)}):")
            for w in result.warnings:
                lines.append(f"  ⚠ [{w.code}] {w.message}")
                if w.suggestion and verbose:
                    lines.append(f"    → {w.suggestion}")
            lines.append("")

        if verbose and result.info:
            lines.append(f"INFO ({len(result.info)}):")
            for i in result.info:
                lines.append(f"  ℹ [{i.code}] {i.message}")
            lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)


# =============================================================================
# DEPENDENCY GRAPH ENGINE
# =============================================================================

@dataclass
class SpecNode:
    """A node in the dependency graph representing a spec file."""
    path: str
    name: str
    spec_type: str  # model, api, feature, tasks
    requirements: List[str]  # REQ-XXX IDs defined in this spec
    references: List[str]  # paths to other specs this one references
    referenced_by: List[str]  # paths of specs that reference this one
    models_used: List[str]  # model names referenced (e.g., "User", "ShortUrl")
    services_used: List[str]  # service names referenced

    def to_dict(self) -> Dict:
        return asdict(self)


@dataclass
class DependencyEdge:
    """An edge in the dependency graph."""
    from_spec: str
    to_spec: str
    edge_type: str  # "references", "uses_model", "uses_service", "implements"
    strength: int  # 1-3, higher = stronger dependency


class DependencyGraph:
    """
    Analyzes spec dependencies and builds an execution graph.

    Features:
    - Parse cross-references between specs
    - Detect model/service dependencies
    - Build optimal wave ordering
    - Detect circular dependencies
    - Generate impact analysis
    - Visualize as ASCII or HTML
    """

    def __init__(self, specs_dir: Path):
        self.specs_dir = specs_dir
        self.nodes: Dict[str, SpecNode] = {}
        self.edges: List[DependencyEdge] = []
        self._build_graph()

    def _build_graph(self):
        """Scan all specs and build the dependency graph."""
        # First pass: create nodes
        for spec_file in self.specs_dir.rglob("*.md"):
            if "_templates" in str(spec_file):
                continue
            self._add_node(spec_file)

        # Second pass: find dependencies
        for path, node in self.nodes.items():
            self._find_dependencies(node)

    def _add_node(self, spec_file: Path):
        """Create a node for a spec file."""
        try:
            content = spec_file.read_text()
        except Exception:
            return

        path = str(spec_file)
        name = spec_file.stem
        spec_type = self._detect_spec_type(path)

        # Extract requirements defined in this spec
        requirements = re.findall(r"REQ-(\d+)", content)
        requirements = [f"REQ-{r}" for r in set(requirements)]

        # Extract cross-references to other specs
        references = re.findall(r"specs/[\w/-]+\.md", content)
        references = list(set(references))

        # Extract model names (from interface/type definitions or references)
        model_pattern = r"(?:interface|type)\s+(\w+)|(\w+)(?:Model|Entity|Schema)"
        model_matches = re.findall(model_pattern, content)
        models_used = list(set([m[0] or m[1] for m in model_matches if m[0] or m[1]]))

        # Extract service references
        service_pattern = r"(\w+)(?:Service|Handler|Controller|Manager)"
        services_used = list(set(re.findall(service_pattern, content)))

        self.nodes[path] = SpecNode(
            path=path,
            name=name,
            spec_type=spec_type,
            requirements=requirements,
            references=references,
            referenced_by=[],
            models_used=models_used,
            services_used=services_used
        )

    def _detect_spec_type(self, path: str) -> str:
        """Detect spec type from path."""
        path_lower = path.lower()
        if "/models/" in path_lower:
            return "model"
        elif "/api/" in path_lower:
            return "api"
        elif "/features/" in path_lower:
            return "feature"
        elif "/tasks/" in path_lower:
            return "tasks"
        return "other"

    def _find_dependencies(self, node: SpecNode):
        """Find all dependencies for a node."""
        # Direct references
        for ref in node.references:
            ref_path = str(self.specs_dir.parent / ref)
            if ref_path in self.nodes:
                self.edges.append(DependencyEdge(
                    from_spec=node.path,
                    to_spec=ref_path,
                    edge_type="references",
                    strength=3
                ))
                self.nodes[ref_path].referenced_by.append(node.path)

        # Model dependencies (APIs/features depend on models)
        if node.spec_type in ["api", "feature"]:
            for model_node in self.nodes.values():
                if model_node.spec_type == "model":
                    # Check if this spec uses models defined in model_node
                    for model in node.models_used:
                        if model.lower() in model_node.name.lower():
                            self.edges.append(DependencyEdge(
                                from_spec=node.path,
                                to_spec=model_node.path,
                                edge_type="uses_model",
                                strength=2
                            ))
                            break

    def get_dependencies(self, spec_path: str) -> List[str]:
        """Get all specs that a given spec depends on."""
        deps = set()
        for edge in self.edges:
            if edge.from_spec == spec_path:
                deps.add(edge.to_spec)
        return list(deps)

    def get_dependents(self, spec_path: str) -> List[str]:
        """Get all specs that depend on a given spec (impact analysis)."""
        deps = set()
        for edge in self.edges:
            if edge.to_spec == spec_path:
                deps.add(edge.from_spec)
        return list(deps)

    def get_impact_analysis(self, spec_path: str) -> Dict:
        """
        Analyze the impact of changing a spec.
        Returns all specs that would need to be updated.
        """
        direct_dependents = self.get_dependents(spec_path)

        # Recursively find all affected specs
        all_affected = set(direct_dependents)
        to_process = list(direct_dependents)

        while to_process:
            current = to_process.pop(0)
            dependents = self.get_dependents(current)
            for dep in dependents:
                if dep not in all_affected:
                    all_affected.add(dep)
                    to_process.append(dep)

        return {
            "spec": spec_path,
            "direct_dependents": direct_dependents,
            "all_affected": list(all_affected),
            "total_impact": len(all_affected),
            "risk_level": "high" if len(all_affected) > 5 else "medium" if len(all_affected) > 2 else "low"
        }

    def detect_circular_dependencies(self) -> List[List[str]]:
        """Detect circular dependencies in the graph."""
        cycles = []
        visited = set()
        rec_stack = set()

        def dfs(node: str, path: List[str]) -> bool:
            visited.add(node)
            rec_stack.add(node)
            path.append(node)

            for edge in self.edges:
                if edge.from_spec == node:
                    neighbor = edge.to_spec
                    if neighbor not in visited:
                        if dfs(neighbor, path.copy()):
                            return True
                    elif neighbor in rec_stack:
                        # Found cycle
                        cycle_start = path.index(neighbor)
                        cycle = path[cycle_start:] + [neighbor]
                        cycles.append(cycle)

            rec_stack.remove(node)
            return False

        for node in self.nodes:
            if node not in visited:
                dfs(node, [])

        return cycles

    def get_execution_order(self) -> List[List[str]]:
        """
        Calculate optimal execution order (waves) based on dependencies.
        Returns list of waves, each wave contains specs that can run in parallel.
        """
        # Build adjacency list
        in_degree = {path: 0 for path in self.nodes}
        adj = {path: [] for path in self.nodes}

        for edge in self.edges:
            if edge.from_spec in adj and edge.to_spec in in_degree:
                adj[edge.to_spec].append(edge.from_spec)
                in_degree[edge.from_spec] += 1

        # Kahn's algorithm for topological sort with waves
        waves = []
        remaining = set(self.nodes.keys())

        while remaining:
            # Find all nodes with no unprocessed dependencies
            wave = [n for n in remaining if in_degree[n] == 0]

            if not wave:
                # Circular dependency - break by taking any remaining
                wave = [next(iter(remaining))]

            waves.append(wave)

            # Remove processed nodes and update in-degrees
            for node in wave:
                remaining.remove(node)
                for dependent in adj[node]:
                    if dependent in remaining:
                        in_degree[dependent] -= 1

        return waves

    def to_ascii(self) -> str:
        """Generate ASCII visualization of the dependency graph."""
        lines = [
            "=" * 60,
            "SPEC DEPENDENCY GRAPH",
            "=" * 60,
            ""
        ]

        # Group by type
        by_type = {}
        for path, node in self.nodes.items():
            if node.spec_type not in by_type:
                by_type[node.spec_type] = []
            by_type[node.spec_type].append(node)

        for spec_type, nodes in sorted(by_type.items()):
            lines.append(f"┌─ {spec_type.upper()} SPECS ─────────────────────")
            for node in nodes:
                deps = self.get_dependencies(node.path)
                dep_count = len(deps)
                refs = len(node.referenced_by)

                lines.append(f"│")
                lines.append(f"├── {node.name}")
                lines.append(f"│   ├─ Requirements: {len(node.requirements)}")
                lines.append(f"│   ├─ Depends on: {dep_count} specs")
                lines.append(f"│   └─ Referenced by: {refs} specs")

                if deps:
                    for dep in deps[:3]:
                        dep_name = Path(dep).stem
                        lines.append(f"│       → {dep_name}")
                    if len(deps) > 3:
                        lines.append(f"│       ... and {len(deps) - 3} more")

            lines.append("└" + "─" * 40)
            lines.append("")

        # Execution order
        waves = self.get_execution_order()
        lines.append("EXECUTION ORDER (by wave):")
        lines.append("-" * 40)
        for i, wave in enumerate(waves, 1):
            wave_names = [Path(p).stem for p in wave]
            lines.append(f"  Wave {i}: {', '.join(wave_names)}")
        lines.append("")

        # Circular dependencies
        cycles = self.detect_circular_dependencies()
        if cycles:
            lines.append("⚠ CIRCULAR DEPENDENCIES DETECTED:")
            for cycle in cycles[:3]:
                cycle_names = [Path(p).stem for p in cycle]
                lines.append(f"  {' → '.join(cycle_names)}")
        else:
            lines.append("✓ No circular dependencies")

        lines.append("")
        lines.append("=" * 60)
        return "\n".join(lines)

    def to_mermaid(self) -> str:
        """Generate Mermaid diagram syntax for the graph."""
        lines = ["graph TD"]

        # Add nodes with styling
        for path, node in self.nodes.items():
            node_id = node.name.replace("-", "_")
            style = {
                "model": "([{}])",
                "api": "[/{}\\]",
                "feature": "{{{}}}",
                "tasks": "[[{}]]",
                "other": "[{}]"
            }.get(node.spec_type, "[{}]")

            lines.append(f"    {node_id}{style.format(node.name)}")

        lines.append("")

        # Add edges
        for edge in self.edges:
            from_id = Path(edge.from_spec).stem.replace("-", "_")
            to_id = Path(edge.to_spec).stem.replace("-", "_")
            arrow = {
                "references": "-->",
                "uses_model": "-.->",
                "uses_service": "==>",
                "implements": "-->"
            }.get(edge.edge_type, "-->")

            lines.append(f"    {from_id} {arrow} {to_id}")

        return "\n".join(lines)

    def to_html(self) -> str:
        """Generate HTML visualization with interactive graph."""
        mermaid = self.to_mermaid()
        waves = self.get_execution_order()
        cycles = self.detect_circular_dependencies()

        html = f"""<!DOCTYPE html>
<html>
<head>
    <title>Spec Dependency Graph</title>
    <script src="https://cdn.jsdelivr.net/npm/mermaid/dist/mermaid.min.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 20px; background: #1a1a2e; color: #eee; }}
        h1, h2 {{ color: #00d9ff; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        .graph-container {{ background: #16213e; padding: 20px; border-radius: 8px; margin: 20px 0; }}
        .mermaid {{ background: white; padding: 20px; border-radius: 8px; }}
        .stats {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin: 20px 0; }}
        .stat-card {{ background: #16213e; padding: 20px; border-radius: 8px; text-align: center; }}
        .stat-value {{ font-size: 2em; font-weight: bold; color: #00d9ff; }}
        .stat-label {{ color: #888; }}
        .wave {{ background: #16213e; padding: 15px; border-radius: 8px; margin: 10px 0; }}
        .wave-header {{ color: #00d9ff; font-weight: bold; }}
        .spec-list {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 10px; }}
        .spec-tag {{ background: #0f3460; padding: 5px 15px; border-radius: 20px; font-size: 0.9em; }}
        .warning {{ background: #ff6b6b22; border-left: 4px solid #ff6b6b; padding: 15px; margin: 20px 0; }}
        .success {{ background: #51cf6622; border-left: 4px solid #51cf66; padding: 15px; margin: 20px 0; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #333; }}
        th {{ background: #16213e; color: #00d9ff; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Spec Dependency Graph</h1>

        <div class="stats">
            <div class="stat-card">
                <div class="stat-value">{len(self.nodes)}</div>
                <div class="stat-label">Total Specs</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{len(self.edges)}</div>
                <div class="stat-label">Dependencies</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{len(waves)}</div>
                <div class="stat-label">Execution Waves</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{len(cycles)}</div>
                <div class="stat-label">Circular Deps</div>
            </div>
        </div>

        <h2>Dependency Diagram</h2>
        <div class="graph-container">
            <div class="mermaid">
{mermaid}
            </div>
        </div>

        <h2>Execution Order</h2>
        {"".join(f'''
        <div class="wave">
            <div class="wave-header">Wave {i+1}</div>
            <div class="spec-list">
                {"".join(f'<span class="spec-tag">{Path(p).stem}</span>' for p in wave)}
            </div>
        </div>
        ''' for i, wave in enumerate(waves))}

        {"<div class='warning'><strong>⚠ Circular Dependencies Detected</strong><br>" +
         "<br>".join(" → ".join(Path(p).stem for p in c) for c in cycles[:3]) +
         "</div>" if cycles else "<div class='success'>✓ No circular dependencies detected</div>"}

        <h2>Spec Details</h2>
        <table>
            <tr>
                <th>Spec</th>
                <th>Type</th>
                <th>Requirements</th>
                <th>Dependencies</th>
                <th>Dependents</th>
            </tr>
            {"".join(f'''
            <tr>
                <td>{node.name}</td>
                <td>{node.spec_type}</td>
                <td>{len(node.requirements)}</td>
                <td>{len(self.get_dependencies(node.path))}</td>
                <td>{len(node.referenced_by)}</td>
            </tr>
            ''' for node in self.nodes.values())}
        </table>
    </div>

    <script>
        mermaid.initialize({{ startOnLoad: true, theme: 'default' }});
    </script>
</body>
</html>"""
        return html

    def save_html(self, output_path: Path) -> str:
        """Save HTML visualization to file."""
        html = self.to_html()
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html)
        return str(output_path)


class SDDFramework:
    """Main SDD automation framework."""

    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root).resolve()
        self.config = self._load_config()
        self.specs_dir = self.project_root / self.config.get("paths", {}).get("specs", "specs")
        self.src_dir = self.project_root / self.config.get("paths", {}).get("src", "src")
        self.tests_dir = self.project_root / self.config.get("paths", {}).get("tests", "tests")

        # SDD working directories
        self.sdd_dir = self.project_root / ".sdd"
        self.prompts_dir = self.sdd_dir / "prompts"
        self.logs_dir = self.sdd_dir / "logs"
        self.state_dir = self.sdd_dir / "state"
        self.reports_dir = self.sdd_dir / "reports"

        # Ensure directories exist
        for d in [self.prompts_dir, self.logs_dir, self.state_dir, self.reports_dir]:
            d.mkdir(parents=True, exist_ok=True)

        # Current execution context
        self.logger: Optional[ExecutionLogger] = None
        self.current_metrics: Optional[ExecutionMetrics] = None
        self.current_state: Optional[ExecutionState] = None

    def _load_config(self) -> Dict:
        """Load SDD configuration."""
        config_path = self.project_root / "sdd.config.json"
        default_config = {
            "paths": {"specs": "specs", "src": "src", "tests": "tests"},
            "validation": {
                "coverageThreshold": 80,
                "strictMode": True,
                "validateAfterWave": True,
                "failFast": True
            },
            "execution": {
                "maxParallelTasks": 5,
                "timeoutPerTask": 300,
                "retryFailedTasks": False
            },
            "logging": {
                "level": "INFO",
                "persistLogs": True,
                "generateReports": True
            },
            "git": {
                "autoCommitAfterWave": False,
                "commitPrefix": "[SDD]"
            }
        }
        if config_path.exists():
            with open(config_path) as f:
                user_config = json.load(f)
                # Deep merge user config into defaults
                self._deep_merge(default_config, user_config)
        return default_config

    def _deep_merge(self, base: Dict, override: Dict):
        """Deep merge override into base dict."""
        for key, value in override.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._deep_merge(base[key], value)
            else:
                base[key] = value

    # =========================================================================
    # EXECUTION STATE MANAGEMENT
    # =========================================================================

    def _generate_execution_id(self) -> str:
        """Generate unique execution ID."""
        return datetime.now().strftime("%Y%m%d-%H%M%S")

    def save_state(self, state: ExecutionState):
        """Save execution state for resumption."""
        state.updated_at = datetime.now().isoformat()
        state_file = self.state_dir / f"{state.execution_id}.state.json"
        with open(state_file, "w") as f:
            json.dump(asdict(state), f, indent=2)
        if self.logger:
            self.logger.info("State saved", execution_id=state.execution_id, status=state.status)

    def load_state(self, execution_id: str) -> Optional[ExecutionState]:
        """Load execution state for resumption."""
        state_file = self.state_dir / f"{execution_id}.state.json"
        if not state_file.exists():
            return None
        with open(state_file) as f:
            data = json.load(f)
        return ExecutionState(**data)

    def list_resumable_executions(self) -> List[Dict]:
        """List all resumable executions."""
        executions = []
        for state_file in self.state_dir.glob("*.state.json"):
            with open(state_file) as f:
                data = json.load(f)
            if data.get("can_resume") and data.get("status") not in ["completed", "failed"]:
                executions.append({
                    "execution_id": data["execution_id"],
                    "feature": data["feature_name"],
                    "status": data["status"],
                    "current_wave": data["current_wave"],
                    "updated_at": data["updated_at"]
                })
        return sorted(executions, key=lambda x: x["updated_at"], reverse=True)

    # =========================================================================
    # METRICS & REPORTING
    # =========================================================================

    def count_tests(self) -> int:
        """Count total number of tests in the project."""
        try:
            result = subprocess.run(
                ["npm", "test", "--", "--listTests", "--json"],
                capture_output=True, text=True, cwd=self.project_root, timeout=30
            )
            # Try to parse Jest output
            if result.returncode == 0:
                try:
                    data = json.loads(result.stdout)
                    return len(data) if isinstance(data, list) else 0
                except:
                    pass
            # Fallback: count test files
            return len(list(self.tests_dir.rglob("*.test.ts")))
        except:
            return 0

    def run_tests_with_count(self) -> Tuple[bool, int, str]:
        """Run tests and return (passed, test_count, output)."""
        try:
            result = subprocess.run(
                ["npm", "test"],
                capture_output=True, text=True, cwd=self.project_root, timeout=120
            )
            output = result.stdout + result.stderr
            passed = result.returncode == 0

            # Parse test count from Jest output
            count_match = re.search(r"Tests:\s+(\d+)\s+passed", output)
            test_count = int(count_match.group(1)) if count_match else 0

            return passed, test_count, output
        except subprocess.TimeoutExpired:
            return False, 0, "Test timeout exceeded"
        except Exception as e:
            return False, 0, str(e)

    def generate_report(self, metrics: ExecutionMetrics, format: str = "html") -> str:
        """Generate execution report in HTML or Markdown format."""
        if format == "html":
            return self._generate_html_report(metrics)
        return self._generate_md_report(metrics)

    def _generate_html_report(self, metrics: ExecutionMetrics) -> str:
        """Generate HTML execution report."""
        report_file = self.reports_dir / f"report-{metrics.feature_name}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.html"

        html = f'''<!DOCTYPE html>
<html><head>
<title>SDD Execution Report: {metrics.feature_name}</title>
<style>
:root {{ --bg: #0f172a; --card: #1e293b; --text: #e2e8f0; --green: #22c55e; --red: #ef4444; --blue: #3b82f6; }}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{ font-family: system-ui; background: var(--bg); color: var(--text); padding: 2rem; }}
.container {{ max-width: 900px; margin: 0 auto; }}
h1 {{ color: var(--blue); margin-bottom: 1rem; }}
.card {{ background: var(--card); border-radius: 8px; padding: 1.5rem; margin: 1rem 0; }}
.stats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; }}
.stat {{ text-align: center; }}
.stat-value {{ font-size: 2rem; font-weight: bold; color: var(--blue); }}
.stat-label {{ color: #94a3b8; font-size: 0.9rem; }}
.success {{ color: var(--green); }}
.failed {{ color: var(--red); }}
table {{ width: 100%; border-collapse: collapse; margin-top: 1rem; }}
th, td {{ padding: 0.75rem; text-align: left; border-bottom: 1px solid #334155; }}
th {{ color: var(--blue); }}
.wave-header {{ background: var(--blue); color: white; padding: 0.5rem 1rem; border-radius: 4px; margin-top: 1.5rem; }}
</style>
</head><body>
<div class="container">
<h1>SDD Execution Report</h1>
<p style="color:#94a3b8">Feature: {metrics.feature_name} | Spec: {metrics.spec_path}</p>

<div class="card">
<h3>Summary</h3>
<div class="stats">
<div class="stat"><div class="stat-value">{metrics.total_tasks}</div><div class="stat-label">Tasks</div></div>
<div class="stat"><div class="stat-value {'success' if metrics.completed_tasks == metrics.total_tasks else ''}">{metrics.completed_tasks}</div><div class="stat-label">Completed</div></div>
<div class="stat"><div class="stat-value {'failed' if metrics.failed_tasks > 0 else ''}">{metrics.failed_tasks}</div><div class="stat-label">Failed</div></div>
<div class="stat"><div class="stat-value">{round(metrics.total_duration_seconds, 1)}s</div><div class="stat-label">Duration</div></div>
</div>
<div class="stats" style="margin-top:1rem">
<div class="stat"><div class="stat-value">{metrics.total_tests_added}</div><div class="stat-label">Tests Added</div></div>
<div class="stat"><div class="stat-value">{metrics.total_files_created}</div><div class="stat-label">Files Created</div></div>
<div class="stat"><div class="stat-value">{metrics.total_lines_of_code}</div><div class="stat-label">Lines of Code</div></div>
<div class="stat"><div class="stat-value {'success' if metrics.final_validation_passed else 'failed'}">{'PASS' if metrics.final_validation_passed else 'FAIL'}</div><div class="stat-label">Validation</div></div>
</div>
</div>

<div class="card">
<h3>Timeline</h3>
<p>Started: {metrics.start_time}</p>
<p>Ended: {metrics.end_time}</p>
</div>
'''
        # Add wave details
        for wave in metrics.waves:
            html += f'''
<div class="wave-header">Wave {wave.wave_number} ({len(wave.tasks)} tasks, {round(wave.duration_seconds, 1)}s)</div>
<div class="card">
<table>
<tr><th>Task</th><th>Status</th><th>Duration</th><th>Tests</th><th>Files</th></tr>
'''
            for task in wave.tasks:
                status_class = "success" if task.status == "completed" else "failed"
                html += f'''<tr>
<td>{task.task_id}: {task.task_name}</td>
<td class="{status_class}">{task.status.upper()}</td>
<td>{round(task.duration_seconds, 1)}s</td>
<td>{task.tests_added}</td>
<td>{len(task.files_created)}</td>
</tr>'''
            html += "</table></div>"

        html += '''
</div></body></html>'''

        with open(report_file, "w") as f:
            f.write(html)
        return str(report_file)

    def _generate_md_report(self, metrics: ExecutionMetrics) -> str:
        """Generate Markdown execution report."""
        report_file = self.reports_dir / f"report-{metrics.feature_name}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.md"

        md = f'''# SDD Execution Report: {metrics.feature_name}

**Spec:** `{metrics.spec_path}`
**Started:** {metrics.start_time}
**Duration:** {round(metrics.total_duration_seconds, 1)} seconds

## Summary

| Metric | Value |
|--------|-------|
| Total Tasks | {metrics.total_tasks} |
| Completed | {metrics.completed_tasks} |
| Failed | {metrics.failed_tasks} |
| Tests Added | {metrics.total_tests_added} |
| Files Created | {metrics.total_files_created} |
| Validation | {"PASS" if metrics.final_validation_passed else "FAIL"} |

## Waves
'''
        for wave in metrics.waves:
            md += f'''
### Wave {wave.wave_number}
- Duration: {round(wave.duration_seconds, 1)}s
- Tests before: {wave.tests_before} → after: {wave.tests_after} (+{wave.tests_after - wave.tests_before})
- Validation: {"PASS" if wave.validation_passed else "FAIL"}

| Task | Status | Duration | Tests |
|------|--------|----------|-------|
'''
            for task in wave.tasks:
                md += f"| {task.task_id}: {task.task_name} | {task.status} | {round(task.duration_seconds, 1)}s | {task.tests_added} |\n"

        md += f'''
---
Generated: {datetime.now().isoformat()}
'''
        with open(report_file, "w") as f:
            f.write(md)
        return str(report_file)

    # =========================================================================
    # WAVE VALIDATION
    # =========================================================================

    def validate_after_wave(self, wave_number: int) -> Tuple[bool, str]:
        """Run validation after a wave completes."""
        if not self.config.get("validation", {}).get("validateAfterWave", True):
            return True, "Validation skipped (disabled in config)"

        if self.logger:
            self.logger.info(f"Running validation after wave {wave_number}")

        passed, test_count, output = self.run_tests_with_count()

        if self.logger:
            if passed:
                self.logger.success(f"Wave {wave_number} validation passed", tests=test_count)
            else:
                self.logger.error(f"Wave {wave_number} validation failed", output=output[:500])

        return passed, output

    # =========================================================================
    # EXECUTION LIFECYCLE
    # =========================================================================

    def start_execution(self, feature_name: str, spec_path: str) -> str:
        """Start a new execution with logging and state tracking."""
        execution_id = self._generate_execution_id()

        # Initialize logger
        self.logger = ExecutionLogger(self.logs_dir, execution_id)
        self.logger.info(f"Starting execution: {feature_name}", spec=spec_path)

        # Initialize metrics
        self.current_metrics = ExecutionMetrics(
            feature_name=feature_name,
            spec_path=spec_path,
            start_time=datetime.now().isoformat()
        )

        # Initialize state
        self.current_state = ExecutionState(
            execution_id=execution_id,
            feature_name=feature_name,
            spec_path=spec_path,
            status="in_progress",
            created_at=datetime.now().isoformat()
        )
        self.save_state(self.current_state)

        # Take git snapshot for potential rollback
        self._git_snapshot(f"pre-execution-{execution_id}")

        return execution_id

    def end_execution(self, success: bool = True) -> Dict:
        """End execution and generate reports."""
        if not self.current_metrics or not self.logger:
            return {"error": "No active execution"}

        self.current_metrics.end_time = datetime.now().isoformat()
        self.current_metrics.total_duration_seconds = sum(
            w.duration_seconds for w in self.current_metrics.waves
        )
        self.current_metrics.final_validation_passed = success

        # Update state
        if self.current_state:
            self.current_state.status = "completed" if success else "failed"
            self.current_state.can_resume = False
            self.save_state(self.current_state)

        self.logger.info(
            f"Execution {'completed' if success else 'failed'}",
            duration=self.current_metrics.total_duration_seconds,
            tasks=self.current_metrics.completed_tasks,
            tests=self.current_metrics.total_tests_added
        )

        # Generate reports
        results = {"success": success}
        if self.config.get("logging", {}).get("generateReports", True):
            results["html_report"] = self.generate_report(self.current_metrics, "html")
            results["md_report"] = self.generate_report(self.current_metrics, "md")
            self.logger.info("Reports generated", html=results["html_report"])

        # Generate changelog
        results["changelog"] = self._generate_changelog()

        self.logger.save_json()
        return results

    def start_wave(self, wave_number: int, task_count: int) -> WaveMetrics:
        """Start tracking a wave."""
        _, tests_before, _ = self.run_tests_with_count()

        wave = WaveMetrics(
            wave_number=wave_number,
            start_time=datetime.now().isoformat(),
            tests_before=tests_before
        )
        self.current_metrics.waves.append(wave)

        if self.logger:
            self.logger.info(f"Starting Wave {wave_number}", tasks=task_count)

        if self.current_state:
            self.current_state.current_wave = wave_number
            self.save_state(self.current_state)

        return wave

    def end_wave(self, wave: WaveMetrics, success: bool = True) -> bool:
        """End a wave with validation and optional git commit."""
        wave.end_time = datetime.now().isoformat()
        start = datetime.fromisoformat(wave.start_time)
        end = datetime.fromisoformat(wave.end_time)
        wave.duration_seconds = (end - start).total_seconds()

        # Run validation
        passed, test_count, _ = self.run_tests_with_count()
        wave.tests_after = test_count
        wave.validation_passed = passed

        if self.logger:
            self.logger.info(
                f"Wave {wave.wave_number} ended",
                passed=passed,
                tests_added=wave.tests_after - wave.tests_before,
                duration=wave.duration_seconds
            )

        # Update state
        if self.current_state and passed:
            self.current_state.waves_completed.append(wave.wave_number)
            self.save_state(self.current_state)

        # Git commit if enabled and passed
        if passed and self.config.get("git", {}).get("autoCommitAfterWave", False):
            self._git_commit_wave(wave)

        # Handle failure
        if not passed and self.config.get("validation", {}).get("failFast", True):
            if self.logger:
                self.logger.error(f"Wave {wave.wave_number} validation failed - stopping execution")
            return False

        return passed

    # =========================================================================
    # GIT INTEGRATION
    # =========================================================================

    def _git_snapshot(self, tag: str):
        """Create a git snapshot for potential rollback."""
        try:
            # Check if in git repo
            result = subprocess.run(
                ["git", "rev-parse", "--is-inside-work-tree"],
                capture_output=True, text=True, cwd=self.project_root
            )
            if result.returncode != 0:
                return  # Not a git repo

            # Stash any uncommitted changes with a marker
            subprocess.run(
                ["git", "stash", "push", "-m", f"sdd-snapshot-{tag}"],
                capture_output=True, cwd=self.project_root
            )
            if self.logger:
                self.logger.debug(f"Git snapshot created: {tag}")
        except Exception as e:
            if self.logger:
                self.logger.warn(f"Git snapshot failed: {e}")

    def _git_commit_wave(self, wave: WaveMetrics):
        """Commit changes after a successful wave."""
        try:
            prefix = self.config.get("git", {}).get("commitPrefix", "[SDD]")
            task_names = [t.task_name for t in wave.tasks]
            tests_added = wave.tests_after - wave.tests_before

            message = f"{prefix} Wave {wave.wave_number}: {', '.join(task_names)}\n\n"
            message += f"Tasks completed: {len(wave.tasks)}\n"
            message += f"Tests added: {tests_added}\n"
            message += f"Duration: {round(wave.duration_seconds, 1)}s\n"
            message += f"\n🤖 Generated with SDD Framework"

            # Stage all changes
            subprocess.run(
                ["git", "add", "-A"],
                capture_output=True, cwd=self.project_root
            )

            # Commit
            result = subprocess.run(
                ["git", "commit", "-m", message],
                capture_output=True, text=True, cwd=self.project_root
            )

            if result.returncode == 0 and self.logger:
                self.logger.success(f"Git commit: Wave {wave.wave_number}")

        except Exception as e:
            if self.logger:
                self.logger.warn(f"Git commit failed: {e}")

    def rollback_wave(self, wave_number: int) -> bool:
        """Rollback changes from a failed wave using git."""
        try:
            # Check for uncommitted changes and reset
            result = subprocess.run(
                ["git", "status", "--porcelain"],
                capture_output=True, text=True, cwd=self.project_root
            )

            if result.stdout.strip():
                # There are uncommitted changes - reset them
                subprocess.run(
                    ["git", "checkout", "--", "."],
                    capture_output=True, cwd=self.project_root
                )

                # Clean untracked files
                subprocess.run(
                    ["git", "clean", "-fd"],
                    capture_output=True, cwd=self.project_root
                )

                if self.logger:
                    self.logger.info(f"Rolled back Wave {wave_number} changes")
                return True

            return False
        except Exception as e:
            if self.logger:
                self.logger.error(f"Rollback failed: {e}")
            return False

    # =========================================================================
    # SPEC COVERAGE TRACKING
    # =========================================================================

    def analyze_spec_coverage(self, spec_path: str) -> Dict:
        """Analyze which requirements from a spec have test coverage."""
        # Parse requirements from spec
        spec_result = self.validate_spec(spec_path)
        requirements = {r.id: {"text": r.text, "covered": False, "test_files": []}
                       for r in spec_result.requirements}

        # Scan test files for @requirement comments
        for test_file in self.tests_dir.rglob("*.test.ts"):
            content = test_file.read_text()

            # Look for @requirement REQ-XXX patterns
            matches = re.findall(r'@requirement\s+(REQ-\d+)', content)
            for req_id in matches:
                if req_id in requirements:
                    requirements[req_id]["covered"] = True
                    requirements[req_id]["test_files"].append(
                        str(test_file.relative_to(self.project_root))
                    )

            # Also look for @spec references
            if spec_path in content or Path(spec_path).name in content:
                # This file references the spec, check for describe blocks
                describes = re.findall(r'describe\([\'"]([^\'"]+)[\'"]', content)
                for desc in describes:
                    # Try to match describe text to requirement
                    for req_id, req in requirements.items():
                        if req_id in desc or any(word in desc.lower() for word in req["text"].lower().split()[:3]):
                            requirements[req_id]["covered"] = True
                            if str(test_file.relative_to(self.project_root)) not in requirements[req_id]["test_files"]:
                                requirements[req_id]["test_files"].append(
                                    str(test_file.relative_to(self.project_root))
                                )

        # Calculate coverage
        total = len(requirements)
        covered = sum(1 for r in requirements.values() if r["covered"])

        return {
            "spec": spec_path,
            "total_requirements": total,
            "covered_requirements": covered,
            "coverage_percent": round((covered / total) * 100, 1) if total > 0 else 0,
            "requirements": requirements
        }

    # =========================================================================
    # CHANGELOG GENERATION
    # =========================================================================

    def _generate_changelog(self) -> str:
        """Generate a changelog from the current execution."""
        if not self.current_metrics:
            return ""

        changelog_file = self.reports_dir / f"changelog-{self.current_state.execution_id}.md"

        lines = [
            f"# Changelog: {self.current_metrics.feature_name}",
            f"",
            f"**Date:** {self.current_metrics.start_time}",
            f"**Spec:** `{self.current_metrics.spec_path}`",
            f"**Duration:** {round(self.current_metrics.total_duration_seconds, 1)}s",
            f"",
            f"## Summary",
            f"",
            f"- Tasks completed: {self.current_metrics.completed_tasks}/{self.current_metrics.total_tasks}",
            f"- Tests added: {self.current_metrics.total_tests_added}",
            f"- Files created: {self.current_metrics.total_files_created}",
            f"- Validation: {'PASSED' if self.current_metrics.final_validation_passed else 'FAILED'}",
            f"",
            f"## Changes by Wave",
            f""
        ]

        for wave in self.current_metrics.waves:
            lines.append(f"### Wave {wave.wave_number}")
            lines.append(f"")
            lines.append(f"**Duration:** {round(wave.duration_seconds, 1)}s | **Tests:** +{wave.tests_after - wave.tests_before}")
            lines.append(f"")
            lines.append(f"| Task | Status | Files |")
            lines.append(f"|------|--------|-------|")

            for task in wave.tasks:
                files = ", ".join(task.files_created[:3])
                if len(task.files_created) > 3:
                    files += f" (+{len(task.files_created) - 3} more)"
                lines.append(f"| {task.task_id}: {task.task_name} | {task.status} | {files or 'N/A'} |")

            lines.append(f"")

        content = "\n".join(lines)
        with open(changelog_file, "w") as f:
            f.write(content)

        return str(changelog_file)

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
            "feature": "feature.template.md",
            "tasks": "tasks.template.md"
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
            "feature": "features",
            "tasks": "tasks"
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

    # =========================================================================
    # AUTOMATIC TASK DECOMPOSITION
    # =========================================================================

    def decompose_spec(self, spec_path: str, output_name: Optional[str] = None) -> Dict:
        """
        Automatically decompose a spec into parallelizable tasks.
        Generates a prompt for Claude to analyze and create task breakdown.
        """
        path = Path(spec_path)
        if not path.exists():
            raise FileNotFoundError(f"Spec file not found: {spec_path}")

        # Read the spec content
        with open(path) as f:
            spec_content = f.read()

        # Determine output name
        if not output_name:
            output_name = path.stem

        # Load the decomposition template
        template_path = Path(__file__).parent.parent / "prompts" / "decompose.template.md"
        if not template_path.exists():
            # Fallback to inline template
            template = self._get_decompose_template()
        else:
            with open(template_path) as f:
                template = f.read()

        # Get feature name from spec
        feature_name = self._extract_feature_name(spec_content, output_name)
        feature_id = feature_name.upper().replace(" ", "_").replace("-", "_")[:10]

        # Fill in the template
        from datetime import datetime
        prompt = template.replace("{{SPEC_CONTENT}}", spec_content)
        prompt = prompt.replace("{{FEATURE_NAME}}", feature_name)
        prompt = prompt.replace("{{FEATURE_ID}}", feature_id)
        prompt = prompt.replace("{{DATE}}", datetime.now().strftime("%Y-%m-%d"))
        prompt = prompt.replace("{{SPEC_PATH}}", spec_path)

        # Save the decomposition prompt
        prompt_dir = self.project_root / ".sdd" / "prompts"
        prompt_dir.mkdir(parents=True, exist_ok=True)
        prompt_file = prompt_dir / f"decompose-{output_name}.md"
        with open(prompt_file, "w") as f:
            f.write(prompt)

        # Define where the output should go
        output_dir = self.specs_dir / "tasks"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{output_name}.tasks.md"

        return {
            "success": True,
            "prompt_file": str(prompt_file),
            "output_file": str(output_file),
            "feature_name": feature_name,
            "instructions": f"""
To decompose this spec into tasks:

1. Run Claude Code with:
   claude 'Read {prompt_file} and generate the task breakdown. Save the output to {output_file}'

2. Or manually:
   - Read the prompt at {prompt_file}
   - Generate tasks following the format
   - Save to {output_file}

3. Then orchestrate:
   python sdd.py orchestrate {output_file}
"""
        }

    def _extract_feature_name(self, content: str, fallback: str) -> str:
        """Extract feature name from spec content."""
        # Try to find the title
        title_match = re.search(r'^#\s+(.+?)(?:\s+Specification)?$', content, re.MULTILINE)
        if title_match:
            return title_match.group(1).strip()
        return fallback.replace("-", " ").replace("_", " ").title()

    def _get_decompose_template(self) -> str:
        """Inline decomposition template as fallback."""
        return """# Automatic Task Decomposition

Analyze this specification and decompose it into parallelizable tasks.

## Specification

{{SPEC_CONTENT}}

## Instructions

1. Identify all components (models, services, APIs, tests)
2. Determine dependencies between them
3. Group into waves for parallel execution
4. Generate a task breakdown file

Output a markdown file with:
- Task definitions (TASK-001, TASK-002, etc.)
- Dependencies for each task
- Acceptance criteria
- Output files
- Execution waves
"""

    def auto_decompose_and_execute(self, spec_path: str, dry_run: bool = False) -> Dict:
        """
        Generate a complete orchestration prompt that:
        1. Analyzes the spec
        2. Creates task breakdown
        3. Executes tasks in parallel

        This is the "fully automatic" mode.
        """
        path = Path(spec_path)
        if not path.exists():
            raise FileNotFoundError(f"Spec file not found: {spec_path}")

        with open(path) as f:
            spec_content = f.read()

        feature_name = self._extract_feature_name(spec_content, path.stem)

        # Find related specs (e.g., model specs for API)
        related_specs = self._find_related_specs(spec_path)

        # Check for existing implementation
        existing_files = self._check_existing_implementation(path.stem, spec_path)

        # Build concise prompt
        prompt = f"""# Auto-Execute: {feature_name}

## Spec
File: `{spec_path}`

## Related Specs
{self._format_related_specs(related_specs)}

## Existing Files
{self._format_existing_files(existing_files)}

## Instructions

1. **Read** the spec file above
2. **Decompose** into tasks:
   - Models (no deps) → Wave 1
   - Services (→ models) → Wave 2
   - APIs (→ services) → Wave 3
   - Tests (→ impl) → with each component

3. **Execute** each wave in PARALLEL:
   - Launch ALL wave tasks simultaneously (multiple Task tool calls in ONE message)
   - Wait for wave completion before next wave
   - Each agent: read spec → write tests → implement → report

4. **Validate**: Run `npm test` then `npm run sdd:check-all`

## Rules
- PARALLEL within waves, SEQUENTIAL between waves
- Test-first for each component
- Fail fast on errors
- Skip existing implementations unless --force

## Output
Save task breakdown to: `specs/tasks/{path.stem}.tasks.md`
Then execute wave by wave.
"""

        # Save prompt
        prompt_dir = self.project_root / ".sdd" / "prompts"
        prompt_dir.mkdir(parents=True, exist_ok=True)
        prompt_file = prompt_dir / f"auto-execute-{path.stem}.md"

        if not dry_run:
            with open(prompt_file, "w") as f:
                f.write(prompt)

        return {
            "prompt_file": str(prompt_file),
            "feature_name": feature_name,
            "spec_path": spec_path,
            "related_specs": related_specs,
            "existing_files": existing_files,
            "dry_run": dry_run
        }

    def _find_related_specs(self, spec_path: str) -> List[str]:
        """Find related spec files (e.g., model specs for an API spec)."""
        related = []
        path = Path(spec_path)

        # If this is an API spec, look for model specs
        if "api" in str(path):
            model_dir = self.specs_dir / "models"
            if model_dir.exists():
                related.extend([str(f.relative_to(self.project_root)) for f in model_dir.glob("*.md")])

        # If this is a feature spec, look for both
        if "feature" in str(path):
            for subdir in ["models", "api"]:
                subdir_path = self.specs_dir / subdir
                if subdir_path.exists():
                    related.extend([str(f.relative_to(self.project_root)) for f in subdir_path.glob("*.md")])

        return related

    def _check_existing_implementation(self, spec_name: str, spec_path: str = None) -> Dict[str, List[str]]:
        """Check if implementation files already exist."""
        existing = {"src": [], "tests": []}
        seen = set()

        # Build search patterns from spec name and spec content
        patterns = self._build_search_patterns(spec_name, spec_path)

        # Key directories to search
        key_dirs = ["models", "services", "api", "routes", "controllers", "handlers"]

        # Search src directory
        if self.src_dir.exists():
            # First check key subdirectories
            for subdir in key_dirs:
                subdir_path = self.src_dir / subdir
                if subdir_path.exists():
                    for f in subdir_path.glob("*"):
                        if f.is_file():
                            rel_path = str(f.relative_to(self.project_root))
                            if rel_path not in seen:
                                existing["src"].append(rel_path)
                                seen.add(rel_path)

            # Then search by patterns
            for pattern in patterns:
                for f in self.src_dir.rglob(f"*{pattern}*"):
                    if f.is_file():
                        rel_path = str(f.relative_to(self.project_root))
                        if rel_path not in seen:
                            existing["src"].append(rel_path)
                            seen.add(rel_path)

        # Check tests directory
        if self.tests_dir.exists():
            for pattern in patterns:
                for f in self.tests_dir.rglob(f"*{pattern}*"):
                    if f.is_file():
                        rel_path = str(f.relative_to(self.project_root))
                        if rel_path not in seen:
                            existing["tests"].append(rel_path)
                            seen.add(rel_path)

        return existing

    def _build_search_patterns(self, spec_name: str, spec_path: str = None) -> List[str]:
        """Build a list of search patterns from spec name and content."""
        patterns = set()

        # Add spec name variations
        patterns.add(spec_name)
        patterns.add(spec_name.replace("-", "_"))
        patterns.add(spec_name.replace("_", "-"))

        # Singular/plural variations
        if spec_name.endswith("s"):
            patterns.add(spec_name[:-1])  # urls -> url
        else:
            patterns.add(spec_name + "s")  # user -> users

        # If spec file exists, extract entity names from content
        if spec_path:
            path = Path(spec_path)
            if not path.is_absolute():
                path = self.project_root / path
            if path.exists():
                with open(path) as f:
                    content = f.read()

                # Find model/entity names (capitalized words after "# " or in schema sections)
                entity_matches = re.findall(r'#\s+(\w+)\s+(?:Model|Specification|Schema)', content)
                for entity in entity_matches:
                    # Convert to different cases
                    patterns.add(entity.lower())
                    patterns.add(self._to_kebab_case(entity))
                    patterns.add(self._to_snake_case(entity))

                # Find interface/type names
                interface_matches = re.findall(r'interface\s+(\w+)|type\s+(\w+)', content)
                for match in interface_matches:
                    entity = match[0] or match[1]
                    patterns.add(entity.lower())
                    patterns.add(self._to_kebab_case(entity))

        return list(patterns)

    def _to_kebab_case(self, name: str) -> str:
        """Convert CamelCase to kebab-case."""
        return re.sub(r'(?<!^)(?=[A-Z])', '-', name).lower()

    def _to_snake_case(self, name: str) -> str:
        """Convert CamelCase to snake_case."""
        return re.sub(r'(?<!^)(?=[A-Z])', '_', name).lower()

    def _format_related_specs(self, specs: List[str]) -> str:
        """Format related specs for prompt."""
        if not specs:
            return "None found"
        return "\n".join([f"- `{s}`" for s in specs])

    def _format_existing_files(self, files: Dict[str, List[str]]) -> str:
        """Format existing files for prompt."""
        all_files = files.get("src", []) + files.get("tests", [])
        if not all_files:
            return "None (fresh implementation)"
        return "\n".join([f"- `{f}` (exists)" for f in all_files])

    # =========================================================================
    # PARALLEL TASK ORCHESTRATION
    # =========================================================================

    def parse_task_file(self, task_file_path: str) -> List[Task]:
        """Parse a task breakdown file and extract all tasks."""
        path = Path(task_file_path)
        if not path.exists():
            raise FileNotFoundError(f"Task file not found: {task_file_path}")

        with open(path) as f:
            content = f.read()

        tasks = []

        # Pattern to match task blocks
        task_pattern = r'### (TASK-\d+):\s*([^\n]+)\n(.*?)(?=### TASK-|\n---\n|## Execution Plan)'

        for match in re.finditer(task_pattern, content, re.DOTALL):
            task_id = match.group(1)
            task_name = match.group(2).strip()
            task_block = match.group(3)

            # Extract properties from the table
            task_type = self._extract_property(task_block, "Type")
            spec_path = self._extract_property(task_block, "Spec")
            deps_str = self._extract_property(task_block, "Dependencies")
            complexity = self._extract_property(task_block, "Estimated Complexity")

            # Parse dependencies
            dependencies = []
            if deps_str and deps_str.lower() != "none":
                dependencies = [d.strip() for d in re.findall(r'TASK-\d+', deps_str)]

            # Extract description
            desc_match = re.search(r'\*\*Description\*\*:\s*([^\n]+)', task_block)
            description = desc_match.group(1).strip() if desc_match else ""

            # Extract acceptance criteria
            criteria = []
            criteria_match = re.search(r'\*\*Acceptance Criteria\*\*:\s*(.*?)(?=\*\*|$)', task_block, re.DOTALL)
            if criteria_match:
                criteria = re.findall(r'- \[.\]\s*(.+)', criteria_match.group(1))

            # Extract output files
            output_files = []
            output_match = re.search(r'\*\*Output Files\*\*:\s*(.*?)(?=\n\n|$)', task_block, re.DOTALL)
            if output_match:
                output_files = re.findall(r'`([^`]+)`', output_match.group(1))

            tasks.append(Task(
                id=task_id,
                name=task_name,
                task_type=task_type,
                spec_path=spec_path,
                dependencies=dependencies,
                complexity=complexity,
                description=description,
                acceptance_criteria=criteria,
                output_files=output_files
            ))

        return tasks

    def _extract_property(self, block: str, prop_name: str) -> str:
        """Extract a property value from a markdown table row."""
        pattern = rf'\*\*{prop_name}\*\*\s*\|\s*([^|\n]+)'
        match = re.search(pattern, block)
        return match.group(1).strip() if match else ""

    def build_execution_plan(self, tasks: List[Task]) -> ExecutionPlan:
        """Build an execution plan with waves of parallel tasks."""
        # Create a map of task dependencies
        task_map = {t.id: t for t in tasks}
        remaining = set(t.id for t in tasks)
        completed = set()
        waves = []
        wave_num = 1

        while remaining:
            # Find tasks whose dependencies are all completed
            ready = []
            for task_id in remaining:
                task = task_map[task_id]
                if all(dep in completed for dep in task.dependencies):
                    ready.append(task)

            if not ready:
                # Circular dependency or missing dependency
                blocked_tasks = [task_map[tid] for tid in remaining]
                for t in blocked_tasks:
                    t.status = TaskStatus.BLOCKED
                raise ValueError(f"Circular or missing dependencies detected. Blocked tasks: {remaining}")

            waves.append(ExecutionWave(wave_number=wave_num, tasks=ready))

            for task in ready:
                remaining.remove(task.id)
                completed.add(task.id)

            wave_num += 1

        # Extract feature name from first task or use default
        feature_name = tasks[0].name.split()[0] if tasks else "Unknown"

        return ExecutionPlan(
            feature_name=feature_name,
            waves=waves,
            total_tasks=len(tasks)
        )

    def generate_agent_prompts(self, plan: ExecutionPlan) -> Dict[str, str]:
        """Generate Claude Code prompts for each task in the plan."""
        prompts = {}

        for wave in plan.waves:
            for task in wave.tasks:
                prompt = self._generate_task_prompt(task)
                task.agent_prompt = prompt
                prompts[task.id] = prompt

        return prompts

    def _generate_task_prompt(self, task: Task) -> str:
        """Generate a detailed prompt for a single task."""
        criteria_list = "\n".join([f"- [ ] {c}" for c in task.acceptance_criteria])
        output_list = "\n".join([f"- `{f}`" for f in task.output_files])

        prompt = f"""# Task: {task.id} - {task.name}

## Type
{task.task_type}

## Specification
Read and follow: `{task.spec_path}`

## Description
{task.description}

## Acceptance Criteria
{criteria_list}

## Output Files
{output_list}

## Instructions

1. Read the specification file: `{task.spec_path}`
2. Generate tests first (if applicable)
3. Implement to pass all tests
4. Validate implementation matches spec
5. Report completion status

## Traceability

Add this header to all generated files:
```typescript
/**
 * @implements {task.spec_path}
 * @task {task.id}
 */
```

## Completion

When done, report:
- Files created/modified
- Tests passing (Y/N)
- Any blockers encountered
"""
        return prompt

    def save_execution_plan(self, plan: ExecutionPlan, output_dir: str = ".sdd/plans") -> str:
        """Save the execution plan to a JSON file."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        plan_data = {
            "feature": plan.feature_name,
            "total_tasks": plan.total_tasks,
            "waves": []
        }

        for wave in plan.waves:
            wave_data = {
                "wave": wave.wave_number,
                "parallel_tasks": len(wave.tasks),
                "tasks": []
            }
            for task in wave.tasks:
                wave_data["tasks"].append({
                    "id": task.id,
                    "name": task.name,
                    "type": task.task_type,
                    "spec": task.spec_path,
                    "dependencies": task.dependencies,
                    "status": task.status.value,
                    "prompt_file": f".sdd/prompts/{task.id.lower()}.md"
                })
            plan_data["waves"].append(wave_data)

        plan_file = output_path / f"{plan.feature_name.lower().replace(' ', '-')}-plan.json"
        with open(plan_file, "w") as f:
            json.dump(plan_data, f, indent=2)

        return str(plan_file)

    def save_agent_prompts(self, plan: ExecutionPlan, output_dir: str = ".sdd/prompts") -> List[str]:
        """Save individual prompt files for each task."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        files_created = []
        for wave in plan.waves:
            for task in wave.tasks:
                prompt_file = output_path / f"{task.id.lower()}.md"
                with open(prompt_file, "w") as f:
                    f.write(task.agent_prompt)
                files_created.append(str(prompt_file))

        return files_created

    def generate_orchestrator_prompt(self, plan: ExecutionPlan) -> str:
        """Generate the master orchestrator prompt for Claude Code."""
        waves_desc = []
        for wave in plan.waves:
            task_list = ", ".join([f"{t.id} ({t.name})" for t in wave.tasks])
            waves_desc.append(f"### Wave {wave.wave_number} ({len(wave.tasks)} parallel tasks)\n{task_list}")

        waves_text = "\n\n".join(waves_desc)

        prompt = f"""# Parallel Task Orchestration: {plan.feature_name}

## Overview
This feature has been decomposed into {plan.total_tasks} tasks organized in {len(plan.waves)} waves.
Tasks within each wave can be executed **in parallel** using the Task tool.

## Execution Waves

{waves_text}

## Execution Instructions

For each wave, launch ALL tasks in parallel using multiple Task tool calls in a SINGLE message.

### Wave Execution Template

For Wave N, send a message like:
```
I'm executing Wave N with {len(tasks)} parallel agents:

<Task tool call for TASK-XXX>
<Task tool call for TASK-YYY>
<Task tool call for TASK-ZZZ>
```

### Agent Prompts

Each task has a dedicated prompt file:
- `.sdd/prompts/task-001.md`
- `.sdd/prompts/task-002.md`
- etc.

### Important Rules

1. **WAIT** for all tasks in a wave to complete before starting the next wave
2. **PARALLEL**: Launch all tasks in a wave simultaneously (single message, multiple Task calls)
3. **DEPENDENCIES**: Tasks in later waves depend on earlier waves completing
4. **FAILURE HANDLING**: If any task fails, do NOT proceed with dependent tasks

### Progress Tracking

After each wave completes, report:
- Tasks completed: X/{plan.total_tasks}
- Tasks failed: Y
- Next wave: Z

## Begin Execution

Start with Wave 1. Read each task's prompt file and launch the agents in parallel.
"""
        return prompt

    def orchestrate(self, task_file_path: str) -> Dict:
        """Main orchestration entry point - parses tasks and generates execution plan."""
        # Parse tasks
        tasks = self.parse_task_file(task_file_path)

        # Build execution plan
        plan = self.build_execution_plan(tasks)

        # Generate prompts for each task
        self.generate_agent_prompts(plan)

        # Save everything
        plan_file = self.save_execution_plan(plan)
        prompt_files = self.save_agent_prompts(plan)

        # Generate orchestrator prompt
        orchestrator_prompt = self.generate_orchestrator_prompt(plan)
        orchestrator_file = Path(".sdd/prompts/orchestrator.md")
        orchestrator_file.parent.mkdir(parents=True, exist_ok=True)
        with open(orchestrator_file, "w") as f:
            f.write(orchestrator_prompt)

        return {
            "success": True,
            "plan_file": plan_file,
            "prompt_files": prompt_files,
            "orchestrator_file": str(orchestrator_file),
            "summary": {
                "total_tasks": plan.total_tasks,
                "total_waves": len(plan.waves),
                "max_parallelism": max(len(w.tasks) for w in plan.waves),
                "waves": [
                    {
                        "wave": w.wave_number,
                        "tasks": [t.id for t in w.tasks]
                    }
                    for w in plan.waves
                ]
            }
        }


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
    new_parser.add_argument("type", choices=["model", "api", "feature", "tasks"])
    new_parser.add_argument("name", help="Name of the spec")

    # decompose command
    decompose_parser = subparsers.add_parser("decompose", help="Auto-decompose a spec into parallelizable tasks")
    decompose_parser.add_argument("spec", help="Path to spec file to decompose")
    decompose_parser.add_argument("--name", help="Output name (default: spec filename)")

    # auto-execute command
    auto_parser = subparsers.add_parser("auto-execute", help="Fully automatic: decompose spec and execute in parallel")
    auto_parser.add_argument("spec", help="Path to spec file")
    auto_parser.add_argument("--dry-run", action="store_true", help="Preview without generating files")
    auto_parser.add_argument("--force", action="store_true", help="Re-implement even if files exist")

    # orchestrate command
    orch_parser = subparsers.add_parser("orchestrate", help="Parse task file and generate parallel execution plan")
    orch_parser.add_argument("task_file", help="Path to task breakdown file")

    # show-plan command
    plan_parser = subparsers.add_parser("show-plan", help="Display execution plan for a task file")
    plan_parser.add_argument("task_file", help="Path to task breakdown file")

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

    # logs command
    logs_parser = subparsers.add_parser("logs", help="View execution logs")
    logs_parser.add_argument("--execution-id", help="Specific execution ID (default: latest)")
    logs_parser.add_argument("--tail", type=int, default=50, help="Number of lines to show")

    # resume command
    resume_parser = subparsers.add_parser("resume", help="Resume a paused execution")
    resume_parser.add_argument("--execution-id", help="Execution ID to resume (default: latest)")
    resume_parser.add_argument("--list", action="store_true", help="List resumable executions")

    # report command
    report_parser = subparsers.add_parser("report", help="Generate or view execution reports")
    report_parser.add_argument("--execution-id", help="Execution ID (default: latest)")
    report_parser.add_argument("--format", choices=["html", "md"], default="html", help="Report format")
    report_parser.add_argument("--list", action="store_true", help="List available reports")

    # init-config command
    subparsers.add_parser("init-config", help="Create sdd.config.json with defaults")

    # status command
    subparsers.add_parser("status", help="Show SDD project status")

    # spec-coverage command
    coverage_parser = subparsers.add_parser("spec-coverage", help="Analyze requirement coverage for a spec")
    coverage_parser.add_argument("spec", help="Path to spec file")
    coverage_parser.add_argument("--json", action="store_true", help="Output as JSON")

    # rollback command
    rollback_parser = subparsers.add_parser("rollback", help="Rollback uncommitted changes from failed wave")
    rollback_parser.add_argument("--wave", type=int, help="Wave number (for logging)")

    # lint command
    lint_parser = subparsers.add_parser("lint", help="Lint spec files for quality and consistency")
    lint_parser.add_argument("spec", nargs="?", help="Path to spec file (or omit for all)")
    lint_parser.add_argument("--verbose", "-v", action="store_true", help="Show suggestions")
    lint_parser.add_argument("--json", action="store_true", help="Output as JSON")
    lint_parser.add_argument("--strict", action="store_true", help="Treat warnings as errors")

    # lint-all command
    lint_all_parser = subparsers.add_parser("lint-all", help="Lint all specs and show summary")
    lint_all_parser.add_argument("--verbose", "-v", action="store_true", help="Show all issues")
    lint_all_parser.add_argument("--json", action="store_true", help="Output as JSON")
    lint_all_parser.add_argument("--min-score", type=int, default=0, help="Minimum passing score (0-100)")

    # deps command - show dependency graph
    deps_parser = subparsers.add_parser("deps", help="Show spec dependency graph")
    deps_parser.add_argument("--html", action="store_true", help="Generate HTML visualization")
    deps_parser.add_argument("--json", action="store_true", help="Output as JSON")
    deps_parser.add_argument("--mermaid", action="store_true", help="Output Mermaid diagram syntax")

    # impact command - analyze impact of changing a spec
    impact_parser = subparsers.add_parser("impact", help="Analyze impact of changing a spec")
    impact_parser.add_argument("spec", help="Path to spec file to analyze")
    impact_parser.add_argument("--json", action="store_true", help="Output as JSON")

    # waves command - show optimal execution order
    waves_parser = subparsers.add_parser("waves", help="Show optimal execution order for specs")
    waves_parser.add_argument("--json", action="store_true", help="Output as JSON")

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

    elif args.command == "decompose":
        try:
            result = sdd.decompose_spec(args.spec, args.name)
            print("\n" + "=" * 60)
            print("SPEC DECOMPOSITION")
            print("=" * 60)
            print(f"\nFeature: {result['feature_name']}")
            print(f"Prompt: {result['prompt_file']}")
            print(f"Output: {result['output_file']}")
            print(result['instructions'])
            print("=" * 60 + "\n")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    elif args.command == "auto-execute":
        try:
            result = sdd.auto_decompose_and_execute(args.spec, dry_run=args.dry_run)
            print("\n" + "=" * 60)
            print("AUTO-EXECUTE" + (" (DRY RUN)" if args.dry_run else ""))
            print("=" * 60)
            print(f"\nSpec: {result['spec_path']}")
            print(f"Feature: {result['feature_name']}")

            if result['related_specs']:
                print(f"\nRelated specs:")
                for s in result['related_specs']:
                    print(f"  - {s}")

            existing = result['existing_files']
            if existing['src'] or existing['tests']:
                print(f"\nExisting files (will skip unless --force):")
                for f in existing['src'] + existing['tests']:
                    print(f"  - {f}")
            else:
                print(f"\nNo existing implementation found.")

            if not args.dry_run:
                print(f"\nPrompt: {result['prompt_file']}")
                print(f"\nRun with Claude Code:")
                print(f"  claude 'Read {result['prompt_file']} and execute'")
            else:
                print(f"\nDry run complete. Use without --dry-run to generate.")
            print("=" * 60 + "\n")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    elif args.command == "orchestrate":
        try:
            result = sdd.orchestrate(args.task_file)
            print("\n" + "=" * 60)
            print("PARALLEL EXECUTION PLAN GENERATED")
            print("=" * 60)
            print(f"\nTask File: {args.task_file}")
            print(f"Total Tasks: {result['summary']['total_tasks']}")
            print(f"Total Waves: {result['summary']['total_waves']}")
            print(f"Max Parallelism: {result['summary']['max_parallelism']} tasks")
            print(f"\nExecution Waves:")
            for wave in result['summary']['waves']:
                print(f"  Wave {wave['wave']}: {', '.join(wave['tasks'])}")
            print(f"\nGenerated Files:")
            print(f"  Plan: {result['plan_file']}")
            print(f"  Orchestrator: {result['orchestrator_file']}")
            print(f"  Task Prompts: {len(result['prompt_files'])} files")
            print(f"\nTo execute, run Claude Code with:")
            print(f"  claude 'Read {result['orchestrator_file']} and execute the parallel tasks'")
            print("=" * 60 + "\n")
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    elif args.command == "show-plan":
        try:
            tasks = sdd.parse_task_file(args.task_file)
            plan = sdd.build_execution_plan(tasks)
            print("\n" + "=" * 60)
            print(f"EXECUTION PLAN: {plan.feature_name}")
            print("=" * 60)
            print(f"\nTotal Tasks: {plan.total_tasks}")
            print(f"Total Waves: {len(plan.waves)}")
            print("\nTask Dependency Graph:")
            print("-" * 40)
            for wave in plan.waves:
                print(f"\n[WAVE {wave.wave_number}] - {len(wave.tasks)} parallel tasks")
                for task in wave.tasks:
                    deps = ", ".join(task.dependencies) if task.dependencies else "none"
                    print(f"  {task.id}: {task.name}")
                    print(f"       Type: {task.task_type} | Deps: {deps}")
            print("\n" + "=" * 60)
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    elif args.command == "logs":
        log_dir = sdd.logs_dir
        if args.execution_id:
            log_file = log_dir / f"execution-{args.execution_id}.log"
        else:
            # Find latest log
            logs = sorted(log_dir.glob("execution-*.log"), key=lambda x: x.stat().st_mtime, reverse=True)
            log_file = logs[0] if logs else None

        if log_file and log_file.exists():
            print(f"\n=== Log: {log_file.name} ===\n")
            with open(log_file) as f:
                lines = f.readlines()
                for line in lines[-args.tail:]:
                    print(line, end="")
        else:
            print("No logs found. Run an execution first.")

    elif args.command == "resume":
        if args.list:
            executions = sdd.list_resumable_executions()
            if executions:
                print("\n=== Resumable Executions ===\n")
                for ex in executions:
                    print(f"  {ex['execution_id']}: {ex['feature']} (wave {ex['current_wave']}, {ex['status']})")
            else:
                print("No resumable executions found.")
        else:
            execution_id = args.execution_id
            if not execution_id:
                executions = sdd.list_resumable_executions()
                if executions:
                    execution_id = executions[0]["execution_id"]
                else:
                    print("No resumable executions found.")
                    sys.exit(1)
            state = sdd.load_state(execution_id)
            if state:
                print(f"\n=== Resuming Execution: {execution_id} ===")
                print(f"Feature: {state.feature_name}")
                print(f"Current Wave: {state.current_wave}")
                print(f"Status: {state.status}")
                print(f"\nTo continue, read the prompt file and execute remaining waves.")
            else:
                print(f"Execution not found: {execution_id}")

    elif args.command == "report":
        if args.list:
            reports = sorted(sdd.reports_dir.glob("report-*.*"), key=lambda x: x.stat().st_mtime, reverse=True)
            if reports:
                print("\n=== Available Reports ===\n")
                for r in reports[:10]:
                    print(f"  {r.name}")
            else:
                print("No reports found.")
        else:
            # Find or generate report
            reports = sorted(sdd.reports_dir.glob(f"report-*.{args.format}"), key=lambda x: x.stat().st_mtime, reverse=True)
            if reports:
                print(f"\nLatest report: {reports[0]}")
                if args.format == "html":
                    print(f"Open in browser: file://{reports[0]}")
            else:
                print("No reports found. Reports are generated after execution.")

    elif args.command == "init-config":
        config_path = sdd.project_root / "sdd.config.json"
        if config_path.exists():
            print(f"Config already exists: {config_path}")
            print("Delete it first if you want to regenerate.")
        else:
            with open(config_path, "w") as f:
                json.dump(sdd.config, f, indent=2)
            print(f"Created: {config_path}")
            print("\nConfiguration options:")
            print("  validation.validateAfterWave: Run tests after each wave")
            print("  validation.failFast: Stop on first failure")
            print("  execution.maxParallelTasks: Max concurrent agents")
            print("  logging.persistLogs: Save execution logs")
            print("  git.autoCommitAfterWave: Commit after each wave")

    elif args.command == "status":
        print("\n" + "=" * 60)
        print("SDD PROJECT STATUS")
        print("=" * 60)

        # Specs
        specs = list(sdd.specs_dir.rglob("*.md"))
        print(f"\nSpecs: {len(specs)} files")
        for subdir in ["models", "api", "features", "tasks"]:
            count = len(list((sdd.specs_dir / subdir).glob("*.md"))) if (sdd.specs_dir / subdir).exists() else 0
            if count > 0:
                print(f"  - {subdir}/: {count}")

        # Tests
        test_files = list(sdd.tests_dir.rglob("*.test.ts"))
        print(f"\nTests: {len(test_files)} files")

        # Recent executions
        executions = sdd.list_resumable_executions()
        if executions:
            print(f"\nResumable executions: {len(executions)}")
            for ex in executions[:3]:
                print(f"  - {ex['feature']} (wave {ex['current_wave']})")

        # Recent logs
        logs = sorted(sdd.logs_dir.glob("execution-*.log"), key=lambda x: x.stat().st_mtime, reverse=True)
        if logs:
            print(f"\nRecent logs: {len(logs)}")
            print(f"  Latest: {logs[0].name}")

        # Config
        config_exists = (sdd.project_root / "sdd.config.json").exists()
        print(f"\nConfig: {'sdd.config.json found' if config_exists else 'using defaults'}")

        print("\n" + "=" * 60)

    elif args.command == "spec-coverage":
        try:
            result = sdd.analyze_spec_coverage(args.spec)

            if args.json:
                print(json.dumps(result, indent=2))
            else:
                print("\n" + "=" * 60)
                print("SPEC COVERAGE ANALYSIS")
                print("=" * 60)
                print(f"\nSpec: {result['spec']}")
                print(f"Coverage: {result['covered_requirements']}/{result['total_requirements']} ({result['coverage_percent']}%)")

                if result['requirements']:
                    print("\nRequirements:")
                    for req_id, req in result['requirements'].items():
                        status = "✓" if req['covered'] else "✗"
                        print(f"  [{status}] {req_id}: {req['text'][:50]}...")
                        if req['test_files']:
                            for tf in req['test_files'][:2]:
                                print(f"       └─ {tf}")

                print("\n" + "=" * 60)
        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    elif args.command == "rollback":
        wave_num = args.wave or 0
        success = sdd.rollback_wave(wave_num)
        if success:
            print(f"✓ Rolled back uncommitted changes" + (f" from wave {wave_num}" if wave_num else ""))
        else:
            print("No uncommitted changes to rollback.")

    elif args.command == "lint":
        try:
            linter = SpecLinter(sdd.specs_dir)

            if args.spec:
                # Lint single spec
                result = linter.lint_spec(args.spec)

                if args.json:
                    print(json.dumps(result.to_dict(), indent=2))
                else:
                    print(linter.format_report(result, verbose=args.verbose))

                # Exit code based on result
                if not result.valid:
                    sys.exit(1)
                if args.strict and result.warnings:
                    print("\n⚠ Strict mode: warnings treated as errors")
                    sys.exit(1)
            else:
                # Lint all specs
                results = linter.lint_all()

                if args.json:
                    output = {k: v.to_dict() for k, v in results.items()}
                    print(json.dumps(output, indent=2))
                else:
                    print("\n" + "=" * 60)
                    print("SPEC LINT SUMMARY")
                    print("=" * 60)

                    passed = sum(1 for r in results.values() if r.valid)
                    total = len(results)
                    avg_score = sum(r.score for r in results.values()) // total if total else 0

                    print(f"\nSpecs: {passed}/{total} passed")
                    print(f"Average Score: {avg_score}/100")
                    print()

                    for path, result in results.items():
                        status = "PASS" if result.valid else "FAIL"
                        name = Path(path).name
                        print(f"  [{status}] {name} (score: {result.score})")
                        if not result.valid and args.verbose:
                            for e in result.errors[:3]:
                                print(f"         ✗ {e.message}")

                    print("\n" + "=" * 60)

                    if passed < total:
                        sys.exit(1)

        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    elif args.command == "lint-all":
        try:
            linter = SpecLinter(sdd.specs_dir)
            results = linter.lint_all()

            if args.json:
                output = {
                    "summary": {
                        "total": len(results),
                        "passed": sum(1 for r in results.values() if r.valid and r.score >= args.min_score),
                        "failed": sum(1 for r in results.values() if not r.valid or r.score < args.min_score),
                        "average_score": sum(r.score for r in results.values()) // len(results) if results else 0,
                        "min_score_threshold": args.min_score
                    },
                    "specs": {k: v.to_dict() for k, v in results.items()}
                }
                print(json.dumps(output, indent=2))
            else:
                print("\n" + "=" * 60)
                print("COMPREHENSIVE SPEC LINT REPORT")
                print("=" * 60)

                passed = sum(1 for r in results.values() if r.valid and r.score >= args.min_score)
                failed = len(results) - passed
                avg_score = sum(r.score for r in results.values()) // len(results) if results else 0

                print(f"\n📊 Summary:")
                print(f"   Total Specs: {len(results)}")
                print(f"   Passed: {passed}")
                print(f"   Failed: {failed}")
                print(f"   Average Score: {avg_score}/100")
                if args.min_score > 0:
                    print(f"   Min Score Threshold: {args.min_score}")
                print()

                # Group by status
                failing = [(p, r) for p, r in results.items() if not r.valid or r.score < args.min_score]
                passing = [(p, r) for p, r in results.items() if r.valid and r.score >= args.min_score]

                if failing:
                    print("❌ Failing Specs:")
                    for path, result in sorted(failing, key=lambda x: x[1].score):
                        name = Path(path).name
                        print(f"\n   {name} (score: {result.score})")
                        if args.verbose:
                            for e in result.errors:
                                print(f"      ✗ [{e.code}] {e.message}")
                            for w in result.warnings[:3]:
                                print(f"      ⚠ [{w.code}] {w.message}")
                    print()

                if passing:
                    print("✅ Passing Specs:")
                    for path, result in sorted(passing, key=lambda x: -x[1].score):
                        name = Path(path).name
                        print(f"   {name} (score: {result.score})")
                    print()

                # Overall health indicator
                health = "🟢 Healthy" if failed == 0 and avg_score >= 80 else \
                         "🟡 Needs Attention" if failed <= 2 or avg_score >= 60 else \
                         "🔴 Critical"
                print(f"Overall Health: {health}")
                print("\n" + "=" * 60)

                if failed > 0:
                    sys.exit(1)

        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    elif args.command == "deps":
        try:
            graph = DependencyGraph(sdd.specs_dir)

            if args.json:
                output = {
                    "nodes": {p: n.to_dict() for p, n in graph.nodes.items()},
                    "edges": [{"from": e.from_spec, "to": e.to_spec, "type": e.edge_type} for e in graph.edges],
                    "waves": [[Path(p).stem for p in w] for w in graph.get_execution_order()],
                    "cycles": graph.detect_circular_dependencies()
                }
                print(json.dumps(output, indent=2))
            elif args.mermaid:
                print(graph.to_mermaid())
            elif args.html:
                output_path = sdd.reports_dir / "dependency-graph.html"
                saved = graph.save_html(output_path)
                print(f"✓ Dependency graph saved to: {saved}")
                print(f"  Open in browser: file://{saved}")
            else:
                print(graph.to_ascii())

        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    elif args.command == "impact":
        try:
            graph = DependencyGraph(sdd.specs_dir)

            # Find the spec path
            spec_path = args.spec
            if not Path(spec_path).exists():
                # Try to find it in specs dir
                matches = list(sdd.specs_dir.rglob(f"*{args.spec}*"))
                if matches:
                    spec_path = str(matches[0])
                else:
                    print(f"Error: Spec not found: {args.spec}")
                    sys.exit(1)

            analysis = graph.get_impact_analysis(spec_path)

            if args.json:
                print(json.dumps(analysis, indent=2))
            else:
                print("\n" + "=" * 60)
                print("IMPACT ANALYSIS")
                print("=" * 60)
                print(f"\nSpec: {Path(spec_path).name}")
                print(f"Risk Level: {analysis['risk_level'].upper()}")
                print(f"Total Affected: {analysis['total_impact']} specs")
                print()

                if analysis['direct_dependents']:
                    print("Direct Dependents:")
                    for dep in analysis['direct_dependents']:
                        print(f"  → {Path(dep).name}")
                else:
                    print("Direct Dependents: None")
                print()

                if analysis['all_affected']:
                    print("All Affected Specs (cascade):")
                    for dep in analysis['all_affected']:
                        print(f"  • {Path(dep).name}")
                print()

                # Risk assessment
                if analysis['risk_level'] == 'high':
                    print("⚠️  HIGH RISK: Changes will affect many specs")
                    print("   Consider breaking this change into smaller parts")
                elif analysis['risk_level'] == 'medium':
                    print("⚡ MEDIUM RISK: Some specs will need updates")
                else:
                    print("✅ LOW RISK: Limited impact")

                print("\n" + "=" * 60)

        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)

    elif args.command == "waves":
        try:
            graph = DependencyGraph(sdd.specs_dir)
            waves = graph.get_execution_order()
            cycles = graph.detect_circular_dependencies()

            if args.json:
                output = {
                    "total_specs": len(graph.nodes),
                    "total_waves": len(waves),
                    "waves": [
                        {
                            "wave": i + 1,
                            "specs": [Path(p).stem for p in wave],
                            "parallelism": len(wave)
                        }
                        for i, wave in enumerate(waves)
                    ],
                    "max_parallelism": max(len(w) for w in waves) if waves else 0,
                    "circular_dependencies": len(cycles)
                }
                print(json.dumps(output, indent=2))
            else:
                print("\n" + "=" * 60)
                print("EXECUTION WAVES")
                print("=" * 60)
                print(f"\nTotal Specs: {len(graph.nodes)}")
                print(f"Total Waves: {len(waves)}")
                print(f"Max Parallelism: {max(len(w) for w in waves) if waves else 0} specs")
                print()

                for i, wave in enumerate(waves, 1):
                    wave_names = [Path(p).stem for p in wave]
                    print(f"Wave {i} ({len(wave)} parallel):")
                    for name in wave_names:
                        print(f"  • {name}")
                    print()

                if cycles:
                    print("⚠️  WARNING: Circular dependencies detected!")
                    print("   Some specs may need manual ordering.")
                    for cycle in cycles[:3]:
                        cycle_names = [Path(p).stem for p in cycle]
                        print(f"   {' → '.join(cycle_names)}")
                else:
                    print("✓ No circular dependencies")

                print("\n" + "=" * 60)

        except Exception as e:
            print(f"Error: {e}")
            sys.exit(1)


if __name__ == "__main__":
    main()
