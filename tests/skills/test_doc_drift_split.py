"""Splitting doc-drift-detection under the 500-line cap lost no section (adopt-local-skills M5).

The source SKILL.md was 516 lines. Its tier procedures move into ``references/``; this
oracle pins every ``##`` and ``###`` heading of the original, so each must still be a
heading (any level) in SKILL.md or in one of its references. CHECK-DEFINITIONS.md loses
the stale claim that it "auto-loads every session": it is read on demand.
"""

from __future__ import annotations

import re

import pytest

from ._helpers import SKILLS_DIR

SKILL_DIR = SKILLS_DIR / "doc-drift-detection"

# The headings of the 2026-12-14 source (md5 f904c611…, adopt-local-skills reference.md).
ORIGINAL_HEADINGS = [
    "Suppression Markers",
    "Modes",
    "Quick Mode (Tier 1-2 only, ~50 tokens overhead)",
    "Standard Mode (Tier 1-2 + Tier 6, ~100 tokens overhead)",
    "Full Mode (All tiers, ~250 tokens overhead)",
    "Modifier flags (orthogonal to mode)",
    "JSON output schema (`--json`)",
    "Detection Procedure",
    "Step 1: Establish Baseline (Multi-Source Version Resolver — P1)",
    "Step 2: Tier 1 — Version String Check (Context-Aware)",
    "Step 3: Tier 2 — CHANGELOG Completeness Check",
    "Step 4: Tier 3 — README Structure Check (Full Mode Only)",
    "Step 5: Tier 4 — CLAUDE.md Accuracy Check (Full Mode Only)",
    "Step 6: Tier 5 — ADR/PDR Index Check (Full Mode Only)",
    "Step 7: Tier 6 — Hardcoded Count Drift Check (Standard + Full Mode)",
    "Step 8: AA-MA Sync Check (P7 — git-log content-based)",
    "Output Structure",
    "Integration Notes",
]


def _headings() -> set[str]:
    skill = SKILL_DIR / "SKILL.md"
    assert skill.is_file(), f"{skill}: not promoted yet"
    files = [skill, *sorted((SKILL_DIR / "references").glob("*.md"))]
    found: set[str] = set()
    for f in files:
        found |= {
            m.group(1).strip()
            for m in re.finditer(
                r"^#+ (.+)$", f.read_text(encoding="utf-8"), re.MULTILINE
            )
        }
    return found


@pytest.mark.parametrize("heading", ORIGINAL_HEADINGS)
def test_original_heading_survives_the_split(heading: str) -> None:
    assert heading in _headings()


def test_tier_procedures_live_in_references() -> None:
    refs = sorted((SKILL_DIR / "references").glob("*.md"))
    assert refs, "no references/*.md: the split did not happen"


def test_check_definitions_does_not_claim_to_auto_load() -> None:
    path = SKILL_DIR / "CHECK-DEFINITIONS.md"
    assert path.is_file(), f"{path}: not promoted yet"
    assert "auto-loads every session" not in path.read_text(encoding="utf-8")
