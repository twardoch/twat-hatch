# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [3.0.1] - 2026-12-24

### Documentation

- The code is the same as in the previous version.
- The tests run on Windows as well as Linux and macOS.
- `AGENTS.md` describes the layout, rules, checks and release of this package.
- Finished and outdated entries are gone from the planning files.

## [3.0.0]

### Fixed

- Preserve CLI annotations in wheels so options such as `--use-vcs=true` parse correctly.
- Give generated plugins a `version` command and document how to run it through `twat` or the standalone script.
- Check for dangling configuration aliases before generation and recheck before each write.
- Reject colliding package directories before creating or publishing any project.
- Read UTF-8 configurations consistently and allow standalone MkDocs generation with just a name.
- Protect existing files and refuse generated destinations that alias the input configuration.
- Honour explicit false publication settings, wait for all local commits before publishing
  and report Git and GitHub failures.
- Default to Python 3.12 and reject reversed Python version ranges.
- Restore test and dependency workflow examples in the development guide.

### Changed

- All entry points use the `twat>=3.0.0` launcher. Names and paths stay text.
  Use full option names instead of one-letter shortcuts. Unknown or repeated options
  and boolean values other than `true` or `false` (case-insensitive) exit with status 2
  before execution. Help goes to stdout and never runs the command.
- Configuration and rendered files use the host's staged writes. Dangling output
  symlinks are refused even with `--overwrite`.
- Python 3.12 or newer is required, by `twat-hatch` and by the projects it generates.
  Lower `min_python` values are rejected.
- `twat hatch` runs the same CLI as `twat-hatch`.
- `create` no longer publishes by itself. A GitHub repository needs `--github-repo` or
  `features.github_repo = true`, and is private unless `--public` / `github_public` is given.
- `license`, `development_status` and `mkdocs` given to `init` now reach the generated project;
  `license` is written as an SPDX expression, and `LICENSE` matches it.
- Generated configuration files keep `--min-python`, `--max-python` and `--use-vcs`
  instead of overwriting them with `3.10` and `true`.
- The `typing-extensions` shim for Python below 3.10 is gone from the templates.

### Added

- The missing `mkdocs` theme, so `--use-mkdocs` works.

### Removed

- Tracked agent files and dumps (`.cursor/`, `CLEANUP.txt`, `REPO_CONTENT.txt`,
  `VERSION.txt`, `cleanup.py`, `github-workflows.md`); `LOG.md` merged into this file.


### Added

- **Docs**: MkDocs Material site (`mkdocs.yml` + `docs/`) explaining scaffolding
  workflow, configuration reference, theme system, and auto-generated API docs
- **Types**: `py.typed` PEP 561 marker so downstream packages see fully typed stubs
- **PyVer API**: `.version` property (returns `(major, minor)` tuple),
  `.version_str` property (returns `"3.10"` string), and `.classifiers(max_ver)`
  instance method on `PyVer` for ergonomic version handling
- **CI/CD**: Complete GitHub Actions workflow for testing, building, and releasing
- **Scripts**: Local development scripts for build, test, and release management
- **Testing**: Comprehensive test suite with multiplatform support; added
  `pythonpath = ["src"]` to pytest config so the local source tree is always
  preferred over any installed wheel during development
- **Security**: Automated security scanning with bandit and safety
- **Dependencies**: Automated dependency update checking
- **Installation**: Universal installation script and comprehensive installation guide
- **Packaging**: Improved build configuration for multiple distribution formats
- **Documentation**: Enhanced installation and development documentation

### Changed

- **`requires_python(max_ver)`**: now returns `">=3.10, <3.13"` style strings
  (space after comma; upper bound is `max_ver.minor + 1` so `max_ver` is
  inclusive) instead of the previous `">=3.10,<3.12"` form
- **`importlib.resources`**: replaced deprecated `importlib.resources.path()`
  calls in `hatch.py` and `config.py` with `Path(__file__).parent / "themes"`,
  fixing compatibility with Python 3.13
- **`tomli` import**: now uses stdlib `tomllib` on Python 3.11 + and falls back
  to the `tomli` package on older versions; no runtime behaviour change
- **Versioning**: Updated to use `guess-next-dev` version scheme for better semver support
- **Build**: Enhanced build configuration with proper source distribution includes/excludes
- **Testing**: Expanded test coverage for all major components; tests updated to
  use the actual `PyVer` dataclass constructor (`PyVer(3, 10)`) and `PyVer.parse()`
  rather than passing strings directly to the constructor
- **CI**: Multiplatform testing on Ubuntu, Windows, and macOS with Python 3.10-3.12

### Fixed

- **Versioning**: Improved git-tag-based semversioning with fallback version
- **Build**: Fixed package metadata and build artifact generation
- **Security**: Added security scanning and vulnerability checks

## [v2.7.6] - 2025-03-07

### Changed

- **Refactor(PyVer)**: Streamlined `PyVer.parse()` logic in `src/twat_hatch/utils.py`. Removed handling for space-separated suffixes (e.g., "3.10 Final") and eliminated redundant internal validation for minor version numbers. Parsing is now stricter, relying on `__post_init__` for validation.
- **Refactor(.gitignore)**: Simplified the `.gitignore` file to be more focused on Python projects. Removed numerous patterns irrelevant to Python development, while ensuring essential ignores for Python artifacts, OS files, IDE directories, and project-specific generated files (`__version__.py`, `llms.txt`, `REPO_CONTENT.txt`, `CLEANUP.txt`) are present.
- **Refactor(Templates)**: Reviewed and refined comments within the `src/twat_hatch/themes/default/pyproject.toml.j2` template. Removed overly verbose, redundant, or prescriptive comments, particularly regarding dependency versioning. Corrected minor typos and added brief clarifications for less obvious configurations to enhance understanding.
- **Docs(PLAN)**: Consolidated initial analysis and decisions for `cleanup.py`/`repomix` usage, `PyVer` parsing, `PackageConfig.from_toml` review, `.gitignore` simplification, CLI argument review, and template comment review into the main `PLAN.md`. These steps were previously part of an implicit plan and are now explicitly documented as completed.

## [v2.7.6] - 2025-03-07

### Changed

- Streamlined `PyVer.parse()` logic in `src/twat_hatch/utils.py` for stricter and simpler Python version string parsing.
- Simplified `.gitignore` to be more focused on Python projects, removing many irrelevant patterns.
- Reviewed and refined comments in the `pyproject.toml.j2` template (`src/twat_hatch/themes/default/pyproject.toml.j2`) for clarity and conciseness, removing prescriptive versioning advice.

## [v1.7.5] - 2025-02-15

### Changed

- Minor documentation updates in README.md

## [v1.7.3] - 2025-02-15

### Changed

- Improved import statements to use absolute imports throughout the codebase
- Added `from __future__ import annotations` to all Python files
- Code quality improvements and type hint optimizations
- Simplified conditional expressions in package initialization

## [v1.7.0] - 2025-02-13

### Added

- GitHub repository creation functionality using `gh` CLI
- New `_create_github_repo` method in PackageInitializer
- Enhanced test configuration in pyproject.toml template
- Added benchmark configuration and markers
- New development and test dependencies

### Changed

- Git initialization now uses 'main' as default branch
- Restructured pyproject.toml template with better organization
- Updated build system configuration
- Enhanced test configuration with more detailed pytest settings
- Improved package structure template

### Fixed

- Fixed package template directory structure
- Updated gitignore to exclude \_private directory

## [v1.6.2] - 2025-02-06

### Fixed

- Bug fixes and stability improvements

## [v1.6.1] - 2025-02-06

### Changed

- Minor updates and improvements

## [v1.6.0] - 2025-02-06

### Added

- Major feature additions and improvements
- Enhanced package initialization capabilities

## [v1.2.0] - 2025-02-03

### Added

- Significant feature enhancements

## [v1.1.1] - 2025-02-03

### Fixed

- Various bug fixes and improvements

## [v1.1.0] - 2025-02-03

### Added

- New features and functionality

## [v1.0.2] - 2025-02-03

### Fixed

- Minor bug fixes and improvements

## [v1.0.1] - 2025-02-03

### Fixed

- Initial bug fixes after release

## [v1.0.0] - 2025-02-03

### Added

- Initial stable release
- Core package initialization functionality
- Basic project templating system
- Configuration management

## [v0.1.0] - 2025-02-03

### Added

- Initial project setup
- Basic functionality
- Project structure and core files

[v0.1.0]: https://github.com/twardoch/twat-hatch/releases/tag/v0.1.0
[v1.0.0]: https://github.com/twardoch/twat-hatch/compare/v0.1.0...v1.0.0
[v1.0.1]: https://github.com/twardoch/twat-hatch/compare/v1.0.0...v1.0.1
[v1.0.2]: https://github.com/twardoch/twat-hatch/compare/v1.0.1...v1.0.2
[v1.1.0]: https://github.com/twardoch/twat-hatch/compare/v1.0.2...v1.1.0
[v1.1.1]: https://github.com/twardoch/twat-hatch/compare/v1.1.0...v1.1.1
[v1.2.0]: https://github.com/twardoch/twat-hatch/compare/v1.1.1...v1.2.0
[v1.6.0]: https://github.com/twardoch/twat-hatch/compare/v1.2.0...v1.6.0
[v1.6.1]: https://github.com/twardoch/twat-hatch/compare/v1.6.0...v1.6.1
[v1.6.2]: https://github.com/twardoch/twat-hatch/compare/v1.6.1...v1.6.2
[v1.7.0]: https://github.com/twardoch/twat-hatch/compare/v1.6.2...v1.7.0
[v1.7.3]: https://github.com/twardoch/twat-hatch/compare/v1.7.0...v1.7.3
[v1.7.5]: https://github.com/twardoch/twat-hatch/compare/v1.7.3...v1.7.5
[v2.7.6]: https://github.com/twardoch/twat-hatch/compare/v2.7.5...v2.7.6
