"""plan-authoring-standards is the one source for plan-authoring checks (ADR-0030, G4).

`plan-verification/references/verification-standards.md` used to carry its own copy of
the checklist, keyed by private lesson IDs. It now points to the skill and keeps a
one-line-per-check index, so the two can only drift if this test fails:

- the index lists exactly the PAS IDs the skill defines;
- the old lesson-keyed checklist rows are gone;
- each index title is the skill's heading title, word for word;
- Vertical Slicing (PAS-10) is in the index;
- no file spells out the ID range or a count, which would go stale on the next check;
- the skill cites no private lesson ID.
"""

from __future__ import annotations

import re

from ._helpers import SKILLS_DIR

SKILL = SKILLS_DIR / "plan-authoring-standards" / "SKILL.md"
STANDARDS = (
    SKILLS_DIR / "plan-verification" / "references" / "verification-standards.md"
)


def _text(path) -> str:
    assert path.is_file(), f"{path.parent.name}: not promoted yet"
    return path.read_text(encoding="utf-8")


def _headings() -> dict[str, str]:
    """PAS ID -> title, from the skill's `## <title> (PAS-NN)` headings."""
    rows = re.findall(r"^## (.*?) \((PAS-\d{2})\)\s*$", _text(SKILL), re.MULTILINE)
    return {pas: title for title, pas in rows}


def _defined() -> set[str]:
    return set(_headings())


def _indexed() -> dict[str, str]:
    """PAS IDs in the verification-standards index: `| PAS-NN | <title> | ...` rows."""
    rows = re.findall(r"^\| (PAS-\d{2}) \| ([^|]+?) \|", _text(STANDARDS), re.MULTILINE)
    return dict(rows)


def test_index_lists_exactly_the_skill_ids() -> None:
    defined = _defined()
    assert defined, "plan-authoring-standards defines no PAS IDs"
    assert set(_indexed()) == defined


def test_old_lesson_keyed_rows_are_gone() -> None:
    assert not re.search(r"^\| L-\d+ \|", _text(STANDARDS), re.MULTILINE)


def test_vertical_slicing_is_pas_10_in_the_index() -> None:
    assert "vertical slicing" in _indexed().get("PAS-10", "").lower()


def test_skill_cites_no_private_lesson_id() -> None:
    assert not re.search(r"\bL-\d{3,4}\b", _text(SKILL))


def test_index_titles_match_the_skill_headings() -> None:
    assert _indexed() == _headings()


def test_no_file_hardcodes_the_id_range() -> None:
    foundations = SKILLS_DIR.parents[1] / "docs" / "spec" / "claude-code-foundations.md"
    env_skill = SKILLS_DIR / "env-var-drift" / "SKILL.md"
    for path in (SKILL, STANDARDS, foundations, env_skill):
        text = _text(path)
        assert not re.search(r"\b(PAS|EVD)-\d{2} to (PAS|EVD)-\d{2}\b", text), path.name
        assert not re.search(r"\b(Eleven|Three) (enforceable )?checks\b", text), (
            path.name
        )
