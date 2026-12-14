# 0029. `aa-ma-sync` Folds Each Sub-Step's Bookkeeping into Its Code Commit

**Status:** Implemented
**Date:** 2026-12-14
**Deciders:** Ste
**Tags:** `aa-ma`, `git`, `hooks`, `workflow`
**Plan:** aa-ma-sync Milestones 1-3 (`src/aa_ma/safe_write.py`, `src/aa_ma/sync.py`, launcher `aa_ma_sync`).

## Context and Problem Statement

The Sub-Step Sync Rule (`claude-code/rules/aa-ma.md`) asks the lead orchestrator to write each
sub-step's Status and Result Log by hand, then commit. In practice that meant hand edits of
tasks.md and provenance.log plus a separate `chore` commit per step. The xetabase-toolkit retro
(2026-12-13) counted 73 `chore` commits of 255, and provenance.log changed 140 times against 47
source commits. Hand edits also drift: nothing checks that only the intended step changed.
Should the bookkeeping be a tool, and should it get its own commit?

## Decision Drivers

- One checked call per sub-step, no hand edits of AA-MA files.
- The commit that changes code also says, in tasks.md, which step it completed.
- Every check an agent's `git commit` gets today must still apply.
- A refusal changes nothing; a failure after writing restores what the tool touched, or says
  plainly when it cannot.

## Considered Options

1. **A CLI that writes the AA-MA files and commits them with the staged code** (chosen).
2. The same CLI, but committing the AA-MA files in a separate commit: keeps today's commit count.
3. Keep the rule as prose: no tool, the drift stays.

## Decision Outcome

Option 1, with these decisions (plan `aa-ma-sync-plan.md`, Stephen 2026-12-13):

1. **Fold into the code commit.** `aa-ma-sync <task> <N.M> --result … (-m | -F)` marks the step
   COMPLETE, writes its Result Log, appends a `STEP COMPLETE` provenance line (and a context-log
   entry with `--context`) and commits them with the staged code. The RED test commit stays
   separate (L-082), so a TDD step costs two commits, not three. The Result Log names the test
   commit's hash; git log is the authority for the code commit's own hash. It never pushes.
2. **Safe writes in Python.** `aa_ma.safe_write` ports the bash `aa_ma_append_target_ok` /
   `aa_ma_safe_append`; a parity test holds the two equal.
5. **Pending edits ride along.** Uncommitted edits already in the task's AA-MA files (a milestone
   ACTIVE flip, a CHECKPOINT) go into the step commit; rollback restores their exact bytes and
   index state. A half-staged AA-MA file is refused.
7. **The tool runs the security check itself.** Before any write it runs the installed
   `security-static-check.sh` with a synthetic `git commit -F <msgfile>` payload: exit 2 or a
   timeout refuses; any other non-zero exit, or a hook that is missing or cannot start, prints one
   notice and the commit continues (the hook's own fail-open).

**Claude-side hooks.** PreToolUse hooks that match a `git commit` command string do not see the
commit inside `aa-ma-sync`. Decision 7 replaces the security check. `aa-ma-commit-signature.sh` is
redundant (the tool writes the `[AA-MA Plan]` footer) and `aa-ma-commit-drift.sh` is redundant
(the tool always commits the AA-MA files). Repository git hooks (pre-commit, commit-msg) and
signing still run, because the commit is a plain `git commit` subprocess.

**ADR-0028's amendment.** It allowed `commit.gpgsign` because "neither codemem nor the stamp ever
commits". That premise still holds for those two, and the stamp's allowlist still guards them.
It must no longer be read as "nothing in `aa_ma` commits": `aa-ma-sync` commits, in the user's own
repo, with that repo's config, hooks and signing on purpose. It is not an analysis of an
untrusted checkout, so `SAFE_GIT_CONFIG` does not apply to it.

**plan.md is not synced.** The tool never ticks plan.md checkboxes: the rule says plan.md is a
historical record, "not part of the sync".

## Consequences

- Good: a TDD step takes two commits, not three; Result Logs are written by a tool that checks,
  through `aa_ma.gate.answer`, that the step now reads COMPLETE, the milestone's pending count fell
  by exactly that step and the milestone list is unchanged.
- Good: one refusal path; a refusal writes nothing, and a failure after writing restores the files
  and index, unless HEAD moved (the commit may have landed): then it restores nothing and says so.
- Bad: the commit happens outside Claude's Bash tool, so a new Claude-side commit hook would not
  see it unless the tool calls it too, as decision 7 does for the security check.
- Neutral: milestone boundary entries (§6.7 evidence lines, approval) stay separate commits;
  `/execute-aa-ma-milestone` is unchanged.
