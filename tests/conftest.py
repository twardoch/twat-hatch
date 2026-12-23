# this_file: tests/conftest.py
"""No test may reach a remote: a real ``gh`` or ``git push`` process fails the test."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest


def _reaches_remote(args: Any) -> bool:
    words = args.split() if isinstance(args, str) else [str(word) for word in args]
    name = Path(words[0]).stem if words else ""
    return name == "gh" or (name == "git" and "push" in words)


@pytest.fixture(autouse=True)
def no_remote_commands(monkeypatch: pytest.MonkeyPatch) -> None:
    real_init = subprocess.Popen.__init__

    def guarded(self: subprocess.Popen[Any], args: Any, *rest: Any, **kwargs: Any) -> None:
        if _reaches_remote(args):
            pytest.fail(f"test tried to run a remote command: {args}")
        real_init(self, args, *rest, **kwargs)

    monkeypatch.setattr(subprocess.Popen, "__init__", guarded)
