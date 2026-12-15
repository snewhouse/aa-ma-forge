"""``private_terms.py --range BASE..HEAD``: scan what a push would publish (adopt-local-skills M4).

Every commit in the range is read: each added line of its diff, each file name it touches and
its message. Lines already on BASE are never read. Exit 0 clean, 1 hits, 2 usage or git failure.

These tests are themselves pushed through that scan, so no home path or e-mail address is
written literally here: fixtures build them at runtime. The private terms are fictitious.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[2]
    / "claude-code/skills/sole-dev-merge/scripts/private_terms.py"
)
HOME_PATH = "/ho" + "me/alice/notes"  # built, so this file holds no literal home path
EMAIL = "bob" + "@" + "example.org"
HIT_RE = re.compile(r"^[0-9a-f]{7,40} \S.*: (private|home-path|email)$")


def _git(repo: Path, *args: str) -> str:
    env = {
        **os.environ,
        "GIT_CONFIG_GLOBAL": os.devnull,  # why: no user hooks, signing or aliases
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "T",
        "GIT_AUTHOR_EMAIL": "t" + "@t.invalid",
        "GIT_COMMITTER_NAME": "T",
        "GIT_COMMITTER_EMAIL": "t" + "@t.invalid",
    }
    return subprocess.run(
        ["git", *args], cwd=repo, env=env, check=True, capture_output=True, text=True
    ).stdout.strip()


def _commit(repo: Path, msg: str, files: dict[str, str | None]) -> str:
    """Write (or, for None, delete) each file, commit everything, return the sha."""
    for name, text in files.items():
        path = repo / name
        if text is None:
            path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "--allow-empty", "-m", msg)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repo whose `base` branch already holds a private term on line 2 of a.txt."""
    terms = tmp_path / "terms.txt"
    terms.write_text("acmecorp\nproject-zephyr\n", encoding="utf-8")
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", str(terms))
    r = tmp_path / "r"
    r.mkdir()
    _git(r, "init", "-q", "-b", "base")
    _commit(r, "init", {"a.txt": "one\nacmecorp was here first\nthree\n"})
    _git(r, "checkout", "-q", "-b", "feature")
    return r


def _scan(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPT), *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )


def _hits(out: str) -> list[str]:
    return [ln for ln in out.splitlines() if HIT_RE.match(ln)]


def test_clean_range_exits_0_and_counts_commits(repo) -> None:
    _commit(repo, "feat: clean", {"b.txt": "nothing to see\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 0, res.stderr
    assert res.stdout.splitlines()[-1] == "hits=0 commits=1 private=active"


def test_term_added_then_removed_is_still_flagged(repo) -> None:
    sha = _commit(repo, "feat: add", {"b.txt": "x\nbuilt for AcmeCorp\n"})
    _commit(repo, "fix: scrub", {"b.txt": "x\nbuilt for a client\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    assert _hits(res.stdout) == [f"{sha[:12]} b.txt:2: private"]
    assert "acmecorp" not in res.stdout.lower()


def test_term_in_a_file_name_is_flagged_and_masked(repo) -> None:
    _commit(repo, "feat: notes", {"docs/acmecorp-notes.md": "clean\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    (hit,) = _hits(res.stdout)
    assert hit.endswith(": private") and "<private>" in hit
    assert "acmecorp" not in res.stdout.lower()


def test_term_in_a_commit_message_is_flagged(repo) -> None:
    _commit(repo, "feat: port the Project-Zephyr loader", {"b.txt": "clean\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    (hit,) = _hits(res.stdout)
    assert " (message):1: private" in hit


def test_lines_already_on_base_are_never_read(repo) -> None:
    # Edit a neighbouring line, then delete the base line: neither re-flags it.
    _commit(repo, "feat: edit", {"a.txt": "ONE\nacmecorp was here first\nthree\n"})
    _commit(repo, "fix: drop", {"a.txt": "ONE\nthree\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 0, res.stdout


def test_added_line_that_looks_like_a_diff_header_is_read(repo) -> None:
    # The diff shows this content line as "+++ acmecorp": a body line, not a header.
    _commit(repo, "feat: odd", {"b.txt": "++ acmecorp\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    assert [h.split(" ", 1)[1] for h in _hits(res.stdout)] == ["b.txt:1: private"]


def test_public_layer_flags_home_paths_and_emails(repo) -> None:
    _commit(repo, "feat: x", {"b.txt": f"see {HOME_PATH}\nmail {EMAIL}\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    assert sorted(h.rsplit(": ", 1)[1] for h in _hits(res.stdout)) == [
        "email",
        "home-path",
    ]


@pytest.mark.parametrize(
    "line",
    [
        "git clone git" + "@ssh.github.com:443/o/r.git",
        "url = git" + "@github.com:o/r.git",
        "files live in /ho" + "me/<user>/.claude",
        "elided as /ho" + "me/.../.claude",
    ],
)
def test_known_public_false_positives_do_not_fire(repo, line) -> None:
    _commit(repo, "docs: x", {"b.txt": line + "\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 0, res.stdout


def test_no_private_skips_only_the_private_layer(repo) -> None:
    _commit(repo, "feat: acmecorp", {"b.txt": f"acmecorp at {HOME_PATH}\n"})
    res = _scan(repo, "--range", "base..HEAD", "--no-private")
    assert res.returncode == 1
    assert [h.rsplit(": ", 1)[1] for h in _hits(res.stdout)] == ["home-path"]
    assert res.stdout.splitlines()[-1] == "hits=1 commits=1 private=skipped"


def test_empty_range_is_clean(repo) -> None:
    res = _scan(repo, "--range", "HEAD..HEAD")
    assert res.returncode == 0
    assert res.stdout.splitlines()[-1] == "hits=0 commits=0 private=active"


@pytest.mark.parametrize(
    "args",
    [
        ["--range"],
        ["--range", "base"],
        ["--range", "base...HEAD"],
        ["--range", "-x..HEAD"],
        ["--range", "base..-x"],
        ["--range", "nosuchref..HEAD"],
    ],
)
def test_bad_range_is_exit_2(repo, args) -> None:
    res = _scan(repo, *args)
    assert res.returncode == 2
    assert "private-terms:" in res.stderr


def test_unreadable_terms_list_is_exit_2(repo, tmp_path, monkeypatch) -> None:
    bad = tmp_path / "bad.txt"
    bad.write_bytes(b"\xff\xfeacme\n")
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", str(bad))
    _commit(repo, "feat: clean", {"b.txt": "clean\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 2
    assert "private-terms:" in res.stderr and "unreadable" in res.stderr


# --- M4 security review: scan exactly what a push publishes; no fail-open -------


def test_empty_terms_env_means_the_default_list(repo, tmp_path, monkeypatch) -> None:
    home = tmp_path / "home"
    (home / ".claude").mkdir(parents=True)
    (home / ".claude/private-terms.txt").write_text("acmecorp\n", encoding="utf-8")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", "")
    _commit(repo, "feat: x", {"b.txt": "acmecorp\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1, res.stderr
    assert res.stdout.splitlines()[-1] == "hits=1 commits=1 private=active"


def test_unpushed_reads_every_commit_no_remote_ref_holds(repo) -> None:
    sha = _commit(repo, "feat: x", {"b.txt": "acmecorp again\n"})
    _git(repo, "update-ref", "refs/remotes/origin/base", "base")
    res = _scan(repo, "--unpushed", "origin")
    assert res.returncode == 1
    assert _hits(res.stdout) == [f"{sha[:12]} b.txt:1: private"]  # base's line unread
    _git(repo, "update-ref", "-d", "refs/remotes/origin/base")
    res = _scan(
        repo, "--unpushed", "origin"
    )  # nothing published: base's commit counts too
    assert res.returncode == 1
    assert res.stdout.splitlines()[-1] == "hits=2 commits=2 private=active"


@pytest.mark.parametrize(
    "args", [["--unpushed"], ["--unpushed", "-x"], ["--unpushed", "a b"]]
)
def test_bad_unpushed_remote_is_exit_2(repo, args) -> None:
    res = _scan(repo, *args)
    assert res.returncode == 2
    assert "private-terms: usage:" in res.stderr
