# this_file: tests/test_publishing.py
"""`create` publishes to GitHub only on explicit opt-in, and privately by default."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

import twat_hatch
from twat_hatch.config import ConfigurationGenerator
from twat_hatch.hatch import PackageInitializer


@pytest.fixture
def commands(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Record git and gh calls instead of running them."""
    run: list[list[str]] = []
    monkeypatch.setattr("subprocess.run", lambda args, **_: run.append(list(args)))
    return run


def _config(tmp_path: Path, *, features: str = "", vcs: bool = True, package_type: str = "package") -> Path:
    extra = {"plugin_host": "demo"} if package_type != "package" else {}
    config = ConfigurationGenerator().generate_config(
        package_type, name="demo", github_username="owner", use_vcs=vcs, **extra
    )
    config = config.replace('output_dir = "."', f'output_dir = "{tmp_path.as_posix()}"')
    if features:
        key = features.split(" =", maxsplit=1)[0]
        config = "\n".join(line for line in config.splitlines() if not line.startswith(f"{key} =")) + "\n"
        config = config.replace("[features]\n", f"[features]\n{features}\n")
    path = tmp_path / "twat-hatch.toml"
    path.write_text(config)
    return path


def _remote(commands: list[list[str]]) -> list[list[str]]:
    return [c for c in commands if c[0] == "gh" or "push" in c]


def _gh(tmp_path: Path, visibility: str) -> list[str]:
    project = str(tmp_path / "demo")
    return ["gh", "repo", "create", "owner/demo", visibility, "--source", project, "--remote=origin", "--push"]


@pytest.mark.parametrize("package_type", ["package", "plugin", "plugin-host"])
def test_create_when_default_config_then_commits_locally_only(
    package_type: str, tmp_path: Path, commands: list[list[str]]
) -> None:
    PackageInitializer(config_path=_config(tmp_path, package_type=package_type)).initialize_all()

    assert ["git", "commit", "-m", "Initial commit"] in commands
    assert _remote(commands) == []


@pytest.mark.parametrize(
    ("flags", "visibility"), [(["--github-repo"], "--private"), (["--github-repo", "--public"], "--public")]
)
def test_create_when_flag_given_then_runs_exactly_gh_repo_create(
    flags: list[str], visibility: str, tmp_path: Path, commands: list[list[str]], monkeypatch: pytest.MonkeyPatch
) -> None:
    config = _config(tmp_path)
    monkeypatch.setattr("sys.argv", ["twat-hatch", "create", "--config-path", str(config), *flags])

    twat_hatch.main()

    assert _remote(commands) == [_gh(tmp_path, visibility)]


def test_create_when_config_opts_in_then_repo_is_private(tmp_path: Path, commands: list[list[str]]) -> None:
    PackageInitializer(config_path=_config(tmp_path, features="github_repo = true")).initialize_all()

    assert _remote(commands) == [_gh(tmp_path, "--private")]


def test_create_when_only_public_is_set_then_nothing_is_published(tmp_path: Path, commands: list[list[str]]) -> None:
    PackageInitializer(config_path=_config(tmp_path, features="github_public = true")).initialize_all()

    assert _remote(commands) == []


def test_create_when_github_repo_without_vcs_then_fails_before_writing(tmp_path: Path) -> None:
    initializer = PackageInitializer(config_path=_config(tmp_path, features="github_repo = true", vcs=False))

    with pytest.raises(ValueError, match="vcs"):
        initializer.initialize_all()
    assert not (tmp_path / "demo").exists()


@pytest.mark.parametrize("args", [["gh", "--version"], ["git", "push"]])
def test_guard_when_a_test_runs_a_remote_command_then_it_fails(args: list[str]) -> None:
    with pytest.raises(pytest.fail.Exception, match="remote command"):
        subprocess.run(args, check=False)
