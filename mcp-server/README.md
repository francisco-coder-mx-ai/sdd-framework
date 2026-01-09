# SDD MCP Server

A Model Context Protocol (MCP) server that exposes the Spec-Driven Development (SDD) framework as tools for AI assistants like Claude.

## Overview

This MCP server provides 14 tools that enable AI assistants to:

- Initialize and manage SDD projects
- Create and validate spec files
- Analyze dependencies between specs
- Trace requirements to tests and implementations
- Generate AI prompts for tests and implementation
- Run CI/CD validation checks

## Requirements

- Python 3.10+
- MCP SDK (`mcp>=1.0.0`)
- Pydantic (`pydantic>=2.0.0`)

## Installation

### Option 1: Install with pip

```bash
cd mcp-server
pip install -e .
```

### Option 2: Install dependencies directly

```bash
pip install mcp pydantic
```

## Configuration

### Claude Code

Add to your Claude Code settings (`~/.config/claude-code/settings.json`):

```json
{
  "mcpServers": {
    "sdd": {
      "command": "python3",
      "args": ["/path/to/sdd-framework/mcp-server/sdd_mcp_server.py"],
      "env": {}
    }
  }
}
```

### Claude Desktop

Add to your Claude Desktop config (`~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "sdd": {
      "command": "python3",
      "args": ["/path/to/sdd-framework/mcp-server/sdd_mcp_server.py"]
    }
  }
}
```

## Available Tools

### Project Management

| Tool | Description |
|------|-------------|
| `sdd_init` | Initialize SDD in a project directory |
| `sdd_status` | Get project status (specs count, tests, config) |

### Spec Management

| Tool | Description |
|------|-------------|
| `sdd_new_spec` | Create a new spec from template (model/api/feature) |
| `sdd_lint` | Lint a single spec file for quality issues |
| `sdd_lint_all` | Lint all specs in the project |

### Dependency Analysis

| Tool | Description |
|------|-------------|
| `sdd_deps` | Show the complete dependency graph |
| `sdd_waves` | Calculate execution waves for parallel implementation |
| `sdd_impact` | Analyze impact of changing a spec |

### Traceability

| Tool | Description |
|------|-------------|
| `sdd_trace` | Trace requirements from spec to tests and implementation |

### Code Generation

| Tool | Description |
|------|-------------|
| `sdd_decompose` | Decompose a spec into implementation tasks |
| `sdd_generate_tests` | Generate AI prompt for tests |
| `sdd_generate_impl` | Generate AI prompt for implementation |

### CI/Validation

| Tool | Description |
|------|-------------|
| `sdd_ci_check` | Run all CI checks (lint, deps, coverage) |
| `sdd_validate` | Validate implementation against a spec |

## Tool Examples

### Initialize a project

```
sdd_init(working_dir="/path/to/project")
```

Creates:
- `specs/` directory with subdirectories
- `.sdd/` state directory
- `specs/OVERVIEW.md` template

### Get project status

```
sdd_status(working_dir="/path/to/project")
```

Returns:
```json
{
  "project_root": "/path/to/project",
  "specs_count": 5,
  "specs_by_type": {"models": 2, "api": 2, "features": 1},
  "tests_count": 10,
  "has_config": true,
  "resumable_executions": 0
}
```

### Create a new spec

```
sdd_new_spec(
  working_dir="/path/to/project",
  spec_type="model",
  name="user"
)
```

Creates `specs/models/user.md` with full template.

### Lint a spec

```
sdd_lint(
  working_dir="/path/to/project",
  spec_path="specs/models/user.md"
)
```

Returns:
```json
{
  "spec_path": "specs/models/user.md",
  "valid": true,
  "score": 85,
  "errors": [],
  "warnings": [{"code": "SPEC-005", "message": "Missing examples section"}]
}
```

### Calculate execution waves

```
sdd_waves(working_dir="/path/to/project")
```

Returns:
```json
{
  "total_specs": 5,
  "total_waves": 3,
  "max_parallelism": 2,
  "waves": [
    {"wave_number": 1, "specs": ["user", "config"], "parallelism": 2},
    {"wave_number": 2, "specs": ["users-api"], "parallelism": 1},
    {"wave_number": 3, "specs": ["auth-feature"], "parallelism": 1}
  ],
  "has_circular": false
}
```

### Trace requirements

```
sdd_trace(
  working_dir="/path/to/project",
  spec_path="specs/api/users.md"
)
```

Returns:
```json
{
  "spec": "specs/api/users.md",
  "requirements": ["REQ-001", "REQ-002", "REQ-003"],
  "test_coverage": {
    "REQ-001": ["tests/test_users.py"],
    "REQ-002": ["tests/test_users.py"],
    "REQ-003": []
  },
  "impl_coverage": {
    "REQ-001": ["src/users.py"],
    "REQ-002": ["src/users.py"],
    "REQ-003": []
  },
  "coverage_percent": 66.7
}
```

### Run CI checks

```
sdd_ci_check(working_dir="/path/to/project", strict=False)
```

Returns:
```json
{
  "passed": true,
  "exit_code": 0,
  "checks": [
    {"name": "lint", "passed": true, "message": "3/3 specs passed (avg score: 82)"},
    {"name": "dependencies", "passed": true, "message": "No circular dependencies"}
  ]
}
```

## Running Tests

```bash
cd mcp-server

# Run directly with Python
python3 tests/test_sdd_mcp_server.py

# Expected output: 21/21 tests passed
```

## Development

### Project Structure

```
mcp-server/
├── sdd_mcp_server.py    # Main MCP server (15 tools)
├── pyproject.toml       # Package configuration
├── README.md            # This file
└── tests/
    └── test_sdd_mcp_server.py  # Comprehensive tests
```

### Adding New Tools

1. Define Pydantic model for output:
```python
class MyOutput(BaseModel):
    field: str = Field(description="Description")
```

2. Create tool function with `@mcp.tool()`:
```python
@mcp.tool()
def sdd_my_tool(working_dir: str, arg: str) -> MyOutput:
    """Tool description."""
    # Implementation
    return MyOutput(field="value")
```

3. Add tests in `test_sdd_mcp_server.py`

## Error Handling

All tools return structured responses even on error:

- Invalid paths return empty/default values
- Missing files return error messages in response
- No tool raises unhandled exceptions

## Known Limitations

### Concurrent Operations

The MCP server uses `os.chdir()` to change to the working directory for each operation. This means:

- **Thread Safety**: Concurrent operations on different projects may interfere with each other in multi-threaded environments
- **Workaround**: For concurrent usage, run separate MCP server instances or serialize operations

This limitation exists because the underlying SDDFramework expects to operate from the project root directory.

### Decompose Tasks

The `sdd_decompose` tool returns an empty `tasks` and `waves` list. This is by design:

- The tool generates a **prompt file** for Claude to analyze the spec
- Claude should read the prompt file and generate the task breakdown
- The generated tasks are saved to `specs/tasks/<name>.tasks.md`

Example workflow:
```bash
# 1. Generate decomposition prompt
sdd_decompose(working_dir, "specs/api/users.md")
# Returns: prompt_file = ".sdd/prompts/decompose-users.md"

# 2. Have Claude read the prompt and generate tasks
# Claude reads .sdd/prompts/decompose-users.md
# Claude creates specs/tasks/users.tasks.md

# 3. Orchestrate the generated tasks
# sdd orchestrate specs/tasks/users.tasks.md
```

## License

MIT License - See LICENSE file in the root directory.
