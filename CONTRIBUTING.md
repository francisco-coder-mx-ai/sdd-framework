# Contributing to SDD Framework

Thank you for your interest in contributing to the SDD Framework!

## Development Setup

### Prerequisites

- Python 3.8+ for core functionality
- Python 3.10+ for MCP server development
- Git

### Installation

```bash
# Clone the repository
git clone https://github.com/akercito/sdd-framework.git
cd sdd-framework

# Install in development mode with all dependencies
make install-dev

# Or manually
pip install -e ".[dev]"

# For MCP server development (Python 3.10+)
pip install -e ".[mcp]"
```

### Running Tests

```bash
# Run all core tests
make test-core

# Run MCP server tests (requires Python 3.10+)
make test-mcp

# Run all tests
make test-all

# Quick smoke test
make test-quick
```

## Code Style

### Formatting

We use Black for code formatting:

```bash
# Format all files
make format

# Check formatting without changing files
make format-check
```

### Linting

We use Ruff for linting:

```bash
make lint
```

### Type Checking

```bash
make typecheck
```

## Project Structure

```
sdd-framework/
├── src/sdd/               # Package source (wrapper)
├── templates/scripts/
│   ├── sdd.py             # Main framework (7300+ lines)
│   ├── test_sdd.py        # Core tests
│   └── test_edge_cases.py # Edge case tests
├── mcp-server/
│   ├── sdd_mcp_server.py  # MCP server
│   └── tests/             # MCP tests
├── examples/              # Example projects
├── .github/workflows/     # CI/CD
└── docs/                  # Documentation
```

## Making Changes

### 1. Create a Branch

```bash
git checkout -b feature/your-feature-name
```

### 2. Make Your Changes

- Keep changes focused and atomic
- Follow existing code style
- Add tests for new functionality
- Update documentation as needed

### 3. Run Tests

```bash
make test-all
make check  # Run all quality checks
```

### 4. Commit

We use conventional commits:

```bash
git commit -m "feat: add new feature"
git commit -m "fix: resolve issue with X"
git commit -m "docs: update README"
git commit -m "test: add tests for Y"
git commit -m "refactor: improve Z"
```

### 5. Push and Create PR

```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub/GitLab.

## Testing Guidelines

### Test Categories

1. **Unit Tests** (`test_sdd.py`)
   - Test individual functions/classes
   - Fast execution
   - No external dependencies

2. **Edge Case Tests** (`test_edge_cases.py`)
   - Test boundary conditions
   - Test error handling
   - Test robustness

3. **MCP Tests** (`mcp-server/tests/`)
   - Test MCP tool functions
   - Test integration with framework
   - Test error responses

4. **E2E Tests** (`test_url_shortener_e2e.py`)
   - Test full workflows
   - Test realistic scenarios

### Writing Tests

```python
def test_feature_does_something():
    """Test that feature does something specific."""
    # Arrange
    sdd = SDDFramework()

    # Act
    result = sdd.some_method()

    # Assert
    assert result.success == True
    assert "expected" in result.output
```

## Architecture

### Core Components

- **SDDFramework**: Main framework class
- **SpecLinter**: Validates spec quality
- **DependencyGraph**: Analyzes spec relationships
- **RequirementTracer**: Tracks requirements to tests/impl

### MCP Server

The MCP server exposes framework functionality via the Model Context Protocol:

- Uses FastMCP for server implementation
- Pydantic models for structured responses
- Thread-safe working directory handling

### Thread Safety

The MCP server uses a thread-safe context manager for working directory changes:

```python
from contextlib import contextmanager
import threading

_cwd_lock = threading.Lock()

@contextmanager
def working_directory(path: str):
    with _cwd_lock:
        original = os.getcwd()
        try:
            os.chdir(path)
            yield
        finally:
            os.chdir(original)
```

## Release Process

1. Update version in:
   - `pyproject.toml`
   - `src/sdd/__init__.py`
   - `CHANGELOG.md`

2. Create a git tag:
   ```bash
   git tag -a v1.7.0 -m "Release v1.7.0"
   git push origin v1.7.0
   ```

3. CI/CD will automatically:
   - Run all tests
   - Build the package
   - Publish to PyPI (on tag push)

## Reporting Issues

When reporting issues, please include:

1. Python version (`python --version`)
2. Operating system
3. Steps to reproduce
4. Expected vs actual behavior
5. Any error messages

## Questions?

Open an issue on GitHub or reach out to the maintainers.

Thank you for contributing!
