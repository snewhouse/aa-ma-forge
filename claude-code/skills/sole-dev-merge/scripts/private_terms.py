"""Private-terms scanner: keep private names, home paths and e-mails out of a public repo.

Two layers, because the forge is a public repo:

* **Public layer** — regexes for home-directory paths and e-mail addresses, plus,
  only when ``nickname=True``, the maintainer's nickname used as an addressee. The
  nickname check is scoped to promoted skill dirs: plans and ADRs may name the
  maintainer, whose name is already public through git authorship.
* **Private layer** — a plaintext list of private terms that never enters git. It is
  read from ``$AA_MA_PRIVATE_TERMS`` (default ``~/.claude/private-terms.txt``) and
  matched case-insensitively as substrings, so multi-word and hyphenated names count.
  When the list is absent (CI), the layer is skipped: one stderr line says so and the
  CLI summary reads ``private=skipped``, so a skip is never mistaken for a clean scan.
  An unreadable list fails closed (``TermsUnreadable``; CLI exit 2).

Two CLI modes; stdlib only, so ``sdm.sh`` can run it with ``python3 -I`` in any repo:

* ``private_terms.py [--nickname] PATH...`` scans files and directories and prints one
  ``path:line: kind: term`` line per hit (private terms as ``<private>``), then
  ``hits=N private=active|skipped``.
* ``private_terms.py --range BASE..HEAD [--no-private]`` scans what a push of that range
  publishes: every added line of every commit's diff (merges against their first parent),
  every file name a commit touches and every commit message. Lines already on BASE are
  never read. It prints ``<commit> <path>:<line>: <kind>`` per hit, with any private term
  in the path masked, then ``hits=N commits=M private=active|skipped``. A file-name hit
  has line ``name``; a message hit has path ``(message)``. ``--no-private`` skips the
  private layer (the caller says so); the public layer always runs.
* ``private_terms.py --unpushed REMOTE [--no-private]`` does the same for every commit HEAD
  reaches that no ref of REMOTE holds (``git rev-list HEAD --not --remotes=REMOTE``): what
  a push can publish, even when the caller's base is a local branch.

Exit 0 clean, 1 on any hit, 2 on a usage error, a missing path, a git failure or an
unreadable terms list.
"""

# ruff: noqa: T201  # why: a CLI — hits go to stdout, diagnostics to stderr
from __future__ import annotations

import os
import re
import subprocess
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_TERMS = Path.home() / ".claude" / "private-terms.txt"
# A home dir: /home/<u>, /Users/<u> (macOS) and /mnt/<d>/Users/<u> (WSL), with or
# without a trailing slash. The name needs a letter or digit, so the placeholders
# /home/<user>/ ('<' is not allowed) and /home/.../ (dots only) do not match.
_HOME_RE = re.compile(r"/(?:home|Users)/(?=[A-Za-z0-9._-]*[A-Za-z0-9])[A-Za-z0-9._-]+")
# VCS and tool-cache dirs hold no authored prose. Any other dir, dot-prefixed or not,
# ships with the skill through install.sh, so it is scanned.
_SKIP_DIRS = frozenset({".git", "__pycache__", ".pytest_cache", ".ruff_cache"})
# The lookbehind anchors the local part at its start, so `git@host` SSH remotes are
# skipped as a whole instead of matching from `it@host`.
_EMAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])(?!git@)[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
)
_NICKNAME_RE = re.compile(r"\bSte(?:'s)?\b")
# A diff hunk header: the new file's first line number is group 1.
_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")
_SHA_SHOWN = 12  # hex digits of a commit id in a hit line
# why: git from PATH, as sdm.sh itself runs it; quotePath off keeps names readable
_GIT = ("git", "-c", "core.quotePath=false")
_GIT_TIMEOUT_S = 120  # one git call; a stalled git must fail the scan, not hang ship


class TermsUnreadable(Exception):
    """The private terms list exists but cannot be read; never treated as empty."""


class GitFailed(Exception):
    """A git call for --range failed; the scan cannot vouch for the range."""


@dataclass(frozen=True)
class Hit:
    """One finding: where it is, which rule matched, and the matched text.

    ``term`` is left out of ``repr`` and of equality, so neither a printed hit nor
    pytest's dataclass diff can show a private term; output goes through ``shown``.
    """

    path: Path
    line: int
    kind: str  # home-path | email | nickname | private
    term: str = field(repr=False, compare=False)

    @property
    def shown(self) -> str:
        """The text safe to print: a private term is masked as ``<private>``."""
        return "<private>" if self.kind == "private" else self.term


def _terms_path() -> Path:
    # why: `or` — an empty value means the default, as in sdm.sh's ${VAR:-default}; read as
    # Path("") it would be "." and silently skip the private layer (security review, M4).
    return Path(os.environ.get("AA_MA_PRIVATE_TERMS") or DEFAULT_TERMS).expanduser()


def _load_terms() -> list[str] | None:
    path = _terms_path()
    if not path.is_file():
        print(f"private-terms: {path} absent — private layer skipped", file=sys.stderr)
        return None
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise TermsUnreadable(
            f"private-terms: {path} unreadable ({exc.__class__.__name__})"
        ) from exc
    stripped = (t.strip() for t in lines)
    return [t.lower() for t in stripped if t and not t.startswith("#")]


def _line_hits(
    line: str, terms: Iterable[str], *, nickname: bool
) -> list[tuple[str, str]]:
    """Return ``(kind, matched text)`` for every rule that matches one line."""
    found = [("home-path", m.group()) for m in _HOME_RE.finditer(line)]
    found += [("email", m.group()) for m in _EMAIL_RE.finditer(line)]
    if nickname:
        found += [("nickname", m.group()) for m in _NICKNAME_RE.finditer(line)]
    low = line.lower()
    found += [("private", t) for t in terms if t in low]
    return found


def _files(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        if not p.is_dir():
            out.append(p)
            continue
        for f in sorted(p.rglob("*")):
            parts = f.relative_to(p).parts
            if f.is_file() and not _SKIP_DIRS.intersection(parts[:-1]):
                out.append(f)
    return out


def scan(paths: list[Path], *, nickname: bool = False) -> list[Hit]:
    """Return every G1 hit in ``paths`` (files or directories, recursively)."""
    return _scan(paths, _load_terms(), nickname=nickname)


def _scan(paths: list[Path], terms: list[str] | None, *, nickname: bool) -> list[Hit]:
    hits: list[Hit] = []
    for f in _files(paths):
        try:
            text = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            # why: binary fixtures carry no prose; say so rather than skip silently.
            print(f"private-terms: {f} not UTF-8 text — not scanned", file=sys.stderr)
            continue
        for n, line in enumerate(text.splitlines(), start=1):
            for kind, text_hit in _line_hits(line, terms or (), nickname=nickname):
                hits.append(Hit(f, n, kind, text_hit))
    return hits


# --- --range: what a push would publish -------------------------------------------


def _git(*args: str) -> str:
    try:
        res = subprocess.run(  # noqa: S603  # why: fixed argv; the range is validated
            [*_GIT, *args],
            capture_output=True,
            check=False,
            timeout=_GIT_TIMEOUT_S,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise GitFailed(f"git {args[0]}: {exc.__class__.__name__}") from exc
    if res.returncode != 0:
        msg = res.stderr.decode("utf-8", "replace").strip().splitlines()
        raise GitFailed(
            f"git {args[0]} failed (rc={res.returncode}): {msg[-1] if msg else ''}"
        )
    # why: replace — a non-UTF-8 byte cannot hide an ASCII term or path around it.
    return res.stdout.decode("utf-8", "replace")


def _diff_lines(diff: str) -> Iterable[tuple[str, int, str]]:
    """Yield ``(path, new line number, text)`` for each added line of a ``git show -p``.

    File headers (``---``/``+++``) appear only between ``diff --git`` and the first
    hunk, so a body line whose text starts ``++`` is read as content, not as a header.
    """
    path, n, in_header = "", 0, False
    for raw in diff.split("\n"):
        if raw.startswith("diff --git "):
            in_header = True
            path = raw.split(" b/", 1)[-1]  # replaced by the +++ line when there is one
            continue
        if in_header:
            if raw.startswith("+++ b/"):
                path = raw[6:]
            m = _HUNK_RE.match(raw)
            if m:
                in_header, n = False, int(m.group(1))
            continue
        if raw.startswith("+"):
            yield path, n, raw[1:]
            n += 1
        elif raw.startswith(" "):
            n += 1
        elif raw.startswith("@@"):
            m = _HUNK_RE.match(raw)
            n = int(m.group(1)) if m else n


def _mask(text: str, terms: Iterable[str]) -> str:
    for t in terms:
        text = re.sub(re.escape(t), "<private>", text, flags=re.IGNORECASE)
    return text


def scan_range(revs: list[str], terms: list[str] | None) -> tuple[list[str], int]:
    """Return ``(hit lines, commit count)`` for every commit ``git rev-list revs`` names."""
    commits = _git("rev-list", "--reverse", *revs, "--").split()
    tl = terms or []
    out: list[str] = []
    for sha in commits:
        short = sha[:_SHA_SHOWN]

        def add(path: str, where: str, line: str, _short: str = short) -> None:
            for kind, _ in _line_hits(line, tl, nickname=False):
                out.append(f"{_short} {_mask(path, tl)}:{where}: {kind}")

        for n, line in enumerate(_git("log", "-1", "--format=%B", sha).splitlines(), 1):
            add("(message)", str(n), line)
        names = _git(
            "show", "-z", "--name-only", "--format=", "--diff-merges=first-parent", sha
        )
        for name in filter(None, names.split("\0")):
            add(name, "name", name)
        diff = _git(
            "show", "--format=", "--patch", "--no-color", "--no-ext-diff", "--no-textconv",
            "--src-prefix=a/", "--dst-prefix=b/", "--diff-merges=first-parent", sha,
        )  # fmt: skip
        for path, n, line in _diff_lines(diff):
            add(path, str(n), line)
    return out, len(commits)


def _valid_range(rng: str) -> bool:
    base, sep, head = rng.partition("..")
    # why: '...' is a symmetric difference (would read base's side); '-x' would be an option
    return bool(sep and base and head) and not any(
        s.startswith(("-", ".")) for s in (base, head)
    )


def _revs(mode: str, arg: str) -> list[str] | None:
    """rev-list arguments for ``--range BASE..HEAD`` or ``--unpushed REMOTE``; None if invalid."""
    if mode == "--range":
        return [arg] if _valid_range(arg) else None
    # Everything HEAD reaches that no ref of REMOTE holds: exactly what a push can publish.
    ok = re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", arg)
    return ["HEAD", "--not", f"--remotes={arg}"] if ok else None


def _main_range(argv: list[str]) -> int:
    no_private = "--no-private" in argv
    rest = [a for a in argv if a != "--no-private"]
    revs = _revs(rest[0], rest[1]) if len(rest) == 2 else None
    if revs is None:
        print(
            "private-terms: usage: private_terms.py (--range BASE..HEAD | --unpushed REMOTE) [--no-private]",
            file=sys.stderr,
        )
        return 2
    try:
        terms = None if no_private else _load_terms()
        hits, commits = scan_range(revs, terms)
    except (TermsUnreadable, GitFailed) as exc:
        msg = str(exc)
        print(
            msg if msg.startswith("private-terms:") else f"private-terms: {msg}",
            file=sys.stderr,
        )
        return 2
    for h in hits:
        print(h)
    print(
        f"hits={len(hits)} commits={commits} private={'skipped' if terms is None else 'active'}"
    )
    return 1 if hits else 0


def main(argv: list[str]) -> int:
    """CLI: print hits and a ``hits=N`` summary; exit 1 when anything matched."""
    if argv[:1] in (["--range"], ["--unpushed"]):
        return _main_range(argv)
    nick = "--nickname" in argv
    paths = [Path(a) for a in argv if a != "--nickname"]
    if not paths:
        print(
            "usage: private_terms.py [--nickname] PATH... | --range BASE..HEAD | --unpushed REMOTE",
            file=sys.stderr,
        )
        return 2
    missing = [p for p in paths if not p.exists()]
    if missing:
        print(
            f"private-terms: no such path: {', '.join(map(str, missing))}",
            file=sys.stderr,
        )
        return 2
    try:
        terms = _load_terms()
    except TermsUnreadable as exc:
        print(exc, file=sys.stderr)
        return 2
    hits = _scan(paths, terms, nickname=nick)
    for h in hits:
        # why: Hit.shown masks a private term, so CI logs cannot leak it.
        print(f"{h.path}:{h.line}: {h.kind}: {h.shown}")
    print(f"hits={len(hits)} private={'skipped' if terms is None else 'active'}")
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
