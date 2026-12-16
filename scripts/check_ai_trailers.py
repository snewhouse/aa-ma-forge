#!/usr/bin/env python3
"""Fail when a commit in a range carries an AI co-author trailer (L-088).

Usage: check_ai_trailers.py <rev-range>     e.g. origin/main..HEAD

House rule: no commit attributes work to Claude, Anthropic or an AI. Cloud sessions and
GitHub squash merges never run local hooks, so CI runs this over every PR's commits.

stdout: one ``<sha12> <subject>`` line per offending commit (data).
stderr: the summary or the error.
Exit: 0 clean · 1 trailer found · 2 usage or git error.
Stdlib only, so CI can run it with ``python3 -I`` before any dependency is installed.
"""

import re
import subprocess
import sys

# A trailer line (start of line) naming Claude or Anthropic; a mention mid-sentence is prose.
TRAILER_RE = re.compile(
    r"^co-authored-by:.*\b(claude|anthropic)\b", re.IGNORECASE | re.MULTILINE
)
RECORD_SEP = (
    "\x1e"  # ASCII record separator: cannot appear in a commit message we care about
)


def main(argv: list[str]) -> int:
    """Check every commit in ``argv[1]``; return the exit code above."""
    if len(argv) != 2 or not argv[1]:
        sys.stderr.write("usage: check_ai_trailers.py <rev-range>\n")
        return 2
    # --end-of-options: a range that starts with "-" is a revision, never a git option.
    cmd = ["git", "log", f"--format=%H%n%s%n%B{RECORD_SEP}", "--end-of-options"]
    # why: S603 — fixed argv (git from PATH, as in CI); the range is one argument
    proc = subprocess.run([*cmd, argv[1], "--"], capture_output=True, text=True)  # noqa: S603
    if proc.returncode != 0:
        sys.stderr.write(f"check_ai_trailers: git log failed: {proc.stderr.strip()}\n")
        return 2
    bad = []
    for record in proc.stdout.split(RECORD_SEP):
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
