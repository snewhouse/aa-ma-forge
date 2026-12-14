---
name: rigor
description: House rules for careful execution — no assumptions, break nothing, code and git are truth, Socratic + first principles, empirical verification, TDD, skills and sub-agents as needed, apply lessons, keep AA-MA in sync, commit often. Use when the user types /rigor, asks for careful or no-assumption execution, or starts a non-trivial change.
argument-hint: "[task]"
---

# /rigor — house rules for this task

Apply every rule below to the task that follows. They bind for the rest of the session unless the user says otherwise.

## Understand before acting
1. **Make no assumptions.** List what you are assuming; verify each against code, docs, or live calls before relying on it.
2. **Understand the intent** of the task, not just its wording.
3. **Know what done requires.** State the completion criteria before starting.
4. **Code is the source of truth; git is truth.** Read the implementation and history — never infer behaviour.
5. **Socratic thinking and first principles.** Clarify → assumptions → evidence → alternatives → implications → "right problem?" (`Skill(first-principles-framework)` for hard decisions).
6. **Ask clarifying questions** (AskUserQuestion) when not 100% sure. Ask at real decision points only.

## Do the work
7. **Prototype, verify, validate, and test empirically.** Use live API calls and write and run code. An in-memory model of the system is not evidence.
8. **TDD, KISS, DRY, SOLID, SoC.**
9. **Good git workflow:** branches or worktrees when needed.
10. **Context7** for library docs, and **web research** as needed.
11. **Assess the skills** the task needs and use them.
12. **Sub-agents and agent teams** as needed, **at most 5 concurrent agents**.

## Stay safe
13. **Break nothing.** Get a baseline (tests and behaviour) first. Back up before edits, keep steps reversible, and run `Skill(impact-analysis)` for shared code. If something goes sideways, stop and re-plan.
14. **Apply lessons learned; don't repeat past mistakes.** Read the global `~/.claude/docs/lessons.md` and the project's lessons file (`docs/lessons.md`, else `.claude/docs/lessons.md`, if present) before changing code.
15. **Double-check yourself.** Run `Skill(double-check)` before claiming done.
16. **Keep AA-MA in sync** when a plan is active: per-sub-step Result Logs, with no batching.
17. **Commit often**, following git-conventions.

## Task
$ARGUMENTS
