# this_file: tests/test_cli.py
"""Tests for twat-hatch CLI entry points."""

import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from twat_hatch.__main__ import cmd_init


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "twat_hatch", *args], capture_output=True, text=True)


@pytest.mark.parametrize("command", [(), ("init",), ("plugin-init",), ("create",), ("config",)])
def test_help_exits_zero(command: tuple[str, ...]) -> None:
    result = run(*command, "--help")
    assert result.returncode == 0
    assert "twat-hatch" in result.stdout


def test_version_leaf() -> None:
    result = run("version")
    assert result.returncode == 0
    assert len(result.stdout.strip().split(".")) >= 2


def test_init_preserves_numeric_path_and_false(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["twat-hatch-init", "--output", "2024_01", "--name", "demo", "--use-vcs=false"])
    cmd_init()
    assert tomllib.loads(Path("2024_01").read_text())["features"]["vcs"] is False


@pytest.mark.parametrize(("option", "status"), [("--unknown", 2), ("-n", 2), ("--overwrite=yes", 2), ("--help", 0)])
def test_init_does_not_write(tmp_path: Path, option: str, status: int) -> None:
    output = tmp_path / "demo.toml"
    result = run("init", "--output", str(output), "--name", "demo", option)
    assert not output.exists()
    assert result.returncode == status
    if status:
        assert option.partition("=")[0] in result.stderr
    else:
        assert "twat-hatch init" in result.stdout
