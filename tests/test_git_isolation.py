"""The suite runs git isolated from the developer's global and system config.

A global ``core.autocrlf=input`` once made ``test_crlf_preserved`` fail locally while CI
(no global config) passed. ``tests/conftest.py::pytest_configure`` points
``GIT_CONFIG_GLOBAL`` at an empty file and sets ``GIT_CONFIG_NOSYSTEM``, so a local run
matches CI. This test writes its "global" config under a temporary HOME, never the real one.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest


def test_global_git_config_is_isolated(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = tmp_path / "home"
    home.mkdir()
    (home / ".gitconfig").write_text("[core]\n\tautocrlf = input\n", encoding="utf-8")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    repo = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    got = subprocess.run(
        ["git", "config", "core.autocrlf"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert got.returncode == 1, (
        f"global config leaked: core.autocrlf={got.stdout.strip()}"
    )
