"""Repo-derived data never reaches a shell unquoted from the codebase-analysis skills (p1 M4.3).

The understand-/assess-codebase skills and their agents tell an LLM agent which shell commands
to run against a repo we did not write. A file name, tag, commit subject, domain term or stamp
read from that repo can hold `;`, `$(` or a quote. The house rule
(``understand-codebase/SKILL.md``, "repo-sourced"): repo data goes into a command single-quoted,
and a value containing `'`, `$` or a backtick is not passed; or it travels NUL-separated
(``-z``/``-0``) or as an argv position git produces itself; or the agent uses Read/Grep/Glob.

These are deny-lists of the spellings found by the 4.3 audit (L-079: every form has a fixture
line). The behavioural backstop runs the shipped snippets against a hostile repo:
``tests/hooks/test_shell_quoting.bats``.
"""

from __future__ import annotations

import re
from pathlib import Path

from aa_ma.analysis.models import HEX12
from tests.test_lib_resolution import QUOTE_EACH_RE, near

REPO_ROOT = Path(__file__).resolve().parents[1]
SHIPPED = REPO_ROOT / "claude-code"

# `git ls-files | xargs …` / `find … | xargs …` split names on blanks and read quotes in them;
# a name such as `--files0-from=x` also becomes an option. Only NUL-separated input is safe.
XARGS_NO_NUL_RE = re.compile(
    r"(?:git ls-files|\bfind\b)[^|`]*\|\s*xargs\b(?![^|`]*(?:\s-0\b|--null))"
)
# `find -exec sh -c '… {} …'` pastes a name into a shell script (sibling of XARGS_SH_RE in tests/test_lib_resolution.py).
FIND_EXEC_SH_RE = re.compile(r"-exec(?:dir)?\s+(?:ba)?sh\s+-c\b")
# A value read from a file in the target, typed bare into argv.
CHANGED_SINCE_BARE_RE = re.compile(r"changed-since\s+<[^>]+>")
# A repo ref/term placeholder in git argv, unquoted (`git log <tag>..HEAD`). `<hex …>` is
# exempt: a value that is only hex digits cannot carry shell syntax.
GIT_PLACEHOLDER_RE = re.compile(
    r"`git\s+(?:log|grep|show|diff|shortlog)\b[^`]*(?<!')<(?!url>|hex )[a-z][^>]*>(?!')"
)
# A single-quoted placeholder (`sg run -p '<fn>($$$)'`): needs the exclusion nearby.
SQ_PLACEHOLDER_RE = re.compile(r"'<[^>'`]+>[^'`]*'")
# An agent told to run the repo's own tooling outside `aa-ma-analysis run`.
REPO_TOOLING_RE = re.compile(
    r"`(?:npm|pnpm|yarn) outdated`[^.]*\b(?:ONLY )?if cheap\b"
    r"|\bverified by running\b|`(?:pytest|go test)` runs"
)
EXCLUSION = "`'`, `$` or a backtick"
# A shape check also guards a quoted value (the stamp); the length is the stamp's own.
HEX_GUARD = f"`[0-9a-f]{{{HEX12}}}`"


def _lines(text: str) -> list[str]:
    return text.splitlines()


def unsafe_xargs_or_exec(text: str) -> list[tuple[int, str]]:
    """Lines piping a repo listing into xargs without NUL, or find -exec into a shell."""
    return [
        (n, line)
        for n, line in enumerate(_lines(text), 1)
        if XARGS_NO_NUL_RE.search(line) or FIND_EXEC_SH_RE.search(line)
    ]


def unquoted_repo_values(text: str) -> list[tuple[int, str]]:
    """Lines placing a repo value bare into argv, or single-quoting one with no exclusion,
    or running repo tooling outside the gate."""
    lines = _lines(text)
    return [
        (i + 1, line)
        for i, line in enumerate(lines)
        if CHANGED_SINCE_BARE_RE.search(line)
        or GIT_PLACEHOLDER_RE.search(line)
        or REPO_TOOLING_RE.search(line)
        or (
            SQ_PLACEHOLDER_RE.search(line)
            and not (near(lines, i, EXCLUSION) or near(lines, i, HEX_GUARD))
        )
    ]


def _files(scope_only: bool) -> list[Path]:
    files = sorted(
        p for ext in ("*.md", "*.sh") for p in SHIPPED.rglob(ext) if p.is_file()
    )
    if scope_only:
        files = [
            p
            for p in files
            if p.name.startswith("codebase-")
            or {"understand-codebase", "assess-codebase"} & set(p.parts)
        ]
    assert files, "empty scan"  # an empty scan must not pass
    return files


def _scan(finder, scope_only: bool) -> list[str]:
    return [
        f"{p.relative_to(REPO_ROOT)}:{n}: {line.strip()}"
        for p in _files(scope_only)
        for n, line in finder(p.read_text(encoding="utf-8"))
    ]


def test_no_repo_listing_reaches_xargs_without_nul() -> None:
    hits = _scan(unsafe_xargs_or_exec, scope_only=False)
    assert hits == [], "xargs without -0 / find -exec sh -c:\n" + "\n".join(hits)


def test_analysis_skills_never_place_repo_values_bare() -> None:
    hits = _scan(unquoted_repo_values, scope_only=True)
    assert hits == [], "repo value bare in argv, or repo tooling run:\n" + "\n".join(
        hits
    )


def test_prose_only_classes_carry_their_safe_form() -> None:
    """Classes no regex can see while they are prose; each fix names a fixed command."""
    agents, uc = SHIPPED / "agents", SHIPPED / "skills" / "understand-codebase"
    pins = {
        agents / "codebase-onboarding-health.md": [
            '"$(git describe --tags --abbrev=0)"..HEAD',  # never retype a tag name
            "with Glob/Read, not a shell command",  # dirs from README; test files
        ],
        agents / "codebase-onboarding-conventions.md": [
            "never put a found term into a command"
        ],
        uc / "references" / "DIMENSIONS.md": ["never put a found term into a command"],
        agents / "codebase-onboarding-synthesizer.md": [
            "never paste a subject or path"
        ],
        uc / "references" / "PLAYBOOK-ADD-FEATURE.md": [
            "never paste a subject or path"
        ],
        uc / "SKILL.md": [
            HEX_GUARD,  # the changed-since stamp shape
            "A legacy dir name comes from the repo",  # never passed to fresh/find
            "`stamp` exits 2",  # an unsafe repo stops the run
        ],
    }
    missing = [
        f"{p.relative_to(REPO_ROOT)}: {s}"
        for p, needles in pins.items()
        for s in needles
        if s not in p.read_text(encoding="utf-8")
    ]
    assert missing == [], "safe form missing:\n" + "\n".join(missing)


def test_quote_exclusion_copies_agree() -> None:
    """Every repo-data quoting rule on the analysis surface names the same exclusion set."""
    bad = []
    for p in _files(scope_only=True):
        lines = _lines(p.read_text(encoding="utf-8"))
        for i, line in enumerate(lines):
            if QUOTE_EACH_RE.search(line) and not near(lines, i, EXCLUSION):
                bad.append(f"{p.relative_to(REPO_ROOT)}:{i + 1}: {line.strip()}")
    assert bad == [], f"quoting rule without {EXCLUSION}:\n" + "\n".join(bad)


# --- negative self-tests: each scanner reports a fixture line ---------------


def test_xargs_exec_scanner_reports_fixture_lines() -> None:
    fixture = (
        "git ls-files | xargs wc -l | sort -rn | head\n"  # 1: hit
        "git ls-files -z | xargs -0 wc -l -- 2>/dev/null | sort -rn\n"  # 2: ok
        "find . -name '*.py' | xargs grep -l foo\n"  # 3: hit
        "find . -print0 | xargs --null wc -l\n"  # 4: ok
        "find . -name '*.py' -exec sh -c 'wc -l {}' \\;\n"  # 5: hit
        "find . -name '*.py' -exec wc -l -- {} +\n"  # 6: ok
        "find . -execdir bash -c 'x'\n"  # 7: hit
    )
    assert [n for n, _ in unsafe_xargs_or_exec(fixture)] == [1, 3, 5, 7]


def test_repo_value_scanner_reports_fixture_lines() -> None:
    fixture = (
        "`aa-ma-analysis changed-since <its stamp sha12> --repo .`\n"  # 1: hit
        "\n\n\n"  # 2-4
        "`aa-ma-analysis changed-since '<sha12>'` (not `[0-9a-f]{12}`: a full run)\n"  # 5: ok
        "`git log <tag>..HEAD --oneline`\n"  # 6: hit
        '`git log --oneline "$(git describe --tags --abbrev=0)"..HEAD`\n'  # 7: ok
        "`npm outdated`/`pip list --outdated` ONLY if cheap & offline\n"  # 8: hit
        "unknown — run `npm outdated` (never run by an agent)\n"  # 9: ok
        "`pytest` runs in seconds\n"  # 10: hit
        "`git clone <url>` / `git show --stat <hex sha>`\n"  # 11: ok (url not run; hex is inert)
        "`sg run -p '<fn>($$$)'`\n"  # 12: hit (no exclusion within 2 lines)
        "\n\n\n"  # 13-15
        "`sg run -p '<fn>($$$)'` (a name containing `'`, `$` or a backtick is not searched)\n"  # 16: ok
    )
    assert [n for n, _ in unquoted_repo_values(fixture)] == [1, 6, 8, 10, 12]


# ast-grep reads the cwd's (the repo's) sgconfig.yml and dlopens its customLanguages library
# unless given an empty config (p1 M4 §6.8 r2 security CRITICAL). Every shipped sg command, and
# every prose "use `sg`" on the analysis surface, names `-c /dev/null`.
# `sg run|scan`, `ast-grep run|scan` and implicit-run `sg -p` / `sg --pattern` all read it.
SG_CMD_RE = re.compile(r"\b(?:sg|ast-grep)\s+(?:run|scan|-p|--pattern)\b")
SG_PROSE_RE = re.compile(r"`sg`")
SG_SAFE = ("-c /dev/null", "--config /dev/null", "--config os.devnull")


def bare_sg(text: str) -> list[tuple[int, str]]:
    """Lines running ``sg run``/``sg scan``, or telling an agent to use `sg`, with no empty config."""
    return [
        (n, line)
        for n, line in enumerate(_lines(text), 1)
        if (SG_CMD_RE.search(line) or SG_PROSE_RE.search(line))
        and not any(s in line for s in SG_SAFE)
    ]


def test_no_shipped_sg_without_an_empty_config() -> None:
    hits = _scan(bare_sg, scope_only=False)
    assert hits == [], "sg without -c /dev/null:\n" + "\n".join(hits)


def test_bare_sg_scanner_reports_fixture_lines() -> None:
    fixture = (
        "sg run -p 'def $F($$$):' -l python src/\n"  # 1: hit
        "sg run -c /dev/null -p 'def $F($$$):' -l python src/\n"  # 2: ok
        "sg scan -r rule.yml a.ts\n"  # 3: hit
        "sg scan --config /dev/null -r rule.yml a.ts\n"  # 4: ok
        "Use `sg` for entry points\n"  # 5: hit
        "Use `sg -c /dev/null` (never the repo's sgconfig.yml) for entry points\n"  # 6: ok
        "`sg` (via `-c /dev/null`) where available\n"  # 7: ok
        "ast-grep run -p 'x' -l python src/\n"  # 8: hit
        "sg -p 'x' -l python\n"  # 9: hit (implicit run)
        "sg --pattern 'x'\n"  # 10: hit
        "ast-grep scan -c /dev/null -r r.yml\n"  # 11: ok
    )
    assert [n for n, _ in bare_sg(fixture)] == [1, 3, 5, 8, 9, 10]


# Skills this repo does not ship (declared-external) whose bodies are bare `sg` commands: the
# shipped text that sends an agent there must carry the empty-config caveat (§6.8 M4 r3).
EXT_SG_SKILL_RE = re.compile(r"Skill\((?:code-intelligence(?:-index)?|ast-grep)\)")


def uncaveated_external_sg(text: str) -> list[tuple[int, str]]:
    lines = _lines(text)
    return [
        (i + 1, line)
        for i, line in enumerate(lines)
        if EXT_SG_SKILL_RE.search(line) and not near(lines, i, "-c /dev/null")
    ]


def test_external_sg_skills_carry_the_empty_config_caveat() -> None:
    files = _files(scope_only=True) + [
        SHIPPED / "skills" / "system-mapping" / "SKILL.md"
    ]
    hits = [
        f"{p.relative_to(REPO_ROOT)}:{n}: {line.strip()}"
        for p in files
        for n, line in uncaveated_external_sg(p.read_text(encoding="utf-8"))
    ]
    assert hits == [], (
        "external sg skill without the -c /dev/null caveat:\n" + "\n".join(hits)
    )


def test_external_sg_scanner_reports_fixture_lines() -> None:
    fixture = (
        "patterns from `Skill(code-intelligence)`\n"  # 1: hit
        "\n\n\n"  # 2-4
        "`Skill(ast-grep)` (add `-c /dev/null` after `run`/`scan`)\n"  # 5: ok
    )
    assert [n for n, _ in uncaveated_external_sg(fixture)] == [1]


def test_step0_probe_fails_closed() -> None:
    text = (SHIPPED / "skills" / "understand-codebase" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    step0 = text.split("## Step 0", 1)[1].split("\n## ", 1)[0]
    assert "cannot run, run no git command" in step0
    assert "AA_MA_ROOT=" in step0  # defined where the probe first uses it
    # Explore agents and Deep workers never read Step 0: the no-git state rides in their prompt.
    assert "every Explore and worker prompt" in step0


def test_system_mapping_ast_grep_caveat_covers_its_config_forms() -> None:
    """The external ast-grep skill uses `sg scan -c sgconfig.yml`, `sg test -c …` and `sg new`."""
    line = next(
        x
        for x in (SHIPPED / "skills" / "system-mapping" / "SKILL.md")
        .read_text()
        .splitlines()
        if "Skill(ast-grep)" in x
    )
    assert "never any other `-c`/`--config`" in line
    assert "`sg test`/`sg new`" in line
