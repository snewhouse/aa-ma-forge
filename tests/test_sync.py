"""aa_ma.sync: one call completes a sub-step and commits it with the staged code.

Spec: .claude/dev/completed/aa-ma-sync/aa-ma-sync-plan.md, Milestone 2 (Interfaces,
Order in `main`, Global constraints, Review focus 1-5). Every test runs in a throwaway
git repo with its own identity, no signing, a local hooks dir and a bare `origin`;
CLAUDE_HOME points at a temp dir whose security hook is a stub.
"""

from __future__ import annotations

import glob
import io
import os
import re
import subprocess
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from aa_ma import gate, grammar, safe_write, sync
from aa_ma.gitutil import GitError

TASK = "demo"
TASK_DIR = Path(".claude/dev/active") / TASK
TASKS = TASK_DIR / f"{TASK}-tasks.md"
PROV = TASK_DIR / f"{TASK}-provenance.log"
CTX = TASK_DIR / f"{TASK}-context-log.md"
SYNC_SET = (TASKS, PROV, CTX)
FOOTER = f"[AA-MA Plan] {TASK} .claude/dev/active/{TASK}"

TASKS_MD = """\
# demo Tasks (HTP)

## Milestone 1: First
- Status: ACTIVE
- Gate: SOFT
- Mode: AFK

### Sub-step 1.1: Do a thing
- Status: PENDING
- Result Log: [pending]

### Sub-step 1.2: Do another
- Status: PENDING
- Result Log: [pending]

## Milestone 2: Second
- Status: PENDING

### Sub-step 2.1: Later
- Status: PENDING
- Result Log: [pending]
"""

STUB_HOOK = """\
#!/usr/bin/env bash
cat > "${CLAUDE_HOME}/hook-stdin"
env > "${CLAUDE_HOME}/hook-env"
rc="${STUB_RC:-0}"
if [ "$rc" != 0 ]; then printf 'stub-hook: rc %s\\n' "$rc" >&2; fi
exit "$rc"
"""


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A committed task dir, a bare origin, a local hooks dir and a stub security hook."""
    origin = tmp_path / "origin.git"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    for key, value in (
        ("user.name", "Test User"),
        ("user.email", "test@example.invalid"),
        ("commit.gpgsign", "false"),
        ("core.hooksPath", str(tmp_path / "githooks")),
    ):
        _git(root, "config", key, value)
    (tmp_path / "githooks").mkdir()
    _git(root, "remote", "add", "origin", str(origin))
    (root / TASK_DIR).mkdir(parents=True)
    (root / TASKS).write_text(TASKS_MD)
    (root / PROV).write_text("# demo Provenance Log\n")
    (root / CTX).write_text("# demo Context Log\n")
    (root / TASK_DIR / f"{TASK}-reference.md").write_text("# ref\n")
    (root / "code.txt").write_text("v0\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "init")
    _git(root, "push", "-q", "origin", "HEAD:refs/heads/main")
    claude = tmp_path / "claude"
    (claude / "hooks" / "lib").mkdir(parents=True)
    hook = claude / "hooks" / "lib" / "security-static-check.sh"
    hook.write_text(STUB_HOOK)
    hook.chmod(0o755)
    monkeypatch.setenv("CLAUDE_HOME", str(claude))
    monkeypatch.delenv("STUB_RC", raising=False)
    monkeypatch.delenv("AA_MA_HOOKS_DISABLE", raising=False)
    monkeypatch.chdir(root)
    return root


def _stage_code(root: Path, text: str = "v1\n") -> None:
    (root / "code.txt").write_text(text)
    _git(root, "add", "code.txt")


def _snapshot(root: Path) -> tuple:
    files = tuple(
        (root / f).read_bytes()
        if (root / f).exists() or (root / f).is_symlink()
        else None
        for f in SYNC_SET
    )
    return (
        files,
        _git(root, "rev-parse", "HEAD"),
        _git(root, "status", "--porcelain"),
        _git(root, "diff", "--cached", "--name-only"),
    )


def _run(*args: str) -> int:
    return sync.main(list(args))


def _sync(*extra: str, step: str = "1.1", result: str = "did it") -> int:
    return _run(TASK, step, "--result", result, "-m", "feat: x", *extra)


def _stderr_lines(err: str) -> list[str]:
    return [line for line in err.splitlines() if line.strip()]


def _pending(root: Path, number: str = "1") -> int:
    answer = gate.answer(root / TASKS, number=number)
    assert answer.exit_code == 0, answer.errors
    return answer.milestone.pending_steps


def _head_files(root: Path) -> set[str]:
    return set(_git(root, "show", "--name-only", "--format=", "HEAD").split())


def _message(root: Path) -> str:
    return _git(root, "log", "-1", "--format=%B")


# ---------------------------------------------------------------- happy path


def test_happy_path_commits_code_and_aa_ma_files(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _stage_code(repo)
    before = _pending(repo)
    assert _sync() == 0
    out = capsys.readouterr().out
    assert re.fullmatch(r"aa-ma-sync: committed [0-9a-f]{7,} — step 1\.1\n", out)
    assert _head_files(repo) == {"code.txt", TASKS.as_posix(), PROV.as_posix()}
    assert _pending(repo) == before - 1
    assert gate.answer(repo / TASKS, number="1", step="1.1").step.status == "COMPLETE"
    last = (repo / PROV).read_text().splitlines()[-1]
    assert re.fullmatch(
        r"\[\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d\] STEP COMPLETE — 1\.1 — did it",
        last,
    )
    assert _git(repo, "status", "--porcelain") == ""


def test_footer_appended_once_as_last_line(repo: Path) -> None:
    _stage_code(repo)
    assert _sync() == 0
    lines = _message(repo).rstrip("\n").splitlines()
    assert lines[-1] == FOOTER
    assert lines.count(FOOTER) == 1


def test_footer_already_present_is_kept_once(repo: Path, tmp_path: Path) -> None:
    _stage_code(repo)
    msg = tmp_path / "msg.txt"
    msg.write_text(
        f"feat: x\n\nbody\n\n{FOOTER}\nCo-Authored-By: A <a@example.invalid>\n"
    )
    assert _run(TASK, "1.1", "--result", "r", "-F", str(msg)) == 0
    lines = _message(repo).rstrip("\n").splitlines()
    assert lines.count(FOOTER) == 1
    assert lines[-1] == "Co-Authored-By: A <a@example.invalid>"


def _stdin(monkeypatch: pytest.MonkeyPatch, data: bytes) -> None:
    monkeypatch.setattr(sys, "stdin", io.TextIOWrapper(io.BytesIO(data)))


def test_msgfile_dash_reads_stdin(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """`-F -` reads the message from stdin, as `git commit -F -` does."""
    _stage_code(repo)
    _stdin(monkeypatch, "feat: from stdin\n\nbody \u00e9\n".encode())
    assert _run(TASK, "1.1", "--result", "r", "-F", "-") == 0
    lines = _message(repo).rstrip("\n").splitlines()
    assert lines[0] == "feat: from stdin"
    assert "body \u00e9" in lines
    assert lines[-1] == FOOTER


def test_msgfile_dash_ignores_a_file_named_dash(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`-` always means stdin, never a file of that name in the cwd."""
    (repo / "-").write_text("feat: from the file\n")
    _stage_code(repo)
    _stdin(monkeypatch, b"feat: from stdin\n")
    assert _run(TASK, "1.1", "--result", "r", "-F", "-") == 0
    assert _message(repo).splitlines()[0] == "feat: from stdin"


@pytest.mark.parametrize(
    ("data", "reason"),
    [(b"", "empty commit message"), (b"\xff\xfe bad\n", "cannot read -F -")],
)
def test_msgfile_dash_refuses_empty_or_undecodable_stdin(
    repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    data: bytes,
    reason: str,
) -> None:
    _stage_code(repo)
    _stdin(monkeypatch, data)
    _assert_refused(repo, capsys, reason, TASK, "1.1", "--result", "r", "-F", "-")


def test_in_progress_step_completes_pending_unchanged(repo: Path) -> None:
    text = (
        (repo / TASKS)
        .read_text()
        .replace(
            "### Sub-step 1.1: Do a thing\n- Status: PENDING",
            "### Sub-step 1.1: Do a thing\n- Status: IN_PROGRESS",
        )
    )
    (repo / TASKS).write_text(text)
    _git(repo, "commit", "-qam", "in progress")
    _stage_code(repo)
    before = _pending(repo)
    assert _sync() == 0
    assert _pending(repo) == before
    assert gate.answer(repo / TASKS, number="1", step="1.1").step.status == "COMPLETE"


def test_pre_existing_uncommitted_milestone_flip_is_in_the_commit(repo: Path) -> None:
    text = (
        (repo / TASKS)
        .read_text()
        .replace(
            "## Milestone 2: Second\n- Status: PENDING",
            "## Milestone 2: Second\n- Status: ACTIVE",
        )
    )
    (repo / TASKS).write_text(text)
    _stage_code(repo)
    assert _sync(step="2.1") == 0
    committed = _git(repo, "show", f"HEAD:{TASKS.as_posix()}")
    assert "## Milestone 2: Second\n- Status: ACTIVE" in committed
    assert _git(repo, "status", "--porcelain") == ""


def test_context_entry_appended_and_committed(repo: Path) -> None:
    _stage_code(repo)
    assert _sync("--context", "chose  A\nover B") == 0
    want = sync.context_entry(date.today(), "1.1", "chose A over B") + "\n"
    assert (repo / CTX).read_text().endswith(want)
    assert CTX.as_posix() in _head_files(repo)


def test_provenance_without_final_newline_gets_its_own_line(repo: Path) -> None:
    (repo / PROV).write_text("# demo Provenance Log\n[x] last")
    _git(repo, "commit", "-qam", "no newline")
    _stage_code(repo)
    assert _sync() == 0
    lines = (repo / PROV).read_text().splitlines()
    assert lines[-2] == "[x] last"
    assert "STEP COMPLETE — 1.1 — did it" in lines[-1]


# ---------------------------------------------------------------- pure helpers


def test_clean_text_flattens_whitespace() -> None:
    assert sync.clean_text("  a\nb\t\tc  \r\n d ") == "a b c d"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "   \n\t",
        "bell\x07",
        "a <!-- b",
        "a --> b",
        "a ``` b",
        "a ~~~ b",
        "CRITICAL_PATH_REVIEW x",
        "TESTS_VERIFIED",
        "IMPACT_VERIFIED",
        "DIAGRAM_VERIFIED",
        "CODE_INTEL_REFRESH",
        "PROTOTYPE — x",
        "GATE APPROVAL: M1",
        "Decision: APPROVED",
    ],
)
def test_clean_text_refuses(text: str) -> None:
    with pytest.raises(sync.SyncRefused):
        sync.clean_text(text)


def test_provenance_line_format() -> None:
    now = datetime(2026, 12, 14, 9, 5, 7, 123456, tzinfo=timezone(timedelta(hours=1)))
    assert (
        sync.provenance_line(now, "2.3", "ok")
        == "[2026-12-14T09:05:07+01:00] STEP COMPLETE — 2.3 — ok"
    )


def test_context_entry_format() -> None:
    assert sync.context_entry(date(2026, 12, 14), "2.3", "why") == (
        "\n## [2026-12-14] Step 2.3\nwhy"
    )


def test_live_lines_masks_comments_and_fences() -> None:
    raw = "a\n<!-- c\n```\n-->\n```\nf\n~~~\ng\n~~~\nh"
    assert sync.live_lines(raw) == [
        True,  # a
        False,  # <!-- c   (comment)
        False,  # ```      (inside the comment: not a fence opener)
        False,  # -->
        False,  # ```      (a real opener)
        False,  # f        (fenced)
        False,  # ~~~      (inside the backtick fence)
        False,  # g
        False,  # ~~~
        False,  # h        (the backtick fence never closed)
    ]


def test_locate_step_returns_milestone_and_span() -> None:
    lines = TASKS_MD.split("\n")
    number, start, end = sync.locate_step(TASKS_MD, "1.2")
    assert number == "1"
    assert lines[start] == "### Sub-step 1.2: Do another"
    assert lines[end] == "## Milestone 2: Second"


def test_locate_step_refuses_unknown_and_ambiguous() -> None:
    with pytest.raises(sync.SyncRefused, match="unknown step 9.9"):
        sync.locate_step(TASKS_MD, "9.9")
    doubled = TASKS_MD + "\n### Sub-step 2.1: Again\n- Status: PENDING\n"
    with pytest.raises(sync.SyncRefused, match="ambiguous step 2.1"):
        sync.locate_step(doubled, "2.1")


def _step_block(text: str, step: str) -> str:
    _, start, end = sync.locate_step(text, step)
    return "\n".join(text.split("\n")[start:end])


@pytest.mark.parametrize(
    ("line", "want"),
    [
        ("- Result Log: [pending]", "- Result Log: R"),
        ("- Result Log: [placeholder]", "- Result Log: R"),
        ("- Result Log: [MANDATORY — fill in evidence]", "- Result Log: R"),
        ("- Result Log:", "- Result Log: R"),
        ("- **Result Log:** [pending]", "- **Result Log:** R"),
        ("- **Result Log**: [pending]", "- **Result Log**: R"),
        (
            "- Result Log: Mode: AFK — auto-dispatched",
            "- Result Log: Mode: AFK — auto-dispatched; R",
        ),
    ],
)
def test_result_log_forms(line: str, want: str) -> None:
    raw = TASKS_MD.replace(
        "### Sub-step 1.1: Do a thing\n- Status: PENDING\n- Result Log: [pending]",
        f"### Sub-step 1.1: Do a thing\n- Status: PENDING\n{line}",
    )
    block = _step_block(sync.complete_step(raw, "1.1", "R"), "1.1")
    assert block.split("\n")[1:3] == ["- Status: COMPLETE", want]


def test_result_log_continuation_lines_unchanged() -> None:
    raw = TASKS_MD.replace(
        "- Status: PENDING\n- Result Log: [pending]\n\n### Sub-step 1.2",
        "- Status: PENDING\n- Result Log: Mode: AFK — auto-dispatched\n"
        "  - detail one\n  - detail two\n\n### Sub-step 1.2",
    )
    block = _step_block(sync.complete_step(raw, "1.1", "R"), "1.1")
    assert block.split("\n")[2:5] == [
        "- Result Log: Mode: AFK — auto-dispatched; R",
        "  - detail one",
        "  - detail two",
    ]


def test_result_log_inserted_after_status_when_absent() -> None:
    raw = TASKS_MD.replace(
        "### Sub-step 1.1: Do a thing\n- Status: PENDING\n- Result Log: [pending]",
        "### Sub-step 1.1: Do a thing\n- Status: PENDING\n- Mode: AFK",
    )
    block = _step_block(sync.complete_step(raw, "1.1", "R"), "1.1")
    assert block.split("\n")[1:4] == [
        "- Status: COMPLETE",
        "- Result Log: R",
        "- Mode: AFK",
    ]


def test_complete_step_changes_only_the_target_block() -> None:
    new = sync.complete_step(TASKS_MD, "1.1", "R")
    old_lines, new_lines = TASKS_MD.split("\n"), new.split("\n")
    changed = [i for i, (a, b) in enumerate(zip(old_lines, new_lines)) if a != b]
    assert len(old_lines) == len(new_lines)
    assert [new_lines[i] for i in changed] == ["- Status: COMPLETE", "- Result Log: R"]


# ---------------------------------------------------------------- review focus


def test_result_is_flattened_to_one_line(repo: Path) -> None:
    _stage_code(repo)
    tasks_lines = len((repo / TASKS).read_text().splitlines())
    prov_lines = len((repo / PROV).read_text().splitlines())
    result = "first\nsecond\t\tthird " + "x" * 5000
    flat = "first second third " + "x" * 5000
    assert _sync(result=result) == 0
    assert len((repo / TASKS).read_text().splitlines()) == tasks_lines
    prov = (repo / PROV).read_text().splitlines()
    assert len(prov) == prov_lines + 1
    assert prov[-1].endswith(f"STEP COMPLETE — 1.1 — {flat}")
    assert f"- Result Log: {flat}" in (repo / TASKS).read_text().splitlines()


def test_step_number_is_exact() -> None:
    raw = TASKS_MD.replace(
        "## Milestone 2: Second",
        "### Sub-step 1.10: Ten\n- Status: PENDING\n- Result Log: [pending]\n\n"
        "### Sub-step 1.11: Eleven\n- Status: PENDING\n- Result Log: [pending]\n\n"
        "## Milestone 2: Second",
    )
    new = sync.complete_step(raw, "1.1", "R")
    for step in ("1.10", "1.11", "1.2"):
        assert _step_block(new, step) == _step_block(raw, step)
    assert "- Status: COMPLETE" in _step_block(new, "1.1")


def test_masked_copies_are_ignored() -> None:
    copy = "### Sub-step 2.1: Fake\n- Status: PENDING\n- Result Log: [pending]\n"
    raw = TASKS_MD.replace(
        "## Milestone 2: Second\n- Status: PENDING\n",
        "## Milestone 2: Second\n- Status: PENDING\n\n"
        f"```markdown\n{copy}```\n\n"
        f"<!--\n{copy}-->\n\n"
        "<!-- a fence marker in a comment: ``` -->\n\n",
    )
    new = sync.complete_step(raw, "2.1", "R")
    assert new.count(copy) == 2  # both masked copies byte-identical
    assert raw.index("```markdown") == new.index("```markdown")
    block = _step_block(new, "2.1")
    assert block.startswith(
        "### Sub-step 2.1: Later\n- Status: COMPLETE\n- Result Log: R"
    )


def test_hook_rejection_rolls_back(
    repo: Path, tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    hook = tmp_path / "githooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho 'pre-commit hook says no' >&2\nexit 1\n")
    hook.chmod(0o755)
    (repo / TASK_DIR / f"{TASK}-reference.md").write_text("# ref v2\n")
    _git(repo, "add", (TASK_DIR / f"{TASK}-reference.md").as_posix())
    _stage_code(repo)
    before = _snapshot(repo)
    assert _sync() == 3
    assert _snapshot(repo) == before
    assert "pre-commit hook says no" in capfd.readouterr().err


def test_crlf_preserved(repo: Path) -> None:
    (repo / TASKS).write_bytes(TASKS_MD.replace("\n", "\r\n").encode())
    _git(repo, "commit", "-qam", "crlf")
    _stage_code(repo)
    assert _sync() == 0
    data = (repo / TASKS).read_bytes()
    lines = data.split(b"\n")
    assert lines[-1] == b""
    assert all(line.endswith(b"\r") for line in lines[:-1])
    assert b"- Status: COMPLETE\r\n- Result Log: did it\r\n" in data


# ---------------------------------------------------------------- refusals


def _assert_refused(
    root: Path, capsys: pytest.CaptureFixture[str], reason: str, *args: str
) -> None:
    before = _snapshot(root)
    assert _run(*args) == 1
    err = _stderr_lines(capsys.readouterr().err)
    assert len(err) == 1, err
    assert err[0].startswith("aa-ma-sync: refused: ")
    assert reason in err[0]
    assert _snapshot(root) == before


def _set_status(root: Path, step: str, status: str) -> None:
    text = (root / TASKS).read_text()
    head = f"### Sub-step {step}:"
    i = text.index(head)
    j = text.index("- Status: PENDING", i)
    (root / TASKS).write_text(text[:j] + f"- Status: {status}" + text[j + 17 :])
    _git(root, "commit", "-qam", f"{step} {status}")


def test_refuses_unknown_step(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _stage_code(repo)
    _assert_refused(
        repo, capsys, "unknown step 9.9", TASK, "9.9", "--result", "r", "-m", "s"
    )


def test_refuses_ambiguous_step(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (repo / TASKS).write_text(
        TASKS_MD + "\n### Sub-step 2.1: Again\n- Status: PENDING\n"
    )
    _git(repo, "commit", "-qam", "dup")
    _stage_code(repo)
    _assert_refused(
        repo, capsys, "ambiguous step 2.1", TASK, "2.1", "--result", "r", "-m", "s"
    )


@pytest.mark.parametrize("status", ["COMPLETE", "BLOCKED"])
def test_refuses_step_not_in_flight(
    repo: Path, capsys: pytest.CaptureFixture[str], status: str
) -> None:
    _set_status(repo, "1.1", status)
    _stage_code(repo)
    _assert_refused(
        repo, capsys, f"step 1.1 is {status}", TASK, "1.1", "--result", "r", "-m", "s"
    )


@pytest.mark.parametrize(
    ("flag", "text", "reason"),
    [
        ("--result", "", "empty"),
        ("--result", "bell\x07", "invisible"),
        ("--result", "a <!-- b", "<!--"),
        ("--result", "a ``` b", "```"),
        ("--context", "GATE APPROVAL: M1", "GATE APPROVAL"),
        ("--result", "CRITICAL_PATH_REVIEW x", "CRITICAL_PATH_REVIEW"),
    ],
)
def test_refuses_bad_text(
    repo: Path, capsys: pytest.CaptureFixture[str], flag: str, text: str, reason: str
) -> None:
    _stage_code(repo)
    args = [TASK, "1.1", "--result", "ok", "-m", "s"]
    if flag == "--result":
        args[3] = text
    else:
        args += [flag, text]
    _assert_refused(repo, capsys, reason, *args)


def test_refuses_malformed_step(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _stage_code(repo)
    _assert_refused(repo, capsys, "1x1", TASK, "1x1", "--result", "r", "-m", "s")


def test_refuses_nothing_staged(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _assert_refused(
        repo, capsys, "nothing staged", TASK, "1.1", "--result", "r", "-m", "s"
    )


def test_refuses_aa_ma_only_with_code_staged(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _stage_code(repo)
    _assert_refused(
        repo,
        capsys,
        "--aa-ma-only but code is staged",
        TASK,
        "1.1",
        "--result",
        "r",
        "-m",
        "s",
        "--aa-ma-only",
    )


def test_refuses_partially_staged_tasks(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (repo / TASKS).write_text(TASKS_MD + "\nstaged\n")
    _git(repo, "add", TASKS.as_posix())
    (repo / TASKS).write_text(TASKS_MD + "\nstaged\nand not\n")
    _stage_code(repo)
    _assert_refused(
        repo, capsys, "partially staged", TASK, "1.1", "--result", "r", "-m", "s"
    )


def test_refuses_context_without_context_log(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _git(repo, "rm", "-q", CTX.as_posix())
    _git(repo, "commit", "-qm", "no ctx")
    _stage_code(repo)
    _assert_refused(
        repo,
        capsys,
        "context-log",
        TASK,
        "1.1",
        "--result",
        "r",
        "--context",
        "c",
        "-m",
        "s",
    )


def test_refuses_path_task(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _stage_code(repo)
    _assert_refused(repo, capsys, "task", "../x", "1.1", "--result", "r", "-m", "s")


def test_refuses_symlinked_provenance(
    repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    outside = tmp_path / "outside.log"
    outside.write_text("keep\n")
    (repo / PROV).unlink()
    (repo / PROV).symlink_to(outside)
    _stage_code(repo)
    _assert_refused(repo, capsys, "symlink", TASK, "1.1", "--result", "r", "-m", "s")
    assert outside.read_text() == "keep\n"


def test_refuses_unreadable_tasks(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # An unclosed fence after the target step: the step is found, the gate refuses.
    (repo / TASKS).write_text(TASKS_MD + "\n```\nnever closed\n")
    _git(repo, "commit", "-qam", "unclosed")
    _stage_code(repo)
    _assert_refused(repo, capsys, "gate:", TASK, "1.1", "--result", "r", "-m", "s")


def test_security_hook_exit_2_refuses(
    repo: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("STUB_RC", "2")
    _stage_code(repo)
    before = _snapshot(repo)
    assert _sync() == 1
    err = _stderr_lines(capsys.readouterr().err)
    refusals = [line for line in err if line.startswith("aa-ma-sync: refused: ")]
    assert refusals == ["aa-ma-sync: refused: security check blocked the commit"]
    assert _snapshot(repo) == before
    payload = (Path(os.environ["CLAUDE_HOME"]) / "hook-stdin").read_text()
    assert '"tool_name": "Bash"' in payload or '"tool_name":"Bash"' in payload
    assert "git commit -F" in payload


def test_security_hook_exit_1_is_a_notice(
    repo: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("STUB_RC", "1")
    _stage_code(repo)
    assert _sync() == 0
    err = capsys.readouterr().err
    assert "aa-ma-sync:" in err and "refused" not in err


# ---------------------------------------------------------------- failures after writing


def test_gate_check_fails_after_write_rolls_back(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = gate.answer
    calls = {"n": 0}

    def flaky(*args: object, **kwargs: object) -> gate.GateAnswer:
        calls["n"] += 1
        if calls["n"] == 1:
            return real(*args, **kwargs)
        return gate.GateAnswer(2, None, ("injected",))

    monkeypatch.setattr(gate, "answer", flaky)
    _stage_code(repo)
    before = _snapshot(repo)
    assert _sync() == 3
    assert _snapshot(repo) == before


def test_head_moved_is_not_restored(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    real = subprocess.run

    def commit_then_fail(argv: list[str], *args: Any, **kwargs: Any) -> Any:
        proc = real(argv, *args, **kwargs)
        if "commit" in argv and "-F" in argv:
            return subprocess.CompletedProcess(argv, 1)
        return proc

    monkeypatch.setattr(subprocess, "run", commit_then_fail)
    _stage_code(repo)
    head = _git(repo, "rev-parse", "HEAD")
    assert _sync() == 3
    assert _git(repo, "rev-parse", "HEAD") != head
    assert "- Status: COMPLETE" in _step_block((repo / TASKS).read_text(), "1.1")
    assert "HEAD moved" in capsys.readouterr().err


# ---------------------------------------------------------------- usage and invariants


@pytest.mark.parametrize(
    "args",
    [
        [TASK, "1.1", "--result", "r", "-m", "s", "-F", "f"],
        [TASK, "1.1", "-m", "s"],
    ],
)
def test_usage_errors_exit_2(repo: Path, args: list[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        sync.main(args)
    assert exc.value.code == 2


def test_never_pushes(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    remote_before = _git(repo, "ls-remote", "origin")
    seen: list[list[str]] = []
    real = subprocess.run

    def spy(argv: list[str], *args: Any, **kwargs: Any) -> Any:
        seen.append([str(a) for a in argv])
        return real(argv, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", spy)
    _stage_code(repo)
    assert _sync() == 0
    monkeypatch.undo()
    assert _git(repo, "ls-remote", "origin") == remote_before
    assert any("commit" in argv for argv in seen)
    assert not any("push" in argv for argv in seen)


def test_tasks_written_once(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[str] = []
    real = safe_write.safe_replace

    def spy(root: Any, file: Any, data: bytes) -> None:
        calls.append(Path(file).name)
        return real(root, file, data)

    monkeypatch.setattr(safe_write, "safe_replace", spy)
    _stage_code(repo)
    assert _sync() == 0
    assert calls == [TASKS.name]


# ---------------------------------------------------------------- §6.8 review fixes

REPO = Path(__file__).resolve().parents[1]


def test_keyboard_interrupt_during_commit_rolls_back(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    real = subprocess.run

    def interrupt(argv: list[str], *args: Any, **kwargs: Any) -> Any:
        if "commit" in argv and "-F" in argv:
            raise KeyboardInterrupt
        return real(argv, *args, **kwargs)

    _stage_code(repo)
    before = _snapshot(repo)
    monkeypatch.setattr(subprocess, "run", interrupt)
    with pytest.raises(KeyboardInterrupt):
        _sync()
    monkeypatch.undo()
    assert _snapshot(repo) == before


def test_unreadable_short_sha_after_commit_is_still_success(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    real = sync.git

    def no_short(args: list[str], *rest: Any, **kwargs: Any) -> str:
        if args[:2] == ["rev-parse", "--short"]:
            raise GitError("injected", args, 1, "injected")
        return real(args, *rest, **kwargs)

    _stage_code(repo)
    head = _git(repo, "rev-parse", "HEAD")
    monkeypatch.setattr(sync, "git", no_short)
    assert _sync() == 0
    assert _git(repo, "rev-parse", "HEAD") != head
    assert capsys.readouterr().out.startswith("aa-ma-sync: committed ")


def test_os_error_before_write_is_a_one_line_refusal(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def full(*args: Any, **kwargs: Any) -> Any:
        raise OSError("disk full")

    _stage_code(repo)
    before = _snapshot(repo)
    monkeypatch.setattr(tempfile, "mkstemp", full)
    assert _sync() == 1
    err = _stderr_lines(capsys.readouterr().err)
    assert len(err) == 1 and err[0].startswith("aa-ma-sync: refused: ")
    assert "disk full" in err[0]
    assert _snapshot(repo) == before


def test_security_hook_that_cannot_start_is_a_notice(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    real = subprocess.run

    def no_bash(argv: list[str], *args: Any, **kwargs: Any) -> Any:
        if argv[0] == "bash":
            raise FileNotFoundError("bash")
        return real(argv, *args, **kwargs)

    _stage_code(repo)
    monkeypatch.setattr(subprocess, "run", no_bash)
    assert _sync() == 0
    err = capsys.readouterr().err
    assert "security check not run" in err and "refused" not in err


def test_security_hook_gets_no_git_redirects(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _stage_code(repo)
    monkeypatch.setenv("GIT_INDEX_FILE", str(repo / "elsewhere.index"))
    assert _sync() == 0
    monkeypatch.delenv("GIT_INDEX_FILE")
    env = (Path(os.environ["CLAUDE_HOME"]) / "hook-env").read_text()
    assert "GIT_INDEX_FILE=" not in env


def _claude_home_with_hook(root: Path, rel: str) -> Path:
    """A fresh CLAUDE_HOME holding the stub hook at ``rel`` only."""
    claude = root.parent / f"claude-{rel.replace('/', '-')}"
    hook = claude / rel
    hook.parent.mkdir(parents=True)
    hook.write_text(STUB_HOOK)
    hook.chmod(0o755)
    return claude


def test_security_check_runs_hook_from_hooks_lib(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # install.sh links the hook into $CLAUDE_HOME/hooks/lib/ — that is where it must be found.
    claude = _claude_home_with_hook(repo, "hooks/lib/security-static-check.sh")
    monkeypatch.setenv("CLAUDE_HOME", str(claude))
    _stage_code(repo)
    assert _sync() == 0
    assert (claude / "hook-stdin").exists()


def test_security_check_ignores_hook_outside_lib(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Only the installer's path counts: a hook left at $CLAUDE_HOME/hooks/ is not run.
    claude = _claude_home_with_hook(repo, "hooks/security-static-check.sh")
    monkeypatch.setenv("CLAUDE_HOME", str(claude))
    _stage_code(repo)
    assert _sync() == 0
    assert not (claude / "hook-stdin").exists()
    assert "security check not run" in capsys.readouterr().err


def test_status_value_replaced_and_tail_kept() -> None:
    raw = TASKS_MD.replace(
        "### Sub-step 1.1: Do a thing\n- Status: PENDING",
        "### Sub-step 1.1: Do a thing\n- **Status:** IN_PROGRESS (waiting on X)",
    )
    block = _step_block(sync.complete_step(raw, "1.1", "R"), "1.1")
    assert block.split("\n")[1] == "- **Status:** COMPLETE (waiting on X)"


@pytest.mark.parametrize("char", ["\u200b", "\u202e", "\ufeff", "\u2060"])
def test_clean_text_refuses_format_characters(char: str) -> None:
    with pytest.raises(sync.SyncRefused):
        sync.clean_text(f"TESTS{char}_VERIFIED")


def test_refuses_unclosed_fence_before_the_step(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    (repo / TASKS).write_text(
        TASKS_MD.replace("### Sub-step 1.1:", "```\n### Sub-step 1.1:", 1)
    )
    _git(repo, "commit", "-qam", "unclosed before")
    _stage_code(repo)
    _assert_refused(repo, capsys, "gate:", TASK, "1.1", "--result", "r", "-m", "s")


CORPUS = sorted(
    glob.glob(str(REPO / ".claude/dev/**/*-tasks.md"), recursive=True)
    + glob.glob(str(REPO / "tests/fixtures/**/*tasks*.md"), recursive=True)
)


@pytest.mark.parametrize("path", CORPUS, ids=lambda p: Path(p).name)
def test_live_lines_agrees_with_grammar_sanitize(path: str) -> None:
    raw = Path(path).read_text(encoding="utf-8")
    live = sync.live_lines(raw)
    lines = raw.split("\n")
    for regex in (grammar.STEP_RE, grammar.MILESTONE_RE):
        want = [m.group(0) for m in regex.finditer(grammar.sanitize(raw))]
        got = [ln for ln, ok in zip(lines, live) if ok and regex.match(ln)]
        assert got == want


def test_corpus_is_not_empty() -> None:
    assert len(CORPUS) >= 1


def test_evidence_tokens_cover_what_the_gate_writes() -> None:
    skill = REPO / "claude-code/skills/execute-aa-ma-milestone"
    text = "".join(
        p.read_text()
        for p in [skill / "SKILL.md", *sorted((skill / "scripts").glob("*.sh"))]
    )
    written = set(re.findall(r"\] ([A-Z][A-Z_]{5,}) —", text))
    assert written  # the scan found the fence tokens
    for token in written | {"PROTOTYPE —", "GATE APPROVAL"}:
        assert token in text
        assert token in sync.EVIDENCE_TOKENS


def test_footer_matches_aa_ma_footer_sh(repo: Path) -> None:
    lib = REPO / "claude-code/hooks/lib/aa-ma-footer.sh"
    out = subprocess.run(
        ["bash", "-c", f'. "{lib}"; emit_aa_ma_footer'],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert out.strip() == sync.footer(TASK) == FOOTER
