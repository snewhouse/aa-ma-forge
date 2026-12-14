<!-- ARCHIVED: 2026-12-14 13:12 -->
<!-- Plan: aa-ma-sync - COMPLETE -->
<!-- Total Milestones: 3 (M1 safe-write, M2 sync command, M3 launcher/skill/rule/ADR) | Duration: 2026-12-13 to 2026-12-14 -->

# aa-ma-sync Tasks (HTP)

## Milestone 1: Python safe-write helper with bash parity
- Status: COMPLETE
- Dependencies: None
- Gate: SOFT
- Audit-Profile: full
- Mode: AFK
- Complexity: 55%
- Effort: 0.5 day
- Acceptance Criteria:
  - `tests/test_safe_write.py` and `tests/test_safe_write_parity.py` green, ≥ 14 parity cases
  - `tests/render/test_leaf_contract.py` green after the `.importlinter` edit
  - `uv run ruff check src tests && uv run ruff format --check src tests` rc 0; Test-Command rc 0

- Impact-Explained: tests/render/test_leaf_contract.py — new test pinning the safe-write-is-self-contained contract, the existing pattern for every .importlinter contract; plan 1.2 requires this file green
- Impact-Explained: docs/architecture/component.md — regen changed only its generated-at stamp (safe_write has no import edges yet), so the stamp diff was reverted; codemem draw --check OK
- Impact-Explained: tests/analysis/test_stamp.py — pre-existing failure on git without `worktree add --relative-paths` (container git 2.43); test now skips on that exact git refusal only (Stephen, 2026-12-14, option A)

### Sub-step 1.1: RED tests for safe_write, committed alone
- Status: COMPLETE
- Result Log: Mode: AFK — auto-dispatched; tests/test_safe_write.py (20 tests) and tests/test_safe_write_parity.py (22 bats-derived cases + count check) written; pytest rc 2 (2 collection errors, aa_ma.safe_write missing); ruff check and format clean. Baseline Test-Command: 7 failures were shallow-clone history lookups in test_split_preserves_content.py; after `git fetch --unshallow` that file is 20 passed.

### Sub-step 1.2: Implement safe_write, update .importlinter, regenerate architecture docs
- Status: COMPLETE
- Result Log: Mode: AFK — auto-dispatched; src/aa_ma/safe_write.py (target_ok, safe_append, safe_replace, UnsafeTarget; stdlib only); test_safe_write 20 + parity 26 cases green; 3 mutations of the checks each caught by parity (2 cases added to catch them: root-alias-outside, root-alias-slash); .importlinter: safe_write added to 6 lists + new contract safe-write-is-self-contained, lint-imports 10 kept 0 broken, test_leaf_contract 7 passed (new test added RED first); regen: io.md gains safe_write node, stamp-only diffs in README/component/plugin-surface reverted, codemem draw --check OK; ruff on touched files clean, repo-wide ruff 132 findings before and after (none new), ruff -S clean; Test-Command 2444 passed, 1 failed = tests/analysis/test_stamp.py::test_a_relative_path_worktree_is_accepted, pre-existing: container git 2.43 has no `worktree add --relative-paths` (verified in a scratch repo).

## Milestone 2: `aa-ma-sync` command
- Status: COMPLETE
- Dependencies: Milestone 1
- Gate: SOFT
- Audit-Profile: full
- Critical-Path: data-xform
- Mode: AFK
- Complexity: 72%
- Effort: 1.25 days
- Acceptance Criteria:
  - `tests/test_sync.py` green, every case listed in plan 2.1
  - `uv run aa-ma-sync --help` rc 0, output starts `usage: aa-ma-sync`
  - 2.3 live run pass conditions met; ruff rc 0; Test-Command rc 0
  - CRITICAL_PATH_REVIEW line for this milestone in provenance.log
- Impact-Explained: src/aa_ma/safe_write.py — landed in Milestone 1 on this branch; the merge-base window spans both milestones, and Milestone 1's fence 4 passed with it (unexplained=0)
- Impact-Explained: tests/test_safe_write.py — landed in Milestone 1 on this branch; the merge-base window spans both milestones, and Milestone 1's fence 4 passed with it (unexplained=0)
- Impact-Explained: tests/test_safe_write_parity.py — landed in Milestone 1 on this branch; the merge-base window spans both milestones, and Milestone 1's fence 4 passed with it (unexplained=0)
- Impact-Explained: tests/analysis/test_stamp.py — landed in Milestone 1 on this branch; the merge-base window spans both milestones, and Milestone 1's fence 4 passed with it (unexplained=0)
- Impact-Explained: tests/render/test_leaf_contract.py — landed in Milestone 1 on this branch; the merge-base window spans both milestones, and Milestone 1's fence 4 passed with it (unexplained=0)

### Sub-step 2.1: RED tests for sync, committed alone
- Status: COMPLETE
- Result Log: Mode: AFK — auto-dispatched; tests/test_sync.py, 42 test functions covering every plan 2.1 case and Review focus 1-5; RED: collection fails with ImportError (cannot import name 'sync' from 'aa_ma'), ruff check and format clean; fixture tasks.md verified readable by gate.answer (M1 pending 2, M2 pending 1). Deviation: the unreadable-tasks case puts the unclosed fence after step 1.1, not before it — before the heading, locate_step (spec order g) masks the step and refuses `unknown step` first, so the `gate:` refusal is only reachable with the fence after the step.

### Sub-step 2.2: Implement sync.py, script entry, .importlinter, regen
- Status: COMPLETE
- Result Log: Mode: AFK — auto-dispatched; src/aa_ma/sync.py; tests/test_sync.py 69 passed (Python 3.13 venv; also 92 passed with test_safe_write under an isolated uv Python 3.11 env); mutation check, each run alone: dropping the unstage in rollback, the `:` in the step regex, the gate re-check, the HEAD-moved check and the placeholder rule each fail their targeted test (1, 1, 1, 1, 10 failures); `uv run aa-ma-sync --help` rc 0, starts `usage: aa-ma-sync`, names --result and --aa-ma-only; ruff check and format clean on touched files, repo-wide ruff 132 (unchanged), ruff --isolated S clean; lint-imports 10 kept 0 broken; tests/render/test_leaf_contract.py 7 passed (aa_ma.sync added to all 7 hand-written lists); regen: component.md and io.md regenerated (sync edges resolve to __init__, enforce, gate, gitutil, grammar, safe_write only), README.md and plugin-surface.md were stamp-only and reverted, codemem draw --check OK; Test-Command 2522 passed, 8 skipped, 0 failed (baseline 2453 + 69). Calls beyond the spec: git commit's stdout goes to fd 2 so stdout stays the one result line (stderr still passed through); HOOK_TIMEOUT_S = 120 for the security hook, a timeout refuses; a git error before any write is a refusal (exit 1); rollback catches any Exception after the first write (BLE001, reason printed).

### Sub-step 2.3: Live run in a scratch clone (success and hook rejection)
- Status: COMPLETE
- Result Log: Mode: AFK — auto-dispatched; scratch clone of d5ad2c35 at $SP/sync-live, task `live` built from tests/test_sync.py TASKS_MD, CLAUDE_HOME = temp dir symlinking the repo security-static-check.sh and hooks/lib (only hooks/lib is installed in this container). Run 1: `aa-ma-sync live 1.1 --result "live run one" --context "live context" -m "feat: live run one"` rc 0, stdout "aa-ma-sync: committed accd079d — step 1.1", git show --name-only HEAD = live-code.txt, live_mod.py, live-context-log.md, live-provenance.log, live-tasks.md; porcelain empty after. Extra: a staged bad_mod.py with subprocess shell=True, sync of 1.2 rc 1, real hook printed S602 then "aa-ma-sync: refused: security check blocked the commit"; porcelain, HEAD and task-file sha1s unchanged. Run 2: .git/hooks/pre-commit exits 1, sync of 1.2 rc 3, stderr "live pre-commit: rejected" then "aa-ma-sync: failed: git commit exited 1; .claude/dev/active/live sync files restored"; git status --porcelain, HEAD and task-file sha1s identical before and after. This sub-step is the first synced by aa-ma-sync itself; `-F -` (stdin) is refused as a missing file, noted for the backlog.

### Sub-step 2.4: CRITICAL_PATH_REVIEW for data-xform
- Status: COMPLETE
- Result Log: Mode: AFK — auto-dispatched; review line appended to provenance by aa_ma_safe_append (milestone-scoped, names src/aa_ma/sync.py); evidence: tests/test_sync.py 69 passed, corpus run 478 of 478 steps edited with 0 problems (424 gate-readable all consistent), 2.3 live runs as specified, five guard mutations each caught. The appended line rides in this commit (decision 5).

### Sub-step 2.5: Fix the §6.8 review warnings (remediation)
- Status: COMPLETE
- Result Log: Mode: AFK — auto-dispatched; RED 5140f384 (12 failing for the intended reasons, plus drift pins for live_lines vs grammar.sanitize over 26 corpus files, gate evidence tokens and footer parity); fixed all 13 lead-verified warnings and four INFOs in this commit; tests/test_sync.py 109 passed (also on isolated Python 3.11); Test-Command 2562 passed, 0 failed; ruff repo-wide 132 unchanged, S clean; lint-imports 10 kept; regen stamp-only (reverted), codemem draw --check OK
- Acceptance Criteria: the 13 lead-verified warnings in aa-ma-sync-impl-review.md (Milestone 2) fixed test-first; RED tests committed alone; tests/test_sync.py green; Test-Command rc 0; fences 3 and 4 re-run PASS

## Milestone 3: Launcher, skill, rule and ADR
- Status: COMPLETE
- Dependencies: Milestone 2
- Gate: HARD
- Audit-Profile: infra
- Critical-Path: hook-modification
- Mode: HITL
- Complexity: 45%
- Effort: 0.5 day
- Impact-Explained: .importlinter — earlier milestone in this branch window, not M3: Milestone 2 (d5ad2c35, 8fd7cf65 in M1): aa_ma.sync and aa_ma.safe_write added to the contracts; reviewed and approved at the M1/M2 gates
- Impact-Explained: pyproject.toml — earlier milestone in this branch window, not M3: Milestone 2 (d5ad2c35): the aa-ma-sync console script the M3 launcher runs; approved at the M2 gate
- Impact-Explained: src/aa_ma/safe_write.py — earlier milestone in this branch window, not M3: Milestone 1 (d1d4b42b, 8fd7cf65); approved at the M1 gate
- Impact-Explained: src/aa_ma/sync.py — earlier milestone in this branch window, not M3: Milestone 2 (d5ad2c35, 7fad235e); approved at the M2 gate
- Impact-Explained: tests/analysis/test_stamp.py — earlier milestone in this branch window, not M3: Milestone 1 (a8bded64): skip on git without worktree --relative-paths (Stephen, option A); approved at the M1 gate
- Impact-Explained: tests/render/test_leaf_contract.py — earlier milestone in this branch window, not M3: Milestone 1 (8fd7cf65); approved at the M1 gate
- Impact-Explained: tests/test_safe_write.py — earlier milestone in this branch window, not M3: Milestone 1 (1d06ccde, a27fdabc); approved at the M1 gate
- Impact-Explained: tests/test_safe_write_parity.py — earlier milestone in this branch window, not M3: Milestone 1 (1d06ccde, a27fdabc, 8fd7cf65); approved at the M1 gate
- Impact-Explained: tests/test_sync.py — earlier milestone in this branch window, not M3: Milestone 2 (4b13176f, 5140f384); approved at the M2 gate
- Impact-Explained: tests/hooks/test_lib_resolution.bats — M3 sub-step 3.4 (ac91e6ca): hostile-repo case for the new aa_ma_sync launcher, asked for by the §6.8 security review; test-only
- Acceptance Criteria:
  - new bats cases and `tests/test_sync_docs.py` green
  - `tests/test_autoload_budget.py`, `tests/test_lib_resolution.py`, `tests/test_rule_references.py` green; `bats --recursive tests/hooks/` rc 0
  - `bash scripts/install.sh --dry-run` rc 0; Test-Command rc 0
  - CRITICAL_PATH_REVIEW line for this milestone; GATE APPROVAL in context-log

### Sub-step 3.1: RED bats and docs tests, committed alone
- Status: COMPLETE
- Result Log: Mode: HITL — Proceed. RED: 2 bats cases in tests/hooks/aa-ma-parse.bats (uv missing → 127 + BLOCKED on stderr; --help → 0) fail as intended (aa_ma_sync: command not found); tests/test_sync_docs.py 10 tests fail as intended (launcher not named, ACTIVE step status, git add ., template comment, README, ADR-0029). Deviation: README check pins the CLI name aa-ma-sync, not the file names, since README lists src/aa_ma by role. Status lists are pinned to enforce.STEP_STATUSES. ruff clean. Committed alone: this commit.

### Sub-step 3.2: Launcher, skill, rule, template, docs, ADR-0029
- Status: COMPLETE
- Result Log: Mode: HITL — Proceed. GREEN: aa_ma_sync launcher plus Exports line in aa-ma-parse.sh (shellcheck clean; run from another repo it resolved that repo's task path); step skill uses IN_PROGRESS and aa_ma_sync, no git add; rule item 1 names aa_ma_sync, rules bytes 20055 before, 20051 after (RATCHET 20072); template, team guide, foundations spec, README, CHANGELOG Unreleased; ADR-0029 and INDEX row. tests/test_sync_docs.py 10 passed; budget, lib-resolution, rule-references 17 passed; install.sh --dry-run rc 0; Test-Command 2572 passed, 8 skipped, 0 failed; bats 729: 720 ok, 9 not ok, the same 9 environmental failures as the baseline by name, none new (plan said rc 0: deviation agreed at the HITL gate). Code: this commit.

### Sub-step 3.3: CRITICAL_PATH_REVIEW for hook-modification
- Status: COMPLETE
- Result Log: Mode: HITL — Proceed. Critical-path review line appended to provenance.log with aa_ma_safe_append, naming the milestone heading, hook-modification, aa-ma-parse.sh and the step skill, with the 3.2 evidence (bats, shellcheck, suites). AA-MA files only: this commit.

### Sub-step 3.4: Fix the §6.8 review findings (remediation)
- Status: COMPLETE
- Result Log: Mode: HITL — Stephen chose fix now. RED ac91e6ca (5 failing as intended: rollback wording x3, helper count, launcher rc; plus 4 drift pins). Fixed: C1 foundations names all 4 hooks/lib helpers; W1 HEAD-moved exception in step skill, ADR-0029, CHANGELOG; W2 launcher --help probe maps a launch failure to 127 (refusal still 1, usage 2, checked live); W3 recorded in context-log; W4 and W5 pinned by tests; INFO: no secrets in --result, ADR re-check and ratio wording, hostile-repo bats case. test_sync_docs plus budget/lib/rule tests 34 passed; shellcheck clean; Test-Command 2579 passed, 0 failed; bats 731: 722 ok, the same 9 environmental failures by name. Code: this commit.
- Acceptance Criteria: C1 and W1-W5 in aa-ma-sync-impl-review.md (Milestone 3) fixed test-first, plus the cheap INFOs (no secrets in evidence, hostile-repo case for aa_ma_sync, ADR wording); RED tests committed alone; W3 recorded in context-log; Test-Command rc 0; bats same 9 environmental failures, none new; fences 3 and 4 re-run

