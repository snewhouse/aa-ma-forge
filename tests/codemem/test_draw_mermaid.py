"""codemem.draw.mermaid — Cut -> mermaid flowchart text (diagram-generation M3).

Render evidence: ``render_check`` is asserted NEVER ``FAIL`` (a definitive parse
error). In CI there is no browser, so it is ``UNKNOWN`` — honest, never counted as
PASS (L-012). Where a renderer works (locally since 2026-09-24) it is ``PASS``, and
that verdict is recorded in provenance as an observation, not inferred from here.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from codemem.cli import main
from codemem.draw.cut import MAX_EDGES, Cut, Level, node_id
from codemem.draw.mermaid import escape_label, to_mermaid
from codemem.storage.db import connect, ensure_schema

from aa_ma.render.mermaid_lint import render_check


def _cut(
    names: list[tuple[str, str, str]], level: Level = Level.L2, dropped: int = 0
) -> Cut:
    ids = {n: node_id(n, level) for a, b, _ in names for n in (a, b)}
    return Cut(
        nodes={i: n for n, i in ids.items()},
        edges={(ids[a], ids[b], k) for a, b, k in names},
        dropped=dropped,
    )


SAMPLE = [
    ("src/a.py", "src/b.py", "import"),
    ("src/a.py", "src/b.py", "call"),
    ("src/b.py", "lib/c (d)-e.py", "call"),
]


def test_header_nodes_and_quoted_sigil_edges() -> None:
    text = to_mermaid(_cut(SAMPLE))
    lines = text.splitlines()
    assert lines[0] == "flowchart LR"
    a, b = node_id("src/a.py", Level.L2), node_id("src/b.py", Level.L2)
    assert f'  {a}["src/a.py"]' in lines
    assert f'  {a} -->|"@import"| {b}' in lines
    assert f'  {a} -->|"@call"| {b}' in lines
    assert "-->|@" not in text  # bare sigil is a mermaid 11 parse error


def test_deterministic() -> None:
    assert to_mermaid(_cut(SAMPLE)) == to_mermaid(_cut(list(reversed(SAMPLE))))


def test_parens_and_hyphen_survive_inside_quotes() -> None:
    assert '["lib/c (d)-e.py"]' in to_mermaid(_cut(SAMPLE))


def test_escape_label() -> None:
    assert escape_label('x"y') == "x#quot;y"
    assert escape_label("a#b") == "a#35;b"
    assert escape_label("<b>") == "#lt;b#gt;"
    assert escape_label("evil\x1b[31m") == "evil?[31m"
    assert escape_label("a (b)-c") == "a (b)-c"


def test_escape_hash_first() -> None:
    """'#' is escaped before the entities it introduces, never double-escaped."""
    assert escape_label('"') == "#quot;"


def test_dropped_is_reported_as_comment() -> None:
    text = to_mermaid(_cut(SAMPLE, dropped=7))
    assert f"%% 7 edges not shown: over mermaid maxEdges {MAX_EDGES}" in text


def test_empty_cut_is_valid_header_only() -> None:
    assert to_mermaid(Cut(nodes={}, edges=set(), dropped=0)) == "flowchart LR\n"


def test_render_never_fails_on_hostile_labels() -> None:
    hostile = SAMPLE + [('x"y#z<w>.py', "é/😀.py", "import")]
    text = to_mermaid(_cut(hostile))
    assert render_check([text]) != "FAIL", text


# ---------------------------------------------------------------------
# `codemem draw` CLI — exit 0 ok / 1 no graph / 2 usage
# ---------------------------------------------------------------------


@pytest.fixture
def db(tmp_path: Path) -> Path:
    p = tmp_path / "idx.db"
    conn = connect(p)
    ensure_schema(conn)
    a, b = (
        conn.execute(
            "INSERT INTO files(path, lang, last_indexed) VALUES (?, 'python', 0)", (f,)
        ).lastrowid
        for f in ("src/a.py", "lib/b.py")
    )
    conn.execute(
        "INSERT INTO file_edges(src_file_id, dst_file_id, kind) VALUES (?, ?, 'import')",
        (a, b),
    )
    conn.commit()
    conn.close()
    return p


def test_cli_emits_mermaid_on_stdout(db: Path, capsys) -> None:
    assert main(["--db", str(db), "draw", "--level", "L2"]) == 0
    out, err = capsys.readouterr()
    assert out.startswith("flowchart LR\n")
    assert '-->|"@import"|' in out
    assert "2 nodes / 1 edges" in err  # summary on stderr keeps stdout pure mermaid


def test_cli_l0_default(db: Path, capsys) -> None:
    assert main(["--db", str(db), "draw"]) == 0
    assert '["src"]' in capsys.readouterr().out


def test_cli_missing_graph_exits_1(tmp_path: Path, capsys) -> None:
    assert main(["--db", str(tmp_path / "none.db"), "draw"]) == 1
    assert "codemem build" in capsys.readouterr().err
    assert not (tmp_path / "none.db").exists()


def test_cli_old_schema_exits_1(tmp_path: Path, capsys) -> None:
    p = tmp_path / "v2.db"
    conn = sqlite3.connect(p)
    conn.execute("PRAGMA user_version = 2")
    conn.close()
    assert main(["--db", str(p), "draw"]) == 1
    assert "codemem build" in capsys.readouterr().err


def test_cli_usage_error_exits_2(db: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--db", str(db), "draw", "--level", "L9"])
    assert exc.value.code == 2


# ---------------------------------------------------------------------
# §6.8 review fixes (M3)
# ---------------------------------------------------------------------


def test_directive_injection_is_inert() -> None:
    """A file name carrying `%%{init}%%` must not become a mermaid directive
    (security review: it could restyle the diagram and beacon via themeCSS)."""
    label = "a%%{init: {'theme':'forest'}}%%b`c`.py"
    out = escape_label(label)
    assert "%" not in out and "{" not in out and "}" not in out and "`" not in out
    text = to_mermaid(_cut([(label, "src/x.py", "import")]))
    assert "%%{" not in text
    assert render_check([text]) != "FAIL"


@pytest.mark.parametrize(
    "argv",
    [
        ["draw", "--hops", "-1"],
        ["draw", "--level", "L3", "--kind", "import"],
    ],
)
def test_cli_rejects_invalid_combinations_with_exit_2(db: Path, argv, capsys) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--db", str(db), *argv])
    assert exc.value.code == 2
    assert "Traceback" not in capsys.readouterr().err
