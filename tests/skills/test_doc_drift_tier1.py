"""doc-drift-detection's own regression script passes under pytest (adopt-local-skills M5).

The skill ships ``tests/test_tier1.sh``, a bash driver over planted-drift fixtures. Running
it here puts it in the default ``uv run pytest`` and in CI, so a change to Tier 1 detection
or the version resolver fails the suite instead of waiting for someone to run it by hand.
The SKILL.md text that states the assertion count is checked against the real run.
It also runs the ```bash blocks of references/detection-procedure.md on scratch repos
(Tiers 1, 2, 3b and 5, and the Step 1 tag guard) and checks the skip analyser's hardening.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from functools import cache
from pathlib import Path

from ._helpers import SKILLS_DIR

SKILL_DIR = SKILLS_DIR / "doc-drift-detection"
SCRIPT = SKILL_DIR / "tests" / "test_tier1.sh"
FORGE_PATH = "claude-code/skills/doc-drift-detection/tests/test_tier1.sh"
COUNT_RE = re.compile(r"runs (\d+) assertions")
# why: the driver echoes one "  PASS: <label>" line per assertion that holds.
PASS_RE = re.compile(r"^\s*PASS: ", re.MULTILINE)
TIMEOUT_S = 60  # the driver finishes in about a second; 60 s only bounds a hang


@cache
def _run() -> subprocess.CompletedProcess[str]:
    assert SCRIPT.is_file(), f"{SCRIPT}: not promoted yet"
    bash = shutil.which("bash")
    assert bash, "bash not on PATH"
    return subprocess.run(  # why: fixed argv, the repo's own script
        [bash, str(SCRIPT)],
        capture_output=True,
        text=True,
        timeout=TIMEOUT_S,
        check=False,
    )


def test_tier1_script_passes() -> None:
    run = _run()
    assert run.returncode == 0, run.stdout + run.stderr


def test_stated_assertion_count_matches_the_run() -> None:
    run = _run()
    stated = COUNT_RE.findall((SKILL_DIR / "SKILL.md").read_text(encoding="utf-8"))
    assert stated, "SKILL.md does not say how many assertions the driver runs"
    passed = len(PASS_RE.findall(run.stdout))
    assert {int(n) for n in stated} == {passed}, (stated, passed)


def test_the_forge_path_is_the_one_documented() -> None:
    assert SCRIPT.is_file(), f"{SCRIPT}: not promoted yet"
    assert FORGE_PATH in (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    header = SCRIPT.read_text(encoding="utf-8").splitlines()[:30]
    assert any(FORGE_PATH in line for line in header), "run line in the header"


ANALYZER = SKILL_DIR / "scripts" / "analyze-skip-history.sh"


# why: built at runtime so no literal e-mail lands in a commit the push-time scan reads (L-085)
FIXTURE_EMAIL = "t" + "@" + "t.invalid"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", f"user.email={FIXTURE_EMAIL}", *args],
        cwd=repo,
        check=True,
        capture_output=True,
        env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"},
    )


def _analyze(repo: Path) -> dict:
    assert ANALYZER.is_file(), f"{ANALYZER}: not promoted yet"
    out = subprocess.run(
        ["bash", str(ANALYZER), "--json", "--since", "10 years ago"],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_S,
        check=False,
    )
    assert out.returncode == 0, out.stderr
    assert out.stderr == "", out.stderr
    return json.loads(out.stdout)


def test_skip_analyzer_with_no_skips_reports_zero(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "chore: nothing skipped")
    report = _analyze(tmp_path)
    assert report["total"] == 0
    assert report["by_reason"] == [] and report["systemic_issues"] == []


def test_skip_analyzer_flags_a_reason_skipped_three_times(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    for i in range(3):
        _git(
            tmp_path,
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            f"fix: {i}\n\nDoc-Check-Skip: flaky",
        )
    _git(
        tmp_path,
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        'fix: q\n\nDoc-Check-Skip: say "hi"',
    )
    report = _analyze(tmp_path)
    assert report["total"] == 4
    assert {"count": 3, "reason": "flaky"} in report["by_reason"]
    assert report["systemic_issues"] == [{"count": 3, "reason": "flaky"}]


# --- The shipped procedure, run as written (M5 §6.8) ------------------------------------
# test_tier1.sh carries its own copy of the resolver and regex, so the procedure could rot
# while the driver stayed green: the `grep -c … || echo 0` bug did. These tests cut the
# ```bash blocks out of references/detection-procedure.md and run them on scratch repos.

PROCEDURE = SKILL_DIR / "references" / "detection-procedure.md"
CHECK_DEFS = SKILL_DIR / "CHECK-DEFINITIONS.md"
BASH_BLOCK_RE = re.compile(r"```bash\n(.*?)```", re.DOTALL)


def _step_blocks(step: int) -> list[str]:
    assert PROCEDURE.is_file(), f"{PROCEDURE}: not promoted yet"
    text = PROCEDURE.read_text(encoding="utf-8")
    m = re.search(
        rf"^## Step {step}:.*?(?=^## Step |\Z)", text, re.MULTILINE | re.DOTALL
    )
    assert m, f"no Step {step} in the procedure"
    return BASH_BLOCK_RE.findall(m.group(0))


def _run_steps(repo: Path, *blocks: str) -> subprocess.CompletedProcess[str]:
    script = "\n".join([*_step_blocks(1), *blocks])
    return subprocess.run(
        ["bash", "-c", script],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_S,
        check=False,
        env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"},
    )


def _repo(tmp_path: Path, files: dict[str, str]) -> Path:
    for rel, body in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(body, encoding="utf-8")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "chore: init")
    return tmp_path


def test_tier3b_warns_when_readme_has_no_install_section(tmp_path: Path) -> None:
    repo = _repo(tmp_path, {"README.md": "# demo\n\nNothing to see.\n"})
    out = _run_steps(repo, *_step_blocks(4))
    assert "integer expected" not in out.stderr, out.stderr
    assert "Tier 3b: README.md missing recognisable installation section" in out.stdout
    assert "Tier 3b: README.md missing install command snippet" in out.stdout


def test_tier5_flags_an_index_with_no_entries(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path,
        {"docs/adr/0001-a.md": "# A\n", "docs/adr/INDEX.md": "# Index\n"},
    )
    out = _run_steps(repo, *_step_blocks(6))
    assert "integer expected" not in out.stderr, out.stderr
    assert "Tier 5: Unindexed Decision Records" in out.stdout


def _tagged_repo(tmp_path: Path, changelog: str) -> Path:
    repo = _repo(tmp_path, {"CHANGELOG.md": changelog})
    _git(repo, "tag", "v0.1.0")
    return repo


def test_tier2_warns_when_changelog_has_no_unreleased_section(tmp_path: Path) -> None:
    repo = _tagged_repo(tmp_path, "# Changelog\n\n## 0.1.0\n- first\n")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "feat: add a thing")
    out = _run_steps(repo, *_step_blocks(3))
    assert "integer expected" not in out.stderr, out.stderr
    assert "[WARNING] Tier 2: CHANGELOG Behind" in out.stdout


def test_tier2_warns_when_unreleased_heading_has_no_bullets(tmp_path: Path) -> None:
    # An empty heading (restored after a release) must not silence the warning.
    repo = _tagged_repo(tmp_path, "# Changelog\n\n## Unreleased\n\n## 0.1.0\n- first\n")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "feat: add a thing")
    out = _run_steps(repo, *_step_blocks(3))
    assert "integer expected" not in out.stderr, out.stderr
    assert "[WARNING] Tier 2: CHANGELOG Behind" in out.stdout


def test_tier2_is_quiet_when_unreleased_has_a_bullet(tmp_path: Path) -> None:
    repo = _tagged_repo(
        tmp_path, "# Changelog\n\n## Unreleased\n### Added\n- a thing\n"
    )
    _git(repo, "commit", "-q", "--allow-empty", "-m", "feat: add a thing")
    out = _run_steps(repo, *_step_blocks(3))
    assert "CHANGELOG Behind" not in out.stdout


def test_tier2_is_quiet_with_an_empty_heading_and_no_notable_commits(
    tmp_path: Path,
) -> None:
    repo = _tagged_repo(tmp_path, "# Changelog\n\n## Unreleased\n\n## 0.1.0\n- first\n")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "chore: tidy")
    out = _run_steps(repo, *_step_blocks(3))
    assert "CHANGELOG Behind" not in out.stdout


def test_tier2_counts_only_dash_entries_like_release_sh(tmp_path: Path) -> None:
    # release.sh accepts only "- " bullets; "* " alone would pass Tier 2 but block the release.
    repo = _tagged_repo(
        tmp_path, "# Changelog\n\n## Unreleased\n* a thing\n\n## 0.1.0\n- first\n"
    )
    _git(repo, "commit", "-q", "--allow-empty", "-m", "feat: add a thing")
    out = _run_steps(repo, *_step_blocks(3))
    assert "[WARNING] Tier 2: CHANGELOG Behind" in out.stdout


def test_tier2_sees_a_breaking_change_footer(tmp_path: Path) -> None:
    repo = _tagged_repo(tmp_path, "# Changelog\n\n## Unreleased\n- a thing\n")
    _git(
        repo,
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "feat: drop the old flag\n\nBREAKING CHANGE: --old is gone",
    )
    out = _run_steps(repo, *_step_blocks(3))
    assert "[CRITICAL] Tier 2: Breaking Change Not in CHANGELOG" in out.stdout


def test_tier2_breaking_change_already_in_unreleased_is_not_flagged(
    tmp_path: Path,
) -> None:
    repo = _tagged_repo(
        tmp_path, "# Changelog\n\n## Unreleased\n### BREAKING\n- --old is gone\n"
    )
    _git(repo, "commit", "-q", "--allow-empty", "-m", "feat!: drop the old flag")
    out = _run_steps(repo, *_step_blocks(3))
    assert "Breaking Change Not in CHANGELOG" not in out.stdout


def test_tier1_scans_a_markdown_path_with_a_space(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path,
        {
            "pyproject.toml": '[project]\nname = "demo"\nversion = "0.2.0"\n',
            "README.md": "# demo\n\n0.2.0\n",
            "my docs/GUIDE.md": "pip install demo==0.1.0\n",
        },
    )
    out = _run_steps(repo, *_step_blocks(2))
    assert "GUIDE.md" in out.stdout and "found 0.1.0" in out.stdout, out.stdout


def test_tier1_driver_uses_the_procedure_regex() -> None:
    def pattern(text: str) -> str:
        m = re.search(r"VERSION_CONTEXT_PATTERN='([^']*)'", text)
        assert m, "no VERSION_CONTEXT_PATTERN"
        return m.group(1)

    assert SCRIPT.is_file(), f"{SCRIPT}: not promoted yet"
    assert pattern(SCRIPT.read_text(encoding="utf-8")) == pattern(
        PROCEDURE.read_text(encoding="utf-8")
    )


def test_tier6_sources_only_the_claude_config_and_says_it_runs_it() -> None:
    proc = PROCEDURE.read_text(encoding="utf-8")
    assert "scripts/doc-counts.sh" not in proc
    skill = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
    assert re.search(r"doc-counts\.sh`[^\n]*runs the project's code", skill), (
        "SKILL.md must say that Tier 6 runs the project's doc-counts.sh"
    )


def test_check_definitions_points_to_the_procedure_instead_of_repeating_bash() -> None:
    assert CHECK_DEFS.is_file(), f"{CHECK_DEFS}: not promoted yet"
    text = CHECK_DEFS.read_text(encoding="utf-8")
    assert "```bash" not in text
    assert not re.search(r"\b\d+ assertions\b", text), "count lives in SKILL.md only"


# --- Skip analyser hardening ------------------------------------------------------------


def _analyze_raw(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    assert ANALYZER.is_file(), f"{ANALYZER}: not promoted yet"
    return subprocess.run(
        ["bash", str(ANALYZER), *args],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_S,
        check=False,
    )


def test_skip_analyzer_json_survives_control_characters(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    _git(
        tmp_path,
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "fix: x\n\nDoc-Check-Skip: bell\x07 and esc\x1b[31m red",
    )
    out = _analyze_raw(tmp_path, "--json", "--since", "10 years ago")
    try:
        report = json.loads(out.stdout)
    except json.JSONDecodeError as exc:
        raise AssertionError(f"--json output is not JSON: {exc}") from exc
    assert report["total"] == 1


def test_skip_analyzer_rejects_a_bad_since(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "chore: x")
    for bad in ("not a date at all", "--foo", "v1.0.0..HEAD"):
        out = _analyze_raw(tmp_path, "--json", "--since", bad)
        assert out.returncode == 2, (bad, out.returncode, out.stdout)
        assert "--since" in out.stderr, (bad, out.stderr)


def test_skip_analyzer_rejects_a_bad_since_across_a_second_boundary(
    tmp_path: Path,
) -> None:
    # git reads garbage as "now"; the clock read must come first, or a second ticking
    # over between the two reads makes the garbage look like a past date (flaky under load).
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "chore: x")
    real_date = shutil.which("date")
    assert real_date, "date not on PATH"
    stub = tmp_path / "bin"
    stub.mkdir()
    (stub / "date").write_text(
        f'#!/bin/sh\nsleep 1.1\nexec {real_date} "$@"\n', encoding="utf-8"
    )
    (stub / "date").chmod(0o755)
    env = {**os.environ, "PATH": f"{stub}{os.pathsep}{os.environ['PATH']}"}
    out = subprocess.run(
        ["bash", str(ANALYZER), "--json", "--since", "not a date at all"],
        cwd=repo,
        capture_output=True,
        text=True,
        timeout=TIMEOUT_S,
        check=False,
        env=env,
    )
    assert out.returncode == 2, (out.returncode, out.stdout)
    assert "--since" in out.stderr, out.stderr


def test_skip_analyzer_reports_a_git_failure(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q")
    (tmp_path / ".git" / "HEAD").write_text(
        "ref: refs/heads/broken\n", encoding="utf-8"
    )
    (tmp_path / ".git" / "refs" / "heads").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".git" / "refs" / "heads" / "broken").write_text("0" * 40 + "\n")
    out = _analyze_raw(tmp_path, "--json")
    assert out.returncode == 1, out.stdout
    assert out.stderr.strip(), "a git failure must say so on stderr"


# --- §6.8 round 2: Tier 2 matching and the tag name ---------------------------------------


def test_tier2_ignores_a_bang_colon_line_in_a_commit_body(tmp_path: Path) -> None:
    repo = _tagged_repo(tmp_path, "# Changelog\n\n## Unreleased\n- a thing\n")
    _git(repo, "commit", "-q", "--allow-empty", "-m", "docs: a\n\nwarn!: careful here")
    out = _run_steps(repo, *_step_blocks(3))
    assert "Breaking Change Not in CHANGELOG" not in out.stdout, out.stdout


def test_tier2_names_the_real_commit_when_a_body_mimics_a_delimiter(
    tmp_path: Path,
) -> None:
    repo = _tagged_repo(tmp_path, "# Changelog\n\n## Unreleased\n- a thing\n")
    _git(
        repo,
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "feat: x\n\n---END---\nnotasha\n\nBREAKING CHANGE: gone",
    )
    sha = subprocess.run(
        ["git", "rev-parse", "--short=8", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    out = _run_steps(repo, *_step_blocks(3))
    assert "Breaking Change Not in CHANGELOG" in out.stdout, out.stdout
    assert sha in out.stdout and "notasha" not in out.stdout, out.stdout


def test_tier2_non_breaking_prose_does_not_document_a_break(tmp_path: Path) -> None:
    repo = _tagged_repo(
        tmp_path, "# Changelog\n\n## Unreleased\n- non-breaking tweak\n"
    )
    _git(
        repo, "commit", "-q", "--allow-empty", "-m", "feat: x\n\nBREAKING CHANGE: gone"
    )
    out = _run_steps(repo, *_step_blocks(3))
    assert "Breaking Change Not in CHANGELOG" in out.stdout, out.stdout


def test_a_tag_name_that_looks_like_an_option_is_refused(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "r", {"CHANGELOG.md": "# Changelog\n"})
    target = tmp_path / "written-by-a-tag"
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    _git(repo, "update-ref", f"refs/tags/--output={target}", head)
    _git(repo, "commit", "-q", "--allow-empty", "-m", "feat: after the tag")
    out = _run_steps(repo, *_step_blocks(3), *_step_blocks(4)[:1])
    assert not list(tmp_path.glob("written-by-a-tag*")), "git read the tag as an option"
    assert "starts with '-'" in out.stdout + out.stderr, out.stdout + out.stderr
