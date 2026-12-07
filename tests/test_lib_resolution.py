"""Shipped AA-MA code never loads or runs code from the working repo's tree (p1 M1).

A repo we did not write can commit ``claude-code/hooks/lib/aa-ma-parse.sh`` (or a
repo-root ``aa_ma/`` package). Any lookup that tries ``$(git rev-parse --show-toplevel)/
claude-code/...`` first, and any ``python -m`` run without ``-I`` (which puts the cwd on
``sys.path``), then executes that repo's code inside a gate. These scanners pin both
holes shut over every shipped ``claude-code/**/*.{md,sh}`` file. The behavioural
counterpart, which plants the hostile files, is ``tests/hooks/test_lib_resolution.bats``.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SHIPPED = REPO_ROOT / "claude-code"

# A candidate path built from the working repo's top level (snippet loops use
# `$(git rev-parse --show-toplevel)/claude-code/…`; fence-common.sh used `${_top}/claude-code/…`).
REPO_TREE_RE = re.compile(r"show-toplevel[^)]*\)/claude-code/|\$\{_top\}/claude-code/")
# `python -m`, `python3.13 -X utf8 -m`: group 1 holds the options (and their arguments)
# before -m. Wider than the plan's `python3? (-[A-Za-z]+ )*-m ` so an option that takes an
# argument (`-X utf8`, `-W ignore`) cannot hide a run from the scan (L-079).
PYTHON_M_RE = re.compile(r"\bpython[0-9.]* ((?:-\S+ (?:[^\s-]\S* )?)*?)-m ")
COMMENT_RE = re.compile(r"^\s*#")


def repo_tree_lookups(text: str) -> list[tuple[int, str]]:
    """Lines (1-based number, text) that build a lib/script path from the working repo."""
    return [
        (n, line)
        for n, line in enumerate(text.splitlines(), 1)
        if REPO_TREE_RE.search(line)
    ]


def unisolated_python_m(text: str) -> list[tuple[int, str]]:
    """Non-comment lines running ``python -m`` with no ``-I`` among the flags before ``-m``."""
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if COMMENT_RE.match(line):
            continue
        for m in PYTHON_M_RE.finditer(line):
            opts = [
                t
                for t in m.group(1).split()
                if t.startswith("-") and not t.startswith("--")
            ]
            if not any("I" in opt for opt in opts):
                hits.append((n, line))
                break
    return hits


def _shipped_files() -> list[Path]:
    files = sorted(
        p for ext in ("*.md", "*.sh") for p in SHIPPED.rglob(ext) if p.is_file()
    )
    assert files, f"no shipped files under {SHIPPED}"  # an empty scan must not pass
    return files


def _scan(finder) -> list[str]:
    return [
        f"{p.relative_to(REPO_ROOT)}:{n}: {line.strip()}"
        for p in _shipped_files()
        for n, line in finder(p.read_text(encoding="utf-8"))
    ]


def test_no_repo_tree_candidate() -> None:
    hits = _scan(repo_tree_lookups)
    assert hits == [], "lib/script lookups from the working repo's tree:\n" + "\n".join(
        hits
    )


def test_python_m_is_isolated() -> None:
    hits = _scan(unisolated_python_m)
    assert hits == [], "`python -m` without -I (cwd lands on sys.path):\n" + "\n".join(
        hits
    )


# --- negative self-tests: each scanner reports a fixture line ---------------


def test_repo_tree_scanner_reports_fixture_lines() -> None:
    fixture = (
        "for _cand in \\\n"
        '  "$(git rev-parse --show-toplevel)/claude-code/hooks/lib/aa-ma-parse.sh" \\\n'
        '  "$(git rev-parse --show-toplevel 2>/dev/null)/claude-code/${_s}" \\\n'
        '        "${_top}/claude-code/hooks/lib/aa-ma-parse.sh" \\\n'
        '  "${CLAUDE_HOME:-${HOME}/.claude}/hooks/lib/aa-ma-parse.sh"; do\n'
    )
    assert [n for n, _ in repo_tree_lookups(fixture)] == [2, 3, 4]


def test_python_m_scanner_reports_fixture_lines() -> None:
    fixture = (
        'uv run --project "$root" python -m aa_ma.deps "$@"\n'  # 1: hit
        'uv run --project "$root" python3 -X utf8 -m aa_ma.deps\n'  # 2: hit (flags, no -I)
        'uv run --project "$root" python -I -m aa_ma.deps "$@"\n'  # 3: isolated
        "python -X utf8 -I -m pkg\n"  # 4: isolated
        "#   `python -m aa_ma.deps` output\n"  # 5: comment
        "    # python -m x\n"  # 6: indented comment
        "echo ok -I; python -m pkg\n"  # 7: hit (-I is not a python flag here)
        "python3.13 -W ignore -m pkg\n"  # 8: hit (versioned binary, option with argument)
        "python -sIB -m pkg\n"  # 9: isolated (combined short options)
        "python -X importtime -m pkg\n"  # 10: hit (the I is in an argument, not an option)
    )
    assert [n for n, _ in unisolated_python_m(fixture)] == [1, 2, 7, 8, 10]
