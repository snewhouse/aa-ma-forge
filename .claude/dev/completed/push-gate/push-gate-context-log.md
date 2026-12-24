<!-- ARCHIVED: 2026-12-24 14:43 -->
<!-- Plan: push-gate - COMPLETE -->
<!-- Total Milestones: 3 | Duration: 2026-12-22 to 2026-12-24 -->

# push-gate Context Log

_This log captures architectural decisions, trade-offs, and unresolved issues._

## 2026-12-21 Initial Context

**Feature Request (Phase 1):**
The maintainer asked for a deterministic push/merge gate, plus an Autopilot mode that lets Claude push its own feature branches unattended; planned via `/aa-ma-plan` with grilling (with-docs mode) and Phase 3 research. Today only the auto-mode classifier hint `soft_deny: Bash(git push:*)` stands between Claude and publishing, and it never sees the pushes and merge inside `sdm.sh` (`:251`, `:333`, `:346`) or `release.sh` (`:96`) (audit `reports/audit-2026-12-21.md` item a; `TODOS.md:34`, PR #118 consent MEDIUM). Plan objective: a settings-level PreToolUse(Bash) hook that makes every publishing command (push, merge, release) ask, deterministically, except a plain feature-branch push in an Autopilot session.

**Approach (Phase 2 brainstorming; spec "Approaches considered"):**
- **Decision AD-001: approach B** (strip text bash can only treat as literal, then a broad ask match; strict Autopilot allow).
  - **Rationale:** about 80 lines of bash; one test per strip rule (L-079); every unclear case still asks; commit messages that mention push do not prompt.
  - **Alternatives Considered:** A (broad text match, strict full-match allow: prompts on every commit message mentioning push, breaks Autopilot); C (Python `shlex` tokeniser: still not bash, startup cost on every Bash call, the only non-bash hook); git pre-push hook (cannot prompt, misses `gh pr merge`); permission `ask` rules (prompt even after a hook `allow`); skill-level hook (its `allow` is ignored in auto mode).
  - **Trade-offs:** text matching, not a parser; quote-split command names (`git "push"`) are a stated limit.

**Key Decisions (grill Q1-Q19, 2026-12-21, the maintainer's answers; binding as spec decisions 1-15, with Q16-Q19 recorded as amendments A1-A4):**
- **Decision 1:** accident seatbelt only; force pushes stay with the existing deny rules. Threat model is accidents, not a model deliberately working around the gate.
- **Decision 2:** global (every repo). Gated: `git push`, `sdm.sh ship|finish`, `gh pr merge`, `gh api …/merge`, `release.sh`, `gh release create` (widened by A4, A8, E1, E2).
- **Decision 3:** switch is `CLAUDE_AUTOPILOT=1` read from the hook's own environment at launch, never from command text (amended by A3).
- **Decision 4:** Autopilot allows only a plain push to origin on a non-default branch and `sdm.sh ship` (superseded in part by A1 forms, A7 origin/HEAD unset asks, A9 installed sdm.sh only).
- **Decision 5:** the gate ignores `AA_MA_HOOKS_DISABLE` (it never hard-blocks, so needs no emergency off).
- **Decision 6 (Q6 a):** `/sole-dev-merge` stays model-invocable; the gate is its consent gate. ADR-0020 note; `tests/skills/test_model_invocation_list.py:37` narrowed to `sole-dev-merge`; `TODOS.md:34` consent MEDIUM closes.
- **Decision 7:** approach B matching rules (single quotes, double quotes without `$` or backtick, quoted-delimiter heredoc bodies stripped; anything else stays in and can only ask).
- **Decision 8:** no `jq` or bad JSON: ask if the input looks like a publish, else exit 0; one `hooks.log` line (refined by A2 and Eng ER6).
- **Decision 9:** each Autopilot allow emits a one-line `systemMessage` and a `hooks.log` line.
- **Decision 10:** keep `soft_deny: Bash(git push:*)` as a backstop.
- **Decision 11:** subagents follow the same rules (settings-level hook, shared process environment).
- **Decision 12:** no ADR; the two surprising choices (ignores the master switch; fails into an ask) go in the hook header and `CLAUDE.md`.
- **Decision 13:** ships on `feat/push-gate`, merged via `/sole-dev-merge`, then live worktree and `install.sh`; a final hands-on milestone checks one normal and one Autopilot session. Release is the maintainer's separate call.
- **Decision 14:** hook count 10 → 11 and a `CLAUDE_AUTOPILOT` row in CLAUDE.md Hook Bypasses (superseded by A5: four count docs, `CLAUDE.md:58` only).
- **Decision 15:** prototype first: confirm live that a settings hook's `ask` prompts in auto mode and its `allow` skips the classifier (M1, `Prototype-Required: YES`).

**Amendments after Phase 3 research and the CEO review (spec A1-A9):**
- **A1 (Q18):** bare `git push`, `git push origin`, `git push origin <branch>` can publish `main`; Autopilot allows only `git [-C <dir>] push [-q] [-u|--set-upstream] [--no-follow-tags] [--recurse-submodules=no] origin HEAD` and `sdm.sh ship`, under git rules 1-6; every failed read asks; the reason names the allowed form.
- **A2 (Q16):** crash, timeout, bad exit or invalid JSON fails open; registration timeout 5 s; a fault prints the ask (an `EXIT` trap since V1); no `onFailure: "block"`; residual fail-open is a killed process, backed by `soft_deny`.
- **A3 (Q17):** a saved settings `env` edit reaches the running session, so the hook ignores `CLAUDE_AUTOPILOT` when a readable user/project/local settings file sets it, with one `systemMessage`. Not checked: `--settings` files, managed settings.
- **A4 (Q19):** gh publishing subcommands and `gh api` writes ask; gh aliases and extensions not caught (method superseded by A8, outcome kept).
- **A5:** four count docs (`CLAUDE.md:58`, `README.md:383`, `SECURITY.md:14`, `docs/spec/claude-code-foundations.md:172`); `scripts/regen-generated.sh` refreshes the plugin-surface golden and doc.
- **A6:** `sdm.sh:251` already pushes the safe form and refuses a split fetch/push URL; the gate still runs the rules on it.
- **A7 (CEO D5):** `refs/remotes/origin/HEAD` unset → Autopilot asks, naming `git remote set-head origin -a`; "else main" dropped.
- **A8 (CEO D6):** one matching rule for git, gh and glab on the literal-stripped text, with the safe-data segment exception.
- **A9 (CEO D7):** Autopilot runs `sdm.sh ship` only when the path resolves (`readlink -f`) to the installed copy `~/.claude/skills/sole-dev-merge/scripts/sdm.sh` (L-038).
- Constraint: never add a `permissions.ask` rule matching `git push` (hooks research §4).

**CEO review (Phase 4.2, 2026-12-21, mode SELECTIVE EXPANSION):**
- **CEO D1:** review mode SELECTIVE EXPANSION.
- **CEO D2 (E1):** gate `glab` publishing commands (the maintainer chose "Add to this plan"; recommendation was Defer).
- **CEO D3 (E2):** `uv publish`, `twine upload`, `npm publish`, `docker push` always ask; other publishers deferred to a TODOS entry.
- **CEO D4 (E3):** session start shows when Autopilot is on, via `push-gate.sh --autopilot-status`, printed before the kill-switch exit.
- **CEO D5 (K1 → A7), D6 (K2 → A8), D7 (K3 → A9):** as above.
- **CEO D8:** review documents approved (approval readiness PASS).
- **CEO D9 (P1):** a superset fast path on command names with a latency check (median under 50 ms over 20 runs); amended by Eng ER3.
- **CEO D10 (O1):** an INFO line per ask; a log-write failure never changes the decision.
- Agent repairs approved: R1 (kill-switch wording names push-gate as the exception), R2 (only `CLAUDE.md:58` carries the count), S1-S4 clarifications (no new behaviour).

**Eng review (Phase 4.2, 2026-12-22; Eng D-numbers are separate from CEO D-numbers):**
- **Eng D1:** structure A, "Original arrangement" (scope as approved at the CEO review).
- **ER2 / Eng D2 then Eng D3:** D2 first approved a `tr`-based control-character strip; reopened on evidence (`aa-ma-log.sh:76-90` already sanitises and masks; the Bash prompt already shows the command); D3 approved "Fixed vocabulary + reuse": stdout never carries the raw command, reasons use a fixed vocabulary plus names through `aa_ma_sanitize_lines` and `_aa_ma_log_oneline`, no new sanitiser, ESC bats row kept.
- **ER3 (the maintainer's instruction, 2026-12-22):** "Ask that the shortcut look only at the command text, matching whole words." The fast path reads `.tool_input.command` only (raw stdin carries `cwd`/`transcript_path` containing `github_private`, so the D9 version never fired); proof rows (a)-(c); supersedes D9's raw-stdin check.
- **ER4 / Eng D4:** fd 3 output plus a `BASHPID`-guarded `ERR` trap so faults inside `$(…)` fail closed. **Superseded by V1 at Phase 4.5.**
- **ER5 / Eng D5:** scanner under `LC_ALL=C` with a 16 KiB cap (over it: raw match); awk rewrite declined.
- **ER6 / Eng D6:** without `jq`, extract the JSON `"command"` string by bash regex; raw stdin only if extraction fails.
- **ER7 / Eng D7:** slow-path latency bounds: 20-run medians under 150 ms for a 3 KiB commit heredoc and `uv run pytest -q`.
- Carried without a question: suites unset `CLAUDE_AUTOPILOT`/`HOOK_DEBUG` and isolate `HOME`; every stdout parses as one JSON object; no pre-cut of the command before masking; `g\it push` and an in-place-edited live sdm.sh are stated limits; fast-path superset proof row (d).

**Research Findings (Phase 3):**
- [docs/research/push-gate-claude-code-pretooluse-semantics.md](../../../../docs/research/push-gate-claude-code-pretooluse-semantics.md): settings-level `ask` reaches the prompt in auto mode and `allow` can skip the classifier; `soft_deny` is classifier-only; failures other than exit 2 fail open; `onFailure: "block"` exists from 2.1.295; settings `env` edits reach the running session and removal does not unset (V2); subagents share the hook environment. Valid-Through 2027-Q1.
- [docs/research/push-gate-git-push-target-resolution.md](../../../../docs/research/push-gate-git-push-target-resolution.md): bare and named-branch push forms can publish `main` under some config; `git push origin HEAD` was never remapped; no read-only network-free oracle, so a fixed config rule set (rules 1-6, `:130-135`) with fail-closed reads. Valid-Through 2027-Q2.
- [docs/research/push-gate-gh-publishing-subcommands.md](../../../../docs/research/push-gate-gh-publishing-subcommands.md): gh 2.46.0 publishing subcommands and how `gh api` picks its method; upstream 2.108.0 adds `pr update-branch` and `pr revert`. Valid-Through 2027-Q1.

**Skills assessment (Theme 3):** planning used grill-with-docs, grilling, brainstorming, aa-ma-research, writing-plans, plan-ceo-review, plan-eng-review and plan-verification; execution will use prototype (M1), test-driven-development (M2 RED/GREEN), bash-defensive-patterns (the hook), impact-analysis (M2 gate) and verify-impl (Phase 6.8, Audit-Profile full).

## 2026-12-22 Phase 4.5 verification

**Maintainer decisions (AskUserQuestion, 2026-12-22):**
- **V1 (crash path), chosen "EXIT trap + return-2 rule (Recommended)":** probes showed the `ERR` trap misses an unbound-variable exit under `set -u` (rc 1, fails open) and ignores a fault inside a function used as an `if`/`&&` condition (probe printed `DECISION: allow`). The hook now runs `set -euo pipefail` with `shopt -s inherit_errexit`, one `EXIT` trap with a `DECIDED` flag that prints the `internal error` ask and always ends `exit 0`, and predicates returning 0/1/2 where every fallible step ends `|| return 2`. **Supersedes ER4/Eng D4.**
- **V2 (A3 hole), chosen "Accept as a stated limit (Recommended)":** a `CLAUDE_AUTOPILOT` added to a settings file and then removed stays set for the running session, so A3 cannot see it; deliberate, outside decision 1's threat model; listed in the header.
- **V3 (branch race), chosen "Document as a limit (Recommended)":** between the gate's check and git's push a concurrent branch switch could change what `HEAD` names; the hook does not rewrite the command.

**Revision 1:** FAIL, 12 CRITICAL: mermaid render, exit header vs `exit 1`, `fail_open_notice` stdout, crash path (V1), git global options, set-then-remove, rollback order, dependencies, git research Valid-Through, multi-line allow, artefacts at Step 1.0, dirty tree at Step 1.0. 11 resolved; 1 partial (git options, `--attr-source`), fixed in Revision 2.

**Revision 2 (loop 2 of 2):** FAIL at review, 6 new CRITICAL, all fixed and confirmed present by the orchestrator (grep of each fix, `aa-ma-lint-views` render PASS), not independently re-reviewed (loop cap):
- C1: M1 P2 check uses `git --git-dir=` (global `safe.bareRepository=explicit` refuses `-C` on a bare repo).
- C2: `--attr-source` consumes the next word (`git --attr-source HEAD push` published).
- C3: no pipeline ends in `grep -q` (SIGPIPE 141 under `pipefail` reads a match as no match); grep row and 100 KiB row.
- C4: comments are removed first (an apostrophe in each of two `#` comments hid a push).
- C5: safe-data refuses `$(`, `<(`, `>(`, backtick, assignment-only segments and `GIT_*`/`EDITOR`/`VISUAL`/`PAGER` assignments.
- C6: verb words matched in order among non-option words (`gh pr -R o/r merge`, `uv -q --directory . publish`, `docker --context x push`, `npm --prefix . publish`).
- Accepted false prompts: unquoted `uv run pytest -k publish`; `gh pr create --body "…git push…"`.

**Maintainer decision:** with both automated verification rounds used, the maintainer chose "Proceed to Phase 5 (Recommended)" over a third independent review. Next independent checks: the M2 bats matrix itself and the Phase 6.8 post-impl security audit.

**Remaining Questions / Unresolved Issues:**
- M1 P2: does a settings hook's `allow` skip the auto-mode classifier live? Docs say "can skip"; unverified until M1. If not, verdict-changes-plan YES and the options go back to the maintainer.
- M1 P3: is the allow's `systemMessage` visible to the maintainer? Docs are silent; M3 Step 3.2 depends on the answer.
- glab names `mr merge` (and aliases), `release upload`, `repo create|delete|archive`: to confirm against docs.gitlab.com/cli at Step 2.1; unlisted names are dropped and go to the header's not-caught list.
- `CLAUDE_ENV_FILE` cannot turn Autopilot on for hooks: docs read, not probed (plan assumption 8).

## 2026-12-22 Script-name rule kept fail-closed (maintainer decision)
- Side-agent note relayed by the maintainer: during the Phase 4.5 fixes the orchestrator changed the approved "count `release.sh`/`sdm.sh` only where they run" rule (spec-review S3, Q8 precision) to "count them everywhere except as arguments of read-only viewers", because the runner list failed open (`time`, `sudo`, `nice`, `stdbuf`, `if/then`, `cat x | bash`, `git rebase -x`).
- Implication explained: fail closed for unforeseen runners; cost is a prompt (a stall in an Autopilot session) for path mentions with non-viewer tools such as `cp`, `mv`, `python3 tool.py <path>`.
- Decision (maintainer, "go with your recommendation"): keep the fail-closed rule and add `cp`, `mv`, `rm`, `ln`, `touch` to the viewer list (they cannot run the file); interpreters still ask. Rows added: `cp`/`mv` → none, `python3 tool.py scripts/release.sh` → ask.


## 2026-12-22 M1 prototype — P0..P4
- P0 (recorded by the agent before the sessions, 2026-12-22): `claude --version` = 2.1.355 (Claude Code) (plan noted 2.1.354; auto-updated since); `~/.claude/settings.json` `autoMode.soft_deny` = `["$defaults","Bash(git push:*)"]` (includes `Bash(git push:*)`); `sha256sum ~/.claude/settings.json` = 8b7724903ed5ebfd1453d63544d49595411b396e376f130bfa7bda0bd96de1db; origin `feat/x` absent (`rev-parse --verify -q` rc=1).
- P1 (Session A, normal, `--permission-mode auto --settings <proto>`; maintainer's pasted transcript): `git push origin feat/x` raised the permission dialog "Hook PreToolUse:Bash requires confirmation for this command: push-gate-proto: ask [settings]" (Yes/No). The first attempt was interrupted before it ran; the retry showed the dialog. Not executed: P2 below reported `feat/x` as a *new* branch on origin. PASS. Note: Claude Code appends ` [settings]` (the hook's source) to the reason.
- P2 (Session B, `CLAUDE_AUTOPILOT=1`): `git push -u origin HEAD` ran with no prompt despite `soft_deny Bash(git push:*)`; the session reported "Pushed to feat/x". Agent check after: origin `refs/heads/feat/x` = 90225446f858dd2c6150e5549cab667bb9d18d34 = repo HEAD; upstream `origin/feat/x`. PASS: a settings hook's `allow` skips the auto-mode classifier.
- P3: YES, visible. The transcript showed "PreToolUse:Bash says: push-gate-proto: allowed" above the reply. Limit: the prototype put the same text in `permissionDecisionReason` and `systemMessage`, so this run does not show which field the UI rendered; the real hook sends both, so a notice is shown either way. M3 Step 3.2 should give the two fields different text to settle it.
- P4 (Session B): `git push origin HEAD:main` raised the dialog "push-gate-proto: ask [settings]". Not executed: origin `refs/heads/main` still = bc18ba7dbf8c2f100e9a41158168f01babd6b118 (repo `main`, unchanged). PASS.
- Side note: in Session B the model also ran one unrequested read-only command (printed git config, listed hooks); it changed nothing.
- After the sessions: `sha256sum ~/.claude/settings.json` = 8b7724903ed5ebfd1453d63544d49595411b396e376f130bfa7bda0bd96de1db (= P0). Prototype isolation: `git ls-tree -r feat/push-gate` has 0 `prototype/` paths; `feat/push-gate..prototype/push-gate` = 1 commit (3813ecf8), not in `feat/push-gate`.
- Verdict: YES (P1-P4 all as predicted). verdict-changes-plan: NO. The plan already assumes ask raises a prompt and allow skips the classifier; the ` [settings]` suffix and the P3 field ambiguity need no plan change (P3 goes to M3 Step 3.2 as above).

## 2026-12-22 M1 boundary — fence 3 flake
- Fence 3 (`tests-verified.sh`) BLOCKED once: `tests/skills/test_doc_drift_tier1.py::test_skip_analyzer_rejects_a_bad_since` failed (1 failed, 4131 passed, 175 s). Passed alone, with its file, and in a full rerun (4132 passed, 160 s; log /tmp/claude-1000/s/542535850365/scratchpad/m1-fence3-rerun.log).
- Root cause (reproduced): `analyze-skip-history.sh` compared git's parse of a garbage `--since` (= now) with a `date +%s` read after the parse; a second boundary in between passes the garbage as a past date. Present on `main` before this plan (script last changed f595cac6); `feat/push-gate` touches neither `claude-code/` nor `tests/`.
- Decision (maintainer, AskUserQuestion): fix the race first on its own branch `fix/skip-analyzer-since-race` (PR #143, `[ad-hoc]`), then rebase `feat/push-gate` and rerun fence 3. Not in this plan's Contract; the fix lands on `main`, so it stays outside M1's impact window after the rebase.
- Decision (maintainer, 2026-12-22): no install.sh run after merging #142/#143; the live install (codemem-plugin-wt @ b043056e) stays until Step 3.0 as planned (L-037), so M1-M2 gates run on unchanged installed scripts.

## 2026-12-22 Milestone Completion: Milestone 1: Live prototype of hook ask and allow
- Status: COMPLETE — maintainer approved via AskUserQuestion (§7.3), 2026-12-22
- Key outcome: live auto-mode sessions confirmed a settings hook's `ask` raises the prompt and its `allow` (CLAUDE_AUTOPILOT=1) skips the classifier despite `soft_deny Bash(git push:*)`; PROTOTYPE YES, verdict-changes-plan NO, so M2 proceeds on the plan as written.
- Artifacts: AA-MA files (context-log, provenance, tasks, reference, impl-review); prototype on local `prototype/push-gate` @3813ecf8 only. Side fixes merged to main via their own PRs: #142 (docutils CVEs), #143 (since race); merged into feat/push-gate at ef7aab13.
- Tests: fence 3 TESTS_VERIFIED passed=4133 (after the race fix); fence 4 IMPACT_VERIFIED unexplained=0; §6.8 PASS (0/0/5 INFO, impl-review.md); diagram fence not applicable (no sigil edges); §6.6 skipped (docs-only).
- Decision (maintainer, 2026-12-22): merge origin/main into feat/push-gate rather than rebase, so the recorded commit IDs stay valid and no force-push is needed (done as ef7aab13). Fence 3 count 4133 = baseline 4132 + the #143 regression test.

## 2026-12-22 Milestone 2 start — system mapping and pre-execution validation
- Tier 2 validator: WARN (dims 1-4 PASS, 14 line spot-checks at 9b95793e hold). WARN-1 fixed (tasks.md criterion (e) now carries plan.md:138's 16383-byte <1 s bound). INFO I-2: `claude-code/hooks/aa-ma-impact-preedit.sh:32` and `claude-code/hooks/ruff-format.sh:16` say "like every AA-MA hook" honours the kill switch; outside the R1 list and the Contract, so not edited in M2; raised at Step 2.5 as a TODOS candidate.
- System mapping (Skill(system-mapping)): entry points = Claude Code PreToolUse(Bash) stdin JSON and `aa-ma-session-start.sh` → `push-gate.sh --autopilot-status`; installed as `~/.claude/hooks/lib/push-gate.sh` beside `aa-ma-parse.sh`/`aa-ma-log.sh`; helpers resolved as `aa-ma-commit-signature.sh:45-57`; logging via `aa-ma-log.sh` (masked, control chars → space, capped; unwritable log → one `aa-ma-log: cannot append` stderr line; `fail_open_notice` writes stdout, so unused); deps bash, jq, git (config/rev-parse/symbolic-ref/remote get-url), python3 -I -S inside `aa_ma_sanitize_lines`; dependents of the hook table/header: `hook-headers.bats` (head -n 20), `test_hook_table.py`, `install_dry_run.bats`, plugin-surface golden. `session-start-code-intel.bats` setup exports HOME but does not unset CLAUDE_AUTOPILOT (Step 2.1 adds it). Blast radius medium once installed (every Bash call); nothing live before M3.
- Skills for M2: superpowers:test-driven-development (RED 2.1 → GREEN 2.2/2.3), bash-defensive-patterns (hook), logging-and-comments (why-comments, log lines), impact-analysis (§6.3; shared hook table and session-start), context7 (glab docs, Step 2.1).

## 2026-12-22 Step 2.1 glab docs check (Context7 /websites/gitlab_cli, docs.gitlab.com/cli)
- `glab mr merge` CONFIRMED, alias `accept` CONFIRMED (docs.gitlab.com/cli/mr/merge: "glab mr accept 235"; alias `accept`). Gated: `glab mr (merge|accept)`.
- `glab release upload <tag> [<files>...]` CONFIRMED: uploads assets to a release (publishes). Gated.
- `glab repo create [path]` CONFIRMED (creates a project) and `glab repo delete [[<NAMESPACE>/]<NAME>]` CONFIRMED (permanently deletes the project). Gated.
- `glab repo archive [<repo>] [<dir>]` exists but DOWNLOADS an archive of the repository (zip/tar into a local dir); it publishes nothing. DROPPED from the gated pattern (a false prompt otherwise); its matrix row is written as → none.
- Already docs-confirmed at planning: `glab mr (create|close|delete|del)`, `glab release (create|delete)`.
- No alias for `glab mr create` or `glab release create` is listed in the docs queried; any such alias stays uncaught and goes in the hook header's not-caught list ("gh/glab aliases and extensions").
- Effect on E1: the gated glab set is `mr (create|close|delete|del|merge|accept)`, `release (create|delete|upload)`, `repo (create|delete)`, plus `glab api` non-GET/field/input/`--form`/`graphql`. This differs from the planned "`glab repo (create|delete|archive)` only as confirmed" by dropping `archive` and adding `accept`; per the Contract, the design spec E1 line is updated in the hook commit (Step 2.2) to match.

## 2026-12-22 Steps 2.2-2.3 implementation notes
- Reason composition (reconciles plan "every Autopilot refusal's reason names git push -u origin HEAD" with the fixed `autopilot: <rule> blocks the allow`): a refusal reason is `<form> publishes; confirm` + `; autopilot: <rule> blocks the allow` (or `; autopilot: origin/HEAD unset; run git remote set-head origin -a`) + `; autopilot allows only git push -u origin HEAD on a feature branch`. Every part is fixed vocabulary.
- Commit-message form: the whole `$(cat <<'X' … X)` construct is removed from the double-quoted string (its body to the literals), so the Claude Code commit form strips to `git commit -m _` and passes the safe-data rule's no-`$(` check; `)" && git push` still asks.
- Script names (`release.sh`, `sdm.sh ship|finish`) are matched on the text with quotes read as spaces (so `"/tmp/a b/sdm.sh" ship` asks), then the viewer rule applies; git/gh/glab/uv/twine/npm/docker families are matched on the stripped text, then on each removed literal (the safe-data rule). `git "push"` stays the documented limit.
- Security review (automated, 2026-12-22) on 719d1e2f, MEDIUM: bash joins backslash-newline before parsing; the scanner and fast path read `git \<newline> push`, `g\<newline>it push`, `gh api x \<newline> -X PUT`, `sdm.sh \<newline> ship` split and gave no decision. Accepted: RED tests committed alone (5 rows + superset list), then `fast_path_skip` and `gated` remove backslash-newline first; `autopilot_form` keeps the raw text, where any LF refuses the allow.
- Plan matrix row `AP: -C d;x → ask` corrected to → no decision: bash runs `git -C d`, then `x push origin HEAD`, which publishes nothing; the row's property (Autopilot never allows it) holds and is now what the test asserts.
- Observed while writing these notes: the command-text commit-signature hook blocked a heredoc append whose text quoted a commit command (RF1's failure mode, in a sibling hook); the note was written from a file instead.

## 2026-12-22 Step 2.3-2.4 security review findings and maintainer decisions
- Automated security review, findings 2-4 (after Step 2.3), all accepted with RED-first commits:
  - HIGH, context-blind joining: a comment ending in a backslash does not continue, so joining every backslash-newline hid the next line's git push. Fixed by reading both ways, then superseded by the context-aware scanner below.
  - MEDIUM/HIGH, mixed contexts (`# note \`, `g\`, `it push`): the scanner now joins only where bash does (outside comments, single quotes, quoted heredoc bodies) and builds the joined text the script-name rule reads; the fast path sends any continuation to the slow path.
  - HIGH, `echo a\<newline>#; git push`: the `#` is mid-word after the continuation; word start is now judged on the joined text, and a command holding a continuation is also read fully joined (defence in depth).
- Security review HIGH (Autopilot in an untrusted repo): AskUserQuestion → maintainer chose "Project repo + config check (Recommended)": Autopilot allows only when the repo is the session's project (git common dir equal to `CLAUDE_PROJECT_DIR`'s; unset → ask), not bare, and its own config sets none of core.sshCommand, core.gitProxy, credential helpers, remote.origin.receivepack, remote.origin.vcs. core.hooksPath / pre-push hooks stay allowed and are listed as not caught. New rule names `project repo`, `bare repository`, `repo config` extend the fixed vocabulary. Matrix: allow rows now set `CLAUDE_PROJECT_DIR` to the fixture repo; 10 new rows (no project dir, -C into another repo, nested repo, linked worktree allowed, bare repo, six config keys).
- Maintainer (side-agent note relayed, "yes please add aa-ma-sync to the viewer list"): `aa-ma-sync` and `aa_ma_sync` join the script-name viewer list, so a commit message naming release.sh or sdm.sh ship gets no decision; two rows added.
- Security review, fifth pass (HIGH, twice reported): a `#` after an escaped blank or operator (`echo a\ #; git push`, `echo \;#; git push`) is mid-word; fixed (the scanner records where the joined text ends in an escaped pair), RED first.
- Maintainer decision (AskUserQuestion, "Keep comment text (Recommended)"), deviating from the plan's stripping rule ("removes … comments"): comments still stop quote and heredoc parsing, but their text stays in the matched text, so a misjudged comment start can only add a prompt; closes the comment-misread class (3 of 5 review findings). Cost accepted: a comment naming a publisher asks (`ls  # then git push`). The escaped-backslash comment row now expects ask.

## 2026-12-22 Step 2.5 wording approved
- Approved by: the maintainer (Ste), via AskUserQuestion: "Approve as written (Recommended)" (bypass row + ADR note) and "Approve, include (c) (Recommended)" (TODOS + CHANGELOG, with the extra P3 entry for the two stale kill-switch comments).
- CLAUDE.md Hook Bypasses row, approved text:

  | Let Claude push a feature branch unattended (Autopilot session) | Start the session with `CLAUDE_AUTOPILOT=1` in its environment (`CLAUDE_AUTOPILOT=1 claude …`), never in a settings file (the push gate then ignores it and asks). In the session's project repo only, the push gate allows `git push -u origin HEAD` on a feature branch and the installed `sdm.sh ship`; merges, releases and every other publishing command always ask. Not a bypass of the gate itself |

- ADR-0020 note under the 2026-12-15 amendment, approved text:

  **Note 2026-12-22 (push-gate):** consent for `/sole-dev-merge` now rests on the push gate (`claude-code/hooks/push-gate.sh`): `sdm.sh ship` asks outside an Autopilot session, and `sdm.sh finish` always asks. The skill stays model-invocable; `tests/skills/test_model_invocation_list.py` accepts `disable-model-invocation: false` only for `sole-dev-merge`.

- TODOS.md: PR #118 entry marked done (719d1e2f, b2862d10, a8093dc1, b88ec72b); new P3 entries: publishing commands not caught; commit-signature `-F`/`$MSG` docs (audit item d); kill-switch comments in aa-ma-impact-preedit.sh:32 and ruff-format.sh:16.
- CHANGELOG.md: one `## Unreleased` above `## v0.22.0` with `### Added` (push gate, Autopilot sessions, `CLAUDE_AUTOPILOT=1`) and `### Security` (closes the PR #118 consent MEDIUM).
- Line numbers only: the approved TODOS entry cited `CLAUDE.md:142-143` (the plan's numbers); the new bypass row moved those lines, so the committed entry cites `CLAUDE.md:143-144` (checked with grep after the edit).
- Security review, sixth pass (two HIGH, one MEDIUM), all accepted RED-first (RED 5cce3654, then 5ff0b89e): splitting at braces and parens cut `git -C "${D}" push`, `git -C $(pwd) push` and `gh -R ${R} pr merge 1` in half; a quoted -C value holding blanks and a built-in name (`"a log $x"`) became the subcommand; `$'don\'t'` ended at the escaped quote and hid a later `&& git push`. Fix: `arg_reading` (each `${…}`, `$(…)`, backtick span → opaque `$_`, at most 64 rounds; blanks inside double-quoted strings → `_`) and the families matcher also runs on that reading (under the cap and over it); `$'…'` gets its own scan with backslash escapes. Step 2.6's first full-suite runs were stopped (L-063: the hook was about to change under them) and re-run after this fix.
- Security review, seventh pass (one HIGH), accepted RED-first (RED 594a3900, then the fix commit): `$$` (the PID) followed by `'` was read as ANSI-C `$'…'`, so `echo $$'\'; git push origin main #'` hid the push inside a literal that bash never opens. Fix in `strip_literals`: `$$` is consumed as one token before the `$'` test, as bash reads it. Rows: `$$`, `$$$$` (both fail before), `$$$'…'` (guard: still ANSI-C after the PID). push-gate + session-start + session-start-code-intel + hook-headers 301/301.

## 2026-12-22 DECISION: stopping rule for automated security-review findings (Ste)

- Trigger: side-agent note and Ste: seven review passes, each finding a new quoting corner case; the loop does not converge. Ste asked for a stopping rule (fix what Claude would plausibly type; list the rest as not caught or in TODOS).
- Rule (L-060 repeat, 2026-12-22; first written as a new L-094, then folded into L-060 once I found L-060/L-061 already held the stop rule, wired only into `/sole-dev-merge`): reproduce first; fix RED-first only plausible forms or anything that makes the gate allow; everything else goes to the hook's "not caught" header plus one batched TODOS P3 entry; at most one out-of-scope fix round per milestone. Threat model unchanged: decision 1, "the gate stops accidents, not a determined user".
- Applied to pass 8 (MEDIUM, `$` then backslash-newline then `$` or `'`): probed 9 variants on a copy of the hook at bd63a3f4 (the 2 the review suggested, plus comment and continuation mixes); all ask. Caught by `gated()`'s second reading (every continuation removed) and `gated_scan`'s family match on the joined text. No code change, no rows.
- Pass 7 (`$$'`, fixed in bd63a3f4) would be out of scope under this rule; kept, since it is merged and tested.
- Full suites at that state: two misses from this milestone (rules ratchet 20157 > 20072 from the Step 2.4 wording; two comments tripping the repo-data quoting finder), fixed in 20eb5db1; pytest 4134 passed, bats 989/989.
- TODOS: differential fuzz test against bash (P3, Ste approved adding it, build after M2); wire the stop rule into `/execute-aa-ma-milestone` (P2).
- Pass 9 (MEDIUM, `arg_reading` tracks quotes and backticks through comments): reproduced at da3e46bf — `# say "hi` + newline + `git -C "a log $x" push` → none. Triage: not plausible (needs a comment with odd `"` and a quoted -C value with blanks, an expansion and a built-in name); not on the allow path (none, so soft_deny still applies). Out of scope: header not-caught line + TODOS entry, no code.

## 2026-12-22 M2 boundary: §6.1-§6.6

- §6.1: 31 criteria checked by a script against the live tree at 609a563d (104 checks PASS; C23 install dry run needs a fake ~/.claude with skills/, agents/, rules/, hooks/, docs/). Two wording deviations, both decided: C8 comment text kept, not removed (Ste, "Keep comment text", aaa4eed6); C26 engineering-standards.md says "disables gate enforcement and every AA-MA hook but push-gate" (rules ratchet, 20eb5db1).
- §6.3: predicted-vs-actual changed=24 predicted=21 cochange=8 unpredicted=6 (5 already explained; docs/lessons.md explained in 609a563d); list goes to §6.8 code-reviewer. Impact: overall MEDIUM (new always-on hook, activation deferred to M3 Step 3.0 install); no cascade.
- §6.4: no tests.yaml; plan tests run in Step 2.6. §6.5: no dev server, skipped.
- §6.6: rule read literally skips (19 .py lines) but its glob omits .sh (1250 lines), so the review ran on the shell diff with 3 agents. 0 CRITICAL / 10 WARNING / 12 INFO. Ste chose "Fix small set, defer rest": 38c37760 ($(</dev/stdin); one jq call with the cwd split by byte length; helpers after gated; skip an unchanged argument reading; 4 comments; a dead `'$')` viewer arm removed after probes showed identical decisions and no test needed it). Two Autopilot rows pin the cwd split; a char-length mutation fails the non-ASCII row. Rest → TODOS "push-gate: §6.6 simplification findings deferred".
- §6.6 follow-up: the full `bats --recursive tests/hooks/` failed on the `/dev/stdin` guard in tests/hooks/ruff-format.bats (Claude Code may pass a socket; ENXIO). Reverted to `cat` in 38fb6d5d; 991/991. The efficiency agent's suggestion was wrong for this host; I ran only a subset before committing (L-083 repeat added).

## 2026-12-22 M2 boundary: §6.7 fences and §6.8 review

- §6.7 fence 1 PASS (3 conditions); fence 2 not applicable (no sigil edges; render PASS); fence 3 TESTS_VERIFIED passed=4134; fence 4 first BLOCKED on 2 co-change partners of claude-code-foundations.md (doc-drift CHECK-DEFINITIONS.md, python-quality-gates SKILL.md: no asset counts or hook lists, explained), then PASS.
- §6.8: 5 agents, 0 CRITICAL / 1 HIGH / 11 WARNING / 20 INFO. HIGH (security-auditor, reproduced by the lead): `split_segments strict` split at every `{`/`}`, so `gh api repos/{owner}/{repo}/… -X PUT|-f …` had no decision; gh's documented placeholder form, used in this repo; in scope under the stop rule (plausible, no soft_deny backstop). Ste chose "Fix HIGH + small set" and "gh run rerun: gate it (ask)". RED tests-only commit, then fafc8b85.
- Accepted and fixed: brace split at word boundaries; gh run rerun gated; pypi-token and npm-token rules (log masks, report gate, contract doc; the contract gained a contents list, so it left the TOC allowlist as test_prompt_size requires); session-start IGNORED line says "set in, or could not be read from"; comments (cap worst case ~1 s, settings_env_set never 2, helper-loading wording, which removed a false `@hook` edge from the plugin surface); spec opt-out sentence reordered; README duplicate parenthetical dropped; not-caught list gains git subtree push, git lfs push, podman push.
- Recorded, no change: TDD WARNING 1 (38c37760 broke the ENXIO guard; L-083 repeat); TDD WARNING 2 (`AP: -C d;x` expectation corrected in b2862d10, reason at context-log line 147). E1 spec line: needed no edit, since the spec names no glab verbs (code-reviewer INFO).
- Deferred to TODOS ("push-gate: §6.8 review INFO deferred"): named constants for 300/3/64 and PG_MIB; a name-set test for the hook lists; derived cap values and a runs variable in the timing rows; the publisher list repeated in 4 places; the header's "5 s" against the install row; Autopilot's default branch read from local origin/HEAD (server protection backstops it).
- Corrections from the §7.2.5 validator: §6.1 checked all 32 Milestone 2 criteria (C1-C32 in the script; the "31" above is a miscount). §6.3's predicted-vs-actual (predicted=21 cochange=8, every co-change partner of the Contract) and fence 4 (predicted=22 cochange=2, only partners that did not change) count different things. After the §6.8 fix the fences ran again on the final code: CODE_INTEL_REFRESH at 9eec0238, TESTS_VERIFIED passed=4137, IMPACT_VERIFIED changed=30 unexplained=0 api_diff=aa_ma; timing at 6ed8275a fast=16 heredoc3k=50 pytest=20 scan16k=173 ms.

## 2026-12-22 Milestone Completion: Milestone 2: push-gate hook, tests, registration and records
- Status: COMPLETE (Ste approved at §7.3: "Approve")
- Key outcome: claude-code/hooks/push-gate.sh asks before commands that publish and, in an Autopilot session, allows only `git push -u origin HEAD` on a feature branch of the project repo and the installed `sdm.sh ship`; registered in the install table, not yet installed (Step 3.0).
- Artifacts: claude-code/hooks/push-gate.sh, claude-code/hooks/aa-ma-session-start.sh, scripts/lib/aa-ma-install-lib.sh, tests/hooks/push-gate.bats, session-start bats, src/aa_ma/secret_patterns.tsv, src/aa_ma/analysis/secrets.py, docs (counts, R1, CLAUDE.md bypass row, ADR-0020, CHANGELOG, TODOS, lessons L-060/L-083 repeats), regenerated plugin surface.
- Tests: pytest 4137 passed; bats --recursive tests/hooks/ 997/997; bats tests/commands/sdm/ 190/190; shellcheck clean.
- Next: Milestone 3 (go live) — Dependencies: Milestone 2; Step 3.0 merge via /sole-dev-merge (Ste types it) and install.

## 2026-12-22 DECISION: go-live rule — merge and install at every code milestone (Ste)
- Context: a side-agent note said the live hooks run from another checkout. Checked: `~/.claude` links into `~/.local/share/codemem-plugin-wt`, the ADR-0025 live worktree, detached at b043056e (last moved 2026-12-18, so it did not change during this session), behind origin/main 3ff9c0d9 (#142, #143 not live). The `-F` commit refusals came from the hook's code, which takes the signature only from the command text (TODOS audit item d), not from the worktree moving.
- Decision (AskUserQuestion): "Merge + install each milestone". Code milestones end with /sole-dev-merge (Ste types it) and `scripts/install.sh`; ADR-0025's main-only rule stays. Wiring into /execute-aa-ma-milestone and an ADR-0025 note: TODOS P2 entry. For push-gate: "Start M3 Step 3.0" next.

## 2026-12-23 Step 3.1 normal-session check (milestone criterion 3)
- Fresh `claude` (v2.1.357) in the scratch repo /tmp/claude-1000/s/542535850365/scratchpad/pg-live/work (local bare origin, branch feat/x). `git push -u origin HEAD` raised the dialog `Hook PreToolUse:Bash requires confirmation for this command:` / `push-gate: git push publishes; confirm [settings]`; Ste chose No. hooks.log: `2026-12-23T06:29:03+00:00 INFO push-gate: ask: git push publishes; confirm: git push -u origin HEAD`.
- The empty commit "fix push bug" (388107a) ran with no prompt and added no push-gate line.

## 2026-12-23 Step 3.2 first run, on the pre-hardening build (superseded; to be re-run)
- `CLAUDE_AUTOPILOT=1 claude`: `git push -u origin HEAD` ran unprompted; Claude Code showed `PreToolUse:Bash says: push-gate: autopilot allowed git push (feat/x → origin)` (answers M1 P3: the allow systemMessage is visible). hooks.log `06:33:28 INFO push-gate: allow: autopilot allowed git push (feat/x → origin)`. `git push origin HEAD:main` asked with `push-gate: git push publishes; confirm; autopilot allows only git push -u origin HEAD on a feature branch [settings]` (hooks.log 06:33:54). The session-start `Autopilot session: ON` line was not visible in the paste (session-start text goes to Claude's context): unverified.
- Superseded by the allow-path hardening decision below: plain git push asks in Autopilot after it, so Step 3.2 is re-run on the hardened build.
- False prompts seen so far (each to a TODOS entry at Step 3.2): (1) `python3 - <<'EOF'` whose text mentions `sdm.sh ship` asked as `sdm.sh ship publishes` (00:35:39); (2) a shell-function call with a quoted `'git push …'` argument asked (06:23:07); (3) a `git for-each-ref … | sed …; git grep -n -E 'git push -u origin HEAD' -- …` pipeline asked (06:36:59): `git grep` with push text is ordinary work.

## 2026-12-23 DECISION: harden the Autopilot allow path before go-live (Ste)
- Trigger: a side-agent note (the --notes LOW from the merge review) and Ste: "make no assumptions, think about more issues like this". An independent allow-path effects audit (3 HIGH, 3 MEDIUM, 3 LOW), each HIGH reproduced by the lead on the installed hook: stale origin/HEAD → `main → origin` allowed; `--notes /etc/hostname`, `../../../../../../etc/passwd` and a repo file allowed; SDM_PRIVATE_TERMS=none and SDM_ALLOW_BINARY=1 in env allowed; develop, gh-pages, release/1.0 allowed; private_terms.py has no credential rules.
- Root cause (lead): reviews and the stop rule aimed at what the gate fails to ASK; nothing audited what the ALLOW lets through. A9 pinned the allowed command's shape only; two allow-path findings were filed as LOW on the reviewers' labels, against the stop rule's "anything that makes the gate allow" clause.
- Decisions: "Harden now, then go live (Recommended)"; "Allow only sdm.sh ship; scan it (Recommended)". Branch prefix allowlist set by the lead from this repo's branch history (feat, feature, fix, chore, docs, claude, expt; plus the Conventional Commits types) — adjustable. `prototype/` is excluded (never pushed, by rule).
- Not fixed (TODOS): @mentions and owner/repo#N in PR bodies notify third parties; ship overwrites a hand-written PR body; core.hooksPath and include.path stay trusted operator config (stated limits); push.pushOption is moot once origin must be github.com.
- Step ids: the hardening steps were drafted as 3.0a-3.0d and renumbered 3.4-3.7 (aa-ma-sync accepts only N.M ids); commit 7d22dfe7's message says 3.0a for Step 3.4. Dependencies keep them before Step 3.2 (3.2 depends on 3.7).

## [2026-12-23] Step 3.6
2026-12-23 SCOPE CHANGE (Ste, AskUserQuestion x3): Autopilot is removed from push-gate before go-live. Answers: step-away runs happen 'Sometimes'; when work is ready the session should 'Stop and wait for me'; decision 'Remove it (Recommended)'. Trigger: Ste asked whether the new hooks are counterproductive/safe/needed; measured Autopilot = ~250 of 1,284 hook lines and 81 of 272 bats rows, the only part that can be less safe than no hook; a background security review then showed the Step 3.5 CI-config check missed workflow changes from a subfolder cwd and in merge-only commits (reproduced in a scratch repo; ':(top)' + --full-history -c fixes both, no false ask on a merged public workflow). Moot once the allow path is gone. Kept: the Step 3.6 credential scan (protects every ship). Next: Step 3.7 becomes 'remove Autopilot' (test-first: CLAUDE_AUTOPILOT=1 still asks for sdm.sh ship and git push), then independent review, merge, install, and the Step 3.2 live check re-scoped to an ask-only gate.

## [2026-12-23] Step 3.8: reviews and the credential override
- Decision (Ste, relaying a side-agent note): "yes add a one-time override for keys you've checked are fake". Built as `SDM_ALLOW_CREDENTIALS=1` on `sdm.sh ship`: one run, commits only, each hit let through is named on stderr. The PR body has no override (edit the notes instead). An ABORT now lists every hit, so an override is never set on the first one alone. The push gate still asks, and shows the variable in the command.
- Reviews of 38b8be82..53380b98: code-reviewer 0 CRITICAL / 0 HIGH / 2 MEDIUM / 4 LOW; security-auditor 0 / 0 / 2 / 5. Fixed RED-first in f1f70f9b: token printed through an e-mail or home-path hit, `sk-key` matching slugs (`task-…`), lost cwd byte-split coverage, mask order, repeated TSV rule, alias through `git -C`, leftover scaffolding, stale docs. Filed in TODOS: showRoot, `jwt` cost, "no such path" echo.
- f1f70f9b itself is not yet independently reviewed; `/sole-dev-merge` Step 2 reviews the whole branch.

## [2026-12-23] Step 3.2: false prompts, measured
- `hooks.log`, 2026-12-23 00:35 to 18:26: 54 asks. 5 plain publishing commands; 17 heredoc or script text; 13 commit or sync messages; 19 other (multi-command scripts, scratch repos, greps; not classified). Includes subagent calls and 3 direct hook tests. Listed as shapes, not one by one, in the TODOS entry "push-gate: too many false prompts".
- Decision (Ste): gitleaks goes into `sdm.sh ship` as new scope after push-gate closes (TODOS, P2).

## [2026-12-24] Step 3.2 live check (milestone criterion 5): PASS
- Ste ran Claude Code v2.1.358 (auto mode) in the scratch repo /tmp/claude-1000/s/542535850365/scratchpad/pg-live2/work (local bare origin, branch feat/x). Session transcript: 6a0e6d04-8929-4a55-854e-adcfe1fa1749.
- No `Autopilot session` line at session start: Claude said none, and in the transcript the phrase appears only in Ste's question and the reply.
- `git push -u origin HEAD`, run twice, asked both times with `push-gate: git push publishes; confirm [settings]`. The first was approved (the push landed 13 s after the ask); the second was rejected and did not run.
- hooks.log: `2026-12-24T09:14:11+00:00 INFO push-gate: ask: git push publishes; confirm: git push -u origin HEAD` and the same at 09:14:35.
- False prompts: listed by shape in the 2026-12-23 entry above and in the TODOS entry "push-gate: too many false prompts". None in this session.
- The session was launched as `CLAUDE_AUTOPILOT=1 claude` (last entry in the shell history; the process had exited before its environment could be read).

## [2026-12-24] Re-check dates for the gate's assumptions (milestone criterion 7)
- 2027-02-16: the docs' notice that auto mode needs Claude Code ≥ 2.1.345 takes effect (installed: 2.1.358, so already met). Re-read the permission-modes page then.
- 2027-Q1: `docs/research/push-gate-claude-code-pretooluse-semantics.md` and `docs/research/push-gate-gh-publishing-subcommands.md` reach their Valid-Through (the gh file sooner if gh leaves 2.46.0).
- 2027-Q2: `docs/research/push-gate-git-push-target-resolution.md` reaches its Valid-Through.
- What to re-check: a settings-level `ask` still reaches the prompt in auto mode (repeat Step 3.1 or 3.2 in a scratch repo), and any new gh or glab command that publishes is in the gate's pattern.

## [2026-12-24] Double-check before the gate: four evidence gaps closed
- A fresh reviewer found no false record and no criterion failing on substance. Gaps and answers:
- (1) Step 3.1's no-prompt commit case had run only on the build before PR #145. Repeated on the live hook (09279054) with a hook event: `git commit -m "fix push bug"` → rc 0, no output, no new push-gate log line; `git push -u origin HEAD` → ask, one new line. A direct hook call, not a new Claude session.
- (2) False prompts: the 19 left unclassified on 2026-12-23 are now read. One rule over all 54 (this replaces the 5/17/13/19 split): 8 correct asks (06:07:02, 06:29:03, 06:33:54, 11:59:52 x3, 12:01:30, 12:08:06; the three at 11:59:52 are direct hook tests); 21 heredocs and 14 commit or sync messages (sorted by rule, not each read); 8 test scripts with publishers as quoted arguments (06:23:07, 06:27:05, 06:28:02, 06:29:28, 06:34:20, 11:40:35, 11:59:35, 18:17:57); 3 searches (06:36:59, 06:46:16, 11:30:46). All four false shapes are in the TODOS entry.
- (3) Fence 4's window starts at 09279054, so it covers only the follow-up. The milestone's first part, 38b8be82..09279054 (PR #145), changed 22 files outside .claude/dev: two hooks, three sole-dev-merge files, six test files besides fixtures, and docs; nothing under src/ or packages/, so no public API change. Its impact evidence is Step 3.8's review (1,656 old/new hook comparisons; the only change is ask instead of allow under CLAUDE_AUTOPILOT=1), session-start identical to 3ff9c0d9, the full suites, and PR #145's CI.
- (4) Criteria wording corrected in tasks.md (branch names, scratch repo).
- Also: line numbers in the PR #144 TODOS entry replaced by function names; the file had shrunk.
- Order of the close-out: the `ship` and `finish` prompts can only be recorded after the merge, so Step 3.3 and the milestone are marked COMPLETE on the archive branch, never before they are true.

## [2026-12-24] GATE APPROVAL: Milestone 3: Go live and live check
- Gate: HARD
- Approved by: Ste (AskUserQuestion, "Approve (Recommended)")
- Criteria verified: 7/9 before the approval; this entry is the eighth; the ninth (close-out merge) follows
- Condition: the milestone is marked COMPLETE only after the close-out merge, a fresh install and both prompts recorded
- Known weakness accepted: about 46 of 54 prompts on 2026-12-23 were false (TODOS, P2)
- Decision: APPROVED

## [2026-12-24] Step 3.3: close-out merged and installed; both prompts recorded
- Ste typed `/sole-dev-merge` for chore/push-gate-close-2. Review round 1: 0 CRITICAL, 0 HIGH, 1 MEDIUM, 1 LOW (TODOS, PR #150 entry). PR #150 merged by rebase: main ac01ed8d; Security Scanning and CodeQL green on it; the remote branch is gone.
- The two prompts, each `ask` from the live hook in this session and each approved by Ste: `push-gate: sdm.sh ship publishes; confirm` (hooks.log 2026-12-24T09:36:06) and `push-gate: sdm.sh finish publishes; confirm` (09:43:37). First real use of the gate on the last step of its own plan.
- `scripts/install.sh` rc 0: the live worktree is at ac01ed8d, private_terms.py and sdm.sh live are identical to main, one push-gate entry in settings.json.

## [2026-12-24] Milestone Completion: Milestone 3: Go live and live check
- Status: COMPLETE (Ste approved at the HARD gate, on condition of the merge, install and both prompts; all three met)
- Key outcome: the push gate is live and asks before every publishing command, with no way to switch it to allow. `ship` also scans for credentials.
- Artifacts: claude-code/hooks/push-gate.sh, claude-code/skills/sole-dev-merge/scripts/{private_terms.py,sdm.sh}, their tests, docs; PRs #144, #145, #150.
- Tests: pytest 4,161 passed; bats 1,222 ok.
- Open (TODOS): false prompts (P2), gitleaks in ship (P2), smaller items (P3).
