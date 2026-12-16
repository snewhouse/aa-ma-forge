---
name: please-proceed
description: Continues ad-hoc work outside an AA-MA plan efficiently, under the house coding and AA-MA rules, and closes each phase with tests and a commit through /commit-and-push. Hands tracked work to the AA-MA execution skills instead. Replaces the old please_proceed command. Use when asked to proceed, continue or carry on with the next phase of work that has no AA-MA plan.
---

# /please-proceed — continue the next phase

Implement the next phase as efficiently as the work allows. Standards are the auto-loaded
[coding standards](../../rules/coding-standards.md) and [AA-MA rules](../../rules/aa-ma.md);
this skill does not restate them.

## Execution loop

1. **Tracked work goes elsewhere.** If `.claude/dev/active/` holds a task directory and the
   request belongs to it, stop and use the AA-MA skills instead:
   - `/execute-aa-ma-step` for one step;
   - `/execute-aa-ma-milestone` for a milestone (the usual choice);
   - `/execute-aa-ma-full` for the whole plan.

   They inject the plan's context, track state and run the gates, which ad-hoc work lacks.
2. **State the phase.** One line: what this phase delivers and how it will be checked.
3. **Read before changing.** Confirm the commit you are on (`git log -1 --oneline`, `git status`),
   read the code you will touch and its callers, and run `Skill(impact-analysis)` before
   editing shared code or a signature.
4. **Work in the smallest verified steps.** Test first for each behaviour change; run the
   relevant tests after each step. Use library docs (Context7) for any API you are not sure
   of; if Context7 fails twice, say so and fall back to the official docs.
5. **Delegate only what is large and independent.** Parallel agents for wide research or
   non-overlapping edits; do small work yourself.
6. **Keep output short.** Results, not logs; one structured summary per step.
7. **Stop on surprise.** When something fails in a way you did not predict, stop, say what
   happened and re-plan rather than pushing on.

Work spanning sessions, with three or more milestones or real risk, belongs in a plan:
suggest `/aa-ma-plan`.

## Completion protocol

When the phase is done:

1. **Check it.** Every requirement met; the relevant tests run and pass (say which command
   and the counts); no stray debug output or unrelated edits.
2. **Commit it.** Use `/commit-and-push`: it stages files by name, runs the repo's checks,
   adds the AA-MA footer and pushes the branch.
3. **Report.** One of:
   - done: what was delivered and the evidence;
   - more to do: the next action, in one line;
   - blocked: the blocker and the quickest way to clear it.
