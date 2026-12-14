"""G1 scanner: keep private names and paths out of promoted skills (adopt-local-skills).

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

Run ad hoc: ``uv run python -I tests/skills/_private_terms.py [--nickname] PATH...``
prints one ``path:line: kind: term`` line per hit (private terms as ``<private>``), then
``hits=N private=active|skipped``. Exit 0 clean, 1 on any hit, 2 on a usage error, a
missing path or an unreadable terms list.
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

DEFAULT_TERMS = Path.home() / ".claude" / "private-terms.txt"
# A home dir: /home/<u>, /Users/<u> (macOS) and /mnt/<d>/Users/<u> (WSL), with or
# without a trailing slash. The placeholder <user> is not a match ('<' is not allowed).
_HOME_RE = re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+")
# VCS and tool-cache dirs hold no authored prose. Any other dir, dot-prefixed or not,
# ships with the skill through install.sh, so it is scanned.
_SKIP_DIRS = frozenset({".git", "__pycache__", ".pytest_cache", ".ruff_cache"})
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_NICKNAME_RE = re.compile(r"\bSte(?:'s)?\b")


class TermsUnreadable(Exception):
    """The private terms list exists but cannot be read; never treated as empty."""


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
    return Path(os.environ.get("AA_MA_PRIVATE_TERMS", DEFAULT_TERMS)).expanduser()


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
            for m in _HOME_RE.finditer(line):
                hits.append(Hit(f, n, "home-path", m.group()))
            for m in _EMAIL_RE.finditer(line):
                hits.append(Hit(f, n, "email", m.group()))
            if nickname:
                for m in _NICKNAME_RE.finditer(line):
                    hits.append(Hit(f, n, "nickname", m.group()))
            low = line.lower()
            for term in terms or ():
                if term in low:
                    hits.append(Hit(f, n, "private", term))
    return hits


def main(argv: list[str]) -> int:
    """CLI: print hits and a ``hits=N`` summary; exit 1 when anything matched."""
    nick = "--nickname" in argv
    paths = [Path(a) for a in argv if a != "--nickname"]
    if not paths:
        print("usage: _private_terms.py [--nickname] PATH...", file=sys.stderr)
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
