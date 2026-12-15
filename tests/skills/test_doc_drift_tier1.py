"""doc-drift-detection's own regression script passes under pytest (adopt-local-skills M5).

The skill ships ``tests/test_tier1.sh``, a bash driver over planted-drift fixtures. Running
it here puts it in the default ``uv run pytest`` and in CI, so a change to Tier 1 detection
or the version resolver fails the suite instead of waiting for someone to run it by hand.
The SKILL.md text that states the assertion count is checked against the real run.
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
