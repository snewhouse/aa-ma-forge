"""The docs that tell an agent to run ``aa_ma_sync`` agree with the CLI (aa-ma-sync M3).

A doc that names a flag the parser does not accept, or a step status the gate
refuses, sends every agent that follows it into a refusal. These pin the prose
to the code that owns the facts: ``aa_ma.sync._parser`` and
``aa_ma.enforce.STEP_STATUSES``.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from aa_ma.enforce import STEP_STATUSES
from aa_ma.sync import _parser

ROOT = Path(__file__).resolve().parents[1]
STEP_SKILL = ROOT / "claude-code/skills/execute-aa-ma-step/SKILL.md"
RULE = ROOT / "claude-code/rules/aa-ma.md"
TEMPLATE = ROOT / "docs/templates/tasks-template.md"
ADR = ROOT / "docs/adr/0029-aa-ma-sync-folds-into-code-commit.md"
ADR_INDEX = ROOT / "docs/adr/INDEX.md"
README = ROOT / "README.md"

# A flag token: `--long-name` or a single-letter `-m` / `-F`.
_FLAG_RE = re.compile(r"(?<![\w-])(--[a-z][a-z-]*|-[A-Za-z])(?![\w-])")


def _sync_lines(path: Path) -> list[str]:
    return [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if "aa_ma_sync" in line
    ]


@pytest.mark.parametrize("doc", [STEP_SKILL, RULE], ids=lambda p: p.name)
def test_doc_names_the_launcher(doc: Path) -> None:
    assert _sync_lines(doc), f"{doc.relative_to(ROOT)} never names aa_ma_sync"


@pytest.mark.parametrize("doc", [STEP_SKILL, RULE], ids=lambda p: p.name)
def test_every_flag_beside_the_launcher_is_one_the_cli_accepts(doc: Path) -> None:
    accepted = {s for action in _parser()._actions for s in action.option_strings}
    used = {flag for line in _sync_lines(doc) for flag in _FLAG_RE.findall(line)}
    assert used, f"{doc.name}: no flags beside aa_ma_sync — the check would be vacuous"
    assert used <= accepted, (
        f"{doc.name}: flags the CLI refuses: {sorted(used - accepted)}"
    )


def test_step_skill_never_sets_a_step_active() -> None:
    text = STEP_SKILL.read_text(encoding="utf-8")
    assert "Status: ACTIVE" not in text


def test_step_skill_status_values_are_the_gate_set() -> None:
    text = STEP_SKILL.read_text(encoding="utf-8")
    m = re.search(r"^# Status values: (.+)$", text, re.MULTILINE)
    assert m, "step skill lost its '# Status values:' line"
    assert {v.strip() for v in m.group(1).split("|")} == STEP_STATUSES


def test_step_skill_stops_suggesting_git_add_dot() -> None:
    assert "git add ." not in STEP_SKILL.read_text(encoding="utf-8")


def test_template_sub_step_status_comment_is_the_gate_set() -> None:
    text = TEMPLATE.read_text(encoding="utf-8")
    sub = text[text.index("### Sub-step 1.1") :]
    m = re.search(r"<!-- Status: ([A-Z_ |]+?)\s*-->", sub)
    assert m, "template sub-step lost its Status comment"
    assert {v.strip() for v in m.group(1).split("|")} == STEP_STATUSES


def test_readme_names_the_cli() -> None:
    assert "aa-ma-sync" in README.read_text(encoding="utf-8")


def test_adr_0029_exists_and_is_indexed() -> None:
    assert ADR.is_file()
    assert "[0029](0029-aa-ma-sync-folds-into-code-commit.md)" in ADR_INDEX.read_text(
        encoding="utf-8"
    )
