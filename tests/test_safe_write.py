"""aa_ma.safe_write: the Python twin of aa_ma_append_target_ok / aa_ma_safe_append.

Behaviour tests for the cases in tests/hooks/aa-ma-log.bats (append target section),
plus the write behaviour of safe_append and safe_replace. Parity with the bash helper,
for every bats append-target case by title, is pinned by tests/test_safe_write_parity.py.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from aa_ma.safe_write import UnsafeTarget, safe_append, safe_replace, target_ok


@pytest.fixture
def work(tmp_path: Path) -> Path:
    """The bats `_mkrepo` layout: WORK/x/repo/.claude/dev and WORK/elsewhere/target."""
    (tmp_path / "x" / "repo" / ".claude" / "dev").mkdir(parents=True)
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / "elsewhere" / "target").write_text("orig\n")
    return tmp_path


def _repo(work: Path) -> Path:
    return work / "x" / "repo"


def test_absent_and_existing_regular_file_ok(work: Path) -> None:
    r = _repo(work)
    f = r / ".claude" / "dev" / "prov.log"
    assert target_ok(r, f) is None
    f.write_text("")
    assert target_ok(r, f) is None


def test_symlinked_file_refused(work: Path) -> None:
    r = _repo(work)
    f = r / ".claude" / "dev" / "prov.log"
    f.symlink_to(work / "elsewhere" / "target")
    reason = target_ok(r, f)
    assert reason is not None and "symlink" in reason


def test_symlinked_directory_component_refused(work: Path) -> None:
    r = _repo(work)
    (r / ".claude" / "link").symlink_to(work / "elsewhere")
    assert target_ok(r, r / ".claude" / "link" / "target") is not None


def test_dangling_symlink_refused(work: Path) -> None:
    r = _repo(work)
    f = r / ".claude" / "dev" / "prov.log"
    f.symlink_to(work / "nowhere")
    assert target_ok(r, f) is not None


def test_non_regular_file_refused(work: Path) -> None:
    r = _repo(work)
    assert target_ok(r, r / ".claude" / "dev") == "not a regular file"
    fifo = r / ".claude" / "dev" / "fifo"
    os.mkfifo(fifo)
    assert target_ok(r, fifo) == "not a regular file"


def test_dotdot_refused(work: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    r = _repo(work)
    assert target_ok(r, f"{r}/.claude/../.claude/dev/prov.log") == "'..' in path"
    monkeypatch.chdir(r)
    assert target_ok(r, "../repo/.claude/dev/prov.log") == "'..' in path"


def test_empty_root_refused(work: Path) -> None:
    assert target_ok("", _repo(work) / ".claude" / "dev" / "prov.log") == "empty ROOT"


def test_root_not_a_directory_refused(work: Path) -> None:
    assert target_ok(work / "missing", work / "missing" / "f") == "ROOT not a directory"


def test_outside_root_refused_boundary_aware(work: Path) -> None:
    r = _repo(work)
    (work / "x" / "repo-evil").mkdir()
    real = os.path.realpath(r)
    assert target_ok(r, work / "x" / "repo-evil" / "f") == f"outside {real}"
    assert target_ok(r, work / "elsewhere" / "target") == f"outside {real}"
    assert target_ok(r, r) == f"outside {real}"


def test_symlinked_root_alias_reanchors(work: Path) -> None:
    r = _repo(work)
    alias = work / "x" / "repo2"
    alias.symlink_to(r)
    assert target_ok(alias, alias / ".claude" / "dev" / "prov.log") is None
    assert target_ok(alias, r / ".claude" / "dev" / "prov.log") is None


def test_symlinked_claude_home_root_accepted(work: Path) -> None:
    (work / "real-claude" / "logs").mkdir(parents=True)
    (work / "dot-claude").symlink_to(work / "real-claude")
    assert (
        target_ok(
            work / "dot-claude", work / "dot-claude" / "dev" / "active" / "t" / "t.log"
        )
        is None
    )
    (work / "loglink").symlink_to(work / "real-claude" / "logs")
    assert target_ok(work / "loglink", work / "loglink" / "hooks.log") is None


def test_relative_file_through_symlinked_cwd(
    work: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    r = _repo(work)
    (work / "xl").symlink_to(work / "x")
    logical = work / "xl" / "repo" / ".claude"
    monkeypatch.chdir(logical)
    assert target_ok(f"{logical}/..", "dev/prov.log") is None
    assert target_ok(work / "xl" / "repo", "dev/prov.log") is None
    assert target_ok(r, "dev/prov.log") is None
    assert (
        target_ok(
            work / "xl" / "repo", work / "xl" / "repo" / ".claude" / "dev" / "prov.log"
        )
        is None
    )


def test_path_with_spaces(work: Path) -> None:
    r = work / "my repo"
    (r / "a dir").mkdir(parents=True)
    assert target_ok(r, r / "a dir" / "prov log") is None
    (r / "a dir" / "evil link").symlink_to(work)
    assert target_ok(r, r / "a dir" / "evil link") is not None


def test_trailing_slashes_on_root(work: Path) -> None:
    r = _repo(work)
    assert target_ok(f"{r}//", r / ".claude" / "dev" / "prov.log") is None


def test_safe_append_writes_line_and_newline(work: Path) -> None:
    r = _repo(work)
    f = r / ".claude" / "dev" / "prov.log"
    safe_append(r, f, "x")
    safe_append(r, f, "y")
    assert f.read_bytes() == b"x\ny\n"


def test_safe_append_refuses_without_writing(work: Path) -> None:
    r = _repo(work)
    f = r / ".claude" / "dev" / "prov.log"
    f.symlink_to(work / "elsewhere" / "target")
    with pytest.raises(UnsafeTarget, match="symlink"):
        safe_append(r, f, "x")
    assert (work / "elsewhere" / "target").read_text() == "orig\n"


def _leftovers(d: Path, keep: set[str]) -> set[str]:
    return {p.name for p in d.iterdir()} - keep


def test_safe_replace_keeps_mode_and_leaves_no_temp(work: Path) -> None:
    r = _repo(work)
    d = r / ".claude" / "dev"
    f = d / "tasks.md"
    f.write_bytes(b"old\r\n")
    f.chmod(0o600)
    safe_replace(r, f, b"new\r\n")
    assert f.read_bytes() == b"new\r\n"
    assert stat.S_IMODE(f.stat().st_mode) == 0o600
    assert _leftovers(d, {"tasks.md"}) == set()


def test_safe_replace_absent_file_uses_umask_default(work: Path) -> None:
    r = _repo(work)
    f = r / ".claude" / "dev" / "new.md"
    old = os.umask(0o022)
    try:
        safe_replace(r, f, b"data")
    finally:
        os.umask(old)
    assert stat.S_IMODE(f.stat().st_mode) == 0o644


def test_safe_replace_refuses_without_writing_or_temp(work: Path) -> None:
    r = _repo(work)
    d = r / ".claude" / "dev"
    f = d / "tasks.md"
    f.symlink_to(work / "elsewhere" / "target")
    with pytest.raises(UnsafeTarget):
        safe_replace(r, f, b"new")
    assert (work / "elsewhere" / "target").read_text() == "orig\n"
    assert _leftovers(d, {"tasks.md"}) == set()


def test_safe_replace_cleans_temp_when_replace_fails(
    work: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    r = _repo(work)
    d = r / ".claude" / "dev"
    f = d / "tasks.md"
    f.write_bytes(b"old")

    def boom(src: str, dst: str) -> None:
        raise OSError("simulated replace failure")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError, match="simulated"):
        safe_replace(r, f, b"new")
    assert f.read_bytes() == b"old"
    assert _leftovers(d, {"tasks.md"}) == set()


def test_safe_replace_never_touches_the_umask(
    work: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The umask is process-wide: reading it by setting it would race other threads."""
    r = _repo(work)
    d = r / ".claude" / "dev"
    (d / "present.md").write_bytes(b"p")
    old = os.umask(0o027)
    try:

        def no_umask(mask: int) -> int:
            raise AssertionError("safe_replace changed the process umask")

        monkeypatch.setattr(os, "umask", no_umask)
        safe_replace(r, d / "absent.md", b"a")
        safe_replace(r, d / "present.md", b"b")
        monkeypatch.undo()
        assert stat.S_IMODE((d / "absent.md").stat().st_mode) == 0o640
    finally:
        os.umask(old)


def test_safe_replace_drops_special_mode_bits(work: Path) -> None:
    r = _repo(work)
    f = r / ".claude" / "dev" / "tasks.md"
    f.write_bytes(b"old")
    f.chmod(0o4755)
    safe_replace(r, f, b"new")
    assert stat.S_IMODE(f.stat().st_mode) == 0o755


def test_safe_append_does_not_follow_a_final_symlink_swapped_in_after_the_check(
    work: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    r = _repo(work)
    f = r / ".claude" / "dev" / "prov.log"
    f.symlink_to(work / "elsewhere" / "target")
    # Simulate the race: the check passed before the symlink appeared.
    monkeypatch.setattr("aa_ma.safe_write.target_ok", lambda root, file: None)
    with pytest.raises(OSError):
        safe_append(r, f, "x")
    assert (work / "elsewhere" / "target").read_text() == "orig\n"
