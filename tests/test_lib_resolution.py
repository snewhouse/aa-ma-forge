"""Shipped AA-MA code never loads or runs code from the working repo's tree (p1 M1).

A repo we did not write can commit ``claude-code/hooks/lib/aa-ma-parse.sh``, a repo-root
``aa_ma/`` or ``codemem/`` package, a stdlib-named module (``json.py``) or a pyproject with its
own ``aa-ma-gate`` script. Three things then run that repo's code from shipped AA-MA text:
a lib/script path built from the working repo; a ``python`` run in a mode that puts the cwd
on ``sys.path`` (``-m``, ``-c``, ``-`` or stdin) without ``-I``; and ``uv run`` of an AA-MA
CLI without ``--project`` (uv then resolves the cwd's project). These scanners pin all
three shut over every shipped ``claude-code/**/*.{md,sh}`` file.

They are deny-lists of the spellings known to do this (L-079: each form has a fixture
line below); a new spelling can still slip past. The behavioural backstop, which plants
the hostile files and drives the entry points, is ``tests/hooks/test_lib_resolution.bats``.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SHIPPED = REPO_ROOT / "claude-code"

# A candidate path built from the working repo's top level (snippet loops use
# `$(git rev-parse --show-toplevel)/claude-code/…`; fence-common.sh used `${_top}/claude-code/…`).
REPO_TREE_RE = re.compile(
    r"show-toplevel[^)]*\)/claude-code/"  # "$(git rev-parse --show-toplevel)/claude-code/…"
    r"|\$\(pwd\)/claude-code/"  # "$(pwd)/claude-code/…"
    r"|(?:^|[;&|(]\s*)(?:\.|source)\s+[\"']?(?:\./)?claude-code/"  # `. claude-code/…` (cwd-relative)
)
# `${VAR}/claude-code/(hooks|skills)/` is fine only when VAR is the script's own forge root
# (derived from its own readlink -f path) or a test's checkout; any other variable may hold
# the working repo's top level (`TOP=$(git rev-parse --show-toplevel)` then `$TOP/…`).
VAR_TREE_RE = re.compile(
    r"\$\{?([A-Za-z_][A-Za-z0-9_]*)[^}/\s]*\}?/claude-code/(?:hooks|skills)/"
)
# Not REPO_ROOT: shipped codemem/hooks/post-commit.sh sets it to the working repo (§6.8 r2).
OWN_FORGE_VARS = frozenset({"FORGE", "FORGE_ROOT", "_forge"})
# A python run whose mode puts the cwd (or '') first on sys.path: `-m`, `-c`, `-` (stdin)
# or no script at all with stdin redirected (`python3 <<'PY'`). Group 1 holds the options
# (and their arguments) before the mode, so `-X utf8` / `-W ignore` cannot hide one (L-079).
_PY_OPTS = r"((?:\s-\S+(?:\s[^\s<|-]\S*)?)*?)"
PYTHON_RUN_RE = re.compile(
    r"\bpython[0-9.]*" + _PY_OPTS + r"(?:\s(?:-m|-c|-)(?=\s|$)|\s*(?:<<|<\s))"
    # bare `… | python3` at end of line; a markdown "```python" fence or `python <path>` is not a run
    r"|\|\s*python[0-9.]*" + _PY_OPTS + r"\s*$"
)
# `uv run` of an AA-MA / codemem CLI or python: without --project uv resolves the cwd's
# project, so a hostile pyproject's own `aa-ma-gate` script (or venv) runs instead.
UV_RUN_RE = re.compile(r"\buv run\b(.*?)\b(?:aa-ma-[a-z-]+|codemem|python[0-9.]*)\b")
# `xargs … sh -c '… {} …'`: xargs pastes each input line (a repo filename) into the shell
# script, so a committed `a$(cmd)` runs cmd; quoting "{}" does not stop `$(…)` (§6.8 r2).
XARGS_SH_RE = re.compile(r"\bxargs\b[^|]*\b(?:ba)?sh\s+-c\s+(['\"]).*?\{\}.*?\1")
# Agent instructions that quote repo data (§6.8 r3). Single quotes stop `$(…)` only until the
# data holds a `'`: `'m'$(cmd)'.py'` runs cmd. So a "single-quote each … path" instruction
# must name the `'` exclusion (understand-codebase/SKILL.md's rule), and a repo command is
# never handed over in double quotes (`--cmd "<command>"` expands before the gate sees it).
# Any single-quoting rule ("single-quote each", "goes in single quotes", "single quotes"); the
# `'` exclusion may sit up to 2 lines away (p1 M4.3: the rule wraps in understand SKILL.md).
QUOTE_EACH_RE = re.compile(r"single[- ]quot", re.IGNORECASE)
QUOTE_WINDOW = (
    2  # lines either side the exclusion may sit (shared with test_shell_quoting)
)
DOUBLE_QUOTED_CMD_RE = re.compile(r'--cmd\s+"')
COMMENT_RE = re.compile(r"^\s*#")


def near(lines: list[str], i: int, needle: str) -> bool:
    """True when ``needle`` occurs within QUOTE_WINDOW lines of line index ``i``."""
    return any(
        needle in x for x in lines[max(0, i - QUOTE_WINDOW) : i + QUOTE_WINDOW + 1]
    )


def repo_tree_lookups(text: str) -> list[tuple[int, str]]:
    """Non-comment lines (1-based number, text) that build a lib/script path from the working repo."""
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if COMMENT_RE.match(line):
            continue
        if REPO_TREE_RE.search(line) or any(
            m.group(1) not in OWN_FORGE_VARS for m in VAR_TREE_RE.finditer(line)
        ):
            hits.append((n, line))
    return hits


def unisolated_python_m(text: str) -> list[tuple[int, str]]:
    """Non-comment lines running python in a cwd-on-sys.path mode (``-m``, ``-c``, ``-``,
    stdin) with no ``-I`` among the options before that mode."""
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if COMMENT_RE.match(line):
            continue
        for m in PYTHON_RUN_RE.finditer(line):
            opts = [
                t
                for t in (m.group(1) or m.group(2) or "").split()
                if t.startswith("-") and not t.startswith("--")
            ]
            if not any("I" in opt for opt in opts):
                hits.append((n, line))
                break
    return hits


def uv_run_without_project(text: str) -> list[tuple[int, str]]:
    """Non-comment lines running an AA-MA CLI, codemem or python via ``uv run`` without
    ``--project`` between ``uv run`` and the command."""
    return [
        (n, line)
        for n, line in enumerate(text.splitlines(), 1)
        if not COMMENT_RE.match(line)
        and any("--project" not in m.group(1) for m in UV_RUN_RE.finditer(line))
    ]


def xargs_into_shell(text: str) -> list[tuple[int, str]]:
    """Non-comment lines where ``xargs`` substitutes its input into a ``sh -c`` script."""
    return [
        (n, line)
        for n, line in enumerate(text.splitlines(), 1)
        if not COMMENT_RE.match(line) and XARGS_SH_RE.search(line)
    ]


def unsafe_repo_data_quoting(text: str) -> list[tuple[int, str]]:
    """Lines telling the agent to single-quote repo data without the `'` exclusion, or to
    pass a repo command in double quotes."""
    lines = text.splitlines()
    return [
        (i + 1, line)
        for i, line in enumerate(lines)
        if (QUOTE_EACH_RE.search(line) and not near(lines, i, "`'`"))
        or DOUBLE_QUOTED_CMD_RE.search(line)
    ]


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
    assert hits == [], (
        "python -m/-c/-/stdin without -I (cwd lands on sys.path):\n" + "\n".join(hits)
    )


def test_no_filename_pasted_into_a_shell() -> None:
    hits = _scan(xargs_into_shell)
    assert hits == [], "xargs pastes repo filenames into sh -c:\n" + "\n".join(hits)


def test_repo_data_quoting_names_the_quote_exclusion() -> None:
    hits = _scan(unsafe_repo_data_quoting)
    assert hits == [], "repo data quoted without the ' exclusion:\n" + "\n".join(hits)


def test_uv_run_names_the_project() -> None:
    hits = _scan(uv_run_without_project)
    assert hits == [], "`uv run` of an AA-MA CLI without --project:\n" + "\n".join(hits)


# --- negative self-tests: each scanner reports a fixture line ---------------


def test_repo_tree_scanner_reports_fixture_lines() -> None:
    fixture = (
        "for _cand in \\\n"
        '  "$(git rev-parse --show-toplevel)/claude-code/hooks/lib/aa-ma-parse.sh" \\\n'
        '  "$(git rev-parse --show-toplevel 2>/dev/null)/claude-code/${_s}" \\\n'
        '        "${_top}/claude-code/hooks/lib/aa-ma-parse.sh" \\\n'
        '  "${CLAUDE_HOME:-${HOME}/.claude}/hooks/lib/aa-ma-parse.sh"; do\n'
        'TOP=$(git rev-parse --show-toplevel); . "$TOP/claude-code/hooks/lib/x.sh"\n'  # 6: hit
        '. "${top:-.}/claude-code/skills/s/scripts/y.sh"\n'  # 7: hit
        'AA_MA_LIB="${FORGE}/claude-code/hooks/lib/aa-ma-parse.sh"\n'  # 8: own forge
        'AA_MA_LIB="${_forge}/claude-code/hooks/lib/aa-ma-parse.sh"\n'  # 9: own forge
        '. "$(pwd)/claude-code/hooks/lib/x.sh"\n'  # 10: hit
        "source claude-code/hooks/lib/x.sh\n"  # 11: hit (cwd-relative)
        "#     source claude-code/hooks/lib/aa-ma-footer.sh\n"  # 12: comment
        '. "${REPO_ROOT}/claude-code/hooks/lib/x.sh"\n'  # 13: hit (REPO_ROOT = working repo)
    )
    assert [n for n, _ in repo_tree_lookups(fixture)] == [2, 3, 4, 6, 7, 10, 11, 13]


def test_xargs_scanner_reports_fixture_lines() -> None:
    fixture = (
        "git ls-files | xargs -I{} sh -c 'wc -l \"{}\" 2>/dev/null' | sort -rn\n"  # 1: hit
        "git ls-files -z | xargs -0 wc -l -- 2>/dev/null | sort -rn\n"  # 2: ok
        'find . | xargs -I % bash -c "cat {}"\n'  # 3: hit (bash, double quotes)
        "xargs -I{} cp {} /tmp/x\n"  # 4: ok (no shell)
        "# git ls-files | xargs -I{} sh -c 'wc -l {}'\n"  # 5: comment
    )
    assert [n for n, _ in xargs_into_shell(fixture)] == [1, 3]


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
        "own=$(uv run --project \"$R\" python -c 'import codemem')\n"  # 11: hit (-c)
        "uv run --project \"$R\" python -I -c 'import codemem'\n"  # 12: isolated
        "python3 - <<'PY' 2>/dev/null || echo no\n"  # 13: hit (stdin -)
        "python3 -I - <<'PY'\n"  # 14: isolated
        "python3 <<'PY'\n"  # 15: hit (bare stdin)
        "printf x | python3\n"  # 16: hit (bare stdin, end of line)
        "python3 -I scripts/x.py\n"  # 17: script mode (its own dir, not cwd)
        "python3 scripts/x.py\n"  # 18: script mode
    )
    assert [n for n, _ in unisolated_python_m(fixture)] == [
        1,
        2,
        7,
        8,
        10,
        11,
        13,
        15,
        16,
    ]


def test_uv_run_scanner_reports_fixture_lines() -> None:
    fixture = (
        "`uv run aa-ma-gate <task>-tasks.md --format kv | grep ^pending_steps=`\n"  # 1: hit
        'uv run --quiet --project "$root" aa-ma-gate "$@"\n'  # 2: ok
        "uv run --quiet codemem build\n"  # 3: hit
        'uv run --quiet --project "$R" python -I -c x\n'  # 4: ok
        "uv run python -I -m aa_ma.deps\n"  # 5: hit (cwd project's venv)
        'TEST_CMD="uv run pytest"\n'  # 6: ok (fence 3 runs the repo's tests by design)
        "# uv run aa-ma-gate x\n"  # 7: comment
    )
    assert [n for n, _ in uv_run_without_project(fixture)] == [1, 3, 5]


def test_quoting_scanner_reports_fixture_lines() -> None:
    fixture = (
        "`codemem query` (single-quote each repo path you pass) with `layers`\n"  # 1: hit
        'aa-ma-analysis run --repo <path> --cmd "<command>"\n'  # 2: hit
        "Single-Quote Each name\n"  # 3: hit (case)
        "each goes in single quotes\n"  # 4: hit (no exclusion within 2 lines)
        "\n\n"  # 5-6
        "single-quote each path; one containing `'`, `$` or a backtick is not passed\n"  # 7: ok
        "aa-ma-analysis run --repo . --cmd '<c>' [--cmd …]\n"  # 8: ok
        "(repo-sourced: single quotes, and one\n"  # 9: ok (exclusion on the next line)
        "containing `'`, `$` or a backtick is not passed)\n"  # 10
    )
    assert [n for n, _ in unsafe_repo_data_quoting(fixture)] == [1, 2, 3, 4]
