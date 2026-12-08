<!-- ARCHIVED: 2026-12-08 11:14 -->
<!-- Plan: p1-untrusted-repo-hardening - COMPLETE -->
<!-- Total Milestones: 4 | Duration: 2026-12-07 to 2026-12-08 -->

# p1-untrusted-repo-hardening Tasks (HTP)

_Hierarchical Task Planning roadmap with dependencies and state tracking._

## Milestone 1: Installed-lib trust
- Status: COMPLETE
- Dependencies: None
- Complexity: 35%
- Gate: HARD
- Audit-Profile: full
- Critical-Path: hook-modification
- Acceptance Criteria:
  - AC 1.1: `tests/test_lib_resolution.py::test_no_repo_tree_candidate` finds 0 matches for `show-toplevel[^)]*\)/claude-code/|\$\{_top\}/claude-code/` over `claude-code/**/*.{md,sh}` (14 today); `::test_python_m_is_isolated` finds 0 non-comment `python -m` lines without `-I` (2 today, `aa-ma-parse.sh:405,407`); each test reports a fixture line (negative self-test).
  - AC 1.1: `tests/hooks/test_lib_resolution.bats` — all 6 hostile-file markers stay absent when `fence_init`, `sdm_footer`, the `execute-aa-ma-milestone/SKILL.md:361` loop, the `aa-ma-chart/SKILL.md:50` loop and `aa_ma_deps check` run inside the hostile repo.
  - AC 1.2: `fence_init` and `sdm_footer` resolve from their own `readlink -f` forge; `sdm_footer` order is `AA_MA_FOOTER_HELPER`, own forge, `[ad-hoc]`; `aa_ma_deps` runs `python -I -m aa_ma.deps` with unchanged output for a benign repo.
  - AC 1.3: each of the 12 snippet loops keeps only its `${CLAUDE_HOME:-${HOME}/.claude}/…` candidate, resets its variable to `""` first, and keeps its hard-fail or advisory behaviour.
  - Milestone goal (plan §3): 0 shipped paths source or run AA-MA code from the working repo; 0 un-isolated `python -m`. `CRITICAL_PATH_REVIEW` in provenance before COMPLETE.
- Close-out: PR squash-merge, main CI green, then `scripts/install.sh`.
- Impact-Explained: claude-code/skills/execute-aa-ma-milestone/references/gate-fences.md — doc drift: its `:22` said "the lib resolves repo-local first, so a clone that has not run install.sh works", false after AC 1.3; rewritten to the CLAUDE_HOME-only rule
- Impact-Explained: tests/hooks/aa-ma-gate-python.bats — its snippet-parity test extracted the old `for _cand … done` shape (0 sites after AC 1.3); extractor moved to the new 3-line shape (7 identical sites, mutation-checked); setup comment updated
- Impact-Explained: tests/hooks/test_diagram_verified.bats — setup comment only: said the fence resolves the lib "from the git toplevel", false after AC 1.3
- Impact-Explained: claude-code/rules/aa-ma.md — §6.8 r1 CRITICAL 1 (accepted by Ste, Sub-step 1.4): `:39` ran `uv run aa-ma-gate` without `--project`; now asks the installed lib's `aa_ma_gate`
- Impact-Explained: claude-code/skills/understand-codebase/SKILL.md — §6.8 r1 CRITICAL 2 (accepted, 1.4): `living_doc` ran `python -c` in the target repo; now `python -I -c`
- Impact-Explained: claude-code/skills/assess-codebase/SKILL.md — §6.8 r1 CRITICAL 3 (accepted, 1.4): the claude-security probe ran `python3 -` in the assessed repo; now `python3 -I -`
- Impact-Explained: claude-code/agents/codebase-onboarding-health.md — §6.8 r2 CRITICAL (accepted by Ste, Sub-step 1.5): `:47` pasted repo filenames into `sh -c`; now `git ls-files -z | xargs -0 wc -l --`
- Impact-Explained: claude-code/skills/understand-codebase/references/DIMENSIONS.md — §6.8 r2 CRITICAL (accepted, 1.5): `:257`, same xargs-into-sh line; same fix
- Impact-Explained: claude-code/skills/execute-aa-ma-milestone/scripts/impact-verified.sh — co-changes with fence-common.sh, but it only calls `fence_init "$1" "its impact"`, whose signature and exports are unchanged; lib resolution moved inside fence_init (driven end-to-end by test_lib_resolution.bats fence 4 and test_impact_verified.bats)

### Sub-step 1.1: RED tests — lib-resolution scanner and hostile-files bats
- Status: COMPLETE
- Mode: AFK
- Dependencies: None
- Acceptance Criteria: AC 1.1 — `tests/test_lib_resolution.py` fails RED with 14 repo-tree matches and 2 un-isolated `python -m` code lines (comments `:19,:391` excluded), each test with a negative self-test; `tests/hooks/test_lib_resolution.bats` plants hostile `aa-ma-parse.sh`, `aa-ma-chart-guard.sh`, `aa-ma-footer.sh`, `tests-verified.sh`, `impact-verified.sh` and repo-root `aa_ma/__init__.py` and drives the 5 entry points (harnesses: `_run_fence` in `test_tests_verified.bats`; `tests/hooks/aa-ma-footer.bats:171,179`).
- Result Log: Mode: AFK — auto-dispatched. RED proven. `uv run pytest tests/test_lib_resolution.py`: 2 failed, 2 passed. `test_no_repo_tree_candidate` lists exactly the 14 reference.md sites; `test_python_m_is_isolated` lists `aa-ma-parse.sh:405,407` (comments excluded); both fixture self-tests pass. Deviation (L-079): the `python -m` regex is wider than the plan's, so `-X utf8`, `-W ignore`, `python3.13` and combined `-sIB` cannot hide a run; 10-line fixture. `bats tests/hooks/test_lib_resolution.bats`: 2 self-tests ok, 6 entry points not ok, each leaving its own marker (fence_init→parse, sdm_footer→footer, fence 3→tv, fence 4→iv, chart guard→guard, aa_ma_deps check→py). Addition: fence 4 (`SKILL.md:377`) is driven too, so the impact-verified marker is exercised (6 entry points, not 5).

### Sub-step 1.2: Scripts resolve from their own real path; `aa_ma_deps` isolated
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.1
- Acceptance Criteria: AC 1.2 — `fence-common.sh` (`fence_init`) and `sdm.sh` (`sdm_footer`) use `FORGE` from `readlink -f "${BASH_SOURCE[0]}"`; `fence_init` keeps `blocked "aa-ma-parse.sh not found at …"` exit 1; `sdm_footer` drops repo-tree and `CLAUDE_HOME` candidates; `sole-dev-merge/SKILL.md:143-144` rewritten; `tests/hooks/aa-ma-footer.bats:165,176` and `tests/commands/sdm/check.bats:674` flipped to "own-forge helper used" / "hostile repo copy never sourced"; `aa-ma-parse.sh:405,407` use `python -I -m`; `tests/hooks/aa-ma-parse.bats` passes.
- Result Log: Mode: AFK — auto-dispatched. `fence_init`: lib = `<own forge>/claude-code/hooks/lib/aa-ma-parse.sh` (readlink -f of BASH_SOURCE[0], `../../../..`), `blocked "aa-ma-parse.sh not found at <path> — run scripts/install.sh."`. `sdm_footer`: `AA_MA_FOOTER_HELPER`, own forge, `[ad-hoc]`. `sole-dev-merge/SKILL.md:143-144` rewritten. `aa_ma_deps`: `python -I -m` (also the header `:19` and the function comment); output identical before/after for graph/check/advisory on this plan's tasks.md. Hostile bats: fence_init, sdm_footer and aa_ma_deps GREEN, each with a positive assertion (gate heading read; plan footer emitted; status 0), so none passes by doing nothing. Flips: aa-ma-footer.bats `:165` (CLAUDE_HOME decoy ignored), `:176` (hostile repo copy never sourced) plus a new case (a forge copy without the helper gives `[ad-hoc]` + notice, so the fallback stays covered); check.bats `:674` (hostile committed copy never sourced, no "not found"). Mutation check: with the old sdm.sh stashed, all 4 flipped cases fail; restored. `bats aa-ma-parse aa-ma-footer aa-ma-deps test_tests_verified test_impact_verified tests/commands/sdm/`: 285/285 ok. shellcheck rc 0 on the 3 shell files.

### Sub-step 1.3: 12 markdown snippet loops load from `CLAUDE_HOME` only
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.1
- Acceptance Criteria: AC 1.3 — the 10 lib loops (`execute-aa-ma-milestone/SKILL.md:60,92,200,297,414`, `verify-impl/SKILL.md:67`, `plan-verification/SKILL.md:181`, `aa-ma-plan/SKILL.md:350`, `aa-ma-chart/SKILL.md:50`, `aa-ma-plan/references/phase-1-context.md:20`) and 2 script-run loops (`execute-aa-ma-milestone/SKILL.md:361,377`) reset `AA_MA_LIB`/`GUARD`/`TV`/`IV` to `""` and keep only the `CLAUDE_HOME` candidate; hard-fail snippets keep `not found — run scripts/install.sh`; advisory snippets keep their fallback; `test_lib_resolution.py` GREEN.
- Result Log: Mode: AFK — auto-dispatched. ❓ checkpoint: `execute-aa-ma-milestone/SKILL.md:60` is advisory (sources if found, else "(dependency advisory unavailable — continuing)"; kept); the other 11 are hard-fail (`:?` or the BLOCKED block; kept). All 12 rewritten to the same 3-line shape: `VAR=""` reset, `_cand=`/`_tv=`/`_iv=` set to the `${CLAUDE_HOME:-${HOME}/.claude}` path, `if [ -f ]; then VAR=…; fi`. `test_lib_resolution.py`: 4 passed (0 repo-tree, 0 un-isolated). Hostile bats 8/8 ok; fence 3, fence 4 and chart now also assert the installed copy ran ("Running Test-Command", "aa-ma-impact", guard usage line). Stale prose fixed: SKILL.md `:194` ("installed lib only"), `references/gate-fences.md:22` (clone without install.sh is BLOCKED), `aa-ma-chart/SKILL.md:59`, `phase-1-context.md:16`, comments in `aa-ma-gate-python.bats:26` and `test_diagram_verified.bats:26`. The `aa-ma-gate-python.bats` parity test ("every lib-resolution snippet is byte-identical") extracted the old `for _cand` shape and failed; its extractor now reads the new shape: 7 sites, identical. Mutation check: one perturbed copy makes it fail; restored. Full suite: pytest 3533 passed/2 skipped rc 0; bats 939/940 before the parity fix (only that case failed), then `aa-ma-gate-python.bats` + `test_lib_resolution.bats` 40/40. gate-fences.md and the two bats comment edits are outside the M1 Contract (doc-drift and parity follow-ons; to explain at fence 4).

### Sub-step 1.4: [§6.8 remediation] cwd-resolved python/uv runs and scanner blind spots
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.3
- Source: p1-untrusted-repo-hardening-impl-review.md v1, User Override Decisions rows 1-3 (all accept, Ste 2026-12-07)
- Acceptance Criteria: RED first — `tests/test_lib_resolution.py` widened so that (a) any non-comment `python[0-9.]*` run in `-m`, `-c`, `-` or bare-heredoc stdin mode without `-I` is reported, (b) `uv run` of an AA-MA/codemem CLI (`aa-ma-*`, `codemem`) without `--project` is reported, (c) a `${VAR}/claude-code/(hooks|skills)/` path whose variable is not an own-forge root (`FORGE`, `FORGE_ROOT`, `_forge`, `REPO_ROOT`) is reported, each with fixture self-tests; it fails on `rules/aa-ma.md:39`, `understand-codebase/SKILL.md:316`, `assess-codebase/SKILL.md:119`. GREEN — `rules/aa-ma.md:39` uses the installed lib launcher (`aa_ma_gate … | aa_ma_gate_field pending_steps`); `understand-codebase` uses `python -I -c`; `assess-codebase` uses `python3 -I -`; both behave as before on a benign repo. Also: `fence-common.sh`/`sdm.sh` use `cd -P` with an accurate why (code-reviewer WARNINGs); scanner docstring says it is a deny-list backed by the bats; `aa-ma-gate-python.bats` comment drops the "3 lines" count; reference.md Trust Boundary notes that fence 3's default `uv run pytest` runs repo code by design. Full pytest + bats green; §6.8 re-run clean.
- Result Log: Mode: AFK — auto-dispatched.
  - RED (17ca8d5f): the scanner covers python `-m`/`-c`/`-`/heredoc/pipe stdin without `-I`, `uv run` of `aa-ma-*`/`codemem`/`python` without `--project`, and non-own-forge `${VAR}/claude-code/(hooks|skills)/`, `$(pwd)/` and cwd-relative sources. 4 fixture self-tests green (18-line python fixture, 7-line uv fixture, 13-line tree fixture). Shipped scans failed on exactly the 3 accepted sites. The generalised tree scan has 0 shipped hits. A first cut flagged ```` ```python ```` fences and `python <path>` prose; tightened to `<<`, `< ` or `| python` at end of line. New bats case: a hostile `json.py` beside the assess-codebase probe left its marker (RED).
  - GREEN (12a50424):
    - `rules/aa-ma.md:39` asks `aa_ma_gate … | aa_ma_gate_field pending_steps` through the installed lib.
    - `understand-codebase/SKILL.md` uses `python -I -c`; `assess-codebase/SKILL.md` uses `python3 -I -`.
    - `fence-common.sh` and `sdm.sh` use `cd -P` with a corrected why.
    - The parity comment drops "3 lines"; reference.md Trust Boundary notes fence 3 runs repo code by design.
  - Benign-repo equivalence: the rule's answer matches old `uv run aa-ma-gate` (pending_steps=1); understand-codebase output is identical with and without `-I`; the assess probe answer is identical. With a failing `readlink` stub, `sdm_footer` through a symlinked skill dir now emits the plan footer; it would have been `[ad-hoc]` before.
  - Full suite at 12a50424: bats 942/942, pytest 2 failed:
    - `test_autoload_budget`: the rules were 20205 bytes > the 20072 ratchet; the rule line was trimmed.
    - `test_plugin_surface` golden: regen added the edge `rule:aa-ma → hook:aa-ma-parse.sh` (ON_DISK, correct); 4 other docs changed only their stamp.
  - Fix in beb42aae. After it: pytest 3535 passed/2 skipped (full), `aa-ma-parse.bats` 47/47 (the only bats suite that reads the rule; comment reference).
  - Follow-up, not in M1 Contract: the same inaccurate why and logical `cd` remain in `code-intel-refresh.sh:42-43` (M2 Contract), `predicted-vs-actual.sh:51-52` and codemem `post-commit.sh:43-44`. Apply the `cd -P` sweep in M2.3 (code-intel-refresh is already in scope there).

### Sub-step 1.5: [§6.8 r2 remediation] filename injection, REPO_ROOT allowlist, rule path, launcher roots
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.4
- Source: p1-untrusted-repo-hardening-impl-review.md v2 (CRITICAL accepted by Ste 2026-12-07; 3 WARNINGs)
- Acceptance Criteria: RED first — `tests/test_lib_resolution.py` reports `xargs … sh -c` with `{}` inside the script (fixture + the 2 shipped sites), drops `REPO_ROOT` from `OWN_FORGE_VARS` (fixture `${REPO_ROOT}/claude-code/hooks/lib/x.sh` becomes a hit); a bats case runs `aa_ma_gate` with a failing `readlink` from a cwd 3 levels inside a hostile project and asserts its script never runs. GREEN — `codebase-onboarding-health.md:47` and `DIMENSIONS.md:257` use `git ls-files -z | xargs -0 wc -l --`; `rules/aa-ma.md:39` names `~/.claude/hooks/lib/aa-ma-parse.sh` (within the autoload ratchet); `aa-ma-parse.sh` `:322,:399,:422` derive root from `_aa_ma_parse_real` with `cd -P`. Full pytest + bats green; §6.8 re-run clean.
- Result Log: Mode: AFK — auto-dispatched.
  - RED (89e54645): `test_no_filename_pasted_into_a_shell` failed on exactly `codebase-onboarding-health.md:47` and `DIMENSIONS.md:257`. The xargs fixture flags lines 1 and 3; the tree fixture now counts `${REPO_ROOT}/claude-code/…` as a hit. The new bats case ran `aa_ma_gate` with a failing `readlink` stub from `$H/a/b/c`; the stub `uv` saw `--project <hostile>`.
  - GREEN (a6813e4d):
    - Both docs use `git ls-files -z | xargs -0 wc -l --`. Lead repro: a committed `a$(touch PWNED_ME)` runs under the old form and not under the new one.
    - The three launcher roots use `cd -P "$(dirname "${_aa_ma_parse_real}")/../../.."`.
    - `rules/aa-ma.md:39` names `~/.claude/hooks/lib/aa-ma-parse.sh`; rules stay within the 20072-byte ratchet (`test_autoload_budget` green).
  - Targeted: pytest 12/12; bats 96/96 across test_lib_resolution, aa-ma-parse, aa-ma-deps and aa-ma-gate-python, including "resolves the forge checkout through the install.sh symlink, from another directory". shellcheck rc 0.
  - Full suite at a6813e4d: pytest 3537 passed/2 skipped rc 0; bats 943/943 rc 0.

### Sub-step 1.6: [§6.8 r3 remediation] quote-breaking repo paths, double-quoted repo command, launcher-root helper
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.5
- Source: p1-untrusted-repo-hardening-impl-review.md v3 (CRITICAL accepted by Ste 2026-12-07; 4 WARNINGs)
- Acceptance Criteria:
  - RED first: `tests/test_lib_resolution.py` reports any "single-quote each … path" instruction that does not name the `'` exclusion, and any `--cmd "` (repo command in double quotes), with fixtures. It fails on `codebase-onboarding-health.md:41`, `DIMENSIONS.md:95,246` and `assess-codebase/SKILL.md:152`.
  - GREEN: those lines follow `understand-codebase/SKILL.md:133` (single quotes; a path or command holding `'`, `$` or a backtick is not passed / `not_run`).
  - `aa-ma-parse.sh`: one `_aa_ma_forge_root` helper replaces the three root expressions. Its comment states that without `readlink -f` the root is CLAUDE_HOME's parent and the launcher fails closed, never the cwd.
  - The readlink-shim bats case pins the exact fallback root.
  - Full pytest + bats green; §6.8 round 4 (M1 delta only) clean.
- Result Log: Mode: AFK — auto-dispatched.
  - RED (8c7e2622): `test_repo_data_quoting_names_the_quote_exclusion` failed on exactly `codebase-onboarding-health.md:41`, `DIMENSIONS.md:95,246` and `assess-codebase/SKILL.md:152`. Fixture self-test green (5 lines). The bats readlink-shim case now pins root == CLAUDE_HOME's parent; it passed before the refactor (contract pin, not new behaviour).
  - GREEN (2c5ad693):
    - The three instructions skip a path holding `'`, `$` or a backtick ("not queried").
    - assess-codebase passes `--cmd '<command>'` with the `not_run` rule.
    - `aa-ma-parse.sh` has one lazy `_aa_ma_forge_root` helper (no source-time fork) with the honest fallback comment; the 3 launchers call it.
  - Targeted: scanner 10/10; bats 117/117 (test_lib_resolution, aa-ma-parse, aa-ma-deps, aa-ma-gate-python, test_diagram_verified). shellcheck rc 0.
  - Full suite at 2c5ad693: pytest 3539 passed/2 skipped rc 0; bats 943/943 rc 0.

---

## Milestone 2: Safe appends
- Status: COMPLETE
- Dependencies: Milestone 1
- Complexity: 45%
- Gate: HARD
- Audit-Profile: full
- Critical-Path: hook-modification
- Acceptance Criteria:
  - AC 2.1: `aa_ma_append_target_ok ROOT FILE` / `aa_ma_safe_append ROOT FILE TEXT` in `aa-ma-log.sh` refuse `..`, any symlink component strictly below ROOT, a non-regular FILE, an empty ROOT and a FILE outside ROOT (boundary-aware: `/x/repo-evil/f` not under `/x/repo`); accept a symlinked ROOT alias and a repo under a symlinked parent; one stderr reason line, empty stdout, return 1 on refusal; header contract updated.
  - AC 2.2: pre-compact, plan-marker and aa-ma-log warn and skip (exit 0, stdout JSON untouched; pre-compact systemMessage names `symlink refused at <path>`); a user-global task still gets its checkpoint; `tests/integration/test_marker_lifecycle.bats` passes.
  - AC 2.3: `aa_ma_trusted_toplevel` in `aa-ma-parse.sh` refuses a steered `core.worktree` / foreign git dir and accepts normal repos and linked worktrees; chart-guard checks `$3` and `$dest` before `:214` and `mkdir`/`mv` (refusal leaves the map unmoved and unstaged); fence scripts and `code-intel-refresh.sh` refuse with `blocked` exit 1.
  - AC 2.4: all 15 snippet appends gain an M1-style lib load and call `aa_ma_safe_append … || { echo "BLOCKED: …"; exit 1; }`; `tests/hooks/test_snippet_appends.bats` asserts status 1 and `BLOCKED:` against a symlinked prov.
  - AC 2.5: `tests/test_append_sites.py` finds 0 raw AA-MA-log `>>` appends outside the `# append-sites: helper` line, with a reporting fixture.
  - Milestone goal (plan §3): 0 of 23 append sites write through a symlink (target sha256 unchanged per site). `CRITICAL_PATH_REVIEW` in provenance before COMPLETE.
- Close-out: PR squash-merge, main CI green, then `scripts/install.sh`.
- Impact-Explained: claude-code/codemem/hooks/post-commit.sh — a 24th append site the plan's 23 missed, found by AC 2.5's scanner: `log_line`'s refresh.log append now goes through `aa_ma_safe_append` (index dir keeps its own `-L` check); plus the recorded `cd -P` follow-up for `FORGE_ROOT` (reference.md M1 Outcomes)
- Impact-Explained: tests/hooks/aa-ma-parse.bats — AC 2.3's `aa_ma_trusted_toplevel` bats (7 cases) live beside the lib's other tests
- Impact-Explained: tests/hooks/code-intel-refresh.bats — AC 2.3 regression: a task dir swapped for a symlink during the refresh is not written through
- Impact-Explained: tests/hooks/test_impact_verified.bats — AC 2.3 regression: a task dir swapped during aa-ma-impact (CODEMEM_BIN wrapper) is not written through
- Impact-Explained: docs/lessons.md — L-082 added at Ste's §6.8 decision (dispute + adopt rule): RED tests committed separately before the fix from M3 on
- Impact-Explained: tests/integration/test_marker_lifecycle.bats — predicted Modify, unchanged: AC 2.2 only requires it to pass with the plan-marker change; it does (6/6), no edit needed
- Impact-Explained: claude-code/skills/execute-aa-ma-milestone/references/gate-fences.md — co-change partner of the fence scripts, unchanged: the fences' inputs, BLOCKED semantics and recorded lines are the same; only the symlink check moved into the shared helper
- Impact-Explained: src/aa_ma/impact.py — co-change partner of impact-verified.sh, unchanged: the script's call to aa-ma-impact and its kv contract did not change, only how its line is appended
- Impact-Explained: tests/test_impact.py — co-change partner of impact-verified.sh, unchanged for the same reason (aa-ma-impact untouched); the fence script's own suite test_impact_verified.bats gained the swap regression
- Impact-Explained: tests/hooks/test_tests_verified.bats — AC 2.3 regression: a task dir swapped during the test command is not written through

### Sub-step 2.1: RED bats, then `aa_ma_append_target_ok` and `aa_ma_safe_append`
- Status: COMPLETE
- Mode: AFK
- Dependencies: None
- Acceptance Criteria: AC 2.1 — bats in `tests/hooks/aa-ma-log.bats` cover each refusal kind, `..`, `ROOT=/x/repo FILE=/x/repo-evil/f` (refused), symlinked ROOT alias (`/x/repo2 -> /x/repo` re-anchors), empty ROOT (refused), symlinked `~/.claude`, symlinked `CLAUDE_HOOK_LOG` dir, logical `$PWD` ROOT, path with spaces, relative FILE from a subdirectory, cwd through a symlinked parent, absent file under real dirs (ok), 0444 file (status 1), empty stdout on refusal; header names the two functions as the only non-zero returners.
- Result Log: Mode: AFK — auto-dispatched. RED first: 16 new cases in `tests/hooks/aa-ma-log.bats` failed (28-43). GREEN: `aa_ma_append_target_ok` + `aa_ma_safe_append` (+ private `_aa_ma_append_refuse`) in `aa-ma-log.sh`; header names them as the only non-zero returners. 44/44 bats (incl. a 17th case added for glob `*` and newline components, which caught two real bugs: `for part in ${rel}` globbing, and an unflattened reason line letting a repo newline forge a second stderr line). Mutation: boundary `"${root}"/*`→`"${root}"*` kills "boundary-aware"; `-L` check disabled kills 4. Neighbours: parse/pre-compact/plan-marker bats 90/90. shellcheck clean.

### Sub-step 2.2: Hooks warn and skip (pre-compact, plan-marker, aa-ma-log)
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.1
- Acceptance Criteria: AC 2.2 — `pre-compact-aa-ma.sh:277,293` with ROOT per task (repo toplevel or `${HOME}/.claude`), file swapped after the `:160-208` early skip leaves target sha256 unchanged, `warn_append` + systemMessage `symlink refused at <path>`, exit 0, "stdout stays empty" cases pass; `aa-ma-plan-marker.sh:99` with ROOT `${HOME:-/tmp}/.claude`, sources `aa-ma-log.sh` via `readlink -f "${BASH_SOURCE[0]}"`, header changed to "0 with a stderr line on a refused append", bats through a symlinked install path; `aa-ma-log.sh:118` with ROOT `${log%/*}`, symlinked hooks.log not followed, `aa-ma-log: cannot append to …` written.
- Result Log: Mode: AFK — auto-dispatched. pre-compact: `append_audit` wraps `aa_ma_safe_append` (ROOT `~/.claude` for tasks under it — covers user-global and ROOT=$HOME dotfiles links — else the toplevel); refusal → log_warn + `warn_append` + notice `symlink refused at <path>`, exit 0. RED: `tail` stub swaps prov+ctx for symlinks after the early skip → failed before, passes after (targets sha256 unchanged, both paths named). User-global CHECKPOINT+summary case passes. plan-marker: sources `aa-ma-log.sh` via `readlink -f "${BASH_SOURCE[0]}"`, ROOT `${HOME:-/tmp}/.claude`, header "0 with a stderr line on a refused append"; RED 2/3 then 13/13 (incl. symlinked install path). aa-ma-log.sh:118 → `aa_ma_safe_append "${dir}" …` in the umask subshell; symlinked hooks.log refused with `aa-ma-log: cannot append to …`, symlinked log dir still written; aa-ma-log.bats 46/46. pre-compact 35/35; tests/integration/test_marker_lifecycle.bats 6/6; full hooks+integration bats 702 ok / 0 not ok. shellcheck clean.

### Sub-step 2.3: Fail-closed sites — chart-guard, fence scripts, code-intel-refresh
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.1
- Acceptance Criteria: AC 2.3 — new `aa_ma_trusted_toplevel` in `aa-ma-parse.sh` used by chart-guard and pre-compact `root_of` (`pre-compact-aa-ma.sh:93-99`), bats in both suites (nested repo with `core.worktree=../../..` refused; subdirectory and linked worktree accepted); chart-guard checks `$3` before `:214` and `$dest` before `mkdir`/`mv`, refusal prints `refused: …`, returns 1, map at source path, `git diff --cached --name-only` empty; `AA_MA_HOOKS_DISABLE=1` prints `symlink pre-checks NOT run`; `fence-common.sh:29-34` walk replaced by the helper after the trusted lib load; `tests-verified.sh:89`, `impact-verified.sh:42`, `code-intel-refresh.sh:98` use `aa_ma_safe_append`, refusal `blocked` exit 1; existing gate bats pass.
- Result Log: Mode: AFK — auto-dispatched. `aa_ma_trusted_toplevel` added to `aa-ma-parse.sh` (+ Exports header): `env -u GIT_DIR -u GIT_WORK_TREE git rev-parse --show-toplevel --absolute-git-dir`, toplevel must contain `pwd -P` and own `$top/.git` (dir), or be a linked worktree whose `gitdir:` file and `<gd>/gitdir` back-link agree; ponytail ceiling: submodules refused. aa-ma-parse.bats 7 RED → 54/54 (normal+subdir, linked worktree accepted; `core.worktree=../../..`, outer real repo, forged .git file refused; inherited GIT_DIR ignored). pre-compact `root_of` uses it (rc 1 not a repo / 2 untrusted; W6 + D2-LOW + worktree cases 35/35). chart-guard import: trusted toplevel, `precheck` of `$3` before `readlink -f` and of `$top/$dest` before mkdir/mv (one `refused: …` line, exit 1, map unmoved, `git diff --cached` empty), `symlink pre-checks NOT run` under the kill switch, MAP_IMPORTED via `aa_ma_safe_append`; 4 RED → 32/32 (steered case confirmed RED against the old guard). Fence scripts: `fence-common.sh` walk replaced by `aa_ma_append_target_ok "$PWD"` after the trusted lib load; `tests-verified.sh` append(), `impact-verified.sh`, `code-intel-refresh.sh` (walk + append) via the helpers, refusal `blocked` exit 1; `code-intel-refresh.sh:43` now `cd -P` (M1 follow-up). New mid-run task-dir-swap bats per script (stub test cmd / CODEMEM_BIN wrapper / graphify stub) RED (old code wrote through) → green. Full bats hooks+integration+commands 964 ok / 0 not ok; pytest tests/skills + lib-resolution + autoload 434 passed. shellcheck clean.

### Sub-step 2.4: 15 agent snippets call `aa_ma_safe_append`
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.1
- Acceptance Criteria: AC 2.4 — each of the 15 Contract M2 snippet appends first gains the lib load (`AA_MA_LIB=""`, `CLAUDE_HOME` only, `|| { echo "BLOCKED: aa-ma-parse.sh not found — run scripts/install.sh"; exit 1; }`, covered by `test_lib_resolution.py`) and then calls `aa_ma_safe_append "$(git rev-parse --show-toplevel)" "<file>" "<line>" || { echo "BLOCKED: …"; exit 1; }`; `tests/hooks/test_snippet_appends.bats` extracts `execute-aa-ma-milestone/SKILL.md:345` and asserts status 1 and `BLOCKED:` against a symlinked prov.
- Result Log: Mode: AFK — auto-dispatched. RED first: new `tests/hooks/test_snippet_appends.bats` runs the shipped §6.7 diagram fence (SKILL.md, DIAGRAM_VERIFIED append) with a holding sigil edge; control passed, symlinked-prov case wrote through (status 0). GREEN: all 15 snippet appends now `aa_ma_safe_append "$(git rev-parse --show-toplevel)" <file> <line> || { echo "BLOCKED: …"; exit 1; }`; 14 gained the M1 lib-load shape + `BLOCKED: aa-ma-parse.sh not found` (the diagram fence already loads it); blocks with two appends load once (post-impl-review, execute-aa-ma-full §6.3); `[task-name]-provenance.log` placeholders now name `.claude/dev/active/[task-name]/…`. 2/2 snippet bats; 0 raw md appends; 15 helper calls. Regenerated docs/architecture + plugin-surface golden: +3 real edges (plan-marker→aa-ma-log.sh, aa-ma-execution→aa-ma-parse.sh, execute-aa-ma-full→aa-ma-parse.sh); a comment-derived plan-marker→chart-guard edge removed by rewording the comment. Full suites on the 2.4 tree (base 5a89897b): pytest 3539 passed, bats 966 ok / 0 not ok.

### Sub-step 2.5: `tests/test_append_sites.py` pins zero raw appends
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.2, Sub-step 2.3, Sub-step 2.4
- Acceptance Criteria: AC 2.5 — 0 lines in `claude-code/**/*.{md,sh}` match `>>` with `provenance|context-log|PROV|prov|ctx_file|LOGFILE|\$\{log\}` outside the `# append-sites: helper` line; covers all 23 sites incl. chart-guard `"$prov"`, plan-marker `"$LOGFILE"`, aa-ma-log `"${log}"`; a one-line fixture is reported.
- Result Log: Mode: AFK — auto-dispatched. New `tests/test_append_sites.py`: AC 2.5 regex (`>>` + provenance|context-log|PROV|prov|ctx_file|LOGFILE|${log}) over `claude-code/**/*.{md,sh}`, helper line excluded; fixture tests (7 raw spellings reported; helper line, `$GITHUB_OUTPUT`, a safe_append call ignored); exactly one `# append-sites: helper` line (aa-ma-log.sh). RED: 1 hit outside the plan`s 23 sites — codemem `post-commit.sh:65` refresh.log append (already `-L`-guarded). Fixed: `log_line` keeps the index-dir (ROOT) `-L` check and appends via `aa_ma_safe_append "${dir}" "${log}" …` (worker-only, after the lib is sourced); also the recorded `cd -P` follow-up at `post-commit.sh:44` (FORGE_ROOT). 4/4 scanner; codemem-post-commit.bats 21/21 (symlinked refresh.log / index dir never written; log lines still land). Remaining follow-up: `predicted-vs-actual.sh:51-52` `cd -P`.

---

## Milestone 3: codemem git isolation
- Status: COMPLETE
- Dependencies: Milestone 2
- Complexity: 55%
- Gate: HARD
- Audit-Profile: full
- Prototype-Required: YES
- Acceptance Criteria:
  - AC 3.1: `docs/research/p1-untrusted-repo-hardening-git-vectors.md` has a `ran`/`did not run` cell per (vector, call), verdicts on `remote.*.glab-resolved`, `core.worktree`, `commit.gpgsign` and command-scope `safe.directory`; `PROTOTYPE — Milestone 3 … — <verdict> — verdict-changes-plan: YES|NO` in provenance.
  - AC 3.2: stamp's `SAFE_GIT_CONFIG` acceptance also passes for lowercased `GIT_OVERRIDES` keys and for `remote.<name>.glab-resolved` (scope change after M3.1, Ste 2026-12-07: proven inert); `core.hooksPath`/`core.fsmonitor`/`log.showSignature` cases flip to accepted; `test_measure.py:826` moves to `filter.x.clean` (exit 2); other refusals unchanged.
  - AC 3.3: `codemem.safety` exports `UnsafeRepo(.key_classes)`, `GIT_OVERRIDES` (no `core.quotePath`), `SAFE_GIT_CONFIG`, `safe_git_env()`, `check_git_config(repo)` with `_check_git_dir`, `GIT_LOCATION` scrub, absolute-only PATH and toplevel normalisation; `tests/codemem/test_safety_parity.py` asserts codemem raises iff stamp raises with equal `set(e.key_classes)`.
  - AC 3.4: `GitMiner.__init__` checks once; blame is `blame --no-textconv --line-porcelain HEAD -- <rel>` (scope change after M3.1, Ste 2026-12-07: second guard against attribute drivers; uncommitted lines no longer count); `owners`/`symbol_history` return the `unsafe_repo` envelope (no config value); `refresh-commits` exits 2, commits count unchanged; `hot_spots`/`co_changes` keep empty-table payload; symbol tools return ≥ 1 result; `core.hooksPath` fixture `owners` ≥ 1 row; `uv run pytest -m perf` exits 0.
  - Milestone goal (plan §3): 0 config-named commands run under codemem's git-history calls; allowlisted/overridden repos keep full results.
- Close-out: PR squash-merge, main CI green, then `scripts/install.sh`.
- Impact-Explained: claude-code/codemem/mcp/server.py — the plugin server merged `{**result, **fresh}`, overwriting the `unsafe_repo` freshness AC 3.4 requires owners/symbol_history to return; it now keeps a tool's own verdict when the result carries `stale_reason` (server-level test)
- Impact-Explained: tests/codemem/test_draw_check.py — AC 3.4's `views.py:279` regression: `_head_sha` ignores an inherited GIT_DIR
- Impact-Explained: tests/codemem/test_mcp_server_integration.py — AC 3.4 regression through the server: owners' `unsafe_repo` envelope survives the freshness merge
- Impact-Explained: packages/codemem-mcp/src/codemem/incremental.py — Contract row was conditional on a plumbing vector running (M3.1: none did); changed only by §6.8 r2: `stdin=DEVNULL` on `_git` (check_freshness runs on every MCP call; a `.git/config -> /dev/stdin` read the JSON-RPC stream)
- Impact-Explained: packages/codemem-mcp/src/codemem/indexer.py — same conditional row; changed only by §6.8 r2: `stdin=DEVNULL` on `ls-files` and `rev-parse HEAD`
- Impact-Explained: src/aa_ma/gitutil.py — byte-identical twin of codemem.gitutil (tests/test_gitutil_contract.py); gets the same §6.8 r3 `stdin=DEVNULL` line, else the twin contract fails
- Impact-Explained: packages/codemem-mcp/src/codemem/gitutil.py — §6.8 r2: `stdin=DEVNULL` on its git helper (same stdin class; tested by test_no_codemem_or_stamp_git_call_reads_our_stdin)

### Sub-step 3.1: Prototype — git attack matrix (Prototype-Required: YES)
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria: AC 3.1 — on throwaway branch `prototype/codemem-git-vectors`, a scratch repo tests every vector (local, worktree, `include.path`, `includeIf`, submodule config, `.gitattributes` global driver, `GIT_CONFIG_PARAMETERS`, `core.pager`, `diff.external`, `diff.*.textconv`, `filter.*`, `core.fsmonitor`, `core.hooksPath`, dubious-ownership `safe.directory`) × each call (`GitMiner._git` `log`, `blame`, `log -L`; `views.py:279` `rev-parse`) under today's invocation and under the twin; each `ran` cell names its marker path; verdicts recorded; PROTOTYPE line in provenance. HITL because the verdict may change the plan (YES triggers a `Skill(plan-verification)` Angle-3 check).
- Result Log: Mode: HITL — Ste approved (Proceed). Prototype by a delegated agent; matrix re-run and marker files spot-checked by the orchestrator (rerun reproduced cell-for-cell; f_j/k blame-twin markers present on disk). Script on throwaway branch `prototype/codemem-git-vectors` (cda0406e, pushed; named file-level ruff suppression with why); doc `docs/research/p1-untrusted-repo-hardening-git-vectors.md`. Findings: 18 vectors × 6 calls × {today, twin} + stamp check + 90 plumbing cells. blame (no revision → working tree) runs fsmonitor, diff.*.textconv, filter clean/smudge/process today; log/log HEAD/log -L run gpg.program via log.showSignature; rev-parse runs nothing. Env-only twin stops fsmonitor, showSignature and GIT_CONFIG_PARAMETERS but NOT attribute drivers via blame (rows b, c, d, f/j, f/k, k'); check_git_config refuses every such repo → full twin runs nothing. Plumbing: 0 of 90 ran → no indexer/incremental change. Verdicts: glab-resolved inert (refused today = false positive); core.worktree runs nothing but steers blame → keep refusing; commit.gpgsign inert, gpg.program stays refused; command-scope safe.directory honoured (and lets git run a foreign repo's gpg.program) → never add it. verdict-changes-plan: YES. Ste (2026-12-07): add `remote.*.glab-resolved` to SAFE_GIT_CONFIG in M3.2; adopt `blame --no-textconv … HEAD` in M3.4. AC 3.2/3.4 updated.

### Sub-step 3.2: stamp.py — overridden keys count as safe
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 3.1
- Acceptance Criteria: AC 3.2 — `{k.lower() for k, _ in GIT_OVERRIDES}` accepted alongside `SAFE_GIT_CONFIG.fullmatch`; `remote\..+\.glab-resolved` accepted (M3.1 verdict; test: a repo carrying it passes `check_git_config` and `head_stamp`); `check_git_config` accepts local `core.hooksPath`/`core.fsmonitor`; `head_stamp` leaves the fsmonitor marker absent; `tests/analysis/test_measure.py:826` moves to `filter.x.clean` and expects exit 2 naming it; `tests/analysis/test_stamp.py:335` (`core.fsmonitor`) and `:343` (`log.showSignature`) move to accepted; `:415` re-checked; other refusal cases pass unchanged.
- Result Log: Mode: AFK — auto-dispatched. RED committed alone (6aff8503, L-082): 5 failed (4 accept cases: core.fsmonitor, core.hooksPath, log.showSignature, remote.origin.glab-resolved; + accepted fsmonitor never runs under head_stamp). GREEN: `stamp.py` adds `OVERRIDDEN_KEYS = frozenset(k.lower() for k, _ in GIT_OVERRIDES)` skipped in `check_git_config`, and `glab-resolved` to the `remote\..+\.(…)` alternation (M3.1 scope change). Refusal list: core.fsmonitor and log.showSignature moved out (to the accepted test); every other refusal case unchanged. `test_measure.py` refusal case moved to `filter.x.clean` (exit 2, names `filter.*.clean`). The showSignature/gpg run_git defence test (~:405) re-checked, unchanged and passing. tests/analysis 574 passed.

### Sub-step 3.3: codemem twin in `codemem/safety.py` + parity test
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 3.2
- Acceptance Criteria: AC 3.3 — `codemem.safety` exports `class UnsafeRepo(Exception)` with `key_classes: list[str]`, `GIT_OVERRIDES` (`core.fsmonitor=false`, `core.hooksPath=/dev/null`, `log.showSignature=false`), `SAFE_GIT_CONFIG`, `safe_git_env() -> dict[str, str]`, `check_git_config(repo: Path) -> None`; carries `_check_git_dir`, `GIT_LOCATION` scrub, absolute-only PATH and toplevel normalisation; `tests/codemem/test_safety_parity.py` covers every matrix config case plus attacker `.git` file, attacker `commondir`, real linked worktree and subdirectory cwd: raises iff stamp raises, equal `set(e.key_classes)`.
- Result Log: Mode: AFK — auto-dispatched. RED committed alone (8edb750e, L-082): 29 failed. GREEN: `codemem.safety` twin — `UnsafeRepo(message, key_classes)`, `GIT_OVERRIDES` (fsmonitor/hooksPath/showSignature; no quotePath), `SAFE_GIT_CONFIG` (stamp allowlist incl. glab-resolved), `OVERRIDDEN_KEYS`, `GIT_LOCATION`, `safe_git_env()` (scrub + absolute-only PATH + command-scope overrides + isolated global/system config), `check_git_config(repo)` with `_check_git_dir`/`_is_worktree_of` (O_NOFOLLOW|O_NONBLOCK back-link read), `CHECK_TIMEOUT_S=30`, toplevel normalisation that falls back to the given path when `--show-toplevel` does not contain it (a steered core.worktree then refuses naming `core.worktree`, as stamp — caught by the parity case). stamp: `UnsafeRepo` gains `key_classes`. Parity: 21 config cases + worktree/submodule config + no-value-in-message + attacker .git file + attacker commondir + real linked worktree + subdirectory + inherited GIT_DIR/GIT_CONFIG_PARAMETERS + safe_git_env vs stamp; 133 passed (parity + test_stamp). tests/codemem 1143 passed; lint-imports 9 kept / 0 broken.

### Sub-step 3.4: Wire GitMiner, tools, CLI and `views.py:279`
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 3.3
- Acceptance Criteria: AC 3.4 — `GitMiner.__init__` calls `check_git_config` once before any thread pool; `get_blame` runs `blame --no-textconv --line-porcelain HEAD -- <rel>` (M3.1: no driver ran in any row under it), with a test that a textconv/filter fixture's marker stays absent even when the check is bypassed; `owners` (`mcp_tools/__init__.py:1110`) and `symbol_history` (`:1228`) return `{"error": "unsafe_repo: <key classes>", **_unknown_freshness("unsafe_repo")}`; `codemem refresh-commits` exits 2 with one stderr line and `SELECT count(*) FROM commits` unchanged (`tests/codemem/test_cli_refresh_commits.py`); `views.py:279` uses `safe_git_env`; every M3.1 `ran` vector's marker stays absent; `hookspath_repo_owners_returns_data` ≥ 1 row; `test_post_commit_storm.py` passes with the refusal line expected; `uv run pytest -m perf` exits 0. indexer/incremental change only if M3.1 marks a plumbing vector `ran`.
- Result Log: Mode: AFK — auto-dispatched. RED committed alone (8bcfebbc, L-082): 12 failed. GREEN: `GitMiner.__init__` calls `check_git_config` once (before any pool); `_git` runs with `safe_git_env()`; `get_blame` → `blame --no-textconv --line-porcelain HEAD -- <rel>` (M3.1 scope change); `owners` (refresh) and `symbol_history` return `{…, "error": "unsafe_repo: <key classes>", **_unknown_freshness("unsafe_repo")}` via `_unsafe_repo()` (no config value); `codemem refresh-commits` exits 2 with one stderr line, commits count unchanged (new tests/codemem/test_cli_refresh_commits.py, 3 keys + an overridden-key repo still refreshes); `views._head_sha` uses `safe_git_env` (inherited GIT_DIR ignored); the plugin server keeps a tool`s own freshness verdict (`{**fresh, **result}` when the result carries stale_reason; before, the envelope`s unsafe_repo was overwritten — caught by the server-level test). With the check bypassed, no M3.1 vector`s marker appears (textconv, filter clean/smudge/process, fsmonitor, gpg+showSignature, dirty tree). hooksPath repo owners ≥ 1 row; showSignature repo symbol_history ≥ 1 file; storm repo (commit.gpgsign) logs `refresh-commits exited 2` and last_sha still reaches HEAD. hot_spots/co_changes untouched (SQLite only); indexer/incremental unchanged (M3.1: 0/90 plumbing cells ran). Fixture change: test_owners concurrency tests (fake git, non-repo tmp dir) also stub `check_git_config`. Process slip: a package-wide `ruff format` reformatted 10 unrelated files; restored to HEAD before commit (diff = 6 files, 56 lines). Commit uses `[security-bypass]` for pre-existing annotated S608 sites in touched files. tests/codemem 1159 passed; `pytest -m perf` 4 passed (rc 0).

---

## Milestone 4: Tracked symlinks + close-out
- Status: COMPLETE
- Dependencies: Milestone 3
- Complexity: 30%
- Gate: SOFT
- Audit-Profile: code-only
- Impact-Explained: docs/spec/aa-ma-specification.md — co-change partner of CHANGELOG/SECURITY; checked: no gate, fence, append or lib-resolution statement changed by M4 (its §6.7 row and fence-4 text still match)
- Impact-Explained: docs/spec/claude-code-foundations.md — co-change partner; checked: no asset count changed (no skill/agent/hook added or removed), and the understand-/assess-codebase and codebase-onboarding-* rows still describe the agents accurately after the 4.3 wording fixes
- Acceptance Criteria:
  - AC 4.1: `indexer.discover_files` (git `ls-files` path and rglob fallback) skips tracked links resolving outside `repo_root` without opening the target, dedupes in-repo links, skips dangling links without raising, logs exactly one `codemem: skipped N tracked symlink(s) resolving outside the repo` line when N ≥ 1 and none when N = 0; `build_index` exits 0.
  - AC 4.2: `TODOS.md` gains 3 `**Done 2026-MM-DD**` lines naming merge shas (the two P1 entries + lib trust); `SECURITY.md` contains `aa_ma_append_target_ok`, `check_git_config` and `installed forge`; CHANGELOG `## Unreleased` has a bullet per M1-M4; codemem README and `docs/codemem/install-zero-config.md` document `refresh-commits` exit 2; `docs/adr/NNNN-stamp-allows-overridden-git-keys.md` exists.
  - Milestone goal (plan §3): 0 bytes read from outside the repo through tracked links; build no longer crashes on one.
- Close-out: PR squash-merge, main CI green, then `scripts/install.sh`.

### Sub-step 4.1: `discover_files` skips outward tracked links
- Status: COMPLETE
- Mode: AFK
- Dependencies: None
- Acceptance Criteria: AC 4.1 — in `tests/codemem/test_indexer.py`: tracked `x.py -> <tmp outside>/evil.py` skipped and never opened (spy on read); `y.py -> src/real.py` yields `src/real.py` once; dangling link skipped without raising; `rglob_fallback_skips_outward_link` passes; one stderr count line when N ≥ 1, none when N = 0; `build_index` exits 0.
- Result Log: Mode: AFK — auto-dispatched. RED committed alone (aaca7842, L-082): 3 failed (outward link indexed; rglob fallback indexed it; build opened the outside target). GREEN: `indexer.discover_files` (ls-files path and rglob fallback, which now resolves too) drops any candidate whose resolved path is not under `repo_root` before anything opens it (resolve() names the target without reading), dedupes in-repo links (resolved path set), skips dangling/missing via `is_file()`, and logs exactly one `codemem: skipped N tracked symlink(s) resolving outside the repo` warning when N ≥ 1 (none at 0). Tests: outward skipped + inward once + dangling ignored + one line; no line at N=0; rglob fallback; build_index with a spy on Path.open/read_bytes/read_text never touches the outside target and indexes ≥ 2 files. `views._tracked` (other git_tracked_files caller) already filters `is_relative_to` and reads names only — unchanged. tests/codemem 1178 passed; `pytest -m perf` 4 passed. Test file reformatted for the touched-file format check (one pre-existing lambda → def). Commit uses [security-bypass] for the pre-existing annotated S608 sites in indexer.py.

### Sub-step 4.2: Docs, ADR and handover archive
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 4.1
- Acceptance Criteria: AC 4.2 — `grep -cE '\*\*Done 2026-[0-9]{2}-[0-9]{2}\*\*' TODOS.md` increases by 3 (entries at `TODOS.md:217`, `:524`, plus a lib-trust line) with merge shas; `SECURITY.md:70` rewritten (trust boundary, residuals incl. Edit/Write note) containing `aa_ma_append_target_ok`, `check_git_config`, `installed forge`; CHANGELOG `## Unreleased` bullets for M1-M4; `claude-code/codemem/README.md` and `docs/codemem/install-zero-config.md` document `refresh-commits` exit 2; `docs/adr/NNNN-stamp-allows-overridden-git-keys.md` created; handover `.claude/handovers/2026-12-07-p1-hardening-plan.md` archived.
- Result Log: Mode: AFK — auto-dispatched. TODOS Done count 1→4 (+3: append-symlink entry → M2 5e913f39; codemem git isolation → M3 1a74cc20 + M4.1 note; new installed-lib trust entry → M1 2097d5e1; sdm_footer P3 entry marked resolved). SECURITY.md: :70 paragraph adds tracked-symlink skip + check_git_config/unsafe_repo paragraph (refresh-commits, owners refresh, symbol_history; draw HEAD isolated env); new "Working in a repo you do not trust" section (installed forge, aa_ma_append_target_ok/safe_append, trusted_toplevel, trust boundary, 4 residuals incl. Edit/Write). CHANGELOG Unreleased ### Security: 4 bullets M1–M4 (incl. CLAUDE_HOOK_LOG `..` refused). codemem README + install-zero-config document refresh-commits exit 2 with the real stderr line (cli.py:180). ADR-0028 + INDEX row. Handovers p1-hardening-plan and p1-execute-m1 archived to .claude/handovers/done/ with Closed line (gitignored). Doc tests: 168 passed, 1 skipped.

### Sub-step 4.3: Shell-quoting audit of the codebase-analysis skills
- Status: COMPLETE
- Mode: AFK
- Dependencies: None
- Source: §6.8 M1 rounds 2-3 (Ste, 2026-12-07). Two pre-existing CRITICALs (xargs into `sh -c`; single-quoted repo paths with no `'` rule) were found one per round in `claude-code/agents/codebase-onboarding-*.md` and `claude-code/skills/{understand,assess}-codebase/**`. A whole-surface audit replaces the one-per-round pattern.
- Acceptance Criteria: M2 §6.8 carry-ins: pre-compact `git -C "$ROOT" worktree list` drops inherited GIT_DIR/GIT_WORK_TREE (as `root_of` now does); chart-guard claim/reclaim through a symlinked `.claude/dev/charting/<effort>` dir (or TODOS P2 residual); cwd inside a planted repo symlink makes ROOT its target (optional logical-$PWD `-L` walk); `predicted-vs-actual.sh:51-52` `cd -P`.
  - Every instruction in those files that puts repo-derived data (paths, filenames, commands, branch/author names, config values) into a shell command is listed with its quoting rule. Each follows `understand-codebase/SKILL.md:133` (single quotes; skip or `not_run` on `'`, `$`, backtick) or uses NUL-separated data (`-z`/`-0`) or argv positions.
  - Scanner rules in `tests/test_lib_resolution.py` (or a sibling) pin each class, including the round-3 INFO gaps: `xargs -I % … %`, `find -exec sh -c`, unquoted `$(git …)` interpolation.
  - A hostile-repo bats case per class.
  - Further pre-existing findings from M1's §6.8 round 4 land here.
  - Round-4 INFOs to take here:
    - Widen `QUOTE_EACH_RE` beyond "single-quote each" and check multi-line exclusions.
    - Reword assess-codebase to "not passed; record it as `not_run`".
    - Make `_aa_ma_parse_real` absolute at source time in the no-readlink branch.
    - Consolidate or pin the 5 prose copies of the quote-exclusion rule.
    - `run -127` for the BW01 warning in test_lib_resolution.bats.
- Result Log: Mode: AFK — auto-dispatched. Inventory (read-only agent): 6 UNSAFE + 2 adjacent rows on the analysis surface; none of xargs -I / find -exec sh -c / eval / unquoted $(git) in scope. RED c29f1486 (L-082). Fixes: PROS-CONS-RUBRIC xargs -0 + `--`; health agent tag via "$(git describe --tags --abbrev=0)"..HEAD, dirs/test files via Glob/Read; conventions + DIMENSIONS fixed git grep pattern; synthesizer/DIMENSIONS/PLAYBOOK-ADD-FEATURE commit by hex sha only; understand SKILL changed-since quoted + [0-9a-f]{12} shape check; PLAYBOOK-CONTRIBUTE sg exclusion; DEEPDIVE fixed globs; repo tooling (npm outdated, pytest, "verified by running") no longer run by agents; assess-codebase "not passed; record it as not_run". Scanners: tests/test_shell_quoting.py (xargs without NUL, find -exec sh -c, bare repo values, repo tooling, prose pins, 5 quote-rule copies pinned to the same exclusion set); QUOTE_EACH_RE widened to single[- ]quot with ±2-line window. Bats: tests/hooks/test_shell_quoting.bats runs the doc-extracted commands against a hostile repo (quote/option/$( names, $(touch${IFS}M) tag) — self-test proves the bare-tag payload runs. Carry-ins: pre-compact worktree list env -u GIT_DIR/GIT_WORK_TREE; predicted-vs-actual cd -P; _aa_ma_parse_real absolutised at source time; run -127 (BW01 gone). DEEPDIVE-TEMPLATES got a TOC (touched allowlisted ref) and left TOC_ALLOWLIST. Deferred to TODOS P2: chart-guard claim/reclaim through symlinked charting dir, cwd in planted symlink, SAFE_GIT→safe_git_env merge. Evidence: pytest 3556 passed + prompt_size 63 passed; bats 1..974 0 not ok; shellcheck clean.
