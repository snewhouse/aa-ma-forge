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
from aa_ma import sync
from aa_ma.sync import _parser

ROOT = Path(__file__).resolve().parents[1]
STEP_SKILL = ROOT / "claude-code/skills/execute-aa-ma-step/SKILL.md"
RULE = ROOT / "claude-code/rules/aa-ma.md"
TEMPLATE = ROOT / "docs/templates/tasks-template.md"
ADR = ROOT / "docs/adr/0029-aa-ma-sync-folds-into-code-commit.md"
ADR_INDEX = ROOT / "docs/adr/INDEX.md"
README = ROOT / "README.md"
LAUNCHER = ROOT / "claude-code/hooks/lib/aa-ma-parse.sh"
FOUNDATIONS = ROOT / "docs/spec/claude-code-foundations.md"
CHANGELOG = ROOT / "CHANGELOG.md"
HOOKS_LIB = ROOT / "claude-code/hooks/lib"
MILESTONE_CONTEXT = (
    ROOT / "claude-code/skills/execute-aa-ma-milestone/references/context-and-todos.md"
)
FULL_CONTEXT = (
    ROOT / "claude-code/skills/execute-aa-ma-full/references/context-and-goal.md"
)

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


@pytest.mark.parametrize("doc", [STEP_SKILL, RULE, LAUNCHER], ids=lambda p: p.name)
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


@pytest.mark.parametrize(
    "doc",
    [STEP_SKILL, MILESTONE_CONTEXT, FULL_CONTEXT],
    ids=lambda p: p.parent.parent.name,
)
def test_status_values_line_is_the_gate_step_set(doc: Path) -> None:
    """Every execute skill's TASKS block names the step statuses the gate accepts."""
    text = doc.read_text(encoding="utf-8")
    m = re.search(r"^# Status values: (.+)$", text, re.MULTILINE)
    assert m, f"{doc.name} lost its '# Status values:' line"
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


def test_every_step_status_list_in_the_step_skill_is_the_gate_set() -> None:
    """§6.8 M3 W5: every `PENDING | …` run, not only the `# Status values:` line."""
    text = STEP_SKILL.read_text(encoding="utf-8")
    runs = re.findall(r"PENDING(?: \| [A-Z_]+)+", text)
    assert runs, "no step status list found — the check would be vacuous"
    for run in runs:
        assert {v.strip() for v in run.split("|")} == STEP_STATUSES, run


def test_launcher_exports_line_states_the_cli_exit_codes() -> None:
    """§6.8 M3 W4: the rc list beside aa_ma_sync in the Exports header is the CLI's."""
    line = next(
        ln
        for ln in LAUNCHER.read_text(encoding="utf-8").splitlines()
        if ln.startswith("#     aa_ma_sync ")
    )
    for code in (
        "0 committed",
        f"{sync.EXIT_REFUSED} refused",
        "2 usage",
        f"{sync.EXIT_FAILED} failed",
        "127",
    ):
        assert code in line, f"Exports line lacks {code!r}: {line}"


@pytest.mark.parametrize("doc", [STEP_SKILL, ADR, CHANGELOG], ids=lambda p: p.name)
def test_rollback_claims_carry_the_head_moved_exception(doc: Path) -> None:
    """§6.8 M3 W1: `_rollback` restores nothing once HEAD moved; the docs must say so."""
    assert "HEAD moved" in doc.read_text(encoding="utf-8")


def test_foundations_names_every_hooks_lib_helper() -> None:
    """§6.8 M3 C1: the helper count drifted ("Two" for four); name them, never count them."""
    text = FOUNDATIONS.read_text(encoding="utf-8")
    helpers = sorted(p.name for p in HOOKS_LIB.glob("*.sh"))
    assert helpers, "no hooks/lib helpers found — the check would be vacuous"
    missing = [h for h in helpers if h not in text]
    assert not missing, f"foundations spec omits {missing}"
    assert "Two further `hooks/lib/` helpers" not in text


def test_msgfile_dash_is_documented_as_stdin() -> None:
    """`-F -` reads stdin: the CLI help, the step skill and the launcher say so."""
    msgfile = next(a for a in _parser()._actions if "-F" in a.option_strings)
    assert "stdin" in (msgfile.help or "")
    for doc in (STEP_SKILL, LAUNCHER):
        text = doc.read_text(encoding="utf-8")
        assert "-F -" in text and "stdin" in text, f"{doc.name} omits -F - (stdin)"
