"""No shipped AA-MA log append writes with a raw ``>>`` (p1 M2.5).

A repo we did not write can commit a symlink in place of a provenance log, a context-log or
anything on the path to one; a raw ``>> "$prov"`` then writes the line (which carries
repo-controlled text) wherever the link points — ``~/.bashrc`` included. Every such append
goes through ``aa_ma_safe_append`` (``claude-code/hooks/lib/aa-ma-log.sh``), whose own write is
the one line marked ``# append-sites: helper``.

This is a deny-list over the names the append sites used at M2.5 (provenance, context-log, PROV,
prov, ctx_file, LOGFILE, ``${log}``); a new spelling can slip past (L-079). The behavioural
backstops are the hostile-symlink bats: ``aa-ma-log.bats``, ``pre-compact.bats``,
``aa-ma-plan-marker.bats``, ``aa-ma-chart-guard.bats``, the fence suites and
``test_snippet_appends.bats``.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SHIPPED = REPO_ROOT / "claude-code"

APPEND_RE = re.compile(r">>")
LOG_NAME_RE = re.compile(r"provenance|context-log|PROV|prov|ctx_file|LOGFILE|\$\{log\}")
HELPER_MARK = "# append-sites: helper"


def raw_appends(text: str) -> list[tuple[int, str]]:
    """(line number, line) for each raw AA-MA log append in ``text``."""
    return [
        (n, line)
        for n, line in enumerate(text.splitlines(), 1)
        if APPEND_RE.search(line)
        and LOG_NAME_RE.search(line)
        and HELPER_MARK not in line
    ]


def test_scanner_reports_a_raw_append() -> None:
    fixture = 'echo "[$ts] CHECKPOINT" >> "${TASK_DIR}/${TASK_NAME}-provenance.log"\n'
    assert raw_appends(fixture) == [(1, fixture.rstrip("\n"))]
    for line in (
        'printf x >> "$prov"',
        'printf x >> "$ctx_file"',
        'printf x >> "$LOGFILE"',
        'printf x >> "${log}"',
        "echo x >> t-context-log.md",
        'echo x >> "$PROV"',
    ):
        assert raw_appends(line), line


def test_scanner_ignores_the_helper_line_and_unrelated_appends() -> None:
    assert not raw_appends(
        '{ printf "%s\\n" "${3-}" >> "${2}"; } 2>/dev/null  # append-sites: helper'
    )
    assert not raw_appends('echo x >> "$GITHUB_OUTPUT"')
    assert not raw_appends('aa_ma_safe_append "$top" "$prov" "line"')


def test_no_raw_aa_ma_log_appends_in_shipped_text() -> None:
    hits = []
    for path in sorted(SHIPPED.rglob("*")):
        if path.suffix not in {".md", ".sh"} or not path.is_file():
            continue
        for n, line in raw_appends(path.read_text(encoding="utf-8")):
            hits.append(f"{path.relative_to(REPO_ROOT)}:{n}: {line.strip()}")
    assert not hits, "raw AA-MA log appends (use aa_ma_safe_append):\n" + "\n".join(
        hits
    )


def test_exactly_one_helper_line() -> None:
    marked = [
        path
        for path in SHIPPED.rglob("*.sh")
        for line in path.read_text(encoding="utf-8").splitlines()
        if HELPER_MARK in line
    ]
    assert [p.relative_to(REPO_ROOT).as_posix() for p in marked] == [
        "claude-code/hooks/lib/aa-ma-log.sh"
    ]


# A fenced shell block (```bash, ```sh or ```shell, optional info string), closed by ``` at the
# same indent. A block the regex misses is caught by the call-count check below.
FENCE_RE = re.compile(
    r"^(?P<ind>[ \t]*)```(?:bash|sh|shell)\b[^\n]*\n(?P<body>.*?)^(?P=ind)```[ \t]*$",
    re.MULTILINE | re.DOTALL,
)
CALL = "aa_ma_safe_append"


def snippet_blocks(root: Path = SHIPPED) -> list[tuple[str, str]]:
    """(location, dedented body) for every fenced shell block under ``root`` that calls the helper."""
    out = []
    for path in sorted(root.rglob("*.md")):
        text = path.read_text(encoding="utf-8")
        for m in FENCE_RE.finditer(text):
            if CALL not in m.group("body"):
                continue
            ind = len(m.group("ind"))
            body = "\n".join(line[ind:] for line in m.group("body").splitlines())
            line_no = text.count("\n", 0, m.start()) + 1
            out.append((f"{path.relative_to(root)}:{line_no}", body))
    return out


def bash_n_failures(blocks: list[tuple[str, str]]) -> list[str]:
    """``bash -n`` each block; one line per block that does not parse."""
    bad = []
    for where, body in blocks:
        r = subprocess.run(
            ["bash", "-n"], input=body, capture_output=True, text=True, check=False
        )
        if r.returncode != 0:
            bad.append(f"{where}: {r.stderr.strip()}")
    return bad


def test_every_snippet_append_block_parses() -> None:
    """§6.8 M2 W4: CI does not run the snippet appends; at least each block must be valid bash."""
    blocks = snippet_blocks()
    assert blocks, "no fenced block calls aa_ma_safe_append: the extractor is broken"
    assert not bash_n_failures(blocks), "\n".join(bash_n_failures(blocks))


def test_every_snippet_call_is_inside_an_extracted_block() -> None:
    """§6.8 M2 r2: a call in a block the extractor misses would escape the bash -n check."""
    in_blocks = sum(body.count(CALL) for _, body in snippet_blocks())
    in_md = sum(
        p.read_text(encoding="utf-8").count(CALL) for p in SHIPPED.rglob("*.md")
    )
    assert in_blocks == in_md, (
        f"{in_md - in_blocks} {CALL} call(s) outside an extracted block"
    )


def test_extractor_finds_and_bash_n_fails_a_broken_indented_block(
    tmp_path: Path,
) -> None:
    md = tmp_path / "s.md"
    md.write_text(
        "1. Log it:\n"
        "   ```bash\n"
        '   aa_ma_safe_append "$top" "f" \\\n'
        '     "unterminated \\\n'
        "     || exit 1\n"
        "   ```\n"
        "\n```bash\necho no helper here\n```\n",
        encoding="utf-8",
    )
    blocks = snippet_blocks(tmp_path)
    assert [where for where, _ in blocks] == ["s.md:2"]
    assert bash_n_failures(blocks)
