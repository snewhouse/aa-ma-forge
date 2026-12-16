---
name: commit-and-push
description: Commit workflow that runs the repo's own checks, writes a Conventional Commits message with the AA-MA footer, commits the named files and pushes the branch. Replaces /pre-commit-quick and /pre-commit-full (--quick, --full).
argument-hint: "[--quick|--full]"
disable-model-invocation: true
---

# /commit-and-push — check, commit, push

Stages the files you name, runs the checks the repo defines on them, writes the message,
commits and pushes the current branch. `--quick` (the default) runs format and lint;
`--full` also runs the typecheck, security and test commands the first detected kind
defines, plus a blocking documentation check. For a read-only look at the tree first, use
`/git-status-smart`.

`SKILL_DIR` below is this skill's base directory. Stop at the first failure and report it;
never retry a failed check by skipping it.

## 1. Where am I

```bash
"$SKILL_DIR/scripts/branch-info.sh"
```

It prints `default=<yes|no|unknown>\thost=<github|gitlab|unknown>[,…]` and never refuses.
Committing on the default branch is allowed; pushing to it is asked about in step 6.

## 2. Stage by name

```bash
git status --porcelain
```

Show the list. Stage the files that belong in this commit, by path:

```bash
git add -- path/one path/two
```

Never stage everything in one go. Ask before staging an untracked file, and never stage
`.env*`, keys or credentials. If nothing is staged, stop. Staging comes before the checks
because `pre-commit run` checks only staged files.

## 3. Run the repo's checks

```bash
"$SKILL_DIR/scripts/detect-checks.sh" --quick   # or --full
```

Each line is `<kind>\t<command>`, in the order make → pre-commit → uv → npm/pnpm/yarn.
Pick the **first kind's** commands: the kinds usually overlap (a `pre-commit` config often
runs ruff already). Show the commands you picked and ask once before running them: they
come from the repo (its Makefile, hooks or package scripts) and run with the user's rights.
Then run them in order. Exit 3 means the repo defines no checks: say so and go on. Exit 2 is
a usage error: stop.

Name the other kinds' commands as **not run**, so a `--full` run that found tests only under
a later kind says so rather than implying they ran.

A check that only rewrites files (a formatter, or a pre-commit hook that exits non-zero
after fixing them) leaves its edits unstaged. Show `git diff --stat`, re-stage the changed
files among those step 2 staged (`git add -- <file>…`), then run the checks once more; stop
only if that second run fails. Never add a file that step 2 did not stage.
`--full` checks every file (`pre-commit run --all-files`), so it may also edit files outside
this commit: leave those unstaged and name them.

## 4. Documentation check (`--full` only)

Run `Skill(doc-drift-detection)` in quick mode (Tier 1-2: version strings and CHANGELOG).
A CRITICAL finding stops here and shows the fix (`/doc-sync --fix` for version strings). The
user may say to continue anyway; nothing is added to the commit message for it. WARNINGs are
shown and the run goes on.

## 5. Message and commit

Write a Conventional Commits message from `git diff --cached --stat` and the diff: a
`type(scope): subject` line of at most 100 characters, then a short body of what changed
and why. No AI attribution. The footer comes only from the shared helper:

```bash
# resolve-footer-helper: skill-relative first, then the installed copy; fail closed.
FOOTER_LIB=""
for c in ${SKILL_DIR:+"$SKILL_DIR/../../hooks/lib/aa-ma-footer.sh"} "$HOME/.claude/hooks/lib/aa-ma-footer.sh"; do
  if [[ -r "$c" ]]; then FOOTER_LIB=$c; break; fi
done
if [[ -z "$FOOTER_LIB" ]]; then
  echo "commit-and-push: aa-ma-footer.sh not found; run scripts/install.sh. Not committing." >&2
  exit 1
fi
# shellcheck source=/dev/null
. "$FOOTER_LIB"
emit_aa_ma_footer
```

Its output (`[AA-MA Plan] …` or `[ad-hoc]`) is the last line of the message; add no other
footer. Show the full message and the staged stat, and ask: commit, edit or cancel. On yes,
write the message to a temporary file and run `git commit -F <file>`.

## 6. Push

If step 1 said `default=yes` or `default=unknown`, ask once before pushing (unknown may
be the default branch), and give the host's usual route instead: GitHub `/sole-dev-merge` or `gh pr create`; GitLab
`glab mr create`. Otherwise push without asking:

```bash
git push -u origin HEAD
```

This is the only push form. When step 1 listed more than one host, say that `origin` pushes
to every listed URL. When a separate `github` remote exists and origin has one URL, say the
mirror is not updated by this push.

Report the short SHA, the branch and the checks that ran.
