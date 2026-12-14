<!-- ARCHIVED: 2026-12-14 13:12 -->
<!-- Plan: aa-ma-sync - COMPLETE -->
<!-- Total Milestones: 3 (M1 safe-write, M2 sync command, M3 launcher/skill/rule/ADR) | Duration: 2026-12-13 to 2026-12-14 -->

# aa-ma-sync Context Log

## 2026-12-13 Initial context

**Feature request:** a single `aa-ma-sync <step>` command that writes the Result Log, provenance and context-log and makes the commit in one go, replacing the scratch `rl.py`. Evidence: xetabase-toolkit retro 2026-12-13, 73 of 255 commits were chore (29%), provenance.log changed 140 times against 47 source commits.

**Key decisions (Stephen):**
- 2026-12-13: fold the sync into the code commit.
- 2026-12-13: safe writes as a Python port plus parity test.
- 2026-12-13: nothing staged outside the task directory → refuse unless `--aa-ma-only`.
- 2026-12-13: scope = CLI + step-skill text + rule; `/execute-aa-ma-milestone` not edited.
- 2026-12-13: defaults 1-7 accepted; all six engineering themes; automated verification.
- 2026-12-14: dirty AA-MA files before a step are included; exact rollback; partially staged file refused.
- 2026-12-14: the tool runs the installed security hook itself before any write.

**My calls (for Stephen's veto at approval):** see plan.md "My calls".

**Verification:** Wave 1 (angles 1-4) and Wave 2 (angles 5-6) run; all CRITICALs fixed in plan revisions 2 and 3. Report: aa-ma-sync-verification.md.

**Remaining questions:** none open; plan awaits Stephen's approval before any code.

## 2026-12-14 Plan approved

- Stephen: "approved, /execute-aa-ma-milestone Milestone 1". Plan revision 3 and the "My calls" list accepted without veto.

## 2026-12-14 Fence 3: old-git test failure

- `tests/analysis/test_stamp.py::test_a_relative_path_worktree_is_accepted` failed before this plan began: container git 2.43 rejects `worktree add --relative-paths`.
- Stephen chose option A: skip that test only when git refuses the option as unknown; any other error still fails it. Kept in its own `test:` commit.
- Also this session: `git fetch --unshallow` cleared 6 history-lookup failures; local `gc.auto=0` makes codemem refuse the repo, so it was unset for the fence 4 run and restored.
- Ruff acceptance read as "no new findings, touched files clean": repo-wide ruff shows 132 pre-existing findings before and after.

## 2026-12-14 §6.8 review of Milestone 1

- 5 auditors: 1 CRITICAL (parity claimed every bats case; glob/newline case missing), 4 WARNING (count floor, umask read, cd physical fallback, unnamed timeout). Stephen accepted the CRITICAL and asked for all warnings fixed; done in a27fdab (RED) and d1d4b42 (GREEN). Report: aa-ma-sync-impl-review.md.
- Lessons for project lessons.md (Ste merges on BATS): (1) reference.md `Test-Command:` must be a bare line at column 0, or fence 3 silently runs `uv run pytest` over the whole tree; (2) a parity floor (`>= N`) cannot see a new case — map cases by title; (3) codemem resolves stdlib module names to same-named repo files (`secrets`).
- Backlog: bash `cd "${root}"` in aa-ma-log.sh is CDPATH-sensitive and treats `-`/`-P` as options (refuses either way).

## 2026-12-14 Milestone 1 COMPLETE

- Stephen approved (§7.3, "Approve"). Ruff criterion read as "no new findings, touched files clean": repo-wide 132 findings before and after.
- Acceptance: test_safe_write + parity 62 passed (31 parity cases covering all 14 bats append-target titles); test_leaf_contract 7 passed; lint-imports 10 kept 0 broken; Test-Command 2453 passed 0 failed (TESTS_VERIFIED); IMPACT_VERIFIED unexplained=0; §6.8 PASS WITH WARNINGS after fixes.
- Next: Milestone 2 (`aa-ma-sync` command), Dependencies: Milestone 1. Not started; awaiting Stephen.

## [2026-12-14] Milestone 2 §6.8 warnings: fix now
- §6.8 verdict PASS WITH WARNINGS (0 CRITICAL, 13 WARNING, 18 INFO), each checked against the code.
- Stephen chose "Fix now, then approve" (AskUserQuestion). Added remediation sub-step 2.5.
- Also fixing four cheap INFOs: hook subprocess env scrubbed like the commit's; Unicode format characters (Cf) refused in text; an unclosed fence before the step reports the gate's reason; `_PLACEHOLDER_RE` names its sources.
- Not changing: `enforce._INVISIBLE_RE` stays private (making it public edits enforce.py, a hook-modification Critical-Path file); `###` step-span boundary and repeated `locate_step` calls (INFO, fail safe).

## [2026-12-14] Milestone 2 COMPLETE
- Approved by Stephen (AskUserQuestion, §7.3). Gate: SOFT.
- Evidence: TESTS_VERIFIED passed=2562; IMPACT_VERIFIED unexplained=0; CRITICAL_PATH_REVIEW data-xform; §6.8 PASS WITH WARNINGS, all 13 warnings fixed in 2.5.
- Backlog: `-F -` (stdin) unsupported; only hooks/lib installed in this container (live runs used a temp CLAUDE_HOME symlinking the repo hook).
- Next: Milestone 3 (launcher, step skill, rule, ADR-0029; Gate HARD, Mode HITL, Critical-Path hook-modification), only when Stephen asks.

## [2026-12-14] Milestone 3: README check pins the CLI name, not module file names (§6.8 W3)
- Plan 3.1 asked tests/test_sync_docs.py to check that README names `sync.py` and `safe_write.py`. README describes `src/aa_ma/` by role ("the gate CLI (aa-ma-gate), plan parsers, …") and names no module file, so the test pins `aa-ma-sync` instead and README gained "the step-sync CLI (aa-ma-sync)".
- Decided by the lead at 3.1 (Result Log 81398d73); surfaced by the M3 code-reviewer; Stephen chose "fix now" for all M3 findings. plan.md stays as written (historical record).

## [2026-12-14] Step 3.4
Milestone 3 §6.8 findings fixed in 3.4 (Stephen: fix now). RED ac91e6ca; code in this step's commit.

## [2026-12-14] GATE APPROVAL: Milestone 3: Launcher, skill, rule and ADR
- Gate: HARD
- Approved by: Stephen Newhouse (AskUserQuestion, §7.3)
- Criteria verified: 4/4
- Decision: APPROVED
- Evidence: TESTS_VERIFIED passed=2579; IMPACT_VERIFIED changed=21 unexplained=0; CRITICAL_PATH_REVIEW hook-modification; §6.8 infra 1 CRITICAL + 5 WARNING fixed in 4226781c; bats same 9 environmental failures (deviation agreed at 3.2 HITL); rules 20051 bytes.
- Backlog: milestone/full skills still carry a mixed '# Status values' line (scope decision 4); `-F -` stdin; private `_parser` import in test_sync_docs; macOS readlink -f fallback shared by all launchers.

## [2026-12-14] Post-M3 scope change: milestone and full-run status values line (Stephen)
- Stephen: "fix it now, with the test pin". This widens decision 4 (`/execute-aa-ma-milestone` not edited) for one line only: the TASKS block comment in `execute-aa-ma-milestone/references/context-and-todos.md` and `execute-aa-ma-full/references/context-and-goal.md` listed `PENDING | ACTIVE | COMPLETE | BLOCKED`; it now lists the gate's step statuses, with a note that a milestone is ACTIVE while its steps run, as in the step skill.
- Milestone-level lines (`Status: PENDING` or `Status: ACTIVE` for milestones, HTP ACTIVE → in_progress) are correct and unchanged. Pinned by `test_status_values_line_is_the_gate_step_set` over all three execute skills. RED e535ed8c.

## [2026-12-14] Post-M3 fix: `-F -` reads stdin (Stephen)
- Stephen: "fix -F - now, with the test pin, park macOS". `aa-ma-sync -F -` read a file named `-` and refused; it now reads stdin as `git commit -F -` does, decoded as UTF-8 like a file. `-` always means stdin, even when a file of that name exists in the cwd. Empty stdin refuses (empty commit message); non-UTF-8 stdin refuses (cannot read -F -); nothing is written on either.
- Pinned by four tests in test_sync.py and test_msgfile_dash_is_documented_as_stdin (CLI help, step skill, launcher). RED f1754761.
- Parked: macOS < 12.3 `readlink -f` fallback shared by all launchers. They fail closed (BLOCKED, 127) there today; the fix touches every launcher on the hook-modification path and no current user needs it.
