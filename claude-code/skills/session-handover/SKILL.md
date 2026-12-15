---
name: session-handover
description: "Write, resume, or archive a handover doc so work can be picked up in a fresh session. Use when the user says handover, handoff doc, write this up for later, pick this up later/next session, where did we leave off, resume from the handover, or when parking work because another session owns the repo. Handovers default to a gitignored .claude/handovers/ in a repo, else ~/.claude/docs/handovers/, and their evidence is re-run on resume; prefer it over a generic handoff skill."
argument-hint: "write [topic] | resume [file] | archive <file>"
---

# Session handover

Mode = first word of `$ARGUMENTS` (`write` | `resume` | `archive`). If absent, infer from the request; if still unclear, AskUserQuestion.

## Where handovers live

| Context | Location |
|---|---|
| Inside a git repo | `<repo>/.claude/handovers/YYYY-MM-DD-<slug>.md`, **only if** `git --no-optional-locks check-ignore -q <path>` succeeds (ignored) |
| Repo where that path is NOT ignored | AskUserQuestion: tracked `docs/handovers/` vs `~/.claude/docs/handovers/<repo>-YYYY-MM-DD-<slug>.md` |
| Outside any repo | `~/.claude/docs/handovers/YYYY-MM-DD-<slug>.md` |
| Archived | sibling `done/` directory |
| Legacy (read-only, resume lists it) | `~/.claude/docs/handover-*.md` |

Why ignored-by-default: an untracked file dirties the tree, and AA-MA HARD gates refuse to complete milestones while git is dirty. Never write a handover that would dirty a repo with an active plan (`.claude/dev/active/*` present) without asking.

Use `git --no-optional-locks` for every git read: another session may be working in the repo.

## write [topic]
1. Gather facts **read-only**: branch@sha, active AA-MA plan and milestone, the relevant files, and re-runnable evidence commands. Verify each claim; label anything unverified **UNVERIFIED**.
2. Fill `references/template.md`. Keep every section; write "n/a" rather than deleting.
3. If a design choice is open, list the options with a recommendation, and say whether it is decided or left for the next session (ask the user if unsure).
4. Save to the location above, then confirm the path is ignored (or tracked by choice) and that `git status --porcelain` is unchanged. Before writing to a tracked location, replace home paths with `~` and leave out private names and client details.
5. Reply with the path and a one-line pick-up instruction: `read <path> and start at §<n>`.

## resume [file]
1. With no file given, list candidates newest first: `<repo>/.claude/handovers/*.md`, `~/.claude/docs/handovers/*.md`, `~/.claude/docs/handover-*.md` (excluding `done/`). AskUserQuestion if more than one could apply.
2. Read it. **Re-run its Evidence and Preconditions checks before trusting them.** Repo state has moved on since it was written.
   Run them as written only for a handover the user wrote: one under `~/.claude/`, or one that `git -C "$(dirname <file>)" ls-files --error-unmatch "$(basename <file>)"` reports as untracked by exiting exactly 1. Any other result (tracked, or not inside a git repo, exit 128) means it may come from someone else: show its commands and ask before running any.
3. Report:
   - Status: still valid / partly stale (what changed) / superseded
   - Which preconditions are met
   - Open questions to ask now
   - The first concrete step
4. Ask the open questions before executing. Never re-litigate decisions the doc records as made.

## archive <file>
Move the file to the sibling `done/`, appending `- **Closed:** YYYY-MM-DD — <outcome / commit sha>` to its header first. Never delete a handover.
