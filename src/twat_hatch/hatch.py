# this_file: src/twat_hatch/hatch.py
"""Core functionality for Python package initialization."""

from __future__ import annotations

import subprocess
from datetime import datetime, timezone, UTC
from pathlib import Path
from typing import Any

import tomllib
from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from pydantic import BaseModel, Field
from rich.console import Console

from twat_hatch.utils import PyVer

console = Console()


def _check_config_alias(output: Path, config: Path | None) -> None:
    if config and (
        output.resolve(strict=False) == config.resolve(strict=False) or (output.exists() and output.samefile(config))
    ):
        msg = f"Output {output} is the input configuration"
        raise ValueError(msg)


class TemplateEngine:
    """Jinja2-based template engine for package generation."""

    def __init__(self, themes_dir: Path) -> None:
        """Initialize template engine with themes directory.

        Args:
            themes_dir: Base directory containing theme templates
        """
        self.loader = FileSystemLoader(str(themes_dir))
        self.env = Environment(
            loader=self.loader,
            autoescape=select_autoescape(),
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )
        # Add filters
        self.env.filters["split"] = lambda value, delimiter: value.split(delimiter)
        self.env.filters["strftime"] = lambda fmt_str: datetime.now(UTC).strftime(fmt_str)

    def render_template(self, template_path: str, context: dict[str, Any]) -> str:
        """Render a template with given context.

        Args:
            template_path: Path to template file relative to themes directory
            context: Template variables

        Returns:
            Rendered template content

        Raises:
            jinja2.TemplateNotFound: If template doesn't exist
        """
        template = self.env.get_template(template_path)
        if "import_name" not in context:
            context = {**context, "import_name": StrictUndefined(name="import_name")}
        return template.render(**context)

    def _theme_files(self, theme_name: str, context: dict[str, Any]) -> dict[Path, str]:
        """Map relative outputs to their source templates."""
        files = {}
        theme_dir = Path(self.loader.searchpath[0]) / theme_name
        if not theme_dir.exists():
            msg = f"Theme '{theme_name}' not found"
            raise FileNotFoundError(msg)

        for template_file in theme_dir.rglob("*.j2"):
            rel_path = template_file.relative_to(theme_dir)

            # Handle hidden prefix in file/directory names
            parts = list(rel_path.parts)
            for i, part in enumerate(parts):
                if part.startswith("hidden."):
                    parts[i] = part.replace("hidden.", ".")
                # Handle __package_name__ template in both files and directories
                elif "__package_name__" in part:
                    parts[i] = part.replace("__package_name__", context["import_name"])
            rel_path = Path(*parts)

            files[rel_path.with_suffix("")] = template_file.relative_to(self.loader.searchpath[0]).as_posix()
        return files

    def apply_theme(
        self,
        theme_name: str | list[str],
        target_dir: Path,
        context: dict[str, Any],
        *,
        overwrite: bool = False,
        config_path: Path | None = None,
    ) -> None:
        """Resolve theme overrides and check every destination before rendering."""
        files = {}
        for theme in [theme_name] if isinstance(theme_name, str) else theme_name:
            files.update(self._theme_files(theme, context))

        for relative in files:
            output_path = target_dir / relative
            _check_config_alias(output_path, config_path)
            if output_path.exists() and overwrite is not True:
                raise FileExistsError(output_path)

        for relative, template in files.items():
            output_path = target_dir / relative
            content = self.render_template(template, context)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            _check_config_alias(output_path, config_path)
            with output_path.open("w" if overwrite is True else "x", encoding="utf-8") as stream:
                stream.write(content)
            console.print(f"Created: [cyan]{output_path}[/]")


class PackageConfig(BaseModel):
    """Stores configuration values for package generation."""

    # Package configuration
    packages: list[str] = Field(description="List of packages to initialize")
    plugin_host: str | None = Field(None, description="Optional plugin host package name")
    output_dir: Path | None = Field(None, description="Where to create packages")

    # Package metadata
    author_name: str = Field(..., description="Name of the package author")
    author_email: str = Field(..., description="Email of the package author")
    github_username: str = Field(..., description="GitHub username")
    min_python: str = Field(..., description="Minimum Python version required")
    max_python: str | None = Field(None, description="Maximum Python version supported (optional)")
    license: str = Field(..., description="Package license")
    development_status: str = Field(..., description="Package development status")

    # Dependencies
    dependencies: list[str] = Field(default_factory=list, description="Regular package dependencies")
    plugin_dependencies: list[str] = Field(default_factory=list, description="Additional dependencies for plugins")
    dev_dependencies: list[str] = Field(default_factory=list, description="Development dependencies")

    # Tool configurations
    ruff_config: dict[str, Any] = Field(default_factory=dict)
    mypy_config: dict[str, Any] = Field(default_factory=dict)

    # Features
    use_mkdocs: bool = Field(default=False, description="Whether to use MkDocs for documentation")
    use_semver: bool = Field(default=False, description="Whether to use semantic versioning")
    use_vcs: bool = Field(default=False, description="Whether to initialize version control")
    github_repo: bool = Field(default=False, description="Create a GitHub repository and push to it")
    github_public: bool = Field(default=False, description="Make that repository public instead of private")

    @property
    def python_version_info(self) -> dict[str, Any]:
        """Get Python version information in various formats needed by tools.

        Returns:
            Dictionary containing:
            - requires_python: Version specifier string for pyproject.toml
            - classifiers: List of Python version classifiers
            - ruff_target: Target version for ruff
            - mypy_version: Version for mypy config
        """
        min_ver = PyVer.parse(self.min_python)
        max_ver = PyVer.parse(self.max_python) if self.max_python else None

        if max_ver and max_ver.major != min_ver.major:
            msg = f"Maximum Python version {max_ver} must have same major version as minimum {min_ver}"
            raise ValueError(msg)

        return {
            "requires_python": min_ver.requires_python(max_ver),
            "classifiers": PyVer.get_supported_versions(min_ver, max_ver),
            "ruff_target": min_ver.ruff_target,
            "mypy_version": min_ver.mypy_version,
        }

    @classmethod
    def from_toml(cls, config_path: Path | str) -> PackageConfig:
        """Create configuration from TOML file.

        Args:
            config_path: Path to configuration file

        Returns:
            Initialized PackageConfig instance

        Raises:
            FileNotFoundError: If config file doesn't exist
            ValidationError: If required fields are missing or invalid
        """
        config_file = Path(config_path)
        if not config_file.exists():
            msg = f"Missing config file: {config_file}"
            raise FileNotFoundError(msg)

        with config_file.open("rb") as stream:
            data = tomllib.load(stream)

        # Extract sections
        project_data = data.get("project", {})
        author_data = data.get("author", {})
        package_data = data.get("package", {})
        dependencies_data = data.get("dependencies", {})
        development_data = data.get("development", {})
        tools_data = data.get("tools", {})
        features_data = data.get("features", {})

        # Parse Python versions
        min_ver = PyVer.parse(package_data.get("min_python"))
        min_ver.require_supported()
        max_ver = PyVer.parse(package_data.get("max_python")) if package_data.get("max_python") else None

        # Combine all data into a single dict matching model structure
        config_dict = {
            "packages": project_data.get("packages", []),
            "plugin_host": project_data.get("plugin_host"),
            "output_dir": project_data.get("output_dir"),
            "author_name": author_data.get("name"),
            "author_email": author_data.get("email"),
            "github_username": author_data.get("github_username"),
            "min_python": str(min_ver),
            "max_python": str(max_ver) if max_ver else None,
            "license": package_data.get("license"),
            "development_status": package_data.get("development_status"),
            "dependencies": dependencies_data.get("dependencies", []),
            "plugin_dependencies": dependencies_data.get("plugin_dependencies", []),
            "dev_dependencies": development_data.get("additional_dependencies", []),
            "ruff_config": tools_data.get("ruff", {}),
            "mypy_config": tools_data.get("mypy", {}),
            "use_mkdocs": features_data.get("mkdocs", False),
            "use_semver": features_data.get("semver", False),
            "use_vcs": features_data.get("vcs", False),
            "github_repo": features_data.get("github_repo", False),
            "github_public": features_data.get("github_public", False),
        }

        return cls(**config_dict)


class PackageInitializer:
    """Manages creation of Python package structures."""

    @staticmethod
    def _convert_name(name: str, *, to_import: bool = True) -> str:
        """Convert between package name formats.

        Args:
            name: Package name to convert
            to_import: If True, converts to import name (using underscores)
                      If False, converts to distribution name (using hyphens)

        Returns:
            Converted name string
        """
        return name.replace("-", "_") if to_import else name.replace("_", "-")

    def __init__(
        self,
        out_dir: str | Path | None = None,
        config_path: Path | str | None = None,
        base_dir: str | Path | None = None,
    ) -> None:
        """Initialize package generator with output directory and optional config.

        Args:
            out_dir: Base directory for generated packages
            config_path: Path to TOML configuration file
            base_dir: Base directory for resolving relative paths (defaults to cwd)
        """
        self.config: PackageConfig | None = None
        self.base_dir = Path(base_dir) if base_dir else Path.cwd()

        self.config_path = Path(config_path).absolute() if config_path else None
        if self.config_path:
            self.config = PackageConfig.from_toml(self.config_path)
            # If output_dir is specified in config and looks relative, make it relative to base_dir
            if self.config.output_dir:
                config_out_dir = Path(self.config.output_dir)
                if not config_out_dir.is_absolute():
                    out_dir = str(self.base_dir / config_out_dir)
                else:
                    out_dir = str(config_out_dir)

        self.out_dir = Path(out_dir) if out_dir else self.base_dir

        # Initialize template engine using the package's own themes directory
        themes_dir = Path(__file__).parent / "themes"
        self.template_engine = TemplateEngine(themes_dir)

    def _init_git_repo(self, pkg_path: Path) -> None:
        """Initialize Git repository in target directory with 'main' branch.

        Args:
            pkg_path: Directory to initialize repository in
        """
        subprocess.run(  # nosec S603 S607
            ["git", "init"],
            cwd=pkg_path,
            check=True,
            capture_output=True,
            text=True,
            shell=False,
        )
        # Rename default branch to 'main'
        subprocess.run(  # nosec S603 S607
            ["git", "branch", "-M", "main"],
            cwd=pkg_path,
            check=True,
            capture_output=True,
            text=True,
            shell=False,
        )
        console.print(f"[green]Initialized Git repo: {pkg_path} (branch: main)[/]")

    def _create_github_repo(self, pkg_path: Path, name: str) -> None:
        """Create and link GitHub repository using gh CLI.

        Args:
            pkg_path: Package directory path.
            name: Package name from pyproject.toml (distribution name)
        """
        if not self.config or not self.config.github_username:
            msg = "GitHub repository creation requires a GitHub username"
            raise ValueError(msg)
        owner = self.config.github_username
        full_repo = f"{owner}/{name}"
        subprocess.run(  # nosec S603 S607
            [
                "gh",
                "repo",
                "create",
                full_repo,
                "--public" if self.config.github_public else "--private",
                "--source",
                str(pkg_path),
                "--remote=origin",
                "--push",
            ],
            cwd=pkg_path,
            check=True,
            capture_output=True,
            text=True,
            shell=False,
        )
        console.print(f"[green]Linked GitHub repo: {full_repo}[/]")

    def _create_version_file(self, pkg_path: Path, import_name: str) -> None:
        """Create empty __version__.py file in package source directory.

        Args:
            pkg_path: Base package directory
            import_name: Python import name for the package
        """
        version_file = pkg_path / "src" / import_name / "__version__.py"
        version_file.parent.mkdir(parents=True, exist_ok=True)
        _check_config_alias(version_file, self.config_path)
        version_file.touch()
        console.print(f"[green]Created version file: {version_file}[/]")

    def _get_context(self, name: str) -> dict[str, Any]:
        """Get template context for package.

        Args:
            name: Package name

        Returns:
            Template context dictionary
        """
        if not self.config:
            msg = "Configuration not loaded"
            raise RuntimeError(msg)

        # Convert package name to Python import name
        import_name = name.replace("-", "_")

        # For plugins, create a shorter import name by removing the plugin host prefix if present
        plugin_import_name = import_name
        if self.config.plugin_host:
            plugin_host_prefix = f"{self.config.plugin_host}_"
            if import_name.startswith(plugin_host_prefix):
                plugin_import_name = import_name[len(plugin_host_prefix) :]
            elif import_name.startswith(self.config.plugin_host):
                plugin_import_name = import_name[len(self.config.plugin_host) :]
                if plugin_import_name.startswith(("-", "_")):
                    plugin_import_name = plugin_import_name[1:]

        # Build template context
        context = {
            "name": name,
            "import_name": import_name,
            "plugin_import_name": plugin_import_name,
            "author_name": self.config.author_name,
            "author_email": self.config.author_email,
            "github_username": self.config.github_username,
            "min_python": self.config.min_python,
            "max_python": self.config.max_python,
            "license": self.config.license,
            "development_status": self.config.development_status,
            "dependencies": self.config.dependencies,
            "plugin_dependencies": self.config.plugin_dependencies,
            "dev_dependencies": self.config.dev_dependencies,
            "use_mkdocs": self.config.use_mkdocs,
            "use_vcs": self.config.use_vcs,
            "python_version_info": self.config.python_version_info,
        }

        # Add plugin host if specified
        if self.config.plugin_host:
            context["plugin_host"] = self.config.plugin_host

        return context

    def initialize_package(self, name: str, *, overwrite: bool = False) -> None:
        """Initialize a package with appropriate theme.

        Args:
            name: Name of package to create (distribution name with hyphens)
        """
        self._initialize_packages([name], overwrite=overwrite)

    def _initialize_packages(self, names: list[str], *, overwrite: bool) -> None:
        if not self.config:
            msg = "No configuration provided"
            raise ValueError(msg)
        if self.config.github_repo and not self.config.use_vcs:
            msg = "A GitHub repository needs vcs = true: there is nothing to push without Git"
            raise ValueError(msg)

        destinations: dict[str, str] = {}
        for name in names:
            destination = (self.out_dir / self._convert_name(name)).resolve(strict=False)
            # Catch case-only collisions even before directories exist on case-insensitive volumes.
            key = str(destination).casefold()
            if key in destinations:
                msg = f"Packages {destinations[key]} and {name} share directory {destination}"
                raise ValueError(msg)
            destinations[key] = name

        # Finish every local commit before publishing any package.
        for name in names:
            self._initialize_local(name, overwrite=overwrite)
        if self.config.github_repo:
            for name in names:
                self._create_github_repo(self.out_dir / self._convert_name(name), name)

    def _initialize_local(self, name: str, *, overwrite: bool) -> None:
        """Render and optionally commit a single project."""
        # Convert hyphenated name to import name for local paths
        import_name = self._convert_name(name, to_import=True)
        context = self._get_context(name)  # Pass original name to get context
        pkg_path = self.out_dir / import_name
        if overwrite is not True and pkg_path.is_dir() and any(pkg_path.iterdir()):
            msg = f"{pkg_path} is not empty; pass --overwrite to replace its files"
            raise FileExistsError(msg)

        version_file = pkg_path / "src" / import_name / "__version__.py"
        _check_config_alias(version_file, self.config_path)

        role = "package"
        if host := context.get("plugin_host"):
            role = "plugin_host" if name == host else "plugin"
        themes = ["default", role]
        if context["use_mkdocs"]:
            themes.append("mkdocs")
        self.template_engine.apply_theme(themes, pkg_path, context, overwrite=overwrite, config_path=self.config_path)
        self._create_version_file(pkg_path, import_name)

        # Initialize Git repository if requested
        if context["use_vcs"]:
            self._init_git_repo(pkg_path)
            # Add all files and make initial commit
            subprocess.run(  # nosec S603 S607
                ["git", "add", "."],
                cwd=pkg_path,
                check=True,
                capture_output=True,
                text=True,
                shell=False,
            )
            subprocess.run(  # nosec S603 S607
                ["git", "commit", "-m", "Initial commit"],
                cwd=pkg_path,
                check=True,
                capture_output=True,
                text=True,
                shell=False,
            )
            console.print(f"[green]Created initial commit in: {pkg_path}[/]")

    def initialize_all(self, *, overwrite: bool = False) -> None:
        """Initialize all packages specified in config.

        The initialization order is:
        1. Initialize plugin_host first (if specified AND included in packages)
        2. Initialize all other packages
        """
        if not self.config:
            msg = "No configuration provided"
            raise ValueError(msg)

        host = self.config.plugin_host
        names = sorted(self.config.packages, key=lambda name: name != host)
        self._initialize_packages(names, overwrite=overwrite)
