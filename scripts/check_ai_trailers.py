#!/usr/bin/env python3
"""Fail when a commit carries an AI co-author trailer (L-088).

Usage: check_ai_trailers.py <rev-range>               e.g. origin/main..HEAD   (a PR)
       check_ai_trailers.py --push <before> <sha>     a push event's two SHAs

House rule: no commit attributes work to Claude, Anthropic or an AI. Cloud sessions and
GitHub's merge button never run local hooks, so CI runs this over every PR's commits and
every push to main. A push only gets flagged after it lands: main has no branch protection.

``--push``: checks ``before..sha``. When ``before`` is all zeros (a new branch) or not in the
clone (a force-push), it checks the pushed head commit alone.

stdout: one ``<sha12> <subject>`` line per offending commit (data).
stderr: the summary or the error.
Exit: 0 clean · 1 trailer found · 2 usage or git error.
Stdlib only, so CI can run it with ``python3 -I`` before any dependency is installed.
"""

import re
import subprocess
import sys

# A trailer line (start of line) naming Claude or Anthropic; a mention mid-sentence is prose.
# A human co-author named Claude would also match: accepted for a solo-developer repo.
TRAILER_RE = re.compile(
    r"^co-authored-by:.*\b(claude|anthropic)\b", re.IGNORECASE | re.MULTILINE
)
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
ZERO_SHA = "0" * 40


def _git(*args: str) -> subprocess.CompletedProcess[str]:
    # why: S603/S607 — fixed argv, git from PATH as in CI; revisions follow --end-of-options
    return subprocess.run(["git", *args], check=False, capture_output=True, text=True)  # noqa: S603, S607


def _push_range(before: str, sha: str) -> str | None:
    """The range a push event covers, or None when either value is not a full SHA."""
    if not (SHA_RE.match(before) and SHA_RE.match(sha)):
        return None
    known = _git("cat-file", "-e", f"{before}^{{commit}}").returncode == 0
    return f"{before}..{sha}" if before != ZERO_SHA and known else f"{sha}^!"


def main(argv: list[str]) -> int:
    """Check the commits named by ``argv``; return the exit code above."""
    if len(argv) == 4 and argv[1] == "--push":
        rev_range = _push_range(argv[2], argv[3])
    elif len(argv) == 2 and argv[1]:
        rev_range = argv[1]
    else:
        rev_range = None
    if rev_range is None:
        sys.stderr.write(
            "usage: check_ai_trailers.py <rev-range> | --push <before-sha> <sha>\n"
        )
        return 2
    # -z: NUL ends each record; a commit message cannot hold NUL, so it cannot fake a record.
    # --end-of-options: a range that starts with "-" is a revision, never a git option.
    proc = _git("log", "-z", "--format=%H%n%s%n%B", "--end-of-options", rev_range, "--")
    if proc.returncode != 0:
        sys.stderr.write(f"check_ai_trailers: git log failed: {proc.stderr.strip()}\n")
        return 2
    bad = []
    for record in proc.stdout.split("\0"):
        sha, _, rest = record.strip("\n").partition("\n")
        subject, _, body = rest.partition("\n")
        if sha and TRAILER_RE.search(body):
            bad.append(f"{sha[:12]} {subject}")
    if bad:
        print("\n".join(bad))
        sys.stderr.write(
            f"check_ai_trailers: {len(bad)} commit(s) carry an AI co-author trailer; "
            "remove it and rewrite the branch (never force-push main)\n"
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
