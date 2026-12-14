"""G1 scanner: keep private names and paths out of promoted skills (adopt-local-skills).

Two layers, because the forge is a public repo:

* **Public layer** — regexes for home-directory paths and e-mail addresses, plus,
  only when ``nickname=True``, the maintainer's nickname used as an addressee. The
  nickname check is scoped to promoted skill dirs: plans and ADRs may name the
  maintainer, whose name is already public through git authorship.
* **Private layer** — a plaintext list of private terms that never enters git. It is
  read from ``$AA_MA_PRIVATE_TERMS`` (default ``~/.claude/private-terms.txt``) and
  matched case-insensitively as substrings, so multi-word and hyphenated names count.
  When the list is absent (CI), the layer is skipped and one stderr line says so; a
  skip is never reported as a clean scan.

Run ad hoc: ``uv run python -I tests/skills/_private_terms.py [--nickname] PATH...``
prints one ``path:line: kind: term`` line per hit, then ``hits=N``; exit 1 on any hit.
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

DEFAULT_TERMS = Path.home() / ".claude" / "private-terms.txt"
# A home dir is /home/<user>/; the generic placeholder <user> is not a match.
_HOME_RE = re.compile(r"/home/[a-z0-9_-]+/")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_NICKNAME_RE = re.compile(r"\bSte(?:'s)?\b")


@dataclass(frozen=True)
class Hit:
    """One finding: where it is, which rule matched, and the matched text."""

    path: Path
    line: int
    kind: str  # home-path | email | nickname | private
    term: str


def _load_terms() -> list[str] | None:
    path = Path(os.environ.get("AA_MA_PRIVATE_TERMS", DEFAULT_TERMS)).expanduser()
    if not path.is_file():
        print(f"private-terms: {path} absent — private layer skipped", file=sys.stderr)
        return None
    lines = path.read_text(encoding="utf-8").splitlines()
    return [t.strip().lower() for t in lines if t.strip() and not t.startswith("#")]


def _files(paths: list[Path]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        out.extend(
            sorted(f for f in p.rglob("*") if f.is_file()) if p.is_dir() else [p]
        )
    return out


def scan(paths: list[Path], *, nickname: bool = False) -> list[Hit]:
    """Return every G1 hit in ``paths`` (files or directories, recursively)."""
    terms = _load_terms()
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
    hits = scan(paths, nickname=nick)
    for h in hits:
        # why: the private term itself is never printed, so CI logs cannot leak it.
        shown = "<private>" if h.kind == "private" else h.term
        print(f"{h.path}:{h.line}: {h.kind}: {shown}")
    print(f"hits={len(hits)}")
    return 1 if hits else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
