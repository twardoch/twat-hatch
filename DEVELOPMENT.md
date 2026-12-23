# Development Guide

## Overview

This document provides a comprehensive guide for developing, testing, and releasing the twat-hatch package.

## Quick Start

1. **Setup development environment:**

   ```bash
   ./scripts/dev-setup.sh
   ```

1. **Run tests:**

   ```bash
   ./scripts/test.sh
   # or
   make test
   ```

1. **Build package:**

   ```bash
   ./scripts/build.sh
   # or
   make build
   ```

1. **Create release:**

   ```bash
   ./scripts/release.sh patch  # or minor, major, or specific version
   # or
   make release VERSION=1.2.3
   ```

## Development Scripts

### `scripts/dev-setup.sh`

- Sets up complete development environment
- Installs all dependencies
- Configures pre-commit hooks
- Runs initial tests

### `scripts/test.sh`

- Runs comprehensive test suite
- Includes linting, type checking, and unit tests
- Generates coverage reports

### `scripts/build.sh`

- Builds wheel and source distributions
- Cleans previous builds
- Verifies build artifacts

### `scripts/release.sh`

- Creates git tags for releases
- Supports semantic versioning (major/minor/patch)
- Runs tests before release
- Pushes tags to trigger CI/CD

## GitHub Actions Workflows

Only [release.yml](.github/workflows/release.yml) is installed. It accepts a
`vMAJOR.MINOR.PATCH` tag push or a manual run with a tag. A manual run can
create the tag. The workflow builds with uv on Ubuntu, checks the distribution
version, creates or updates the GitHub release and publishes through the
`pypi` environment using Trusted Publishing. It needs no PyPI token.
Run the checks before tagging because the release workflow does not run tests.

The following optional definitions adapt the test and dependency workflows
from `github-workflows.md` at `a582d91`. Save each block at the indicated path
to enable it. Both use read-only repository permissions.

### `.github/workflows/test.yml`

```yaml
name: Test
on:
  push:
    branches: [main, develop, v3]
  pull_request:
    branches: [main, develop, v3]
permissions:
  contents: read
jobs:
  test:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest, macos-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - uses: astral-sh/setup-uv@v5
      - run: uvx ruff check src tests
      - run: uvx ruff format --check src tests
      - run: uvx hatch test
      - run: uvx hatch run type-check
      - run: uvx hatch run test-cov
      - run: uv build
```

### `.github/workflows/dependencies.yml`

The weekly check reports outdated packages in the run summary. A newer
version alone does not fail the job. The security checks fail on findings.

```yaml
name: Dependencies
on:
  schedule:
    - cron: "0 0 * * 1"  # Monday at midnight UTC
  workflow_dispatch:
permissions:
  contents: read
jobs:
  dependency-update:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - uses: astral-sh/setup-uv@v5
      - run: uv sync --frozen --extra test --extra dev
      - run: uv pip list --outdated >> "$GITHUB_STEP_SUMMARY"
      - run: uvx bandit -r src/
      - if: always()
        run: |
          uv pip freeze --exclude-editable > requirements-audit.txt
          uvx pip-audit -r requirements-audit.txt --no-deps
```

## Versioning Strategy

The project uses **git-tag-based semversioning** with hatch-vcs:

- **Development versions**: Auto-generated from git commits
- **Release versions**: Created from git tags (e.g., `v1.2.3`)
- **Version scheme**: `guess-next-dev` with fallback to `0.1.0`

### Creating Releases

1. **Patch release** (1.0.0 → 1.0.1):

   ```bash
   ./scripts/release.sh patch
   ```

1. **Minor release** (1.0.0 → 1.1.0):

   ```bash
   ./scripts/release.sh minor
   ```

1. **Major release** (1.0.0 → 2.0.0):

   ```bash
   ./scripts/release.sh major
   ```

1. **Specific version**:

   ```bash
   ./scripts/release.sh 1.2.3
   ```

## Testing

### Test Structure

- `tests/test_twat_hatch.py` - Comprehensive test suite
- Unit tests for all major components
- Integration tests for end-to-end workflows
- Mock tests for external dependencies

### Test Categories

- **PyVer utility tests** - Version parsing and formatting
- **Configuration tests** - Config generation and validation
- **Package initialization tests** - Core functionality
- **Integration tests** - Complete workflows

### Running Tests

```bash
# All tests
hatch run test

# With coverage
hatch run test-cov

# Specific test file
hatch run test tests/test_twat_hatch.py

# Specific test class
hatch run test tests/test_twat_hatch.py::TestPyVer
```

## Code Quality

### Linting and Formatting

- **Ruff** - Fast Python linter and formatter
- **MyPy** - Static type checking
- **Bandit** - Security vulnerability scanning
- **Safety** - Known vulnerability checking

### Running Quality Checks

```bash
# All linting
hatch run lint:all

# Type checking
hatch run lint:typing

# Security scanning
bandit -r src/
safety check
```

## Installation Methods

### From Source

```bash
git clone https://github.com/twardoch/twat-hatch.git
cd twat-hatch
pip install -e .
```

### Universal Installer

```bash
curl -sSL https://raw.githubusercontent.com/twardoch/twat-hatch/main/install.sh | bash
```

### Manual Installation

```bash
# Via pip
pip install twat-hatch

# Via uv
uv pip install twat-hatch
```

## Build Configuration

### Package Structure

- **Wheel builds** - Binary distributions
- **Source distributions** - Full source code
- **Multiple Python versions** - 3.12
- **Multiple platforms** - Linux, Windows, macOS

### Build Targets

- `hatch build` - Build all distributions
- `hatch build -t wheel` - Build wheel only
- `hatch build -t sdist` - Build source distribution only

## Configuration Files

### `pyproject.toml`

- Project metadata and dependencies
- Build system configuration
- Tool configurations (ruff, mypy, pytest)
- Hatch environment definitions

### `.github/workflows/`

- Release automation and any [optional checks](#github-actions-workflows) you enable

### `scripts/`

- Local development automation
- Build, test, and release scripts
- Development environment setup

## Contributing

1. Fork the repository
1. Create feature branch
1. Make changes with tests
1. Run quality checks
1. Submit pull request

### Development Workflow

```bash
# Setup
./scripts/dev-setup.sh

# Make changes
# ... edit code ...

# Test changes
./scripts/test.sh

# Build and verify
./scripts/build.sh

# Create PR or release
git push origin feature-branch
```

## Troubleshooting

### Common Issues

1. **Python version** - Ensure Python 3.12+
1. **Dependencies** - Run `./scripts/dev-setup.sh`
1. **Tests failing** - Check test output for specific errors
1. **Build issues** - Clean with `make clean`

### Getting Help

- Check existing issues on GitHub
- Review test output for error details
- Consult documentation and README
- Create new issue with reproduction steps

## Future Enhancements

- Additional platform support
- Performance optimizations
- Enhanced security features
- Extended test coverage
- Documentation improvements
