"""
SDD Framework - Structured Logging

This module provides structured logging capabilities for the SDD Framework,
with support for CI/CD environments, JSON output, and debug modes.
"""

import os
import sys
import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List
from pathlib import Path
from contextlib import contextmanager

from .models import LogLevel, CIConfig


# =============================================================================
# CUSTOM LOG FORMATTER
# =============================================================================

class SDDFormatter(logging.Formatter):
    """Custom formatter with color support and CI-friendly output."""

    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
        'RESET': '\033[0m',
    }

    ICONS = {
        'DEBUG': '[D]',
        'INFO': '[I]',
        'WARNING': '[W]',
        'ERROR': '[E]',
        'CRITICAL': '[!]',
    }

    def __init__(self, use_color: bool = True, use_icons: bool = True):
        super().__init__()
        self.use_color = use_color and sys.stdout.isatty()
        self.use_icons = use_icons

        # Disable colors in CI environments if NO_COLOR is set
        if os.environ.get('NO_COLOR', ''):
            self.use_color = False

    def format(self, record: logging.LogRecord) -> str:
        """Format the log record."""
        timestamp = datetime.fromtimestamp(record.created).strftime('%H:%M:%S')
        level = record.levelname

        # Build the prefix
        if self.use_icons:
            icon = self.ICONS.get(level, '[?]')
        else:
            icon = f'[{level[:4]}]'

        # Apply colors if enabled
        if self.use_color:
            color = self.COLORS.get(level, '')
            reset = self.COLORS['RESET']
            prefix = f'{color}{icon}{reset}'
        else:
            prefix = icon

        # Format the message
        message = record.getMessage()

        # Add extra context if available
        extra = ''
        if hasattr(record, 'task_id') and record.task_id:
            extra = f' [task:{record.task_id}]'
        if hasattr(record, 'spec') and record.spec:
            extra = f' [spec:{record.spec}]'

        return f'{timestamp} {prefix}{extra} {message}'


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging output."""

    def format(self, record: logging.LogRecord) -> str:
        """Format the log record as JSON."""
        log_data = {
            'timestamp': datetime.fromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'message': record.getMessage(),
            'logger': record.name,
        }

        # Add extra fields if available
        for field in ['task_id', 'spec', 'wave', 'duration_ms', 'file', 'line']:
            if hasattr(record, field) and getattr(record, field) is not None:
                log_data[field] = getattr(record, field)

        # Add exception info if present
        if record.exc_info:
            log_data['exception'] = self.formatException(record.exc_info)

        return json.dumps(log_data)


# =============================================================================
# GITHUB ACTIONS FORMATTER
# =============================================================================

class GitHubActionsFormatter(logging.Formatter):
    """Formatter that outputs GitHub Actions workflow commands."""

    def format(self, record: logging.LogRecord) -> str:
        """Format as GitHub Actions workflow commands."""
        message = record.getMessage()

        # Build location parameters
        params = []
        if hasattr(record, 'file') and record.file:
            params.append(f'file={record.file}')
        if hasattr(record, 'line') and record.line:
            params.append(f'line={record.line}')
        if hasattr(record, 'col') and record.col:
            params.append(f'col={record.col}')

        param_str = ','.join(params)
        if param_str:
            param_str = ' ' + param_str

        # Map log levels to GitHub Actions commands
        if record.levelno >= logging.ERROR:
            return f'::error{param_str}::{message}'
        elif record.levelno >= logging.WARNING:
            return f'::warning{param_str}::{message}'
        elif record.levelno == logging.DEBUG:
            return f'::debug::{message}'
        else:
            return message


# =============================================================================
# SDD LOGGER
# =============================================================================

class SDDLogger:
    """
    Main logger class for the SDD Framework.

    Provides a consistent logging interface with support for:
    - Standard console output with colors
    - JSON structured output
    - CI/CD specific formatting (GitHub Actions, GitLab CI)
    - File logging
    - Context managers for task/spec scoping
    """

    def __init__(
        self,
        name: str = 'sdd',
        level: int = logging.INFO,
        config: Optional[CIConfig] = None,
        log_file: Optional[Path] = None,
    ):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)
        self.logger.handlers.clear()

        self.config = config or CIConfig.from_env()
        self._context: Dict[str, Any] = {}

        # Set up handlers based on environment
        self._setup_handlers(log_file)

    def _setup_handlers(self, log_file: Optional[Path] = None):
        """Set up appropriate log handlers."""
        # Console handler
        console_handler = logging.StreamHandler(sys.stdout)

        # Choose formatter based on environment
        if os.environ.get('GITHUB_ACTIONS'):
            formatter = GitHubActionsFormatter()
        elif self.config.output_format == 'json':
            formatter = JSONFormatter()
        else:
            use_color = not self.config.no_color
            formatter = SDDFormatter(use_color=use_color)

        console_handler.setFormatter(formatter)

        # Set level based on config
        if self.config.quiet:
            console_handler.setLevel(logging.WARNING)
        else:
            console_handler.setLevel(logging.DEBUG)

        self.logger.addHandler(console_handler)

        # File handler if specified
        if log_file:
            file_handler = logging.FileHandler(log_file)
            file_handler.setFormatter(JSONFormatter())
            file_handler.setLevel(logging.DEBUG)
            self.logger.addHandler(file_handler)

    def _log(self, level: int, message: str, **kwargs):
        """Internal log method with context injection."""
        # Merge context with kwargs
        extra = {**self._context, **kwargs}
        self.logger.log(level, message, extra=extra)

    def debug(self, message: str, **kwargs):
        """Log a debug message."""
        self._log(logging.DEBUG, message, **kwargs)

    def info(self, message: str, **kwargs):
        """Log an info message."""
        self._log(logging.INFO, message, **kwargs)

    def warning(self, message: str, **kwargs):
        """Log a warning message."""
        self._log(logging.WARNING, message, **kwargs)

    def error(self, message: str, **kwargs):
        """Log an error message."""
        self._log(logging.ERROR, message, **kwargs)

    def critical(self, message: str, **kwargs):
        """Log a critical message."""
        self._log(logging.CRITICAL, message, **kwargs)

    def success(self, message: str, **kwargs):
        """Log a success message (uses INFO level with special formatting)."""
        if hasattr(self.logger.handlers[0].formatter, 'use_color'):
            # Add green checkmark for console output
            message = f'\033[32m✓\033[0m {message}'
        self._log(logging.INFO, message, **kwargs)

    @contextmanager
    def task_context(self, task_id: str, spec: Optional[str] = None):
        """Context manager for task-scoped logging."""
        old_context = self._context.copy()
        self._context['task_id'] = task_id
        if spec:
            self._context['spec'] = spec
        try:
            yield
        finally:
            self._context = old_context

    @contextmanager
    def wave_context(self, wave: int):
        """Context manager for wave-scoped logging."""
        old_context = self._context.copy()
        self._context['wave'] = wave
        try:
            yield
        finally:
            self._context = old_context

    @contextmanager
    def timed(self, operation: str):
        """Context manager that logs operation duration."""
        start = datetime.now()
        self.debug(f'Starting: {operation}')
        try:
            yield
        finally:
            duration = (datetime.now() - start).total_seconds() * 1000
            self.debug(f'Completed: {operation}', duration_ms=int(duration))

    def set_level(self, level: int):
        """Set the logging level."""
        self.logger.setLevel(level)
        for handler in self.logger.handlers:
            handler.setLevel(level)

    def enable_debug(self):
        """Enable debug logging."""
        self.set_level(logging.DEBUG)

    def enable_quiet(self):
        """Enable quiet mode (warnings and errors only)."""
        self.set_level(logging.WARNING)


# =============================================================================
# CI OUTPUT HELPER
# =============================================================================

class CIOutput:
    """CI-friendly output formatter for structured results."""

    def __init__(self, config: Optional[CIConfig] = None, logger: Optional[SDDLogger] = None):
        self.config = config or CIConfig.from_env()
        self.logger = logger or SDDLogger(config=self.config)
        self._annotations: List[Dict] = []

    def print(self, message: str, level: str = "info"):
        """Print message with appropriate formatting."""
        if level == "error":
            self.logger.error(message)
        elif level == "warning":
            self.logger.warning(message)
        elif level == "debug":
            self.logger.debug(message)
        else:
            self.logger.info(message)

    def error(self, message: str, file: str = None, line: int = None, col: int = None):
        """Output error with CI annotation."""
        self.logger.error(message, file=file, line=line, col=col)
        self._annotations.append({
            "type": "error",
            "message": message,
            "file": file,
            "line": line,
            "col": col
        })

    def warning(self, message: str, file: str = None, line: int = None, col: int = None):
        """Output warning with CI annotation."""
        self.logger.warning(message, file=file, line=line, col=col)
        self._annotations.append({
            "type": "warning",
            "message": message,
            "file": file,
            "line": line,
            "col": col
        })

    def start_group(self, name: str):
        """Start a collapsible group (GitHub Actions)."""
        if os.environ.get('GITHUB_ACTIONS'):
            print(f'::group::{name}')
        else:
            self.logger.info(f'=== {name} ===')

    def end_group(self):
        """End a collapsible group (GitHub Actions)."""
        if os.environ.get('GITHUB_ACTIONS'):
            print('::endgroup::')

    def set_output(self, name: str, value: Any):
        """Set an output variable (GitHub Actions)."""
        if os.environ.get('GITHUB_ACTIONS'):
            # Use GITHUB_OUTPUT file for newer versions
            output_file = os.environ.get('GITHUB_OUTPUT')
            if output_file:
                with open(output_file, 'a') as f:
                    f.write(f'{name}={value}\n')
            else:
                print(f'::set-output name={name}::{value}')

    def get_annotations(self) -> List[Dict]:
        """Get all collected annotations."""
        return self._annotations.copy()

    def to_junit_xml(self, test_results: List[Dict]) -> str:
        """Convert results to JUnit XML format for CI systems."""
        lines = ['<?xml version="1.0" encoding="UTF-8"?>']
        lines.append('<testsuites>')

        for suite in test_results:
            name = suite.get('name', 'SDD Tests')
            tests = suite.get('tests', [])
            failures = sum(1 for t in tests if not t.get('passed', True))

            lines.append(f'  <testsuite name="{name}" tests="{len(tests)}" failures="{failures}">')

            for test in tests:
                test_name = test.get('name', 'unknown')
                passed = test.get('passed', True)
                duration = test.get('duration_ms', 0) / 1000

                lines.append(f'    <testcase name="{test_name}" time="{duration:.3f}">')
                if not passed:
                    message = test.get('message', 'Test failed')
                    lines.append(f'      <failure message="{message}"/>')
                lines.append('    </testcase>')

            lines.append('  </testsuite>')

        lines.append('</testsuites>')
        return '\n'.join(lines)


# =============================================================================
# GLOBAL LOGGER INSTANCE
# =============================================================================

# Global logger instance (lazy initialization)
_global_logger: Optional[SDDLogger] = None


def get_logger(name: str = 'sdd') -> SDDLogger:
    """Get or create the global SDD logger."""
    global _global_logger
    if _global_logger is None:
        _global_logger = SDDLogger(name=name)
    return _global_logger


def configure_logging(
    level: int = logging.INFO,
    config: Optional[CIConfig] = None,
    log_file: Optional[Path] = None,
) -> SDDLogger:
    """Configure and return the global logger."""
    global _global_logger
    _global_logger = SDDLogger(
        level=level,
        config=config,
        log_file=log_file,
    )
    return _global_logger
