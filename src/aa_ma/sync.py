"""aa-ma-sync: complete one AA-MA sub-step and commit it with the staged code.

One call per sub-step: sets the step's ``Status: COMPLETE`` and its Result Log in
``<task>-tasks.md``, appends a ``STEP COMPLETE`` line to ``<task>-provenance.log`` (and,
with ``--context``, an entry to ``<task>-context-log.md``), then commits those files
together with whatever code is already staged, under the AA-MA footer. It never pushes,
never runs tests and never writes a number it computed (L-071).

Spec: ``.claude/dev/completed/aa-ma-sync/aa-ma-sync-plan.md``, Milestone 2. Exit codes:
0 committed; 1 refused, nothing changed; 3 failed after writing, the sync files restored
(unless HEAD moved: then nothing is restored and the message says so); argparse usage
errors exit 2.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from aa_ma import gate, grammar, safe_write
from aa_ma.enforce import _INVISIBLE_RE, read_step_status
from aa_ma.gitutil import GitError, git, split_z

COMMIT_TIMEOUT_S = (
    300  # why: repo hooks run ruff, gitleaks, zizmor; signing may wait on an agent
)
HOOK_TIMEOUT_S = 120  # why: ruff + regex over up to 250 staged/modified/untracked .py (250 x 2.1k lines measured 30 s)
EXIT_REFUSED = 1  # why: refused before any write; nothing changed
EXIT_FAILED = (
    3  # why: failed after writing; the sync files were restored unless HEAD moved
)
_HOOK_BLOCKED = 2  # why: a Claude Code PreToolUse hook exits 2 to block
_COMMENT_OPEN, _COMMENT_CLOSE = "<!--", "-->"

EVIDENCE_TOKENS = (
    "CRITICAL_PATH_REVIEW",
    "TESTS_VERIFIED",
    "IMPACT_VERIFIED",
    "DIAGRAM_VERIFIED",
    "CODE_INTEL_REFRESH",
    "PROTOTYPE —",
    "GATE APPROVAL",
    "Decision:",
)
"""Gate evidence and approval markers: free text carrying one could forge a gate line."""

_SCRUBBED_ENV = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_INDEX_FILE",
    "GIT_OBJECT_DIRECTORY",
    "GIT_COMMON_DIR",
    "GIT_NAMESPACE",
)
_STDERR_FD = (
    2  # why: git's own stdout goes to stderr, so stdout stays the one result line
)
_IN_FLIGHT = frozenset({"PENDING", "IN_PROGRESS"})
_TASK_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
_STEP_ARG_RE = re.compile(r"^\d+\.\d+$")
_FENCE_RUN_RE = re.compile(r"`{3,}|~{3,}")
_HEADING_RE = re.compile(r"^#{2,3}(?:[ \t]|$)")
_STATUS_LINE_RE = re.compile(
    r"^(?P<lead>(?P<indent>[ \t]*)(?:-[ \t]+)?\*{0,2}Status\*{0,2}:\*{0,2}[ \t]*)(?P<value>\S+)"
)
# Result Log placeholders: `[placeholder]` from the aa-ma-plan skill's tasks.md template,
# `[MANDATORY …]` from the aa-ma-execution skill's, `[pending]` from the aa-ma-scribe agent.
_PLACEHOLDER_RE = re.compile(r"^(?:|\[pending\]|\[placeholder\]|\[MANDATORY[^\]]*\])$")

RESULT_LOG_RE = re.compile(
    r"^(?P<indent>[ \t]*)-[ \t]*(?:\*\*Result Log:\*\*|\*\*Result Log\*\*:|Result Log:)"
    r"[ \t]*(?P<value>.*?)[ \t]*$"
)
"""A Result Log line, empty value included (``grammar.field_pattern`` skips empty ones)."""


class SyncRefused(Exception):
    """A refusal; its message is the reason printed after ``refused: ``."""


class _AfterWrite(Exception):
    """A failure after the first write: the caller rolls back and exits 3."""


def clean_text(text: str) -> str:
    """Flatten ``text`` to one line and refuse what could corrupt or forge AA-MA files.

    Args:
        text: A ``--result`` or ``--context`` value.

    Returns:
        ``text`` with every whitespace run collapsed to one space, stripped.

    Raises:
        SyncRefused: empty, an invisible control character, an HTML comment marker,
            a fence run (3+ backticks or tildes) or a gate evidence token.
    """
    bad = _INVISIBLE_RE.search(text)
    if bad:
        raise SyncRefused(f"invisible character U+{ord(bad.group()):04X}")
    fmt = next((ch for ch in text if unicodedata.category(ch) == "Cf"), None)
    if fmt is not None:
        # why: zero-width and bidi characters let text render as an evidence line it is not
        raise SyncRefused(f"invisible format character U+{ord(fmt):04X}")
    flat = " ".join(text.split())
    if not flat:
        raise SyncRefused("empty text")
    for marker in (_COMMENT_OPEN, _COMMENT_CLOSE):
        if marker in flat:
            raise SyncRefused(f"contains {marker!r}")
    run = _FENCE_RUN_RE.search(flat)
    if run:
        raise SyncRefused(f"contains a fence run {run.group()!r}")
    for token in EVIDENCE_TOKENS:
        if token in flat:
            raise SyncRefused(f"contains gate evidence token {token!r}")
    return flat


def live_lines(raw: str) -> list[bool]:
    r"""Per raw line, False when it is inside an HTML comment span or a fence.

    Same order as ``grammar.sanitize``: comments first, then fences. A comment span is
    replaced by its own newlines so line numbers hold; an unclosed ``<!--`` is left in
    place, as ``plan_parsers._strip_html_comments`` leaves it.

    Args:
        raw: The file text, split on ``\n`` only.

    Returns:
        One flag per line: True when the line is markup a parser reads.
    """
    lines = raw.split("\n")
    in_span = [False] * len(lines)
    out: list[str] = []
    pos = 0
    while True:
        start = raw.find(_COMMENT_OPEN, pos)
        end = (
            raw.find(_COMMENT_CLOSE, start + len(_COMMENT_OPEN)) if start != -1 else -1
        )
        if end == -1:
            out.append(raw[pos:])
            break
        stop = end + len(_COMMENT_CLOSE)
        first = raw.count("\n", 0, start)
        for i in range(first, first + raw.count("\n", start, stop) + 1):
            in_span[i] = True
        out.append(raw[pos:start] + "\n" * raw.count("\n", start, stop))
        pos = stop
    masked = grammar.scan_fences("".join(out)).stripped.split("\n")
    return [not span and m == r for span, m, r in zip(in_span, masked, lines)]


def locate_step(raw: str, step: str) -> tuple[str, int, int]:
    """Find step ``step`` on live lines.

    Args:
        raw: tasks.md text.
        step: ``N.M``.

    Returns:
        ``(milestone_number, start, end)``: the nearest live milestone heading above the
        step, and the raw line span ``[start, end)`` from the step heading to the next live
        ``##``/``###`` heading or EOF.

    Raises:
        SyncRefused: ``unknown step`` or ``ambiguous step``.
    """
    lines = [line.rstrip("\r") for line in raw.split("\n")]
    live = live_lines(raw)
    hits = [
        i
        for i, line in enumerate(lines)
        if live[i]
        and (m := grammar.CANONICAL_STEP_RE.match(line))
        and m.group("number") == step
    ]
    if not hits:
        raise SyncRefused(f"unknown step {step}")
    if len(hits) > 1:
        raise SyncRefused(f"ambiguous step {step}")
    start = hits[0]
    number = next(
        (
            m.group("number")
            for i in range(start - 1, -1, -1)
            if live[i] and (m := grammar.MILESTONE_RE.match(lines[i]))
        ),
        None,
    )
    if number is None:
        raise SyncRefused(f"step {step} is under no milestone heading")
    end = next(
        (
            i
            for i in range(start + 1, len(lines))
            if live[i] and _HEADING_RE.match(lines[i])
        ),
        len(lines),
    )
    return number, start, end


def complete_step(raw: str, step: str, result: str) -> str:
    """Return ``raw`` with step ``step`` set COMPLETE and its Result Log written, in one edit.

    An existing Result Log value is kept as ``<existing>; <result>`` unless it is a
    placeholder (empty, ``[pending]``, ``[placeholder]``, ``[MANDATORY …]``), which is
    replaced. With no Result Log line one is inserted after ``Status``. Line endings are
    preserved line by line.

    Raises:
        SyncRefused: the step is unknown, ambiguous, or not PENDING / IN_PROGRESS.
    """
    _, start, end = locate_step(raw, step)
    lines = raw.split("\n")
    status = read_step_status("\n".join(lines[start:end]))
    if not status.is_valid:
        raise SyncRefused(f"step {step}: {status.error}")
    if status.value not in _IN_FLIGHT:
        raise SyncRefused(f"step {step} is {status.value or 'without a Status: line'}")
    live = live_lines(raw)
    span = [i for i in range(start + 1, end) if live[i]]
    status_at = next((i for i in span if _STATUS_LINE_RE.match(lines[i])), None)
    if status_at is None:
        raise SyncRefused(f"step {step}: no live Status: line")
    st = _STATUS_LINE_RE.match(lines[status_at])
    indent, eol = st.group("indent"), "\r" if lines[status_at].endswith("\r") else ""
    lines[status_at] = (
        f"{st.group('lead')}COMPLETE{lines[status_at][st.end('value') :]}"
    )
    log_at = next((i for i in span if RESULT_LOG_RE.match(lines[i].rstrip("\r"))), None)
    if log_at is None:
        lines.insert(status_at + 1, f"{indent}- Result Log: {result}{eol}")
        return "\n".join(lines)
    line = lines[log_at]
    eol = "\r" if line.endswith("\r") else ""
    match = RESULT_LOG_RE.match(line.rstrip("\r"))
    value = match.group("value")
    new = result if _PLACEHOLDER_RE.match(value) else f"{value}; {result}"
    prefix = line[: match.start("value")].rstrip(" \t")
    lines[log_at] = f"{prefix} {new}{eol}"
    return "\n".join(lines)


def provenance_line(now: datetime, step: str, result: str) -> str:
    """``[<iso seconds>] STEP COMPLETE — <step> — <result>`` (``now`` is timezone-aware)."""
    return f"[{now.isoformat(timespec='seconds')}] STEP COMPLETE — {step} — {result}"


def context_entry(today: date, step: str, text: str) -> str:
    r"""``\n## [YYYY-MM-DD] Step <step>\n<text>``; ``safe_append`` adds the final newline."""
    return f"\n## [{today.isoformat()}] Step {step}\n{text}"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="aa-ma-sync",
        description="Complete one AA-MA sub-step and commit it with the staged code. Never pushes.",
    )
    parser.add_argument("task", help="task name: .claude/dev/active/<task>")
    parser.add_argument("step", help="sub-step number N.M")
    parser.add_argument("--result", required=True, help="Result Log text (one line)")
    parser.add_argument("--context", help="also append a context-log entry")
    message = parser.add_mutually_exclusive_group(required=True)
    message.add_argument("-m", dest="subject", help="commit message")
    message.add_argument(
        "-F",
        dest="msgfile",
        help="read the commit message from a file; - reads stdin",
    )
    parser.add_argument(
        "--aa-ma-only",
        action="store_true",
        help="commit only the task's AA-MA files; refuses when code is staged",
    )
    return parser


@dataclass
class _Run:
    """What one sync call has resolved and recorded."""

    root: Path
    task_dir: Path
    files: tuple[Path, Path, Path]  # tasks, provenance, context-log
    step: str
    result: str
    context: str | None
    message: str
    saved: dict[Path, bytes | None] = field(default_factory=dict)
    staged: set[str] = field(default_factory=set)
    head: str = ""

    def rel(self, path: Path) -> str:
        """``path`` relative to the repo root, as git prints it."""
        return path.relative_to(self.root).as_posix()


def main(argv: list[str] | None = None) -> int:
    """``aa-ma-sync TASK STEP --result TEXT [--context TEXT] (-m SUBJECT | -F FILE) [--aa-ma-only]``.

    Args:
        argv: Arguments; ``sys.argv[1:]`` when None.

    Returns:
        0 committed, 1 refused, 3 failed after writing.
    """
    args = _parser().parse_args(argv)
    msgfile = None
    try:
        run = _prepare(args)
        fd, msgfile = tempfile.mkstemp(prefix="aa-ma-sync-", suffix=".txt")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(run.message)
        _security_check(run, msgfile)
        edit = _plan_edit(run)
        return _write_and_commit(run, edit, msgfile)
    except (SyncRefused, GitError, OSError) as exc:
        sys.stderr.write(f"aa-ma-sync: refused: {exc}\n")
        return EXIT_REFUSED
    finally:
        if msgfile is not None:
            os.unlink(msgfile)


def _prepare(args: argparse.Namespace) -> _Run:
    """Steps (a)-(e): validate arguments, resolve files, refuse unsafe or ambiguous state."""
    task, step = args.task, args.step
    if not _TASK_RE.match(task) or ".." in task:
        raise SyncRefused(f"task {task!r} is not a plain task name")
    if not _STEP_ARG_RE.match(step):
        raise SyncRefused(f"step {step!r} is not N.M")
    result = _clean("--result", args.result)
    context = None if args.context is None else _clean("--context", args.context)
    try:
        root = Path(git(["rev-parse", "--show-toplevel"], Path.cwd()).strip())
    except GitError as exc:
        raise SyncRefused(f"not in a git repository ({exc})") from exc
    task_dir = root / ".claude" / "dev" / "active" / task
    files = tuple(
        task_dir / f"{task}-{name}"
        for name in ("tasks.md", "provenance.log", "context-log.md")
    )
    run = _Run(root, task_dir, files, step, result, context, _message(args, task))
    needed = files[:2] + ((files[2],) if context is not None else ())
    for path in needed:
        if not os.path.lexists(path):
            raise SyncRefused(f"missing {run.rel(path)}")
    for path in files:
        reason = safe_write.target_ok(root, path)
        if reason is not None:
            raise SyncRefused(f"{run.rel(path)}: {reason}")
    _refuse_index_state(run, aa_ma_only=args.aa_ma_only)
    return run


def _clean(flag: str, text: str) -> str:
    try:
        return clean_text(text)
    except SyncRefused as exc:
        raise SyncRefused(f"{flag}: {exc}") from exc


def _message(args: argparse.Namespace, task: str) -> str:
    """The commit message with the AA-MA footer as its last line, appended once."""
    if args.msgfile is not None:
        try:
            if args.msgfile == "-":
                # As `git commit -F -`; bytes decoded as UTF-8, the same as a file.
                text = sys.stdin.buffer.read().decode("utf-8")
            else:
                text = Path(args.msgfile).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise SyncRefused(f"cannot read -F {args.msgfile}: {exc}") from exc
    else:
        text = args.subject
    text = text.rstrip("\n")
    if not text.strip():
        raise SyncRefused("empty commit message")
    if footer(task) in text.split("\n"):
        return text + "\n"
    return text + ("\n" if "\n\n" in text else "\n\n") + footer(task) + "\n"


def footer(task: str) -> str:
    """The AA-MA commit footer line; pinned to ``aa-ma-footer.sh`` by a parity test."""
    return f"[AA-MA Plan] {task} .claude/dev/active/{task}"


def _names(run: _Run, args: list[str], paths: tuple[str, ...] = ()) -> set[str]:
    return set(split_z(git([*args, "--name-only", "-z"], run.root, paths=paths)))


def _refuse_index_state(run: _Run, *, aa_ma_only: bool) -> None:
    """Steps (d)-(e): a partially staged sync file; nothing (or, with --aa-ma-only, code) staged."""
    rels = tuple(run.rel(f) for f in run.files)
    partial = _names(run, ["diff"], rels) & _names(run, ["diff", "--cached"], rels)
    if partial:
        raise SyncRefused(f"partially staged: {', '.join(sorted(partial))}")
    prefix = run.rel(run.task_dir) + "/"
    code = {n for n in _names(run, ["diff", "--cached"]) if not n.startswith(prefix)}
    if not code and not aa_ma_only:
        raise SyncRefused("nothing staged")
    if code and aa_ma_only:
        raise SyncRefused("--aa-ma-only but code is staged")


def _security_check(run: _Run, msgfile: str) -> None:
    """Step (f): the Claude-side security hook, run on a synthetic commit command."""
    home = os.environ.get("CLAUDE_HOME") or str(Path.home() / ".claude")
    # why: install.sh links hooks only into $CLAUDE_HOME/hooks/lib/, where settings.json runs them.
    hook = Path(home) / "hooks" / "lib" / "security-static-check.sh"
    if not hook.is_file():
        sys.stderr.write(f"aa-ma-sync: security check not run: {hook} not found\n")
        return
    payload = {
        "tool_name": "Bash",
        "tool_input": {"command": f"git commit -F {msgfile}\n{run.message}"},
    }
    env = {k: v for k, v in os.environ.items() if k not in _SCRUBBED_ENV}
    try:
        proc = subprocess.run(  # noqa: S603  # why: fixed argv (bash + the installed hook path), no shell
            ["bash", str(hook)],  # noqa: S607  # why: bash from PATH, as the hook runs under Claude Code
            input=json.dumps(payload),
            cwd=run.root,
            env=env,
            capture_output=True,
            text=True,
            timeout=HOOK_TIMEOUT_S,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise SyncRefused(f"security check timed out after {HOOK_TIMEOUT_S}s") from exc
    except OSError as exc:
        sys.stderr.write(f"aa-ma-sync: security check not run: {exc}\n")
        return
    sys.stderr.write(proc.stdout + proc.stderr)
    if proc.returncode == _HOOK_BLOCKED:
        raise SyncRefused("security check blocked the commit")
    if proc.returncode != 0:
        sys.stderr.write(
            f"aa-ma-sync: security check exited {proc.returncode}; continuing (its own fail-open)\n"
        )


@dataclass(frozen=True)
class _Edit:
    """The computed edit and the gate's reading before it."""

    text: str
    milestone: str
    before: gate.GateAnswer
    numbers: list[str]


def _plan_edit(run: _Run) -> _Edit:
    """Step (g): find the step, ask the gate, compute the edit and record the state to restore."""
    tasks = run.files[0]
    try:
        text = tasks.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise SyncRefused(f"cannot read {run.rel(tasks)}: {exc}") from exc
    if grammar.has_unterminated_fence(text):
        raise SyncRefused(
            f"gate: {run.rel(tasks)}: unclosed code fence hides everything after it"
        )
    milestone, _, _ = locate_step(text, run.step)
    answer = gate.answer(tasks, number=milestone, step=run.step)
    if answer.exit_code != 0:
        first = answer.errors[0] if answer.errors else f"exit {answer.exit_code}"
        raise SyncRefused(f"gate: {first}")
    new_text = complete_step(text, run.step, run.result)
    numbers = [b.number for b in grammar.split_milestones(text.replace("\r\n", "\n"))]
    run.head = git(["rev-parse", "HEAD"], run.root).strip()
    run.saved = {f: f.read_bytes() if f.exists() else None for f in run.files}
    run.staged = _names(run, ["diff", "--cached"], tuple(run.rel(f) for f in run.files))
    return _Edit(new_text, milestone, answer, numbers)


def _write_and_commit(run: _Run, edit: _Edit, msgfile: str) -> int:
    """Steps (h)-(k): write, re-check with the gate, stage and commit; roll back on failure."""
    tasks, prov, ctx = run.files
    now = datetime.now().astimezone()
    try:
        safe_write.safe_replace(run.root, tasks, edit.text.encode("utf-8"))
        gap = "\n" if run.saved[prov] and not run.saved[prov].endswith(b"\n") else ""
        safe_write.safe_append(
            run.root, prov, gap + provenance_line(now, run.step, run.result)
        )
        if run.context is not None:
            safe_write.safe_append(
                run.root, ctx, context_entry(now.date(), run.step, run.context)
            )
        _recheck(run, edit)
        git(["add"], run.root, paths=tuple(run.rel(f) for f in run.files if f.exists()))
        _commit(run, msgfile)
    except Exception as exc:  # noqa: BLE001  # why: any failure after the first write rolls back; _rollback reports it
        return _rollback(run, str(exc) or type(exc).__name__)
    except BaseException:
        _rollback(
            run, "interrupted"
        )  # why: Ctrl-C mid-commit still restores, then propagates
        raise
    try:
        short = git(["rev-parse", "--short", "HEAD"], run.root).strip()
    except GitError as exc:
        sys.stderr.write(
            f"aa-ma-sync: committed, but the short sha is unreadable: {exc}\n"
        )
        short = "(sha unreadable)"
    sys.stdout.write(f"aa-ma-sync: committed {short} — step {run.step}\n")
    return 0


def _recheck(run: _Run, edit: _Edit) -> None:
    """Step (i): only the target step changed, as the gate reads the written file."""
    before = edit.before
    after = gate.answer(run.files[0], number=edit.milestone, step=run.step)
    if after.exit_code != 0 or after.milestone is None or after.step is None:
        raise _AfterWrite(
            f"gate re-check failed: {'; '.join(after.errors) or after.exit_code}"
        )
    drop = 1 if before.step.status == "PENDING" else 0
    if after.step.status != "COMPLETE":
        raise _AfterWrite(f"gate re-check: step {run.step} reads {after.step.status}")
    if after.milestone.pending_steps != before.milestone.pending_steps - drop:
        raise _AfterWrite("gate re-check: pending count changed by more than this step")
    text = run.files[0].read_bytes().decode("utf-8").replace("\r\n", "\n")
    if [b.number for b in grammar.split_milestones(text)] != edit.numbers:
        raise _AfterWrite("gate re-check: the milestone list changed")


def _commit(run: _Run, msgfile: str) -> None:
    """Step (j): ``git commit -F``; repo hooks run, git's output goes to stderr."""
    env = {k: v for k, v in os.environ.items() if k not in _SCRUBBED_ENV}
    proc = subprocess.run(  # noqa: S603  # why: fixed git argv, no shell; message from a file
        ["git", "-c", "core.fsmonitor=false", "commit", "-F", msgfile],  # noqa: S607  # why: git from PATH, as every gitutil call
        cwd=run.root,
        env=env,
        stdout=_STDERR_FD,
        timeout=COMMIT_TIMEOUT_S,
        check=False,
    )
    if proc.returncode != 0:
        raise _AfterWrite(f"git commit exited {proc.returncode}")


def _rollback(run: _Run, reason: str) -> int:
    """Step (k): restore the sync files' bytes and index state, unless HEAD moved."""
    try:
        moved = git(["rev-parse", "HEAD"], run.root).strip() != run.head
    except GitError as exc:
        sys.stderr.write(
            f"aa-ma-sync: failed: {reason}; HEAD unreadable ({exc}); nothing restored\n"
        )
        return EXIT_FAILED
    if moved:
        sys.stderr.write(
            f"aa-ma-sync: failed: {reason}; commit may have landed (HEAD moved); check git log\n"
        )
        return EXIT_FAILED
    try:
        for path, data in run.saved.items():
            if data is not None:
                safe_write.safe_replace(run.root, path, data)
        rels = [run.rel(f) for f in run.files if f.exists()]
        restage = tuple(r for r in rels if r in run.staged)
        unstage = tuple(r for r in rels if r not in run.staged)
        if restage:
            git(["add"], run.root, paths=restage)
        if unstage:
            git(["reset", "-q"], run.root, paths=unstage)
    except (safe_write.UnsafeTarget, OSError, GitError) as exc:
        sys.stderr.write(f"aa-ma-sync: failed: {reason}; rollback incomplete: {exc}\n")
        return EXIT_FAILED
    sys.stderr.write(
        f"aa-ma-sync: failed: {reason}; {run.rel(run.task_dir)} sync files restored\n"
    )
    return EXIT_FAILED
