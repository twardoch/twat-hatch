# this_file: tests/test_generated_projects.py
"""Generated projects require Python 3.12 or newer, in every theme."""

from __future__ import annotations

import os
import re
import tomllib
from importlib import import_module
from pathlib import Path

import pytest

import twat_hatch
from twat_hatch.config import ConfigurationGenerator
from twat_hatch.hatch import PackageInitializer

_OLD_PYTHON = re.compile(r"3\.(?:9|10|11)(?![0-9])|py(?:39|310|311)|3\.(?:9|10|11)\+")
_ROLES = {
    "package": ("package", "demo-package", None),
    "plugin": ("plugin", "host-demo", "host"),
    "plugin_host": ("plugin-host", "host", "host"),
}


@pytest.fixture(autouse=True)
def commands(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Record instead of running git and gh: a test must never create a repository."""
    run: list[list[str]] = []
    monkeypatch.setattr("subprocess.run", lambda args, **_: run.append(list(args)))
    return run


def _generate(role: str, out_dir: Path, **kwargs: str) -> Path:
    """Write a config for ROLE, create the project and return its directory."""
    package_type, name, host = _ROLES[role]
    extra = {"plugin_host": host} if host else {}
    config = ConfigurationGenerator().generate_config(package_type, name=name, use_vcs=False, **extra, **kwargs)
    config = config.replace('output_dir = "."', f'output_dir = "{out_dir.as_posix()}"')
    config_path = out_dir / "twat-hatch.toml"
    config_path.write_text(config)
    PackageInitializer(config_path=config_path).initialize_all()
    return out_dir / name.replace("-", "_")


def test_build_preserves_cli_annotations() -> None:
    config = tomllib.loads((Path(__file__).parents[1] / "pyproject.toml").read_text())
    build = config["tool"]["hatch"]["build"]
    assert "minify" not in build.get("hooks", {})
    assert "minify" not in build["targets"]["wheel"].get("hooks", {})
    assert not any("hatch-minify" in req for req in config["build-system"]["requires"])


def test_generated_plugin_runs_through_host(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setitem(_ROLES, "demo", ("plugin", "twat-demo", "twat"))
    project = _generate("demo", tmp_path)
    metadata = tomllib.loads((project / "pyproject.toml").read_text())["project"]
    dist = project / "src/twat_demo-1.0.dist-info"
    dist.mkdir()
    (dist / "METADATA").write_text("Name: twat-demo\nVersion: 1.0\n")
    monkeypatch.syspath_prepend(str(project / "src"))
    monkeypatch.setattr("sys.argv", ["twat demo", "version"])
    plugin = import_module(metadata["entry-points"]["twat.plugins"]["demo"])
    capsys.readouterr()
    plugin.main()
    assert "1.0" in capsys.readouterr().out
    assert "twat>=3.0.0" in metadata["dependencies"]
    assert metadata["scripts"]["twat-demo"] == "twat_demo.__main__:main"
    readme = (project / "README.md").read_text()
    assert "twat demo version" in readme
    assert "twat-demo version" in readme


@pytest.mark.parametrize("role", list(_ROLES))
def test_generate_when_no_version_given_then_project_needs_python_312(role: str, tmp_path: Path) -> None:
    project = _generate(role, tmp_path)

    pyproject = tomllib.loads((project / "pyproject.toml").read_text())
    assert pyproject["project"]["requires-python"] == ">=3.12"
    stale = [
        f"{path.relative_to(project)}: {line.strip()}"
        for path in project.rglob("*")
        if path.is_file()
        for line in path.read_text().splitlines()
        if _OLD_PYTHON.search(line)
    ]
    assert not stale, "\n".join(stale)


@pytest.mark.parametrize("version", ["3.10", "3.11"])
def test_generate_when_python_below_312_then_fails(version: str, tmp_path: Path) -> None:
    with pytest.raises(ValueError, match=r"3\.12 or newer"):
        _generate("package", tmp_path, min_python=version)


def test_generate_when_python_313_given_then_keeps_it(tmp_path: Path) -> None:
    project = _generate("package", tmp_path, min_python="3.13")

    pyproject = tomllib.loads((project / "pyproject.toml").read_text())
    assert pyproject["project"]["requires-python"] == ">=3.13"
    assert "Programming Language :: Python :: 3.13" in pyproject["project"]["classifiers"]


def test_generate_when_vcs_disabled_then_no_git_or_github_commands(tmp_path: Path, commands: list[list[str]]) -> None:
    _generate("package", tmp_path, github_username="someone")

    assert commands == []


def test_main_when_called_by_the_twat_host_then_runs_the_cli(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.argv", ["twat hatch", "version"])

    twat_hatch.main()

    assert twat_hatch.__version__ in capsys.readouterr().out


@pytest.mark.parametrize(("use_vcs", "expected"), [(None, True), (False, False), (True, True)])
def test_generate_config_when_use_vcs_given_then_config_keeps_it(use_vcs: bool | None, expected: bool) -> None:
    config = ConfigurationGenerator().generate_config("package", name="demo", use_vcs=use_vcs)

    assert tomllib.loads(config)["features"]["vcs"] is expected


def test_create_when_project_directory_has_files_then_refuses_without_overwrite(tmp_path: Path) -> None:
    project = _generate("package", tmp_path)
    (project / "README.md").write_text("mine")
    config = tmp_path / "twat-hatch.toml"

    with pytest.raises(FileExistsError):
        PackageInitializer(config_path=config).initialize_all()
    assert (project / "README.md").read_text() == "mine"

    PackageInitializer(config_path=config).initialize_all(overwrite=True)
    assert (project / "README.md").read_text() != "mine"


@pytest.mark.parametrize("command", ["init", "plugin-init"])
def test_init_when_config_exists_then_refuses_without_overwrite(
    command: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    output = tmp_path / "twat-hatch.toml"
    output.write_text("mine")
    argv = ["twat-hatch", command, "--output", str(output), "--name", "demo"]

    monkeypatch.setattr("sys.argv", argv)
    with pytest.raises(SystemExit):
        twat_hatch.main()
    assert output.read_text() == "mine"

    monkeypatch.setattr("sys.argv", [*argv, "--overwrite"])
    twat_hatch.main()
    assert tomllib.loads(output.read_text())["project"]["packages"] == ["demo"]


def test_write_config_when_file_exists_then_refuses_without_overwrite(tmp_path: Path) -> None:
    output = tmp_path / "twat-hatch.toml"
    output.write_text("mine")

    with pytest.raises(FileExistsError):
        ConfigurationGenerator().write_config("package", output)
    ConfigurationGenerator().write_config("package", output, overwrite=True)
    assert "packages" in output.read_text()


def test_write_config_refuses_dangling_symlink(tmp_path: Path) -> None:
    output = tmp_path / "config.toml"
    output.symlink_to("missing")
    with pytest.raises(FileExistsError):
        ConfigurationGenerator().write_config("package", output, overwrite=True)
    assert not output.exists()


@pytest.mark.parametrize("role", list(_ROLES))
def test_generate_when_options_given_then_project_keeps_them(role: str, tmp_path: Path) -> None:
    project = _generate(role, tmp_path, license="Apache-2.0", development_status="3 - Alpha", use_mkdocs=True)

    pyproject = tomllib.loads((project / "pyproject.toml").read_text())["project"]
    assert pyproject["license"] == "Apache-2.0"
    assert "Development Status :: 3 - Alpha" in pyproject["classifiers"]
    assert not [c for c in pyproject["classifiers"] if c.startswith("License ::")]
    assert "SPDX-License-Identifier: Apache-2.0" in (project / "LICENSE").read_text()
    assert "site_name:" in (project / "mkdocs.yml").read_text()
    assert (project / "docs" / "index.md").is_file()


def test_generate_when_license_is_mit_then_license_file_has_its_text(tmp_path: Path) -> None:
    project = _generate("package", tmp_path)

    assert "Permission is hereby granted" in (project / "LICENSE").read_text()
    assert not (project / "mkdocs.yml").exists()


def test_pyver_defaults_to_supported_minimum() -> None:
    from twat_hatch.utils import PyVer

    assert str(PyVer()) == "3.12"


def test_reversed_versions_refused_before_config_write(tmp_path: Path) -> None:
    output = tmp_path / "config.toml"
    with pytest.raises(ValueError, match="Maximum Python"):
        ConfigurationGenerator().write_config("package", output, min_python="3.13", max_python="3.12")
    assert not output.exists()


@pytest.mark.parametrize("alias", ["direct", "hardlink", "symlink", "version", "dangling"])
def test_create_refuses_config_alias_before_rendering(tmp_path: Path, alias: str) -> None:
    project = tmp_path / "demo"
    dest = project / ("src/demo/__version__.py" if alias == "version" else "docs/index.md")
    dest.parent.mkdir(parents=True)
    config = dest if alias == "direct" else tmp_path / "config.toml"
    if alias == "dangling":
        config = project / "config.toml"
    ConfigurationGenerator().write_config("package", config, name="demo", use_vcs=False, use_mkdocs=True)
    original = config.read_bytes()
    if alias == "symlink":
        dest.symlink_to(config)
    elif alias == "dangling":
        # Windows cannot follow a link with slashes, and may fold ".." into an existing path.
        dest.symlink_to("missing.toml" if os.name == "nt" else "../src/demo/../../config.toml")
        assert not dest.exists()
    elif alias != "direct":
        dest.hardlink_to(config)

    error, message = (FileExistsError, "dangling symlink") if alias == "dangling" else (ValueError, "also an input")
    with pytest.raises(error, match=message):
        PackageInitializer(config_path=config, base_dir=tmp_path).initialize_all(overwrite=True)
    assert config.read_bytes() == original
    assert not (project / "README.md").exists()


def test_apply_theme_protects_existing_output(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text("mine")
    initializer = PackageInitializer()
    with pytest.raises(FileExistsError):
        initializer.template_engine.apply_theme("default", tmp_path, {"import_name": "demo"})
    assert readme.read_text() == "mine"


def test_apply_theme_rechecks_alias_after_render(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = tmp_path / "config.toml"
    config.write_bytes(b"original")
    engine = PackageInitializer().template_engine
    render = engine.render_template

    def link_during_render(template: str, context: dict[str, str]) -> str:
        if template == "mkdocs/mkdocs.yml.j2":
            (tmp_path / "mkdocs.yml").hardlink_to(config)
        return render(template, context)

    monkeypatch.setattr(engine, "render_template", link_during_render)
    with pytest.raises(ValueError, match="also an input"):
        engine.apply_theme(
            "mkdocs", tmp_path, {"name": "demo", "import_name": "demo"}, overwrite=True, config_path=config
        )
    assert config.read_bytes() == b"original"


def test_config_round_trips_utf8_with_legacy_locale(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = tmp_path / "config.toml"
    ConfigurationGenerator().write_config("package", config, name="demo", author_name="René")
    read_text = Path.read_text

    def legacy_read(path: Path, encoding: str | None = None) -> str:
        return read_text(path, encoding=encoding or "cp1252")

    monkeypatch.setattr(Path, "read_text", legacy_read)
    loaded = PackageInitializer(config_path=config).config
    assert loaded and loaded.author_name == "René"


def test_apply_mkdocs_with_name_only(tmp_path: Path) -> None:
    PackageInitializer().template_engine.apply_theme("mkdocs", tmp_path, {"name": "demo"})
    assert "site_name: demo" in (tmp_path / "mkdocs.yml").read_text(encoding="utf-8")
    assert "# demo" in (tmp_path / "docs/index.md").read_text(encoding="utf-8")
