"""Which skills the model may not invoke on its own (code-conventions-impact D9 revised).

Four with outward effects carry ``disable-model-invocation: true``: publishing a link,
commit-and-push (commits and pushes), and the two that commit, tag and push without a
per-step gate (execute-aa-ma-full, archive-aa-ma; §6.8 security review). sole-dev-merge
sets it ``false`` explicitly (ADR-0020 amendment, 2026-12-15): the model may run it, and
``sdm.sh`` keeps its own gates. Every other skill stays model-invocable, so ``/execute-aa-ma-full`` can delegate to ``/execute-aa-ma-milestone``.
"""

from __future__ import annotations

from pathlib import Path

from ._helpers import SKILLS_DIR, split_frontmatter

EXPECTED = {"aa-ma-share", "commit-and-push", "execute-aa-ma-full", "archive-aa-ma"}


def _frontmatter(path: Path) -> dict:
    # Strict: a SKILL.md whose frontmatter does not parse fails here, never reads as {}.
    return split_frontmatter(path.read_text(encoding="utf-8"))[1]


def test_exactly_the_outward_skills_disable_model_invocation() -> None:
    got = {
        p.parent.name
        for p in sorted(SKILLS_DIR.glob("*/SKILL.md"))
        if _frontmatter(p).get("disable-model-invocation") is True
    }
    assert got == EXPECTED


def test_the_flag_is_never_spelled_any_other_way() -> None:
    """A quoted "true" or a typo'd key would read as model-invocable; a YAML bool is fine."""
    for p in sorted(SKILLS_DIR.glob("*/SKILL.md")):
        fm = _frontmatter(p)
        flag = fm.get("disable-model-invocation")
        assert flag in (None, True) or (
            flag is False and p.parent.name == "sole-dev-merge"
        ), p
        assert not {
            k for k in fm if "model-invocation" in k and k != "disable-model-invocation"
        }, p


def test_only_sole_dev_merge_may_set_false() -> None:
    """Only /sole-dev-merge opts in explicitly; its consent rests on the push gate (push-gate M2).

    ``ship`` asks outside an Autopilot session and ``finish`` always asks, so a second skill
    that sets ``false`` would need its own consent story.
    """
    got = {
        p.parent.name
        for p in sorted(SKILLS_DIR.glob("*/SKILL.md"))
        if _frontmatter(p).get("disable-model-invocation") is False
    }
    assert got == {"sole-dev-merge"}
