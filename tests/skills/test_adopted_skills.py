"""Promoted skills meet the adoption bar (adopt-local-skills, ADR-0030).

Each name in ADOPTED was promoted from the user's own ``~/.claude`` into this public
repo. For each one: the dir and frontmatter ``name`` agree, G1 finds no private term,
home path, e-mail or addressee nickname (the private layer skips in CI and says so),
every reference it makes resolves (ON_DISK or DECLARED_EXTERNAL, never DANGLING), its
description says when to use it, and it never spells the model-invocation flag.
"""

from __future__ import annotations

import re

import pytest
from codemem.draw.plugin_surface import RefClass, extract

from ._helpers import REPO_ROOT, SKILLS_DIR, split_frontmatter
from ._private_terms import scan

ADOPTED = [
    "rigor",
    "double-check",
    "session-handover",
    "extract-lessons",
    "plan-authoring-standards",
    "env-var-drift",
    "doc-drift-detection",
    "doc-sync",
]


@pytest.fixture(scope="module")
def surface():
    return extract(REPO_ROOT)


def _frontmatter(name: str) -> dict:
    path = SKILLS_DIR / name / "SKILL.md"
    assert path.is_file(), f"{name}: not promoted yet"
    return split_frontmatter(path.read_text(encoding="utf-8"))[1]


@pytest.mark.parametrize("name", ADOPTED)
def test_dir_and_frontmatter_name_agree(name: str) -> None:
    assert _frontmatter(name)["name"] == name


@pytest.mark.parametrize("name", ADOPTED)
def test_g1_scan_is_clean(name: str) -> None:
    assert (SKILLS_DIR / name).is_dir(), f"{name}: not promoted yet"
    hits = scan([SKILLS_DIR / name], nickname=True)
    assert hits == [], [f"{h.path.name}:{h.line}: {h.kind}" for h in hits]


@pytest.mark.parametrize("name", ADOPTED)
def test_every_reference_resolves(name: str, surface) -> None:
    assert (SKILLS_DIR / name).is_dir(), f"{name}: not promoted yet"
    dangling = [
        e.dst
        for e in surface.edges
        if e.src == f"skill:{name}" and e.ref_class is RefClass.DANGLING
    ]
    assert dangling == []


@pytest.mark.parametrize("name", ADOPTED)
def test_description_says_when_to_use_it(name: str) -> None:
    assert "use when" in _frontmatter(name)["description"].lower()


@pytest.mark.parametrize("name", ADOPTED)
def test_model_invocation_flag_is_absent(name: str) -> None:
    assert "disable-model-invocation" not in _frontmatter(name)


# Q15 (2026-12-14): doc-sync never writes CHANGELOG stubs from commit subjects and never
# stages everything; it detects and reports, and applies fixes only with --fix.
DOC_SYNC_FORBIDDEN = re.compile(r"git log --(format|pretty)=%s|git add (-A|\.)")


def test_doc_sync_fixes_only_with_the_flag_and_never_stubs_or_stages_all() -> None:
    path = SKILLS_DIR / "doc-sync" / "SKILL.md"
    assert path.is_file(), f"{path}: not promoted yet"
    text = path.read_text(encoding="utf-8")
    assert "--fix" in text
    assert DOC_SYNC_FORBIDDEN.findall(text) == []
