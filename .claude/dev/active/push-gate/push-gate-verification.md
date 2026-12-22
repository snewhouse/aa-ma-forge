# Verification Report: push-gate
Generated: 2026-12-22T08:30:00Z | Mode: automated | Revision: 1

## Summary
- CRITICAL: 12 findings (0 resolved at time of writing)
- WARNING: ~45 findings
- INFO: ~15 findings
- Overall: FAIL (revision required)

Angles: 6/6 complete. Wave 1: ground truth (Explore), assumptions (general-purpose, probes), impact (general-purpose), falsifiability (general-purpose). Wave 2: fresh-agent simulation, specialist audit (security, with probes) + engineering-standards structural checks run by the orchestrator.

## Angle 1: Ground-Truth Audit
### Findings
- [CRITICAL] Header `# Exit: 0 always` vs the planned trap's `exit 1`: `tests/hooks/hook-headers.bats:59-60` requires `1 … infra` in the Exit header when code contains `exit 1`.
- [CRITICAL] `fail_open_notice` prints its own `{"systemMessage":…}` to stdout (`claude-code/hooks/lib/aa-ma-log.sh:153,159`): the no-jq `ls` row would emit output, and an ask would emit two JSON objects.
- [WARNING] `aa_ma_sanitize_lines` runs `python3 -I -S` (sed fallback) and reads stdin (`aa-ma-parse.sh:575-593`); "Bash + jq only" is inaccurate.
- [WARNING] Line drift: `mask_secrets` is `aa-ma-log.sh:90-105` (not 76-80); README `-F`/`$MSG` at :416-417; plugin-surface node id is `hook:push-gate.sh`; Claude Code is 2.1.354; `tests/test_bats_assertions.py` enforces only bare `! cmd`, not `a && b`.
- [WARNING] `docs/spec/aa-ma-specification.md:193` ("skips ALL aa-ma gates"), `claude-code/skills/verify-impl/SKILL.md:225`, `claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md:135`, `docs/adr/0008-sole-dev-merge-pr-workflow.md:210` also make all-hooks/all-gates claims.
- [INFO] CHANGELOG has no `## Unreleased` heading today (top is v0.22.0): the plan must create it. `session-start.bats` lacks `bats_require_minimum_version`.
- [OK] All other cited paths, lines and facts match (count sites, table format, sdm.sh lines, release.sh:96, log helpers, header test rules, fixtures, CI bats command, Test-Command default, lessons).

## Angle 2: Assumption Extraction & Challenge
### Assumptions Identified
- [CRITICAL] ERR trap catches every fault — contradicted (probed): a `set -u` unbound-variable exit in the main shell exits rc 1 without the trap; a fault inside a function called as an `if`/`&&`/`||` condition is ignored and can end in allow (probe printed `DECISION: allow`).
- [CRITICAL] git global options `-C|-c|--git-dir=|--work-tree=|--no-pager` cover git's syntax — contradicted by `git --help`: `-p/-P/--paginate`, `--no-optional-locks`, `--literal-pathspecs`, `--bare`, `--namespace=`, `--config-env=`, `--exec-path`, spaced `--git-dir <p>`; `git -c alias.p=push p` and configured aliases also push.
- [CRITICAL] A3 stops settings-injected Autopilot — contradicted by the hooks research: removing a variable from a settings file does not unset it in the running session (set-then-remove leaves no file naming it).
- [CRITICAL] M3 rollback order — contradicted by `scripts/uninstall.sh:166-218` (deregisters only rows still in the table): uninstall first, then delete the row, then install.
- [CRITICAL] Valid-Through "2027-Q1" for all three research files — the git research says 2027-Q2.
- [WARNING] Settings project dir should be `CLAUDE_PROJECT_DIR`, not `git -C D rev-parse --show-toplevel`; double emit after a decision; `local s=$(f)` hides faults (SC2155); seam placement vs fast path; runner prefixes `time`, `sudo`, `nice`, `stdbuf`, `!`, `(`, `{`, `if/then/do` for `release.sh`/`sdm.sh`; attached flag forms `-XPUT`, `--method=PUT`, `--field=`, `-fref=x`; `url.<base>.pushInsteadOf`/`include.path`/env-injected config not in the not-caught list; "allow skips the classifier" proved only by M1 P2; timing rows on shared CI runners; `uv.lock` wording; hook-headers registration window between Steps 2.2 and 2.4.
- [VERIFIED] bats 1.13.0 `--filter-tags '!tag'`; git 2.53.0; jq 1.8.1; `--permission-mode auto`; `--settings` adds; install layout and live worktree; no `permissions.ask` rule or settings `env.CLAUDE_AUTOPILOT` today; hot reload; subagents fire settings hooks; BASHPID guard works for `s=$(f)`; timing (lib source + jq ~9.5 ms; 16 KiB C-locale scan 0.26 s).

## Angle 3: Impact Analysis on Proposed Changes
### Files Affected
- [CRITICAL] `claude-code/hooks/push-gate.sh` — `exit 1` vs Exit header (duplicate of Angle 1).
- [WARNING] `tests/hooks/session-start-code-intel.bats` (not in the Contract) — `:40`, `:110`, `:116` assert empty output and `:123` asserts line 1 is `Code-intel:`; an Autopilot-session bats run flips them after E3. Add `unset CLAUDE_AUTOPILOT` to its setup and add it to the Contract.
- [WARNING] `claude-code/hooks/aa-ma-session-start.sh` — the `# Fail-open:` header at `:5` also becomes false; the status call goes between the helper source (`:24-35`) and the kill-switch exit (`:37-39`).
- [WARNING] M3 rollback order (duplicate of Angle 2).
- [WARNING] Plan drift: CEO-review data-flow diagram still says raw-stdin fast path and 256 KiB.
- [OK] `scripts/lib/aa-ma-install-lib.sh` consumers are table-driven (install.sh:566, uninstall.sh:213, install_dry_run.bats, hook-headers.bats, codemem `_HOOK_ROW`); golden/arch doc regenerate (`regen-generated.sh` needs `push-gate.sh` committed first); 11th hook only touches the four count sites; spec copies refresh on install; `test_model_invocation_list.py` docstring (`:5-6`) needs an update; the design spec is uncommitted.
- Suggested additions: `tests/hooks/session-start-code-intel.bats` (required); `SECURITY.md` controls bullet (optional); `docs/runbooks/release.md` note (optional).

## Angle 4: Acceptance Criteria Falsifiability
### Criteria Audit
- [WARNING] RF5 metacharacter set unspecified; M1-P1 needs a fixed prompt string and recorded version/soft_deny; M1-AC6 needs a settings.json hash before/after; S1.1 "expected JSON" (banned term) — list commands and JSON; AC3 enumerated alternatives mostly untested (use one array loop mirrored from the hook's list); AC4 missing-push-gate.sh case; AC6/AC7 prefix, separator and safe-data-head rows; AC8 reason assertion on every AP denial; AC12 `uv.lock` wording; AC13(d) needs a declared seam (`fast_path_skip`, hook sourceable); AC14 sentinel row and static no-sanitiser grep; AC15 log-failure and secret-masking rows; AC25 "reviewing against the code" unfalsifiable — name RF1-RF5 with test names; S2.5 approval needs a context-log artefact; M3-AC3 must isolate push-gate via hooks.log; S3.2 "none seen" record; S3.3 evidence of a non-Autopilot session; Contract env list incomplete (`PUSH_GATE_FAULT`, `HOOK_DEBUG`, `AA_MA_HOOKS_DISABLE`, `LC_ALL`).
### Score: 39/58 falsifiable and fully specified (67%); banned terms: "expected" (S1.1).

## Angle 5: Fresh-Agent Simulation
### Implementation Barriers
- [CRITICAL] Step 1.0 commits "the AA-MA artefacts", but only plan.md exists: say they are created by `/aa-ma-plan` Phase 5 before Step 1.0.
- [CRITICAL] Step 1.0 requires `git status --porcelain` empty, but `reports/audit-2026-12-21.md` must stay uncommitted (maintainer instruction) and the design spec is modified.
- [WARNING] Reason/notice vocabulary not listed; `aa-ma-sync` invocation form; Step 1.1 `<scratch>`, branch base, prototype type, push or not, command/JSON list; autopilot tag scope contradicts Step 2.2's filter; D in hook mode (payload `.cwd`?) and relative `-C`; `decide` stderr separation and status.
- [INFO] no-jq tool list finalised in Step 2.2; timing method and CI; 16384-byte boundary row; session-start per-run `HOME` pattern.

## Angle 6: Specialist Domain Audit
### Specialists Dispatched: Security Auditor; Engineering Standards structural checks (orchestrator)
- [CRITICAL] (structural #6) `aa-ma-lint-views`: `render: FAIL` — Flow view message `H->>H: strip literals; gated text?` (`;` ends a mermaid sequence statement); confirmed with `mmdc` ("Parse error on line 8"); a completed plan renders PASS on this machine.
- [CRITICAL] (security) The Autopilot allow form can match a multi-line command: `[[:space:]]` matches LF, so `git push -u origin\nHEAD` (bash runs `git push -u origin` alone) would be allowed; allow tokens must be separated by spaces/tabs only and any LF/CR in the trimmed command rules out allow.
- [WARNING] (structural #8) UNDRAWN_PATH: `CLAUDE.md`, `claude-code/rules/engineering-standards.md`.
- [WARNING] (security) push destination not pinned: require fetch URL == push URL, one each (as `sdm.sh:162-168`); settings-file read can hang (symlink to `/dev/zero`, FIFO) → read only regular files ≤ 1 MiB; relative `-C` must resolve against payload `.cwd`; HEAD TOCTOU between check and push (background branch switch); `CLAUDE_CONFIG_DIR` user settings; `CLAUDE_ENV_FILE`.
- [INFO] (security) planned git reads run no repo code (probed with `core.fsmonitor`): pin the allowed git subcommands and add a fsmonitor/hooksPath marker row; conservative branch allowlist `^[A-Za-z0-9._/-]+$`; bidi in hooks.log; non-empty, executable `readlink -f` for SDM; name `(`, backtick, `{` as leading boundaries; `git-push` dashed form not caught; 1 MiB timing row for the raw path; hooks.log masking scope stated in the header.
- Structural checks #1 (element 12), #3 (TDD theme vs test sub-tasks), #7 (Contract per code milestone): PASS. #2, #4, #5 (gate field parsing): SKIP — `push-gate-tasks.md` not yet written (Phase 5); re-run after artefacts exist.

## Revision History
- v1: 2026-12-22 — 12 CRITICAL, ~45 WARNING, ~15 INFO → FAIL
- v2: 2026-12-22 — loop 2 of 2: Revision 1 CRITICALs 11 resolved, 1 partial (#5); 6 new CRITICAL, ~16 WARNING, ~15 INFO → FAIL at review; all 6 fixed afterwards and confirmed by the orchestrator (grep of each fix, lint PASS), not independently re-reviewed (loop cap)


---

# Revision 2 (loop 2 of 2)
Generated: 2026-12-22 | Mode: automated | Revision: 2

Maintainer decisions taken before the revision (AskUserQuestion, 2026-12-22): V1 replace the ERR trap with an EXIT trap + DECIDED flag + predicate statuses 0/1/2 (supersedes ER4/D4); V2 settings set-then-remove is a stated limit under decision 1; V3 the check-to-push HEAD race is a stated limit. All other Revision 1 findings applied as factual fixes or hardening.

Reviewers: one fresh agent for angles 1, 4, 5 (CRITICAL resolution, ground truth, falsifiability, fresh-agent); one fresh agent for angles 2, 3, 6 (adversarial bash/security, with live probes in the session scratchpad, local bare remotes only). Structural checks re-run by the orchestrator: `aa-ma-lint-views` render PASS, 0 findings; `--coverage` no UNDRAWN_PATH; checks 2/4/5 still SKIP until tasks.md exists (Phase 5).

## Revision 1 CRITICALs
Resolved: 1 mermaid, 2 exit header, 3 fail_open_notice, 4 crash path (V1), 6 set-then-remove stated consistently, 7 rollback order, 8 dependencies, 9 Valid-Through, 10 multi-line allow, 11 artefacts at Step 1.0, 12 dirty tree. Partial: 5 git options (`--attr-source` missing), fixed below.

## New CRITICALs (all fixed after the review)
- C1 M1 P2 check used `git -C <bare>`; the maintainer's global `safe.bareRepository=explicit` refuses it (probed rc 128). Fixed: `--git-dir=`.
- C2 `git --attr-source HEAD push …` published with no decision (probed). Fixed: `--attr-source` consumes the next word.
- C3 `pipefail` + `printf … | grep -q` reads a match as no match on large text (SIGPIPE 141, probed 3/3 at 200 KB). Fixed: ban early-exiting pipelines, use `[[ =~ ]]`/here-strings, grep row, 100 KiB row.
- C4 an apostrophe in each of two `#` comments formed a fake literal hiding a push (probed, published). Fixed: comments removed first; row.
- C5 `echo $(sh -c 'git push')` and `cat <(bash -c 'git push')` had safe-data heads (probed, published). Fixed: safe-data refuses `$(`, `<(`, `>(`, backtick, assignment-only segments and `GIT_*`/`EDITOR`/`VISUAL`/`PAGER` assignments; rows.
- C6 options between a family's name and verb (`gh pr -R o/r merge`, `uv -q --directory . publish`, `docker --context x push`, `npm --prefix . publish`) missed (probed, publish). Fixed: verb words matched in order among non-option words (fail closed); rows.

## WARNINGs fixed
Return-2 rule now covers every function a predicate calls plus a grep row (probed transitive fail-open); trap always ends `exit 0`; `emit_*` print once; ESC row has a space; `decide` default cwd is the fixture repo; `sdm.sh` gated only with `ship|finish`; no-`jq` fallback uses the fast-path word set; over-cap path runs the gated matcher on unstripped text; NUL in command asks; alias values matched as git forms, 4th hop asks, `help.autocorrect` asks; built-ins skip the alias read (no false prompt for `git -C ~/x status`); Claude Code's `$(cat <<'EOF' …)` commit form strips its body; viewer rule needs every segment to be a viewer and narrows `git`; status mode never prints JSON; session-start ignores unexpected output; secret row builds its token at runtime (gitleaks); exit grep ignores comments; `check_conventions.py` in Steps 2.2-2.3; Step 1.0 writes BASELINE before its commit; `aa-ma-sync` form with `-m`; 16385-byte row; `jq -s 'length == 1'`; status-mode fault row.

## Verified OK
Rule 7 catches `pushInsteadOf` (exact, prefix, via include) and a differing `pushurl`; allows an equal `pushurl` and a plain `insteadOf` (both URLs rewritten alike). Helper libraries run under strict mode. All 23 Contract Modify paths exist; all newly cited file:line references match (`sdm.sh:162-168` starts with its comment). No other hook, test, CI job or install path breaks.

## Remaining (accepted, recorded)
False prompts accepted: unquoted `uv run pytest -k publish`; `gh pr create --body "…git push…"` (head not safe-data). Stated limits: V2, V3, decision-1 list in the header.

## Result
FAIL at review (6 CRITICAL), all 6 fixed and confirmed present by the orchestrator; no independent re-review (automated loop cap of 2 reached). Next independent check: the M2 bats matrix itself and the Phase 6.8 post-impl security audit (Audit-Profile full).
