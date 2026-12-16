"""scripts/check_ai_trailers.py: no AI co-author trailer reaches main (L-088)."""

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_ai_trailers.py"
# why: built at runtime so no e-mail literal sits in the repo (L-085)
AI_TRAILER = "Co-Authored-By: Claude Opus 5.5 <" + "noreply" + "@" + "anthropic.com>"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(  # why: fixed argv, test-local repo
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.name", "t")
    _git(tmp_path, "config", "user.email", "t" + "@" + "t.invalid")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "chore: base")
    return tmp_path


def _commit(repo: Path, message: str) -> str:
    _git(repo, "commit", "-q", "--allow-empty", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _check(repo: Path, rev_range: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # why: fixed argv, the repo's own script
        [sys.executable, "-I", str(SCRIPT), rev_range],
        cwd=repo,
        capture_output=True,
        text=True,
    )


def test_clean_range_passes(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _commit(repo, "feat: a thing\n\n[ad-hoc]")
    out = _check(repo, "HEAD~1..HEAD")
    assert out.returncode == 0, out.stderr
    assert out.stdout == ""


def test_ai_trailer_fails_and_names_the_commit(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    sha = _commit(repo, f"fix: a thing\n\n{AI_TRAILER}")
    _commit(repo, "docs: clean")
    out = _check(repo, "HEAD~2..HEAD")
    assert out.returncode == 1
    assert sha[:12] in out.stdout
    assert "fix: a thing" in out.stdout
    assert "1 commit" in out.stderr


def test_lowercase_trailer_without_address_fails(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _commit(repo, "fix: a thing\n\nco-authored-by: claude")
    assert _check(repo, "HEAD~1..HEAD").returncode == 1


def test_human_co_author_passes(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _commit(
        repo, "fix: pair work\n\nCo-authored-by: Ada <" + "ada" + "@" + "t.invalid>"
    )
    assert _check(repo, "HEAD~1..HEAD").returncode == 0


def test_mention_inside_a_line_passes(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _commit(
        repo, "docs: explain\n\nWe reject a `Co-Authored-By: Claude` trailer in CI."
    )
    assert _check(repo, "HEAD~1..HEAD").returncode == 0


def test_bad_range_is_a_usage_error(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    out = _check(repo, "nope..HEAD")
    assert out.returncode == 2
    assert out.stderr


def test_missing_argument_is_a_usage_error(tmp_path: Path) -> None:
    out = subprocess.run(  # why: fixed argv, the repo's own script
        [sys.executable, "-I", str(SCRIPT)],
        cwd=_repo(tmp_path),
        capture_output=True,
        text=True,
    )
    assert out.returncode == 2


def test_merge_commit_with_trailer_fails(tmp_path: Path) -> None:
    # A cloud-session merge commit carried the trailer (527781e3); merges are checked too.
    repo = _repo(tmp_path)
    _git(repo, "switch", "-q", "-c", "side")
    _commit(repo, "docs: side")
    _git(repo, "switch", "-q", "main")
    _commit(repo, "docs: main")
    _git(
        repo,
        "merge",
        "-q",
        "--no-ff",
        "side",
        "-m",
        f"Merge branch 'side'\n\n{AI_TRAILER}",
    )
    out = _check(repo, "HEAD~1..HEAD")
    assert out.returncode == 1
    assert "Merge branch 'side'" in out.stdout


def test_dash_range_is_never_a_git_option(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    out = _check(repo, f"--output={tmp_path / 'x'}")
    assert out.returncode == 2
    assert not (tmp_path / "x").exists()
