# =============================================================================
# SDD Framework - Development Makefile
# =============================================================================

.PHONY: help install install-dev install-mcp test test-core test-mcp test-all \
        lint format typecheck build clean publish-test publish docs

# Default Python version
PYTHON ?= python3
PYTEST ?= pytest

# Colors for terminal output
BLUE := \033[34m
GREEN := \033[32m
YELLOW := \033[33m
RED := \033[31m
RESET := \033[0m

help: ## Show this help message
	@echo "$(BLUE)SDD Framework - Development Commands$(RESET)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | \
		awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-20s$(RESET) %s\n", $$1, $$2}'
	@echo ""
	@echo "$(YELLOW)Examples:$(RESET)"
	@echo "  make install        # Install the package"
	@echo "  make test           # Run all tests"
	@echo "  make build          # Build distribution packages"

# =============================================================================
# INSTALLATION
# =============================================================================

install: ## Install the package in development mode
	$(PYTHON) -m pip install -e .

install-dev: ## Install with development dependencies
	$(PYTHON) -m pip install -e ".[dev]"

install-mcp: ## Install with MCP server dependencies (requires Python 3.10+)
	$(PYTHON) -m pip install -e ".[mcp]"

install-all: ## Install with all optional dependencies
	$(PYTHON) -m pip install -e ".[all]"

# =============================================================================
# TESTING
# =============================================================================

test: test-core ## Run core tests (alias for test-core)

test-core: ## Run core functionality tests (Python 3.8+)
	@echo "$(BLUE)Running core functionality tests...$(RESET)"
	$(PYTHON) templates/scripts/test_sdd.py
	@echo "$(BLUE)Running edge case tests...$(RESET)"
	$(PYTHON) templates/scripts/test_edge_cases.py
	@echo "$(GREEN)Core tests passed!$(RESET)"

test-mcp: ## Run MCP server tests (requires Python 3.10+ and mcp package)
	@echo "$(BLUE)Running MCP server tests...$(RESET)"
	$(PYTHON) mcp-server/tests/test_sdd_mcp_server.py
	@echo "$(BLUE)Running adversarial tests...$(RESET)"
	$(PYTHON) mcp-server/tests/test_adversarial.py
	@echo "$(BLUE)Running critical gap tests...$(RESET)"
	$(PYTHON) mcp-server/tests/test_critical_gaps.py
	@echo "$(BLUE)Running E2E integration test...$(RESET)"
	$(PYTHON) mcp-server/tests/test_url_shortener_e2e.py
	@echo "$(GREEN)MCP tests passed!$(RESET)"

test-all: test-core test-mcp ## Run all tests (core + MCP)
	@echo "$(GREEN)All tests passed!$(RESET)"

test-quick: ## Run quick smoke test
	@echo "$(BLUE)Running quick smoke test...$(RESET)"
	$(PYTHON) -c "from sdd import SDDFramework; print('Import OK')"
	$(PYTHON) templates/scripts/sdd.py --help > /dev/null
	@echo "$(GREEN)Smoke test passed!$(RESET)"

# =============================================================================
# CODE QUALITY
# =============================================================================

lint: ## Run linters (ruff)
	@echo "$(BLUE)Running ruff...$(RESET)"
	ruff check .

format: ## Format code with black
	@echo "$(BLUE)Formatting with black...$(RESET)"
	black .

format-check: ## Check code formatting without modifying
	@echo "$(BLUE)Checking formatting...$(RESET)"
	black --check --diff .

typecheck: ## Run type checking with mypy
	@echo "$(BLUE)Running mypy...$(RESET)"
	mypy src/sdd --ignore-missing-imports

check: lint format-check typecheck ## Run all code quality checks
	@echo "$(GREEN)All checks passed!$(RESET)"

# =============================================================================
# BUILD & PUBLISH
# =============================================================================

build: clean ## Build distribution packages
	@echo "$(BLUE)Building package...$(RESET)"
	$(PYTHON) -m pip install --upgrade build
	$(PYTHON) -m build
	@echo "$(GREEN)Build complete! Packages in dist/$(RESET)"

build-check: build ## Build and check packages
	@echo "$(BLUE)Checking packages...$(RESET)"
	$(PYTHON) -m pip install --upgrade twine
	twine check dist/*
	@echo "$(GREEN)Package check passed!$(RESET)"

publish-test: build-check ## Publish to TestPyPI
	@echo "$(YELLOW)Publishing to TestPyPI...$(RESET)"
	twine upload --repository testpypi dist/*
	@echo "$(GREEN)Published to TestPyPI!$(RESET)"

publish: build-check ## Publish to PyPI (use with caution!)
	@echo "$(RED)Publishing to PyPI...$(RESET)"
	@read -p "Are you sure you want to publish to PyPI? [y/N] " confirm && \
		[ "$$confirm" = "y" ] || [ "$$confirm" = "Y" ] || (echo "Aborted." && exit 1)
	twine upload dist/*
	@echo "$(GREEN)Published to PyPI!$(RESET)"

# =============================================================================
# DOCUMENTATION
# =============================================================================

docs: ## Build documentation (requires mkdocs)
	@echo "$(BLUE)Building documentation...$(RESET)"
	mkdocs build

docs-serve: ## Serve documentation locally
	@echo "$(BLUE)Serving documentation at http://localhost:8000$(RESET)"
	mkdocs serve

# =============================================================================
# CLEANUP
# =============================================================================

clean: ## Clean build artifacts
	@echo "$(BLUE)Cleaning build artifacts...$(RESET)"
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf src/*.egg-info/
	rm -rf .pytest_cache/
	rm -rf .mypy_cache/
	rm -rf .ruff_cache/
	rm -rf __pycache__/
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@echo "$(GREEN)Clean complete!$(RESET)"

clean-all: clean ## Clean everything including virtual environments
	rm -rf .venv/
	rm -rf venv/

# =============================================================================
# DEVELOPMENT UTILITIES
# =============================================================================

version: ## Show current version
	@grep -m1 'version' pyproject.toml | cut -d'"' -f2

bump-patch: ## Bump patch version (x.y.Z)
	@echo "$(YELLOW)Bumping patch version...$(RESET)"
	@current=$$(grep -m1 'version' pyproject.toml | cut -d'"' -f2); \
	major=$$(echo $$current | cut -d. -f1); \
	minor=$$(echo $$current | cut -d. -f2); \
	patch=$$(echo $$current | cut -d. -f3); \
	new="$$major.$$minor.$$((patch + 1))"; \
	echo "$$current -> $$new"; \
	sed -i.bak "s/version = \"$$current\"/version = \"$$new\"/" pyproject.toml; \
	sed -i.bak "s/__version__ = \"$$current\"/__version__ = \"$$new\"/" src/sdd/__init__.py; \
	rm -f pyproject.toml.bak src/sdd/__init__.py.bak

bump-minor: ## Bump minor version (x.Y.0)
	@echo "$(YELLOW)Bumping minor version...$(RESET)"
	@current=$$(grep -m1 'version' pyproject.toml | cut -d'"' -f2); \
	major=$$(echo $$current | cut -d. -f1); \
	minor=$$(echo $$current | cut -d. -f2); \
	new="$$major.$$((minor + 1)).0"; \
	echo "$$current -> $$new"; \
	sed -i.bak "s/version = \"$$current\"/version = \"$$new\"/" pyproject.toml; \
	sed -i.bak "s/__version__ = \"$$current\"/__version__ = \"$$new\"/" src/sdd/__init__.py; \
	rm -f pyproject.toml.bak src/sdd/__init__.py.bak

setup-dev: install-dev ## Set up development environment
	@echo "$(GREEN)Development environment ready!$(RESET)"
	@echo "Run 'make test' to verify installation"
