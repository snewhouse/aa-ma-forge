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
HIT_RE = re.compile(
    r"^[0-9a-f]{7,40} \S.*: (private|home-path|email|lfs|binary|credential)$"
)
# Built at runtime, so this file holds no literal token (it is pushed through the scan).
GHP = "ghp_" + "a1B2c3D4e5F6g7H8i9J0" + "k1L2m3N4o5P6q7R8"
AKIA = "AKIA" + "Q7ZXM3PL" + "K9WRT2VB"


def _git(repo: Path, *args: str, input_text: str | None = None, **extra: str) -> str:
    env = {
        **os.environ,
        "GIT_CONFIG_GLOBAL": os.devnull,  # why: no user hooks, signing or aliases
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "T",
        "GIT_AUTHOR_EMAIL": "t" + "@t.invalid",
        "GIT_COMMITTER_NAME": "T",
        "GIT_COMMITTER_EMAIL": "t" + "@t.invalid",
        **extra,
    }
    return subprocess.run(
        ["git", *args],
        cwd=repo,
        env=env,
        input=input_text,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def _commit(
    repo: Path, msg: str, files: dict[str, str | bytes | None], **env: str
) -> str:
    """Write (or, for None, delete) each file, commit everything, return the sha."""
    for name, text in files.items():
        path = repo / name
        if text is None:
            path.unlink()
        elif isinstance(text, bytes):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(text)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "--allow-empty", "-m", msg, **env)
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
    (hit,) = _hits(res.stdout)
    shown, rest = hit.split(" ", 1)
    assert sha.startswith(shown) and rest == "b.txt:2: private"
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


def _remote(tmp_path: Path, name: str) -> Path:
    bare = tmp_path / f"{name}.git"
    _git(tmp_path, "init", "-q", "--bare", str(bare))
    return bare


def test_unpushed_excludes_only_what_the_remote_holds(repo, tmp_path) -> None:
    bare = _remote(tmp_path, "pub")
    _git(repo, "remote", "add", "origin", str(bare))
    _git(repo, "push", "-q", "origin", "base")
    sha = _commit(repo, "feat: x", {"b.txt": "acmecorp again\n"})
    res = _scan(repo, "--unpushed", "origin")
    assert res.returncode == 1, res.stderr
    (hit,) = _hits(res.stdout)  # base's line is on the remote: unread
    shown, rest = hit.split(" ", 1)
    assert sha.startswith(shown) and rest == "b.txt:1: private"
    # A tracking ref the remote does not hold proves nothing: still scanned.
    _git(repo, "update-ref", "refs/remotes/origin/feature", "HEAD")
    assert _scan(repo, "--unpushed", "origin").returncode == 1


def test_unpushed_after_origin_is_repointed_reads_the_whole_history(
    repo, tmp_path
) -> None:
    # Open-sourcing a private repo: the old remote's refs must not count as public.
    priv = _remote(tmp_path, "priv")
    _git(repo, "remote", "add", "origin", str(priv))
    _commit(repo, "feat: x", {"b.txt": "acmecorp again\n"})
    _git(repo, "push", "-q", "origin", "base", "feature")
    _git(repo, "fetch", "-q", "origin")
    _git(repo, "remote", "set-url", "origin", str(_remote(tmp_path, "pub")))
    res = _scan(repo, "--unpushed", "origin")
    assert res.returncode == 1
    assert res.stdout.splitlines()[-1] == "hits=2 commits=2 private=active"


def test_unpushed_with_an_unreachable_remote_is_exit_2(repo, tmp_path) -> None:
    _git(repo, "remote", "add", "origin", str(tmp_path / "missing.git"))
    res = _scan(repo, "--unpushed", "origin")
    assert res.returncode == 2
    assert "private-terms:" in res.stderr


@pytest.mark.parametrize(
    "args", [["--unpushed"], ["--unpushed", "-x"], ["--unpushed", "a b"]]
)
def test_bad_unpushed_remote_is_exit_2(repo, args) -> None:
    res = _scan(repo, *args)
    assert res.returncode == 2
    assert "private-terms: usage:" in res.stderr


# --- M4 §6.8 security review: content git does not show as text -----------------


def test_binary_and_no_diff_files_are_read(repo) -> None:
    _commit(
        repo,
        "feat: data",
        {
            ".gitattributes": "notes.txt -diff\n",
            "notes.txt": "acmecorp\n",
            "data.csv": b"acmecorp\x00blob\n",
        },
    )
    # --allow-binary: the text inside is still read; see the binary-hit tests below
    res = _scan(repo, "--range", "base..HEAD", "--allow-binary")
    assert res.returncode == 1
    assert sorted(h.split(" ", 1)[1] for h in _hits(res.stdout)) == [
        "data.csv:1: private",
        "notes.txt:1: private",
    ]


def test_utf16_text_is_matched(repo) -> None:
    _commit(repo, "feat: u16", {"u16.txt": "built for acmecorp\n".encode("utf-16")})
    res = _scan(repo, "--range", "base..HEAD", "--allow-binary")
    assert res.returncode == 1
    assert [h.rsplit(": ", 1)[1] for h in _hits(res.stdout)] == ["private"]


LFS_OID = "oid sha256:" + "0" * 64


def test_an_added_lfs_pointer_is_a_hit(repo) -> None:
    pointer = f"version https://git-lfs.github.com/spec/v1\n{LFS_OID}\nsize 12\n"
    _commit(repo, "feat: lfs", {"big.bin": pointer})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    assert [h.split(" ", 1)[1] for h in _hits(res.stdout)] == ["big.bin:2: lfs"]


def test_a_changed_lfs_pointer_is_a_hit(repo) -> None:
    head = "version https://git-lfs.github.com/spec/v1\n"
    _git(repo, "checkout", "-q", "base")
    _commit(repo, "lfs", {"big.bin": f"{head}{LFS_OID}\nsize 12\n"})
    _git(repo, "checkout", "-q", "-B", "feature")
    _commit(repo, "lfs v2", {"big.bin": f"{head}oid sha256:{'1' * 64}\nsize 13\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    assert [h.split(" ", 1)[1] for h in _hits(res.stdout)] == ["big.bin:2: lfs"]


def test_identity_is_checked_by_the_private_layer_only(repo) -> None:
    _commit(
        repo,
        "feat: x",
        {"b.txt": "clean\n"},
        GIT_AUTHOR_EMAIL="dev" + "@acmecorp.invalid",
    )
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    assert [h.split(" ", 1)[1] for h in _hits(res.stdout)] == ["(identity):1: private"]
    assert "acmecorp" not in res.stdout.lower()


@pytest.mark.parametrize("text", ["", "# only a comment\n\n"])
def test_a_terms_list_with_no_terms_is_exit_2(
    repo, tmp_path, monkeypatch, text
) -> None:
    empty = tmp_path / "empty.txt"
    empty.write_text(text, encoding="utf-8")
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", str(empty))
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 2
    assert "no terms" in res.stderr


def test_path_mode_no_private_skips_only_the_private_layer(repo, tmp_path) -> None:
    body = tmp_path / "body.md"
    body.write_text(f"acmecorp at {HOME_PATH}\n", encoding="utf-8")
    res = _scan(repo, "--no-private", str(body))
    assert res.returncode == 1
    assert res.stdout.splitlines()[-1] == "hits=1 private=skipped"
    assert ": home-path: " in res.stdout


# --- M4 §6.8 re-run: what the first round of fixes still missed -----------------


@pytest.mark.parametrize("encoding", ["latin-1", "utf-16"])
def test_path_mode_reads_text_that_is_not_utf8(repo, tmp_path, encoding) -> None:
    body = tmp_path / "body.md"
    body.write_bytes(f"Caf\u00e9 for acmecorp at {HOME_PATH}\n".encode(encoding))
    res = _scan(repo, str(body))
    assert res.returncode == 1, res.stderr
    assert sorted(ln.split(": ")[1] for ln in res.stdout.splitlines()[:-1]) == [
        "home-path",
        "private",
    ]


def test_an_added_binary_file_is_a_hit_unless_allowed(repo) -> None:
    sha = _commit(repo, "feat: img", {"img.png": b"\x89PNG\r\n\x1a\n\x00\x00clean"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    (hit,) = _hits(res.stdout)
    shown, rest = hit.split(" ", 1)
    assert sha.startswith(shown) and rest == "img.png:name: binary"
    assert _scan(repo, "--range", "base..HEAD", "--allow-binary").returncode == 0


def test_deleting_a_binary_file_is_not_a_hit(repo) -> None:
    _git(repo, "checkout", "-q", "base")
    _commit(repo, "img", {"img.png": b"\x00\x01clean"})
    _git(repo, "checkout", "-q", "-B", "feature")
    _commit(repo, "drop img", {"img.png": None})
    assert _scan(repo, "--range", "base..HEAD").returncode == 0


def test_replace_refs_cannot_hide_content(repo) -> None:
    _commit(repo, "feat: x", {"b.txt": "acmecorp\n"})
    leaky = _git(repo, "rev-parse", "HEAD:b.txt")
    clean = _git(repo, "hash-object", "-w", "--stdin", input_text="clean\n")
    _git(repo, "replace", leaky, clean)
    assert _scan(repo, "--range", "base..HEAD").returncode == 1


# --- M4 §6.8 re-run #3: binary-ness is decided by the scanner, not by git ---------


@pytest.mark.parametrize(
    ("files", "name"),
    [
        # git looks for a NUL only in the first 8000 bytes (real PDFs can pass as text)
        ({"r.pdf": b"%PDF-1.7\n" + b"a" * 9000 + b"\x00stream"}, "r.pdf"),
        # a bare `diff` attribute makes git call any file text
        (
            {".gitattributes": "*.gz diff\n", "r.gz": b"\x1f\x8b\x08\xff\xfe\x01zz"},
            "r.gz",
        ),
        # not UTF-8 at all, no NUL: compressed bytes, or latin-1 text
        ({"l1.txt": "Café\n".encode("latin-1")}, "l1.txt"),
    ],
)
def test_content_that_is_not_utf8_text_is_binary(repo, files, name) -> None:
    _commit(repo, "feat: blob", files)
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    assert [h.split(" ", 1)[1] for h in _hits(res.stdout)] == [f"{name}:name: binary"]


@pytest.mark.parametrize(
    "oid_line",
    [f"{LFS_OID}\r", f"  oid sha256:{'A' * 64}  "],  # CRLF; spaces + upper hex
)
def test_lfs_oid_line_variants_are_hits(repo, oid_line) -> None:
    _commit(repo, "feat: lfs", {"p.bin": f"version x\n{oid_line}\nsize 1\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    assert [h.split(" ", 1)[1] for h in _hits(res.stdout)] == ["p.bin:2: lfs"]


def test_credential_in_an_added_line_is_flagged_without_its_value(repo) -> None:
    """push-gate M3 3.0c: ship must not publish a committed token unprompted."""
    _commit(repo, "feat: cfg", {"cfg.py": f"TOKEN = '{GHP}'\nKEY = '{AKIA}'\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1, res.stderr
    hits = _hits(res.stdout)
    assert [h.split(" ", 1)[1] for h in hits] == [
        "cfg.py:1: credential",
        "cfg.py:2: credential",
    ]
    assert GHP not in res.stdout and AKIA not in res.stdout


def test_credential_in_a_pr_body_names_the_rule_not_the_value(tmp_path) -> None:
    body = tmp_path / "body.md"
    body.write_text(f"## Notes\n\nuse {GHP} here\n", encoding="utf-8")
    res = _scan(tmp_path, "--no-private", str(body))
    assert res.returncode == 1, res.stderr
    assert "credential" in res.stdout and "github-token" in res.stdout
    assert GHP not in res.stdout


def test_pypi_names_are_not_credentials(repo) -> None:
    _commit(
        repo,
        "ci: publish",
        {"w.yml": "name: pypi-publish-workflow\nuses: pypi-trusted-publishing\n"},
    )
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 0, res.stdout


def test_missing_secret_patterns_fail_closed(repo, tmp_path) -> None:
    """A copy with no forge src/aa_ma/secret_patterns.tsv above it cannot vouch: exit 2."""
    lone = tmp_path / "lone" / "private_terms.py"
    lone.parent.mkdir()
    lone.write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
    _commit(repo, "feat: clean", {"b.txt": "nothing\n"})
    res = subprocess.run(
        [sys.executable, "-I", str(lone), "--range", "base..HEAD"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 2, (res.returncode, res.stdout, res.stderr)


def test_credential_in_a_file_name_is_masked_in_the_hit(repo) -> None:
    """A hit prints the path; a token in a file name must not reach the log."""
    _commit(repo, "feat: oops", {f"{GHP}.txt": "nothing\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1, res.stderr
    assert GHP not in res.stdout
    assert [h.split(" ", 1)[1] for h in _hits(res.stdout)] == [
        "[REDACTED:github-token].txt:name: credential"
    ]


def test_allow_credentials_lets_only_credentials_through_and_lists_them(repo) -> None:
    """Ste 2026-12-23: a one-run override for keys checked to be fake; nothing is hidden."""
    _commit(repo, "test: sample", {"a.py": f"A = '{GHP}'\n", "b.py": f"B = '{AKIA}'\n"})
    res = _scan(repo, "--range", "base..HEAD", "--allow-credentials")
    assert res.returncode == 0, res.stdout
    assert "a.py:1: credential" in res.stderr and "b.py:1: credential" in res.stderr
    assert GHP not in res.stderr + res.stdout and AKIA not in res.stderr + res.stdout
    _commit(repo, "docs: path", {"c.md": f"see {HOME_PATH}\n"})
    res = _scan(repo, "--range", "base..HEAD", "--allow-credentials")
    assert res.returncode == 1
    assert [h.split(" ", 1)[1] for h in _hits(res.stdout)] == ["c.md:1: home-path"]


def test_allow_credentials_is_not_a_file_mode_flag(tmp_path) -> None:
    """The PR body has no override: the flag reads as a missing path, exit 2."""
    body = tmp_path / "body.md"
    body.write_text(f"use {GHP}\n", encoding="utf-8")
    res = _scan(tmp_path, "--no-private", "--allow-credentials", str(body))
    assert res.returncode == 2


def test_token_inside_an_email_or_home_path_hit_is_redacted(tmp_path) -> None:
    """`https://<token>@host` matches the e-mail rule, which prints what it matched."""
    body = tmp_path / "body.md"
    home = "/ho" + f"me/{GHP}/x"
    body.write_text(f"git clone https://{GHP}@github.com/o/r\n{home}\n", "utf-8")
    res = _scan(tmp_path, "--no-private", str(body))
    assert res.returncode == 1
    assert "email" in res.stdout and "home-path" in res.stdout
    assert GHP not in res.stdout + res.stderr


def test_sk_key_needs_a_word_start(repo) -> None:
    slug = "#ta" + "sk-tracking-tools-in-subagents-and-agent-teams"
    _commit(repo, "docs: link", {"a.md": f"see docs{slug}\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 0, res.stdout
    _commit(repo, "feat: key", {"b.py": "K='s" + "k-" + "a1B2" * 10 + "'\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert [h.split(" ", 1)[1] for h in _hits(res.stdout)] == ["b.py:1: credential"]


def test_private_term_inside_a_token_file_name_does_not_unmask_it(
    repo, tmp_path, monkeypatch
) -> None:
    terms = tmp_path / "t.txt"
    terms.write_text("c3d4\n", encoding="utf-8")
    monkeypatch.setenv("AA_MA_PRIVATE_TERMS", str(terms))
    _commit(repo, "feat: oops", {f"{GHP}.txt": "x\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert res.returncode == 1
    assert "[REDACTED:github-token].txt" in res.stdout and GHP[-12:] not in res.stdout


def test_repeated_token_rule_fails_closed(repo, tmp_path) -> None:
    """A second github-token line must not silently decide which regex is used."""
    root = tmp_path / "forge"
    lone = root / SCRIPT.relative_to(SCRIPT.parents[4])
    lone.parent.mkdir(parents=True)
    lone.write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
    tsv = root / "src/aa_ma/secret_patterns.tsv"
    tsv.parent.mkdir(parents=True)
    real = (SCRIPT.parents[4] / "src/aa_ma/secret_patterns.tsv").read_text("utf-8")
    tsv.write_text("github-token\tzzz\n" + real, encoding="utf-8")
    res = subprocess.run(
        [sys.executable, "-I", str(lone), "--range", "base..HEAD", "--no-private"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 2, (res.stdout, res.stderr)
    assert "github-token" in res.stderr


@pytest.mark.parametrize(
    "before",
    [
        "\\n",
        "\\t",
        "%3D",
        "%20",
        "\\u003d",
        "\\x3d",
        "\x1b[0m",
        "\x1b[32m",
        "\x1b[0;1m",
        "\x1b[1;32m",
        "\x1b[38;5;196m",
        "\x1b[01;31m\x1b[K",
    ],
)
def test_sk_key_directly_after_an_escape_is_a_hit(repo, before) -> None:
    """The word-start rule must not read an escape's last character as a word."""
    key = "s" + "k-" + "a1B2" * 10
    _commit(repo, "feat: key", {"b.txt": f"KEY{before}{key}\n"})
    res = _scan(repo, "--range", "base..HEAD")
    assert [h.split(" ", 1)[1] for h in _hits(res.stdout)] == ["b.txt:1: credential"]
