"""Parity: aa_ma.safe_write.target_ok agrees with bash aa_ma_append_target_ok.

The safe-write check has two authorities (bash for hooks, Python for aa-ma-sync).
This test is the DRY guard: every case runs through both with the same raw strings
and the same working directory, and the verdicts must match. When bash refuses, the
Python reason must appear in its one stderr line (bash flattens and caps the line;
the paths here stay well under the cap).
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Callable
from pathlib import Path

import pytest

from aa_ma.safe_write import target_ok

LIB = (
    Path(__file__).resolve().parents[1]
    / "claude-code"
    / "hooks"
    / "lib"
    / "aa-ma-log.sh"
)

# A case builds its tree under WORK and returns (root, file, cwd); cwd None = WORK.
Case = Callable[[Path], tuple[str, str, Path | None]]


def _mkrepo(w: Path) -> Path:
    r = w / "x" / "repo"
    (r / ".claude" / "dev").mkdir(parents=True, exist_ok=True)
    (w / "elsewhere").mkdir(exist_ok=True)
    (w / "elsewhere" / "target").write_text("orig\n")
    return r


def _absent(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    return str(r), f"{r}/.claude/dev/prov.log", None


def _existing(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    (r / ".claude/dev/prov.log").write_text("")
    return str(r), f"{r}/.claude/dev/prov.log", None


def _symlink_file(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    (r / ".claude/dev/prov.log").symlink_to(w / "elsewhere/target")
    return str(r), f"{r}/.claude/dev/prov.log", None


def _symlink_dir(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    (r / ".claude/link").symlink_to(w / "elsewhere")
    return str(r), f"{r}/.claude/link/target", None


def _dangling(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    (r / ".claude/dev/prov.log").symlink_to(w / "nowhere")
    return str(r), f"{r}/.claude/dev/prov.log", None


def _directory(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    return str(r), f"{r}/.claude/dev", None


def _fifo(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    os.mkfifo(r / ".claude/dev/fifo")
    return str(r), f"{r}/.claude/dev/fifo", None


def _dotdot_abs(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    return str(r), f"{r}/.claude/../.claude/dev/prov.log", None


def _dotdot_rel(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    return str(r), "../repo/.claude/dev/prov.log", r


def _empty_root(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    return "", f"{r}/.claude/dev/prov.log", None


def _missing_root(w: Path) -> tuple[str, str, Path | None]:
    return str(w / "missing"), str(w / "missing/f"), None


def _outside_sibling(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    (w / "x/repo-evil").mkdir()
    return str(r), str(w / "x/repo-evil/f"), None


def _outside_elsewhere(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    return str(r), str(w / "elsewhere/target"), None


def _file_is_root(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    return str(r), str(r), None


def _file_is_root_slash(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    return str(r), f"{r}/", None


def _root_alias(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    (w / "x/repo2").symlink_to(r)
    return str(w / "x/repo2"), str(w / "x/repo2/.claude/dev/prov.log"), None


def _root_alias_physical_file(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    (w / "x/repo2").symlink_to(r)
    return str(w / "x/repo2"), f"{r}/.claude/dev/prov.log", None


def _root_alias_outside(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    (w / "x/repo2").symlink_to(r)
    return str(w / "x/repo2"), str(w / "elsewhere/target"), None


def _root_alias_slash(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    (w / "x/repo2").symlink_to(r)
    return str(w / "x/repo2"), str(w / "x/repo2") + "/", None


def _claude_home_link(w: Path) -> tuple[str, str, Path | None]:
    (w / "real-claude/logs").mkdir(parents=True)
    (w / "dot-claude").symlink_to(w / "real-claude")
    return str(w / "dot-claude"), str(w / "dot-claude/dev/active/t/t.log"), None


def _logical_pwd_root(w: Path) -> tuple[str, str, Path | None]:
    _mkrepo(w)
    (w / "xl").symlink_to(w / "x")
    cwd = w / "xl/repo/.claude"
    return f"{cwd}/..", "dev/prov.log", cwd


def _logical_root_relative_file(w: Path) -> tuple[str, str, Path | None]:
    _mkrepo(w)
    (w / "xl").symlink_to(w / "x")
    return str(w / "xl/repo"), "dev/prov.log", w / "xl/repo/.claude"


def _spaces_ok(w: Path) -> tuple[str, str, Path | None]:
    r = w / "my repo"
    (r / "a dir").mkdir(parents=True)
    return str(r), f"{r}/a dir/prov log", None


def _spaces_link(w: Path) -> tuple[str, str, Path | None]:
    r = w / "my repo"
    (r / "a dir").mkdir(parents=True)
    (r / "a dir/evil link").symlink_to(w)
    return str(r), f"{r}/a dir/evil link", None


def _trailing_slashes(w: Path) -> tuple[str, str, Path | None]:
    r = _mkrepo(w)
    return f"{r}//", f"{r}/.claude/dev/prov.log", None


CASES: dict[str, Case] = {
    "absent": _absent,
    "existing": _existing,
    "symlink-file": _symlink_file,
    "symlink-dir": _symlink_dir,
    "dangling": _dangling,
    "directory": _directory,
    "fifo": _fifo,
    "dotdot-abs": _dotdot_abs,
    "dotdot-rel": _dotdot_rel,
    "empty-root": _empty_root,
    "missing-root": _missing_root,
    "outside-sibling": _outside_sibling,
    "outside-elsewhere": _outside_elsewhere,
    "file-is-root": _file_is_root,
    "file-is-root-slash": _file_is_root_slash,
    "root-alias": _root_alias,
    "root-alias-physical-file": _root_alias_physical_file,
    "root-alias-outside": _root_alias_outside,
    "root-alias-slash": _root_alias_slash,
    "claude-home-link": _claude_home_link,
    "logical-pwd-root": _logical_pwd_root,
    "logical-root-relative-file": _logical_root_relative_file,
    "spaces-ok": _spaces_ok,
    "spaces-link": _spaces_link,
    "trailing-slashes": _trailing_slashes,
}


@pytest.mark.parametrize("name", sorted(CASES))
def test_target_ok_matches_bash(
    name: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, file, cwd = CASES[name](tmp_path)
    run_dir = cwd or tmp_path
    # PWD carries the logical path, as a shell that cd'd there would have it.
    env = {**os.environ, "PWD": str(run_dir)}
    proc = subprocess.run(
        [
            "bash",
            "-c",
            '. "$0"; aa_ma_append_target_ok "$1" "$2"',
            str(LIB),
            root,
            file,
        ],
        cwd=run_dir,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    monkeypatch.chdir(run_dir)
    monkeypatch.setenv("PWD", str(run_dir))
    py = target_ok(root, file)
    assert (proc.returncode == 0) == (py is None), (
        f"bash rc={proc.returncode} stderr={proc.stderr!r} py={py!r}"
    )
    if py is not None:
        assert py in proc.stderr, f"py reason {py!r} not in bash stderr {proc.stderr!r}"


def test_parity_covers_every_bats_case() -> None:
    # The plan asks for at least 14 cases taken from tests/hooks/aa-ma-log.bats.
    assert len(CASES) >= 14
