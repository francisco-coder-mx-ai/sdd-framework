# Changelog

All notable changes to the SDD Framework are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.7.0] - 2026-01-09

### Added
- **Shell Completion** - Tab completion for bash, zsh, and fish via `sdd completion <shell>`
- **PyPI Package** - Install via `pip install sdd-framework`
- **GitLab CI Configuration** - Full CI/CD pipeline with coverage reporting
- **Coverage Reporting** - pytest-cov integration with Cobertura XML output
- **Shared Test Utilities** - `test_utils.py` with `TestResult`, `create_test_project()` helpers
- **Makefile** - Development commands (`make test`, `make build`, etc.)
- **Structured Logging** - New logging module with CI-friendly formatters
- **CONTRIBUTING.md** - Contribution guidelines
- **Configurable Thresholds** - Impact and CI thresholds via `sdd.config.json`

### Changed
- **Thread-safe MCP Server** - Uses lock-protected context manager for working directory changes
- Reorganized package structure under `src/sdd/`
- Updated installation instructions for pip install
- Unified test result tracking across all test files

### Fixed
- **Thread Safety** - MCP server now safe for concurrent operations on different projects
- **Circular Import** - Fixed `src/sdd/__init__.py` using importlib to load bundled module
- **CWD Restoration** - All tests now use try/finally to restore working directory
- Removed 15 direct `os.chdir()` calls in MCP server
- Replaced bare `except:` with `except Exception:`
- Fixed unused exception variables in error handlers

## [1.6.1] - 2026-01-09

### Added
- URL Shortener E2E integration test (11 phases, 56 checks)
- Simulates complete Claude workflow using MCP tools

## [1.6.0] - 2026-01-09

### Added
- **MCP Server** for Claude and AI assistant integration
  - 14 tools exposing all SDD functionality via Model Context Protocol
  - Structured Pydantic responses for type safety
  - Support for stdio transport
  - Comprehensive documentation and examples
- **76 automated tests** for MCP server
  - 21 functional tests
  - 35 adversarial/edge case tests
  - 20 critical gap tests (integration, accuracy validation)

### Fixed
- `sdd_trace` now correctly accesses `file_path` attribute (was `file`)
- `sdd_impact` now uses absolute paths for dependency lookup
- `sdd_generate_impl` handles missing test_path parameter with auto-detection

### MCP Tools
| Tool | Description |
|------|-------------|
| `sdd_init` | Initialize SDD in a project |
| `sdd_status` | Get project status |
| `sdd_new_spec` | Create spec from template |
| `sdd_lint` | Lint a single spec |
| `sdd_lint_all` | Lint all specs |
| `sdd_deps` | Show dependency graph |
| `sdd_waves` | Calculate execution waves |
| `sdd_impact` | Analyze change impact |
| `sdd_trace` | Trace requirements |
| `sdd_decompose` | Decompose spec to tasks |
| `sdd_generate_tests` | Generate test prompt |
| `sdd_generate_impl` | Generate implementation prompt |
| `sdd_ci_check` | Run CI checks |
| `sdd_validate` | Validate implementation |

## [1.5.1] - 2026-01-09

### Fixed
- State file corruption crashes (`list_resumable_executions()`, `load_state()`)
- Config null value crashes in `_detect_test_runner()`
- `.sdd` as file crash (now checks `is_dir()`)
- Permission denied crash on mkdir
- Binary file crash in `lint_spec()` (catches `UnicodeDecodeError`)
- Validate directory crash (checks if arg is directory)
- Concurrent execution ID collision (added random suffix)

### Changed
- Improved error messages throughout
- Added comprehensive edge case test suite (35 tests)

## [1.5.0] - 2026-01-09

### Added
- `init` command for full project scaffolding
- Configurable test runner support (npm/Jest, pytest, go test, cargo test)
- Auto-detection of test runner based on project files
- Comprehensive regression test suite (46 tests)
- `sdd.config.json` support for `testing.runner` override

### Fixed
- Command reference mismatches (`history` -> `logs`, `validate` -> `validate-spec`)
- Template path construction in `new_spec()`
- Status command test counting (uses `_get_test_patterns()`)

## [1.4.0] - 2026-01-09

### Added
- **Watch Mode** for real-time spec monitoring
  - `watch` command with file system watching
  - Polling fallback for environments without native watching
  - Configurable debounce interval
  - Selective checks (`--lint-only`, `--deps-only`, `--trace-only`)
  - Auto-open HTML reports on failures (`--open`)

### Commands
| Command | Description |
|---------|-------------|
| `watch` | Watch specs for changes |
| `watch --lint-only` | Only lint checks |
| `watch --open` | Auto-open reports |

## [1.3.0] - 2026-01-09

### Added
- **CI/CD Integration Kit**
  - `ci-check` command with configurable thresholds
  - `ci-setup` command for generating CI configurations
  - GitHub Actions workflow template
  - GitLab CI configuration template
  - Pre-commit hook configuration
  - JSON and JUnit XML output formats
  - Exit codes for CI systems (0-6)

### Commands
| Command | Description |
|---------|-------------|
| `ci-check` | Run all CI checks |
| `ci-setup` | Generate CI config files |

## [1.2.0] - 2026-01-09

### Added
- **Requirement Traceability Matrix**
  - `trace` command for single spec tracing
  - `trace-all` command for project-wide tracing
  - `orphans` command for finding untraced code
  - Multi-format output (ASCII, HTML, JSON, Markdown)
  - Test and implementation reference detection
  - Coverage percentage calculation

### Annotation Formats
```typescript
// In tests
/** @spec specs/api/users.md */
/** @requirement REQ-001 */

// In implementation
/** @implements REQ-001 */
```

## [1.1.0] - 2025-01-09

### Added
- **Spec Linting** with 15 quality rules
  - Structure validation (sections, tables)
  - Language checking (ambiguous words)
  - Requirement ID validation
  - Cross-reference verification
- **Dependency Graph** visualization
  - ASCII, HTML (Mermaid), JSON output
  - Circular dependency detection
- **Impact Analysis** for change assessment
- **Wave Execution** ordering using topological sort

## [1.0.0] - 2025-01-09

### Added
- Initial release
- Task decomposition from specs
- Auto-execute with Claude Code
- Coverage tracking
- Spec templates (API, Model, Feature)
- `CLAUDE.md` AI assistant instructions
- Basic project structure
