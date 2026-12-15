"""The `resolve` block in extract-lessons/SKILL.md follows G3 (adopt-local-skills, ADR-0030).

The test runs the fenced block the skill ships, not a copy of it, so the documented
behaviour and the tested behaviour cannot drift apart:

- the project file is ``docs/lessons.md``, else ``.claude/docs/lessons.md``, else a single
  ``.claude/docs/lessons-*.md``; several are "ambiguous" and none is "none" (both: ask);
- the heading form and ID prefix follow the target file (``## L-``, ``### L-``, ``### GA-``);
- the next ID is the maximum over the whole file plus one, never the top entry's plus one.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from ._helpers import SKILLS_DIR

SKILL = SKILLS_DIR / "extract-lessons" / "SKILL.md"
BLOCK_RE = re.compile(r"```bash\n(# resolve\b.*?)```", re.DOTALL)

FORGE = "# Lessons\n\n## L-084 (2026-12-14) — newest\n\n## L-083 (2026-12-08) — older\n"
GLOBAL = (
    "# Lessons\n\n## Git\n\n### L-0005: top entry\n**Rule:** r\n\n"
    "### L-1353: first\n**Rule:** r\n\n## Tests\n\n### L-1353: duplicate\n**Rule:** r\n"
)


def _resolve(
    project: Path, home: Path, cwd: Path | None = None, path: str = "/usr/bin:/bin"
) -> list[list[str]]:
    assert SKILL.is_file(), "extract-lessons: not promoted yet"
    match = BLOCK_RE.search(SKILL.read_text(encoding="utf-8"))
    assert match, "extract-lessons: no fenced `# resolve` bash block"
    out = subprocess.run(
        ["bash", "-c", match.group(1)],
        cwd=cwd or project,
        env={"HOME": str(home), "PATH": path},
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [line.split("\t") for line in out.splitlines()]


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_docs_lessons_wins_when_both_exist(tmp_path: Path) -> None:
    _write(tmp_path / "p/docs/lessons.md", FORGE)
    _write(tmp_path / "p/.claude/docs/lessons.md", FORGE)
    rows = _resolve(tmp_path / "p", tmp_path / "h")
    assert rows[0][0] == "docs/lessons.md"


def test_dot_claude_lessons_when_it_is_the_only_one(tmp_path: Path) -> None:
    _write(tmp_path / "p/.claude/docs/lessons.md", FORGE)
    rows = _resolve(tmp_path / "p", tmp_path / "h")
    assert rows[0][0] == ".claude/docs/lessons.md"


def test_forge_format_gives_h2_heading_and_next_id(tmp_path: Path) -> None:
    _write(tmp_path / "p/docs/lessons.md", FORGE)
    rows = _resolve(tmp_path / "p", tmp_path / "h")
    assert rows[0][1:] == ["heading=## L-", "next=L-085"]


def test_global_format_takes_max_plus_one_over_duplicates(tmp_path: Path) -> None:
    (tmp_path / "p").mkdir()
    _write(tmp_path / "h/.claude/docs/lessons.md", GLOBAL)
    rows = _resolve(tmp_path / "p", tmp_path / "h")
    assert rows[-1][1:] == ["heading=### L-", "next=L-1354"]


def test_single_legacy_lessons_file_keeps_its_own_prefix(tmp_path: Path) -> None:
    legacy = "# Lessons\n\n### GA-012: newest\n\n### GA-003: older\n"
    _write(tmp_path / "p/.claude/docs/lessons-legacy.md", legacy)
    rows = _resolve(tmp_path / "p", tmp_path / "h")
    assert rows[0] == [
        ".claude/docs/lessons-legacy.md",
        "heading=### GA-",
        "next=GA-013",
    ]


def test_several_legacy_lessons_files_are_reported_ambiguous(tmp_path: Path) -> None:
    _write(tmp_path / "p/.claude/docs/lessons-a.md", FORGE)
    _write(tmp_path / "p/.claude/docs/lessons-b.md", FORGE)
    rows = _resolve(tmp_path / "p", tmp_path / "h")
    assert rows[0] == [
        "project: ambiguous",
        ".claude/docs/lessons-a.md",
        ".claude/docs/lessons-b.md",
    ]


def test_no_project_file_is_reported_not_skipped(tmp_path: Path) -> None:
    (tmp_path / "p").mkdir()
    rows = _resolve(tmp_path / "p", tmp_path / "h")
    assert rows[0] == ["project: none"]


def test_non_lesson_headings_do_not_set_the_prefix(tmp_path: Path) -> None:
    text = (
        "# Lessons\n\n## UTF-8 notes\n\n## ADR-0001 link\n\n## L-010 (2026-01-01) — t\n"
    )
    _write(tmp_path / "p/docs/lessons.md", text)
    rows = _resolve(tmp_path / "p", tmp_path / "h")
    assert rows[0][1:] == ["heading=## L-", "next=L-011"]


def test_headings_inside_code_fences_are_ignored(tmp_path: Path) -> None:
    text = (
        "# Lessons\n\n```markdown\n## L-500 example\n```\n\n## L-003 (2026-01-01) — t\n"
    )
    _write(tmp_path / "p/docs/lessons.md", text)
    rows = _resolve(tmp_path / "p", tmp_path / "h")
    assert rows[0][1:] == ["heading=## L-", "next=L-004"]


def test_runs_from_a_subdirectory_of_the_repo(tmp_path: Path) -> None:
    _write(tmp_path / "p/docs/lessons.md", FORGE)
    (tmp_path / "p/src/pkg").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(tmp_path / "p")], check=True)
    rows = _resolve(tmp_path / "p", tmp_path / "h", cwd=tmp_path / "p/src/pkg")
    assert rows[0] == ["docs/lessons.md", "heading=## L-", "next=L-085"]


def test_empty_lessons_file_falls_back_to_the_forge_form(tmp_path: Path) -> None:
    _write(tmp_path / "p/docs/lessons.md", "# Lessons\n")
    rows = _resolve(tmp_path / "p", tmp_path / "h")
    assert rows[0][1:] == ["heading=none", "next=L-001"]


def test_tilde_fences_are_ignored_too(tmp_path: Path) -> None:
    text = "# Lessons\n\n~~~md\n## L-900 example\n~~~\n\n## L-002 (2026-01-01) — t\n"
    _write(tmp_path / "p/docs/lessons.md", text)
    rows = _resolve(tmp_path / "p", tmp_path / "h")
    assert rows[0][1:] == ["heading=## L-", "next=L-003"]


def test_project_file_that_is_the_global_file_is_listed_once(tmp_path: Path) -> None:
    _write(tmp_path / "h/.claude/docs/lessons.md", GLOBAL)
    rows = _resolve(tmp_path / "h", tmp_path / "h")
    assert rows == [
        [".claude/docs/lessons.md", "heading=### L-", "next=L-1354"],
        ["global: same file as the project file"],
    ]


def test_global_file_is_still_listed_when_realpath_is_missing(tmp_path: Path) -> None:
    # PR #114 review: comparing two empty `realpath` outputs read as "same file".
    tools = tmp_path / "bin"
    tools.mkdir()
    for name in ("bash", "git", "grep", "awk", "sed", "sort", "uniq", "head", "tail"):
        (tools / name).symlink_to(f"/usr/bin/{name}")
    _write(tmp_path / "p/docs/lessons.md", FORGE)
    _write(tmp_path / "h/.claude/docs/lessons.md", GLOBAL)
    rows = _resolve(tmp_path / "p", tmp_path / "h", path=str(tools))
    assert rows[-1][1:] == ["heading=### L-", "next=L-1354"]
