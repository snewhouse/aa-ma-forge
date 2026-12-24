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
    "commit-and-push",
    "git-status-smart",
    "please-proceed",
]

# User-invoked (it commits and pushes): carries the flag and a human-facing description.
USER_INVOKED = {"commit-and-push"}
MODEL_INVOKED = [n for n in ADOPTED if n not in USER_INVOKED]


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


@pytest.mark.parametrize("name", MODEL_INVOKED)
def test_description_says_when_to_use_it(name: str) -> None:
    assert "use when" in _frontmatter(name)["description"].lower()


@pytest.mark.parametrize("name", MODEL_INVOKED)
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


def _skill_text(name: str) -> str:
    path = SKILLS_DIR / name / "SKILL.md"
    assert path.is_file(), f"{path}: not promoted yet"
    return path.read_text(encoding="utf-8")


# M6: commit-and-push stages by name, pushes one way only, and takes its footer from the
# shared helper, resolved skill-relative first and checked before sourcing.
def test_commit_and_push_staging_push_and_footer() -> None:
    text = _skill_text("commit-and-push")
    assert re.findall(r"git add (-A|\.)", text) == []
    pushes = re.findall(r"git push[^`\n]*", text)
    assert pushes, "names no push"
    assert {p.strip() for p in pushes} == {"git push -u origin HEAD"}, pushes
    assert "emit_aa_ma_footer" in text
    assert "# resolve-footer-helper" in text
    assert "../../hooks/lib/aa-ma-footer.sh" in text
    assert "[[ -r" in text
    assert "Doc-Check-Skip" not in text and "Code-Review-Skip" not in text
    assert "/git-status-smart" in text
    assert "first kind" in text  # 6.1 verdict: run only the first detected kind


def test_git_status_smart_names_no_package_paths() -> None:
    assert re.findall(r"\bsrc/[A-Za-z_]", _skill_text("git-status-smart")) == []


def test_please_proceed_is_slim() -> None:
    text = _skill_text("please-proceed")
    h2 = re.findall(r"^## (.+?)\s*$", text, re.MULTILINE)
    assert h2 == ["Execution loop", "Completion protocol"]
    assert len(text.splitlines()) <= 150
    assert "rules/aa-ma.md" in text and "coding-standards.md" in text
    assert re.findall(r"git (add|push)", text) == []
    assert not re.search(r"/execute-aa-ma-(\*|\s|$)", text, re.MULTILINE)


def test_aa_ma_execution_names_please_proceed() -> None:
    text = _skill_text("aa-ma-execution")
    assert "/please-proceed" in text
    assert "please_proceed" not in text


# M6 §6.8 C1: stage first, then check, so pre-commit (staged files by default) sees them.
def test_commit_and_push_stages_before_it_checks() -> None:
    text = _skill_text("commit-and-push")
    assert text.index("Stage by name") < text.index("Run the repo's checks")
    assert "re-stage" in text  # a formatter's edits go back into the commit


# M6 §6.8 W2, W3, W6: unknown default asks; commands shown before running; skipped kinds named.
def test_commit_and_push_asks_and_reports() -> None:
    text = _skill_text("commit-and-push")
    assert "default=unknown" in text
    assert "ask once before running" in text
    assert "not run" in text


def _script_kind_order() -> list[str]:
    script = (
        SKILLS_DIR / "commit-and-push" / "scripts" / "detect-checks.sh"
    ).read_text(encoding="utf-8")
    kinds: list[str] = []
    for k in re.findall(r'\bemit "?([a-z$-]+)', script):
        k = "npm/pnpm/yarn" if k.startswith("$") else k
        if k not in kinds:
            kinds.append(k)
    return kinds


# M6 §6.8 W9: the order SKILL.md states is the order the script emits.
def test_commit_and_push_order_matches_the_script() -> None:
    stated = re.search(r"in the order ([a-z/ →-]+?)\.", _skill_text("commit-and-push"))
    assert stated, "SKILL.md states no order"
    assert [k.strip() for k in stated.group(1).split("→")] == _script_kind_order()


# M6 §6.8 W4: --full's doc gate is quick mode (Tier 1-2); nothing may claim it blocks AA-MA.
def test_commit_and_push_full_gate_claims_tier_1_2_only() -> None:
    matrix = (SKILLS_DIR / "doc-drift-detection" / "CHECK-DEFINITIONS.md").read_text(
        encoding="utf-8"
    )
    row = next(
        line
        for line in matrix.splitlines()
        if line.startswith("| `/commit-and-push --full`")
    )
    cells = [c.strip() for c in row.strip("|").split("|")]
    assert cells[1:3] == ["**Block**", "**Block**"]
    assert set(cells[3:]) == {"Skip"}
    pqg = _skill_text("python-quality-gates")
    full_line = next(
        line for line in pqg.splitlines() if "`/commit-and-push --full`" in line
    )
    assert "AA-MA" not in full_line


# M6 §6.8 round 2: a fixing pre-commit hook exits non-zero; re-stage and re-run once.
def test_commit_and_push_reruns_after_a_fixing_check() -> None:
    text = _skill_text("commit-and-push")
    assert "run the checks once more" in text
    assert "`--full` checks every file" in text


def test_please_proceed_describes_stage_then_check() -> None:
    text = _skill_text("please-proceed")
    assert "runs the repo's checks, stages" not in text
    assert "stages files by name, runs the repo's checks" in text


def test_double_check_unknown_diff_result_is_not_unchanged() -> None:
    """`git diff --quiet` exits 128 when the cited commit is missing: not a pass."""
    step = next(
        line
        for line in _skill_text("double-check").splitlines()
        if line.startswith("4. **Previous report:**")
    )
    template = (
        SKILLS_DIR / "double-check" / "references" / "report-template.md"
    ).read_text(encoding="utf-8")
    assert "only exit 0 means unchanged" in step
    assert "any other exit" in step and "could not check" in step
    assert "only exit 0 means unchanged" in " ".join(template.split())
