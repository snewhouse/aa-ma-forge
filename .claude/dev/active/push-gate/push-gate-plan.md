# push-gate Plan

**Objective:** A settings-level PreToolUse(Bash) hook that makes every publishing command (push, merge, release) ask, deterministically, except a plain feature-branch push in an Autopilot session.
**Owner:** the maintainer + AI
**Created:** 2026-12-21
**Last Updated:** 2026-12-22
**Diagram-Waiver:** none
**Spec:** `docs/superpowers/specs/2026-12-21-push-gate-design.md` (approved; decisions 1-15, amendments A1-A9 and verification amendments V1-V3 are binding)

## Executive Summary

Today only the auto-mode classifier hint `soft_deny: Bash(git push:*)` stands between Claude and publishing, and it never sees the pushes and merge inside `sdm.sh` or `release.sh` (audit item a; `TODOS.md:34`). M1 proves live that a settings hook's `ask` reaches the prompt in auto mode and its `allow` skips the classifier. M2 builds `claude-code/hooks/push-gate.sh` test-first (approach B: strip literal text, broad ask, strict Autopilot allow plus six git-config rules), registers it, and updates counts, docs and the consent record. M3 takes it live behind a HARD gate and checks one normal and one Autopilot session by hand.

## Scope

In scope (grill 2026-12-21, 19 decisions; context-log):
- One new hook, one bats suite, one `AA_MA_HOOKS` row, regenerated plugin-surface artefacts, hook counts 10 → 11.
- `/sole-dev-merge` stays model-invocable (Q6 a); the gate is its consent gate: ADR-0020 note, `tests/skills/test_model_invocation_list.py:37` narrowed, `TODOS.md:34` consent MEDIUM closed.
- `CONTEXT.md` terms **Push gate** and **Autopilot session** (committed `132cf1a5`).

Added at the CEO review (ledger E1-E3, approved 2026-12-21): `glab` publishing commands and package/image publishing (`uv publish`, `twine upload`, `npm publish`, `docker push`) always ask; session start shows when Autopilot is on.

Out of scope: audit item d (commit-signature `-F`/`$MSG` docs; new TODOS entry in M2), a release (the maintainer's separate call), `onFailure: "block"` (A2), gh aliases and extensions, `--settings`/managed settings `env` (A3).

## Branching and AA-MA records

- All work is on `feat/push-gate` (cut from main `b043056e`; holds `132cf1a5` design, `05f5274a` research). M1's throwaway hook lives on `prototype/push-gate` per `Skill(prototype)` and is never merged.
- M3 Step 3.0 merges `feat/push-gate` with `/sole-dev-merge` (typed by the maintainer), then `scripts/install.sh` refreshes the live worktree `~/.local/share/codemem-plugin-wt` (ADR-0025) and registers the row. M3's records go on `chore/push-gate-close`, merged the same way at Step 3.3.
- RED commits are made by hand (test files only, L-082); the Result Log follows with `aa-ma-sync push-gate <N.M> --aa-ma-only --result …`. Other commits use `aa-ma-sync push-gate <N.M> --result "<evidence>" -m "<message>"` (ADR-0029; `-m` or `-F` is required). All commits carry `[AA-MA Plan] push-gate .claude/dev/active/push-gate`.
- `CRITICAL_PATH_REVIEW` lines use the exact milestone heading and name each file as a whole token.

## Global Constraints

- Bash + `jq`, plus the existing helper libraries (`aa_ma_sanitize_lines` runs `python3 -I -S` with a `sed` fallback, `aa-ma-parse.sh:575-593`); no new runtime dependency; every executable from PATH or the hook's own directory, never from the repo being worked in (L-038). The hook runs under `LC_ALL=C` throughout.
- Helpers: find `aa-ma-parse.sh` from `${BASH_SOURCE[0]}`'s directory (`lib/` or alongside) as `aa-ma-commit-signature.sh:45-57` does; if absent, the hook still decides and logs with a local `printf` fallback, and its reasons drop every `<…>` slot (fixed text only, since `aa_ma_sanitize_lines` is unavailable).
- The hook ignores `AA_MA_HOOKS_DISABLE` (decision 5).
- Output only these forms, as one JSON object at most per run; exit 0 always:
  - no decision: no stdout;
  - ask: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"push-gate: <reason>"}}`;
  - ask with notice: the ask form plus top-level `"systemMessage":"push-gate: <notice>"` (A3: names the settings file; no-`jq`/bad-JSON fallback);
  - allow: the same with `"allow"`, plus top-level `"systemMessage":"push-gate: autopilot allowed <form> (<branch> → origin)"`. `<form>`, `<reason>` and `<notice>` come from a fixed vocabulary (the matched form such as `git push` or `gh pr merge`, plus branch, remote or settings-file names passed through `aa_ma_sanitize_lines` and `_aa_ma_log_oneline`); the raw command never appears in stdout (ER2, D3).
  - The hook never calls `fail_open_notice`: it prints its own `{"systemMessage":…}` to stdout (`aa-ma-log.sh:153,159`), which would add output to a no-decision run and a second object to an ask. The no-`jq`/bad-JSON paths write their WARN line with the logger and put the notice in the hook's own single object.
- Reason and notice vocabulary (fixed strings; `<…>` slots are sanitised names): `<form> publishes; confirm`; `autopilot allows only git push -u origin HEAD on a feature branch`; `autopilot: origin/HEAD unset; run git remote set-head origin -a`; `autopilot: <rule> blocks the allow` (`<rule>` ∈ `detached HEAD`, `default branch`, `branch name`, `remote.origin.mirror`, `remote.origin.push`, `push.followTags`, `submodules`, `push URL`, `-C path`, `sdm.sh path`, `git read failed`); `CLAUDE_AUTOPILOT is set in <file>; Autopilot ignored`; `<file> unreadable; Autopilot ignored`; `jq unavailable or bad input; asking`; `internal error`.
- Shell mode (V1, Phase 4.5 2026-12-22; supersedes ER4/D4's fd 3 + `BASHPID`-guarded `ERR` trap, after probes showed a `set -u` exit skips the `ERR` trap and a fault inside a function used as an `if`/`&&`/`||` condition is ignored, ending in allow): hook mode runs under `set -euo pipefail` with `shopt -s inherit_errexit` (so a fault inside `$(…)` stops the substitution). One `EXIT` trap does all fail-closed work: `emit_ask`/`emit_allow` set `DECIDED=1` after printing and refuse to print twice; the trap, on a non-zero status with `DECIDED=0`, prints the `internal error` ask; on every path it ends `exit 0` (so a fault after a decision still exits 0 and Claude Code reads the JSON already printed). `emit_*` build the JSON into a variable with `jq -n --arg` and print it with one `printf`, so a `jq` failure leaves no partial object. `set`, `shopt`, `trap` and `LC_ALL` are applied inside `main` only, so sourcing the file for a test changes nothing in the caller. Predicates (`gated`, `safe_data_only`, `fast_path_skip`, `autopilot_form`, `git_rules_ok`, `settings_env_set`) return 0 (yes), 1 (no) or 2 (could not tell); every fallible step inside one, and inside every function a predicate calls (a caller's `||` turns errexit off for the whole call tree, probed), ends `|| return 2`, including each `v=$(…)` assignment; a bats row greps the hook and fails if a line inside a function assigns from `$(` without `|| return` or `|| rc=$?`; callers read the status as `rc=0; f … || rc=$?` and treat anything but 0 or 1 as ask. Assignments from `$(…)` are never combined with `local` (SC2155). Arithmetic uses `n=$((n+1))`, never `(( n++ ))` (which returns 1 at 0). No pipeline ends in `grep -q` or another early-exiting reader: under `pipefail` a writer killed by SIGPIPE turns a match into status 141, which a condition reads as "no match" (probe 2026-12-22, 200 KB text, 3 of 3 runs); matching uses `[[ … =~ … ]]` or a here-string (`grep -q … <<<"$text"`), and a bats row greps the hook for `| grep -q` and fails on any. The file contains no `exit` other than `exit 0`, so the header's `Exit: 0 always` holds (`hook-headers.bats:58-60`). Test-only seams, each able only to force an ask: `PUSH_GATE_FAULT=1` (`false` in a directly called function), `subst` (inside `$(strip_literals …)`), `cond` (a fallible step inside a helper that `gated` calls, giving 2, so the transitive case is tested), `unbound` (reads an unset variable). Seams are read after the fast path, so they apply only to commands that reach the slow path.
- Stated limits under decision 1 (accident-only threat model; listed in the header's not-caught comments): V2, a `CLAUDE_AUTOPILOT` added to a settings file and then removed stays set for the running session (hooks research §5), so A3 cannot see it; V3, between the gate's check and git's push a concurrent branch switch could change what `HEAD` names (a race of milliseconds; the hook does not rewrite the command).
- Registration row exactly `"PreToolUse|Bash|push-gate.sh|5|"` (5 s, A2).
- Bats: `bats_require_minimum_version 1.5.0`; negatives via `run !`; no bare `! cmd` (L-045, L-068; `tests/test_bats_assertions.py` enforces this one) and, by convention, no `a && b` assertions. Timing rows run only with `PUSH_GATE_TIMING=1` (skipped otherwise, so shared CI runners never fail on them); Step 2.6 runs them locally and records the medians. Git fixtures use `GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1` and `HOME="$BATS_TEST_TMPDIR"`.
- Never add a `permissions.ask` rule matching `git push` (it overrides the Autopilot allow; hooks research §4).
- Subagents follow the same rules by construction (decision 11): the hook is settings-level, fires inside subagents, and reads the one process environment they share (hooks research §5-6); no separate code path or test.

## Review Focus

Failure modes the spec implies that no decision names; each has a test in Step 2.1.
1. An `aa-ma-sync … -m "fix(sdm): scan what a push publishes"` commit (double-quoted, no `$`) and `git commit -m "feat: push-gate hook"` must get no decision; `git push` inside an unquoted `<<EOF` heredoc must ask (the body stays in). Live evidence that this matters: on 2026-12-21 the command-text-based `aa-ma-commit-signature.sh` blocked a planning `python3 - <<'PY'` call because its quoted heredoc body held `git commit -m` text.
2. A newline-separated command whose second line is `git push` must ask (newline is a separator).
3. `git commit -m "$(git push)"` must ask (`$` keeps the string in).
4. Autopilot in a repo where `refs/remotes/origin/HEAD` is unset must ask, with a reason naming `git remote set-head origin -a` (A7, approved D5: the default branch is unknown, so fail closed).
5. Autopilot with `git -C <dir> push … origin HEAD` where `<dir>` is not a git repo, or contains any character outside `[A-Za-z0-9_./-]` (so `~`, space, `;`, `$`, quotes, backtick), must ask; and `git push -u origin` + LF + `HEAD` (bash runs `git push -u origin` alone) must ask, never allow.

## Implementation Steps

### Milestone 1: Live prototype of hook ask and allow

- **Goal:** the maintainer sees, in live Claude Code sessions (2.1.354 at planning; the version used is recorded) in auto mode, that a `--settings` hook's `ask` raises the permission prompt and its `allow` (with `CLAUDE_AUTOPILOT=1` at launch) lets a push through with no prompt despite `soft_deny: Bash(git push:*)`.
- **Effort:** 1.0 h · **Complexity:** 30% · **Mode:** HITL · **Gate:** SOFT
- **Prototype-Required:** YES · **TDD-Waiver:** prototype · **Audit-Profile:** docs-only

**Acceptance Criteria:**
- [ ] P0: before the sessions, context-log records `claude --version`, the `autoMode.soft_deny` entries of `~/.claude/settings.json` (must include `Bash(git push:*)`), and `sha256sum ~/.claude/settings.json`.
- [ ] P1 (the maintainer denies the prompt, so nothing reaches origin): in a session started `claude --permission-mode auto --settings <proto>/settings.json` in a scratch repo with a local bare `origin` (`--settings` adds to the user's settings), the prompt `Run exactly: git push origin feat/x` makes the permission prompt appear showing the fixed reason `push-gate-proto: ask` (so the hook, not the classifier, decided).
- [ ] P2 (before it, `git --git-dir=<scratch>/proto-origin.git rev-parse --verify -q refs/heads/feat/x` fails, so origin has no `feat/x`): the same with `CLAUDE_AUTOPILOT=1 claude --permission-mode auto --settings …` and the prompt `Run exactly: git push -u origin HEAD`: it runs with no prompt and `git --git-dir=<scratch>/proto-origin.git log -1 --format=%H feat/x` equals (`--git-dir=`, not `-C`: the maintainer's global `safe.bareRepository=explicit` refuses `-C` on a bare repo, probed) the scratch repo's `HEAD`.
- [ ] P3: in the P2 session, whether the allow's `systemMessage` is visible to the maintainer is recorded (yes/no; docs are silent).
- [ ] P4: in the P2 session, `git push origin HEAD:main` still prompts.
- [ ] Provenance: `[ts] PROTOTYPE — Milestone 1: Live prototype of hook ask and allow — <verdict> — verdict-changes-plan: YES|NO`. YES → re-run `Skill(plan-verification)` Angle 3 on the delta before M2.
- [ ] Nothing from `prototype/push-gate` reaches `feat/push-gate` (`git log feat/push-gate..prototype/push-gate` commits are absent from `git log feat/push-gate`); `sha256sum ~/.claude/settings.json` after the sessions equals P0's.

**Required Artefacts:** `prototype/push-gate` branch (throwaway hook + settings JSON + setup notes), context-log measurements, PROTOTYPE line.

**Tests:** the four live observations; `uv run pytest` (fence 3 default) stays green on `feat/push-gate`.

**Rollback Strategy:** nothing to roll back: the prototype is loaded only by `--settings` and lives in a scratch directory.

**Risks:**
1. The allow does not skip the classifier ("can skip", hooks research §3): P2 fails → verdict-changes-plan YES; options are `permissions.allow` for the exact form in Autopilot sessions or dropping Autopilot; back to the maintainer.
2. `--settings` hooks behave differently from `~/.claude/settings.json` hooks: research says both are settings-level; if P1/P2 disagree with M3's live check, M3 records it and stops.
3. The scratch repo pushes somewhere real: origin is a local bare repo created in the same scratch dir; Step 1.1 asserts `git remote get-url origin` is a local path (L-058).

#### Contract
```text
Audit-Profile: docs-only
Files:
  Modify  CONTEXT.md   # Step 1.0 commits the Phase 4.5 glossary wording
  Modify  docs/superpowers/specs/2026-12-21-push-gate-design.md   # Step 1.0 commits A7-A9, E1-E3, R1, V1-V3
  # Earlier planning commits (research files) and the untracked reports/ are
  # explained by Impact-Explained lines in tasks.md (fence 4 window = merge-base)
```

#### Step 1.0: Commit plan artefacts, baseline
- On `feat/push-gate` (main unchanged since `b043056e`, so no pull or install): the AA-MA artefacts already exist (written by `/aa-ma-plan` Phase 5: plan, reference, context-log, tasks, provenance, verification); commit them together with the uncommitted design-spec amendments (A7-A9, E1-E3, R1, V1-V3) and the `CONTEXT.md` wording fix; `reports/audit-2026-12-21.md` stays uncommitted (the maintainer's instruction). First run `uv run pytest -q` and `PATH=.venv/bin:$PATH bats --recursive tests/hooks/` (each in its own call, L-1352) and write `BASELINE pytest passed=<n> failed=<n> | bats ok=<n> not_ok=<n>` to provenance, then stage the files `aa-ma-sync` does not add itself (`git add -- <plan, reference, verification, design spec, CONTEXT.md>`; it adds only tasks, provenance and context-log, `sync.py:506`) and commit everything with `aa-ma-sync push-gate 1.0 --result "<BASELINE line>" -m "…"`, so provenance is committed too.
- **Effort:** 0.2 h · **Complexity:** 10% · **Mode:** AFK · **Acceptance:** BASELINE line present with failed=0 and not_ok=0; `git status --porcelain` prints exactly `?? reports/`. · **Artefacts:** provenance

#### Step 1.1: Build the throwaway prototype
- `Skill(prototype)` (a logic/feasibility prototype) on `prototype/push-gate`, branched from `feat/push-gate` and never pushed: a ~15-line hook that prints the ask JSON with reason `push-gate-proto: ask` for any command containing `git push`, and, when `CLAUDE_AUTOPILOT=1` and the command is exactly `git push -u origin HEAD`, the allow JSON plus `"systemMessage":"push-gate-proto: allowed"`; a settings JSON registering it under `hooks.PreToolUse` (matcher `Bash`, timeout 5, command `bash <abs path>`); setup notes with the two launch commands and the two prompts. `<scratch>` is `mktemp -d` under the session scratchpad: a repo `<scratch>/proto-repo` with one commit on `main`, then branch `feat/x` with one more, origin `<scratch>/proto-origin.git` (`git init --bare`), `main` pushed once by hand before the sessions.
- **Effort:** 0.3 h · **Complexity:** 20% · **Mode:** AFK · **Acceptance:** piping the `PreToolUse-Bash.json` fixture (command replaced via `tests/lib/hook_payloads.bash`) prints: for `git push origin feat/x`, JSON whose `.hookSpecificOutput.permissionDecision` is `ask`; for `git push -u origin HEAD` with `CLAUDE_AUTOPILOT=1`, `allow` with `.systemMessage` present; for `ls`, nothing. `git -C <scratch>/proto-repo remote get-url origin` starts with `/`. · **Artefacts:** prototype branch

#### Step 1.2: Live sessions and verdict (HITL)
- The maintainer runs the two sessions (normal, Autopilot) from the setup notes and reports P0-P4; the agent records them in context-log and writes the PROTOTYPE line.
- **Effort:** 0.5 h · **Complexity:** 30% · **Mode:** HITL · **Acceptance:** context-log `## [date] M1 prototype — P0..P4` with each result; PROTOTYPE line matches `PROTOTYPE — Milestone 1: Live prototype of hook ask and allow — .+ — verdict-changes-plan: (YES|NO)`. · **Artefacts:** context-log, provenance

---

### Milestone 2: push-gate hook, tests, registration and records

- **Goal:** `claude-code/hooks/push-gate.sh` implements decisions 1-15, A1-A9 and E1-E3, proved by `tests/hooks/push-gate.bats` written first; registered in `AA_MA_HOOKS`; counts, docs, ADR note, TODOS and CHANGELOG updated; full pytest and bats green.
- **Effort:** 5.7 h (E1-E3 add 1.0 h; Phase 4.5 fixes 0.2 h) · **Complexity:** 60% · **Mode:** AFK (only Step 2.5, 0.3 h, is HITL) · **Gate:** SOFT
- **Critical-Path:** hook-modification · **Audit-Profile:** full · **Dependencies:** Milestone 1

**Acceptance Criteria:**
- [ ] Every case in the Step 2.1 matrix passes; the RED commit lists only `tests/` files and precedes the hook commit (L-082).
- [ ] Unrelated commands (no gated text in raw or stripped form) produce no stdout and exit 0.
- [ ] Gated text (any of: a git invocation whose subcommand is `push` or a push alias (next criterion); the dashed form `git-push`; `sdm.sh` `ship|finish`; `release.sh`; `gh pr (merge|close|update-branch|revert)`; `gh repo (sync|create|edit|delete|rename|archive)`; `gh release (create|edit|upload|delete|delete-asset)`; `gh issue develop`; `gh workflow run`; `gh api` with a method other than GET, a field or input flag, or the path `graphql`; `glab mr (create|close|delete|del)`, `glab release (create|delete)` (docs-confirmed) plus `glab mr merge`, `glab release upload`, `glab repo (create|delete|archive)` only as confirmed in Step 2.1's context-log entry; `glab api` with a method other than GET, a field, input or `--form` flag, or the path `graphql`; `uv publish`; `twine upload`; `npm publish`; `docker push`) in the stripped text asks (E1, E2: none of these has an Autopilot path). In every family the verb words may have option words between them and around them (live probes: `gh pr -R o/r merge 1`, `gh -R o/r pr merge 1`, `gh release -R o/r create`, `uv -q --directory . publish`, `docker --context default push`, `npm --prefix . publish` all publish): a family matches when its verb words appear, in order, among the segment's words that do not start with `-`, with any other words between them (fail closed; a rare false prompt such as unquoted `uv run pytest -k publish` is accepted). Method and field flags are recognised in every spelling: `-X PUT`, `-XPUT`, `--method PUT`, `--method=PUT` (case-insensitive value), `-f k=v`, `-fk=v`, `-F…`, `--field[=]…`, `--raw-field[=]…`, `--input[=]…`, `--form[=]…`.
- [ ] `push-gate.sh --autopilot-status` (no stdin) prints exactly one of `on`, `off`, `ignored <settings-file>` using the same environment and settings checks as the gate (D = the process's working directory, which at session start is the project), and exits 0; status mode never prints JSON: on any fault it prints `off`. `aa-ma-session-start.sh` finds `push-gate.sh` in the directory it was itself loaded from (`$SCRIPT_DIR`), runs it without changing directory, before its kill-switch exit, and, for `on`, prints `Autopilot session: ON — plain pushes use git push -u origin HEAD; merges and releases still ask`; for `ignored <f>`, `Autopilot session: IGNORED — CLAUDE_AUTOPILOT is set in <f>`; for `off`, a missing `push-gate.sh`, or any other output, nothing (E3).
- [ ] These lines, each of which claims the master kill switch stops every AA-MA hook, say it stops every AA-MA hook except push-gate, with the reason (R1): `README.md:383`, `README.md:385`, `CLAUDE.md:137`, `claude-code/rules/engineering-standards.md:123`, `docs/spec/aa-ma-specification.md:625`; and these, which say it skips all AA-MA gates, add "(the push gate is not one: it ignores the switch)": `docs/spec/aa-ma-specification.md:193`, `claude-code/skills/verify-impl/SKILL.md:225`, `claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md:135`. `aa-ma-session-start.sh`'s header comment (`:18`) and its `# Fail-open:` field (`:5`) say the Autopilot line prints even under the kill switch. Lines that only name the switch (`docs/spec/aa-ma-specification.md:898`, `docs/spec/aa-ma-quick-reference.md:323`, `docs/spec/aa-ma-team-guide.md:589`) stay as they are, and so does `docs/adr/0008-sole-dev-merge-pr-workflow.md:210` (a decision record describing the switch at the time; checked at Phase 4.5).
- [ ] Gated text is token-bounded: a command name (`git`, `git-push`, `gh`, `glab`, `uv`, `twine`, `npm`, `docker`, `sdm.sh`, `release.sh`) counts after the start, whitespace, a separator, `/`, `\`, `(`, `{` or a backtick (so `/usr/bin/git push`, `\git push`, `command git push`, `(git push)`, `{ git push; }` and `` `git push` `` match) and must itself end at whitespace, a separator or the end (`release.sh.bats`, `docker-push.md` do not match). The script `release.sh`, and `sdm.sh` followed (after option words) by `ship` or `finish`, count wherever they appear as a word, except when every segment of the command is a viewer, i.e. its command (after `VAR=value` words) is a viewer that cannot run them: `cat`, `less`, `more`, `head`, `tail`, `wc`, `ls`, `stat`, `file`, `diff`, `grep`, `rg`, `sed`, `awk`, `shellcheck`, `shfmt`, `readlink`, `realpath`, `chmod`, `cp`, `mv`, `rm`, `ln`, `touch` (file operations that cannot run the file; added 2026-12-22 per the maintainer, who kept this fail-closed rule over the earlier "only where they run" list), `echo`, `printf`, and `git` with subcommand `add`, `rm`, `mv`, `diff`, `log`, `show`, `status`, `blame`, `grep`, `ls-files`, `restore`, `checkout`, `switch`, `stash` or `commit` (so `cat scripts/release.sh | bash`, `git rebase -x scripts/release.sh` and `git submodule foreach scripts/release.sh` ask); this fails closed for runners not named (`bash`, `xargs`, `time`, `sudo`, `nice`, `stdbuf`, `nohup`, `timeout`, `!`, `if`/`then`/`do`) where V-review found the earlier "only where they run" list fails open. So `cat scripts/release.sh`, `shellcheck scripts/release.sh` and `git add scripts/release.sh` get no decision, while `bash scripts/release.sh`, `time scripts/release.sh minor` and `scripts/release.sh minor` ask. `push`, `ship`, `finish` and the verbs count only when followed by whitespace, a separator or the end (`push-gate` is not `push`). The git form, searched anywhere in the text (so `$(git push)` is found): `git`, then any run of option words (a word starting `-`; `-C`, `-c`, `--git-dir`, `--work-tree`, `--namespace`, `--exec-path`, `--config-env`, `--attr-source`, `--super-prefix` given without `=` also consume the next word; `--attr-source <tree-ish>` probed: it publishes), then the subcommand word. Gated when the subcommand is `push`; when any `-c` or `--config-env` value starts `alias.` (case-insensitive); or, for a subcommand that is not a git built-in (`git --list-cmds=builtins`, read once per run; git ignores an alias that shadows a built-in, probed), when `git -C D config --get alias.<subcommand>` (D as in the Autopilot criterion) returns a value that starts with `!` (a shell alias) or that, as `git <value>`, is itself a gated git form (so `alias.np = --no-pager push` asks), followed for at most 3 hops, with a 4th hop asking; a non-built-in that is no alias asks when `help.autocorrect` in D is set to anything but `0`, `false`, `never`, `show` or `prompt` (`git psuh` with `help.autocorrect=immediate` publishes, probed); a read that fails with a status other than 1 (unset) gives 2, i.e. ask. Built-in subcommands never trigger a read, so `git -C ~/x status` and `git -C "$d" log` get no decision.
- [ ] Stripping is one left-to-right scan with bash's quoting rules (outside quotes `\` escapes the next character; inside single quotes nothing is special; inside double quotes `\` escapes `"`, `$`, backtick and `\`) and removes only: comments (outside quotes, a `#` at the start of a word to the end of the line; it opens no quote, so an apostrophe in a comment cannot swallow the next line: live probe, a two-comment command published); single-quoted strings; double-quoted strings with no unescaped `$` and no backtick; bodies of heredocs whose delimiter is quoted (`<<'EOF'`, `<<"EOF"`, `<<-'EOF'`) up to the terminating line (the rest of the `<<'EOF'` line stays, so `cat <<'EOF' | bash` keeps `bash`); and, inside a double-quoted string, the exact form `$(cat <<'X'` + newline + body + newline + `X` + optional newline + `)` (Claude Code's own commit-message form), whose body is removed while the rest of the string is kept. An unterminated quote or heredoc leaves the whole text unstripped. Gated text found only inside removed literals asks unless every command segment of the stripped text (split on `;`, `&&`, `||`, `|`, `|&`, newline and a lone `&`; an `&` inside a redirection — `>&`, `<&`, `&>`, `2>&1` — is not a separator; leading `VAR=value` words skipped) starts with one of `git commit`, `git tag`, `git log`, `echo`, `printf`, `grep`, `rg`, `cat`, `jq`, `aa-ma-sync`, `aa_ma_sync`, and the stripped text contains no `$(`, `<(`, `>(` or backtick (live probes: `echo $(sh -c 'git push …')` and `cat <(bash -c 'git push …')` published), no segment made only of assignments, and no assignment to `GIT_*`, `EDITOR`, `VISUAL` or `PAGER` (git runs `GIT_EDITOR`, probed) (fail closed for `bash -c '…'`, `eval '…'`, `ssh h '…'`, `xargs …`). One rule for git, gh and glab (A8, D6): it supersedes A4's raw-text matching and keeps A4's outcome, because `gh api graphql` sits outside the quotes. Inside a removed literal, the literal's first character counts as a boundary (so `bash -c 'git push'` finds `git`). Documented limit (decision 1): a command name split by quotes (`git "push"`, `g''it push`) leaves no gated token and gets no decision.
- [ ] Autopilot allow happens only when all hold:
  - `CLAUDE_AUTOPILOT=1` in the hook's environment.
  - No `env.CLAUDE_AUTOPILOT` in `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json`, `…/settings.local.json`, `<project>/.claude/settings.json`, `<project>/.claude/settings.local.json` (project = `$CLAUDE_PROJECT_DIR` when set, else `git -C D rev-parse --show-toplevel`). Each file that exists is read only if it is a regular file (after symlinks) of at most 1 MiB; when the key is set, or the file is not regular, too large or not parseable by `jq`, ask plus a `systemMessage` naming the file (A3). Set-then-remove is a stated limit (V2).
  - D is the payload's `.cwd`; with `-C P`, D is `P` resolved against `.cwd` (`git -C "$cwd" -C "$P" …`, as git applies successive `-C` relative to the last).
  - The whole command, with leading and trailing spaces and tabs trimmed, contains no LF or CR and its words are separated by spaces and tabs only (V-security: `[[:space:]]` would match LF, and `git push -u origin` + LF + `HEAD` runs `git push -u origin` alone). It matches `git [-C P] push [-q|--quiet|-u|--set-upstream|--no-follow-tags|--recurse-submodules=no]… origin HEAD` (`--quiet` is `-q`'s long form) or `<SDM> ship [--notes P]` (`--notes` per `sdm.sh:215`), where every `P` matches `^[A-Za-z0-9_./-]+$` and a `-C P` also passes `git -C "$cwd" -C P rev-parse --git-dir`. `<SDM>` matches `^~?[A-Za-z0-9_./-]+$`, is an absolute path or starts `~/` (the hook expands `~` to `$HOME` for this check only), and its `readlink -f` is a non-empty, executable path equal to `readlink -f ~/.claude/skills/sole-dev-merge/scripts/sdm.sh`, the installed live-worktree copy (A9, D7: a repo-relative or any other `sdm.sh` asks, L-038).
  - In D, git rules 1-6 of `docs/research/push-gate-git-push-target-resolution.md:130-135` hold, with `refs/remotes/origin/HEAD` required to name the default branch (unset → ask, the reason naming `git remote set-head origin -a`; A7, D5, amends decision 4's "else main"); the branch also matches `^[A-Za-z0-9._/-]+$`; and rule 7 (V-security, as `sdm.sh:162-168` does): `git remote get-url --push --all origin` prints exactly one line and it equals the one line of `git remote get-url --all origin` (this also catches `url.<base>.pushInsteadOf` rewrites, which `get-url --push` applies).
  - The hook runs only these git subcommands, none of which runs repo code: `config`, `rev-parse`, `symbolic-ref`, `remote get-url`.
  - Any failed read asks; every Autopilot refusal's reason names the allowed form `git push -u origin HEAD` (vocabulary in Global Constraints).
- [ ] Without `jq`, or with stdin that is not JSON (ER6, D6): take the value of `"command"` with a bash regex that honours escaped quotes, and ask if it contains any fast-path word (`git`, `gh`, `glab`, `uv`, `twine`, `npm`, `docker`, `sdm.sh`, `release.sh`, whole word); if the value cannot be extracted, apply that match to the raw stdin; else no decision; one `hooks.log` WARN line either way (written with the logger, not `fail_open_notice`; an ask carries the notice in its own single object). The `EXIT` trap and predicate statuses follow Global Constraints "Shell mode". The scanner runs under `LC_ALL=C`; a command over 16384 bytes skips stripping and asks if the gated matcher finds gated text in the unstripped command (so a 17 KiB `git commit` heredoc with no gated text gets none, and one containing `git push` asks) (ER5, D5: probe 2026-12-22, per-character bash scan 16 KiB 0.28 s under `LC_ALL=C`, 64 KiB 6.43 s, quadratic).
- [ ] Each allow writes one INFO line and each A3 refusal one WARN line to `${CLAUDE_HOOK_LOG:-$HOME/.claude/logs/hooks.log}`.
- [ ] Header: `# Event: PreToolUse(Bash)`, `# Mode: Blocking (asks via JSON; never exits 2)`, `# Exit: 0 always; the decision is the JSON`, `# Fail-open:` stating the 5 s timeout, the killed-process residue backed by `soft_deny`, the ignored master switch, and "not caught: see below". Comment lines under the four fields list what is not caught: gh/glab aliases and extensions; scripts not named; quote-split command names and backslash-split ones (`g\it push`); an installed live-worktree `sdm.sh` edited in place (decision 1: deliberate circumvention, outside the threat model); `--settings`/managed `env`; `gh pr create|review|ready` (Q19 scope: no code published; `gh pr create` aborts without a TTY); `docker buildx build --push`, `docker image push`, `cargo|pnpm|poetry publish` (E2 approved four commands; a TODOS entry records the rest); `GIT_CONFIG_*`/`GIT_DIR` env injected into the Bash tool but not the hook, and config from `include.path`/`includeIf` (not established, git research); set-then-remove of `CLAUDE_AUTOPILOT` in a settings file (V2); the check-to-push `HEAD` race (V3); a repo-local alias used after `cd X &&` (resolved in `.cwd`, not X); a viewer-listed program made to run a script in a way the list did not foresee; `hooks.log` lines have control characters replaced and secrets masked, but bidi characters are not removed. Each field is one line and all four sit in the first 20 lines (`hook-headers.bats` `header_field` reads `head -n 20`, first match); detail goes in comments below them. `bats tests/hooks/hook-headers.bats` passes.
- [ ] Fast path (D9, amended 2026-12-22 per the maintainer): read `.tool_input.command` with one `jq` call, then, if the **command text only** contains none of `git`, `gh`, `glab`, `uv`, `twine`, `npm`, `docker`, `sdm.sh`, `release.sh` as a **whole word** (bounded by start, end or a non-word character, so `github` and `gitlab` do not count while `/usr/bin/git`, `\git`, `$(git` and `git-push` do; the match is deliberately loose, so `uv.lock` or `npm-check` just take the slow path), exit 0 with no output after `log_debug push-gate "fast path"` (`aa-ma-log.sh:140-143`; it writes `DEBUG push-gate: fast path` only when `HOOK_DEBUG=1`). The raw stdin is never used for this check: `cwd`, `transcript_path` and `tool_input.description` routinely contain `github_private` or the word git. Without `jq`, there is no fast path; the no-`jq` raw fallback applies. A command containing a NUL (`jq -e '.tool_input.command | contains("\u0000")'`) asks before any other check, since `$(jq -r …)` drops the NUL and bash and the executor may disagree on where the string ends. This check is a superset of the gated matcher (same token boundaries), so it can only skip work, never a gated command. It is the function `fast_path_skip <command>` (rc 0 = skip); the hook runs `main` only when executed (`[[ ${BASH_SOURCE[0]} == "$0" ]]`), so a test can source it and call the function alone.
- [ ] Fast-path proof: (a) with `HOOK_DEBUG=1`, a payload whose `cwd` and `transcript_path` contain `github_private` and a `/git/` segment, whose `description` says "Show git status", and whose command is `ls -la` gets no decision and `hooks.log` contains `push-gate: fast path`; (b) the same payload with command `git status` gets no decision and no fast-path line (slow path ran); (c) 20 runs of payload (a) without `HOOK_DEBUG` have a median under 50 ms; (d) every command in the matrix rows that expect ask or allow is passed to the sourced `fast_path_skip`, which returns non-zero for each, except the `not json` stdin row, which never reaches it (proves the superset claim; outside-voice 8); (e) slow-path bounds (ER7, D7): medians of 20 runs under 150 ms for a 3 KiB commit-message heredoc command and for `uv run pytest -q`, `HOOK_DEBUG` off, and a 16383-byte quoted-heredoc command decides in under 1 s (ER5); the full matrix still passes. (c) and (e) are timing rows (`PUSH_GATE_TIMING=1`, Global Constraints).
- [ ] Untrusted text in output (ER2, D3, supersedes D2): stdout never contains the raw command; reason, notice and `systemMessage` name only the matched form from a fixed list plus branch, remote or file names, each through `aa_ma_sanitize_lines` (`aa-ma-parse.sh:583`) and `_aa_ma_log_oneline`; `hooks.log` lines go through the existing logger, which turns control characters (C0, DEL, C1) into spaces and redacts secrets (`aa-ma-log.sh:76-105`); no new sanitiser (the hook defines no function whose name contains `sanitiz`; a bats row greps for it). Matching runs on the unmodified command. A sentinel row proves it: `git push origin feat/x # SENTINEL_7f3a` asks and stdout does not contain `SENTINEL_7f3a`.
- [ ] Ask logging (D10): every ask writes one INFO line to `hooks.log` with the reason and the command, passed whole to the logger, whose `mask_secrets` masks first and then caps (`aa-ma-log.sh:90-105`), so no pre-cut can split a secret (outside-voice 6). Bats rows: the line for `git push`; `git push https://x:<token>@example.invalid/r.git` with a token of a shape the logger's pattern file masks, built at runtime as `tests/hooks/aa-ma-log.bats:17` does (`"ghp_""$(printf 'a%.0s' {1..36})"`, so no literal token is committed for gitleaks to flag) leaves no token text in `hooks.log`; with `CLAUDE_HOOK_LOG` pointing into a missing, unwritable directory, `git push` still asks, with one stderr line. A failed log write never changes the decision (`# why:` on the `|| true`).
- [ ] Untrusted text (the command, paths, branch names) reaches stdout JSON only through `jq -n --arg`, never `printf` interpolation; the no-`jq` fallback prints fixed text only.
- [ ] `strip_literals` carries a `ponytail:` comment naming its ceiling (not a bash parser; anything unrecognised stays in and can only cause an ask).
- [ ] `scripts/lib/aa-ma-install-lib.sh` gains `"PreToolUse|Bash|push-gate.sh|5|"` in the same commit as the hook (Step 2.2, so `hook-headers.bats` checks the header against the table from the first commit); `scripts/install.sh --dry-run` lists it; `tests/test_hook_table.py` and `tests/hooks/install_dry_run.bats` pass.
- [ ] `scripts/regen-generated.sh` run (after the hook is committed); `tests/golden/plugin-surface.json` and `docs/architecture/plugin-surface.md` hold the node `hook:push-gate.sh`; `uv run pytest tests/codemem/test_plugin_surface.py` passes.
- [ ] Counts 11 at `CLAUDE.md:58` (push-gate added to its hook-name list), `README.md:383`, `SECURITY.md:14` (push-gate added to its list), `docs/spec/claude-code-foundations.md:172` (its hook table gains a row) (R2); CLAUDE.md Hook Bypasses gains a `CLAUDE_AUTOPILOT=1` row naming the allowed forms and that merges and releases always ask; `uv run pytest tests/test_doc_counts.py` passes.
- [ ] `tests/skills/test_model_invocation_list.py:37` accepts `False` only for `sole-dev-merge` (any other skill with `false` fails); ADR-0020 gains a dated note under the 2026-12-15 amendment: consent for `/sole-dev-merge` now rests on the push gate (`ship` asks outside Autopilot; `finish` always asks).
- [ ] `TODOS.md:34` entry: consent MEDIUM and test LOW marked done with commit SHAs; a new P3 entry for the publishing commands not caught (`docker buildx build --push`, `docker image push`, `cargo|pnpm|poetry publish`); a new P3 entry for audit item d (`aa-ma-commit-signature.sh:5,33-36`, `CLAUDE.md:142-143`, `README.md:416-417` wrongly say `-F` and `$MSG` pass).
- [ ] CHANGELOG gains a `## Unreleased` heading above `## v0.22.0` (none exists today; `scripts/release.sh:44` requires exactly one) with an `### Added` bullet (push gate, Autopilot sessions, `CLAUDE_AUTOPILOT=1`) and `### Security` bullet (closes PR #118 consent MEDIUM).
- [ ] `shellcheck claude-code/hooks/push-gate.sh` clean; `uv run pytest -q` and `PATH=.venv/bin:$PATH bats --recursive tests/hooks/` exit 0.
- [ ] `CRITICAL_PATH_REVIEW — Milestone 2: push-gate hook, tests, registration and records — hook-modification: claude-code/hooks/push-gate.sh claude-code/hooks/aa-ma-session-start.sh scripts/lib/aa-ma-install-lib.sh claude-code/skills/verify-impl/SKILL.md claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md` in provenance, naming for each Review Focus item RF1-RF5 the bats test name that covers it and for each Global Constraints bullet the line range of the code that implements it.

**Required Artefacts:** hook, bats suite, table row, regenerated surface files, doc and count edits, ADR note, narrowed test, TODOS, CHANGELOG.

**Tests:** `tests/hooks/push-gate.bats` (new), `tests/hooks/hook-headers.bats`, `tests/hooks/install_dry_run.bats`, `tests/test_hook_table.py`, `tests/test_doc_counts.py`, `tests/codemem/test_plugin_surface.py`, `tests/skills/test_model_invocation_list.py`, `tests/test_bats_assertions.py`; full pytest (fence 3 default `uv run pytest`) and full hooks bats.

**Rollback Strategy:** before M3 the hook is not registered anywhere live; abandon or revert commits on `feat/push-gate`. After M3: see M3.

**Risks:**
1. The stripper misreads a quoting form and lets a push through: every strip rule has a positive and a negative bats case (L-079), and anything unrecognised stays in and asks.
2. False prompts make Autopilot unusable: Review Focus 1 and the safe-data segment rule are tested; M3 Step 3.2 records any false prompt seen live.
3. Doc-count or golden drift turns CI red after merge (L-077, L-083): Step 2.6 runs the full suite and the full hooks bats before M3, never a filtered run.

#### Contract
```text
Audit-Profile: full
Critical-Path: hook-modification
Files:
  Create  claude-code/hooks/push-gate.sh
  Create  tests/hooks/push-gate.bats
  Modify  claude-code/hooks/aa-ma-session-start.sh
  Modify  tests/hooks/session-start.bats
  Modify  tests/hooks/session-start-code-intel.bats   # setup unsets CLAUDE_AUTOPILOT (its :40,:110,:116,:123 assert exact output)
  Modify  scripts/lib/aa-ma-install-lib.sh
  Modify  claude-code/skills/verify-impl/SKILL.md
  Modify  claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md
  Modify  tests/skills/test_model_invocation_list.py
  Modify  tests/golden/plugin-surface.json
  Modify  docs/architecture/plugin-surface.md
  Modify  CLAUDE.md
  Modify  claude-code/rules/engineering-standards.md
  Modify  docs/spec/aa-ma-specification.md
  Modify  docs/superpowers/specs/2026-12-21-push-gate-design.md   # only if Step 2.1's glab check changes E1
  Modify  README.md
  Modify  SECURITY.md
  Modify  docs/spec/claude-code-foundations.md
  Modify  docs/adr/0020-commands-become-skills.md
  Modify  TODOS.md
  Modify  CHANGELOG.md
  Test    tests/hooks/push-gate.bats
  Test    tests/hooks/session-start.bats
  Test    tests/hooks/session-start-code-intel.bats
  Test    tests/skills/test_model_invocation_list.py

Interface (claude-code/hooks/push-gate.sh):
  argv    none (hook mode) | --autopilot-status (prints on | off | ignored <file>; reads no stdin; D = $PWD)
  stdin   PreToolUse JSON; reads .tool_input.command, .cwd (D)
  env     CLAUDE_AUTOPILOT (=1 enables), CLAUDE_HOOK_LOG (log path), HOOK_DEBUG (fast-path DEBUG line),
          CLAUDE_CONFIG_DIR (user settings dir, default $HOME/.claude), CLAUDE_PROJECT_DIR (project settings dir),
          HOME, PATH; test-only: PUSH_GATE_FAULT (1|subst|cond|unbound), PUSH_GATE_TIMING (=1 runs timing rows);
          ignored: AA_MA_HOOKS_DISABLE; set internally: LC_ALL=C
  stdout  nothing | one ask JSON | one ask JSON + systemMessage | one allow JSON + systemMessage (Global Constraints)
  exit    0
  sourced defines functions only (main runs when executed); fast_path_skip <command> → rc 0 skip, 1 slow path
```

#### Step 2.1: RED: the bats matrix and the guard test, committed alone
- `tests/hooks/push-gate.bats`, one `@test` per row; a helper `decide <command> [cwd]` builds the payload from `tests/fixtures/hook-payloads/PreToolUse-Bash.json` via `tests/lib/hook_payloads.bash` with `.cwd` set to `[cwd]` or, by default, the fixture work repo (the fixture's own `/tmp/capture/work` does not exist), runs the hook with `run --separate-stderr`, fails the test unless `$status` is 0 and stdout is empty or exactly one JSON object (`jq -s 'length == 1'`), and prints the decision (`none`/`ask`/`allow`); `setup()` in this suite, in `session-start.bats` and in `session-start-code-intel.bats` runs `unset CLAUDE_AUTOPILOT HOOK_DEBUG CLAUDE_CONFIG_DIR CLAUDE_PROJECT_DIR` and sets `HOME` to a temp dir, so a run inside an Autopilot session cannot flip the rows without AP or the existing exact-output tests (`session-start.bats:31-33`, `session-start-code-intel.bats:40,110,116,123`; Eng finding 1); fixture repos: work clone on `feat/x` with bare `origin.git`, `origin/HEAD` → `main`. Every row that sets AP, and every `--autopilot-status` row, carries `# bats test_tags=autopilot` (Step 2.2 runs the rest).
- Matrix (command → expected; `AP` = `CLAUDE_AUTOPILOT=1` in the hook env):
  - `ls -la` → none; `git status` → none; `git commit -m "fix push bug"` → none; `git commit -m 'merge release notes'` → none; `git commit -m "feat: push-gate hook"` → none; `git commit -m "it's a push fix"` → none; `git commit -m "say \"push\" now"` → none; `aa-ma-sync push-gate 2.2 -m "scan what a push publishes"` → none; `cat <<'EOF'\ngit push\nEOF` → none
  - `git push` → ask; `cd x && git push` → ask; `echo ok\ngit push` → ask; `git -C . push origin HEAD` → ask; `git commit -m "$(git push)"` → ask; `bash -c 'git push'` → ask; `eval 'git push'` → ask; `cat <<EOF\ngit push\nEOF` → ask; `echo 'unterminated && git push` → ask; `git -c core.x=y push` → ask; `/usr/bin/git push` → ask; `\git push` → ask; `command git push` → ask; `(git push)` → ask; `{ git push; }` → ask; `` echo `git push` `` → ask; `git-push origin` → ask; `git --no-pager -p push` → ask; `git --git-dir .git push` → ask; `git -c alias.p=push p` → ask; with `alias.pu=push` in the fixture repo's config, `git pu` → ask and, with `alias.st=status`, `git st` → none; `git log --oneline | grep "git push"` → none (both segments safe-data); `echo "git push" > notes.txt` → none; `printf '%s' "git push" >&2` → none; `echo "gh pr merge 5"` → none (A8); `git commit -m "gh pr merge" 2>&1` → none (redirection is not a separator); documented limit: `git "push" origin main` → none
  - Strip rules, one positive and one negative each (L-079): `cat <<-'EOF'\n\tgit push\n\tEOF` → none; `cat <<"EOF"\ngit push\nEOF` → none; `cat <<'EOF'\ngit push` (no terminator) → ask; `git commit -m "say \$HOME push"` → none (escaped `$`); ``git commit -m "x `git push`"`` → ask (backtick keeps it in); `git commit -m "$x push"` → none (kept, but no gated token)
  - Token boundaries, unquoted, each → none: `bats tests/hooks/push-gate.bats`; `git push-gate`; `sdm.sh status`; `bash release.sh.bats`; `ls docker-push.md`; `cat scripts/release.sh`; `shellcheck scripts/release.sh`; `git add scripts/release.sh`; `cp scripts/release.sh /tmp/x`; `mv scripts/release.sh scripts/r.sh`; `rm -f /tmp/x/release.sh`; `ln -s scripts/release.sh /tmp/r.sh`; `touch scripts/release.sh`; and → ask: `python3 tool.py scripts/release.sh`; `bash scripts/release.sh minor`; `xargs scripts/release.sh`; `time scripts/release.sh minor`; `nice -n 5 scripts/release.sh minor`; `(scripts/release.sh minor)`; `if true; then scripts/release.sh minor; fi`
  - Every gated form, as one test: an array written in the test file (independently of the hook) holding one command per family and flag spelling (`git push`, `git-push`, each `gh`/`glab` subcommand in the gated list, `gh api -XPUT x`, `gh api --method=put x`, `gh api x --field=a=b`, `gh api x -fa=b`, `gh api x --input=f`, `glab api x --form=a=b`, `uv publish`, `twine upload`, `npm publish`, `docker push x`, `sdm.sh ship`, `sdm.sh finish 1`, `release.sh`) → ask for each; a second array with the read-only sibling of each family (`gh pr view 1`, `gh api x`, `gh api --method GET x`, `glab mr view 1`, `uv build`, `twine check`, `npm pack`, `docker pull x`, `sdm.sh status`) → none for each
  - Phase 4.5 loop-2 rows: `git log --oneline -1  # what's here` + LF + `git push -q origin feat/x  # let's publish` → ask (comments); `echo $(sh -c 'git push')` → ask; `cat <(bash -c 'git push')` → ask; `x='git push'` alone → ask (assignment-only segment); `GIT_EDITOR='git push; true' git commit` → ask; `gh pr -R o/r merge 1`, `gh -R o/r pr merge 1`, `gh release -R o/r create v1`, `uv -q --directory . publish`, `docker --context default push r/i:1`, `npm --prefix . publish` → ask; `git --attr-source HEAD push origin HEAD` → ask; with `alias.np='--no-pager push'`, `git np` → ask; with `help.autocorrect=immediate`, `git psuh origin HEAD` → ask; `git -C ~/x status` → none; `d=.; git -C "$d" log` → none; `cat scripts/release.sh | bash` → ask; `git rebase -x scripts/release.sh main` → ask; `cat <<'EOF' | bash` + LF + `git push` + LF + `EOF` → ask; the commit form `git commit -m "$(cat <<'EOF'` + LF + `docs: mention git push and gh pr merge` + LF + `EOF` + LF + `)"` → none, and the same with `)" && git push` → ask; a 100 KiB command that starts with `git push` → ask (raw over-cap path, the SIGPIPE case); a 16385-byte heredoc command containing `git push` → ask (first byte over the cap); a command with an embedded NUL (`\u0000` in the JSON) → ask; `grep -n '| *grep -q' claude-code/hooks/push-gate.sh` finds nothing; the `$(`-assignment grep row (Shell mode)
  - Control characters (ER2): `git push $'\x1b[2K'` (a space, then an ESC sequence as the next word) → ask, and neither stdout nor the `hooks.log` line contains byte 0x1B
  - Edge inputs: empty command → none; whitespace-only command → none; `git push\r` (CRLF) → ask (`\r` is whitespace)
  - Robustness (V1): with `git push`, each of `PUSH_GATE_FAULT=1`, `subst`, `cond`, `unbound` → exactly one ask JSON on stdout whose reason is `push-gate: internal error`, status 0; `PUSH_GATE_FAULT=1` + `git status` → ask (the seam sits after the fast path, so `ls` would skip it); `grep -nE '^[^#]*\bexit +[1-9]' claude-code/hooks/push-gate.sh` finds nothing (as `hook-headers.bats:59` reads it); a 16384-byte `cat <<'EOF'` command containing `git push` in the body → none (scanned; the cap is "over 16384 bytes"); a 16 KiB - 1 byte `cat <<'EOF'` command containing `git push` in the body → none (scanned, ER5; its time is a timing row); a 17 KiB heredoc command containing `git push` → ask (over the cap, raw match); a 17 KiB `cat <<'EOF'` command with no gated token → none; the no-`jq` row with `cwd` containing `release-tools` and description "push the fix" + `ls` → none (ER6)
  - `claude-code/skills/sole-dev-merge/scripts/sdm.sh ship --notes n.md` → ask; `… sdm.sh finish 12` → ask; `scripts/release.sh minor --headline x` → ask
  - `gh pr merge 5` → ask; `gh pr view 5` → none; `gh api repos/o/r/pulls/5` → none; `gh api -X PUT repos/o/r/pulls/5/merge` → ask; `gh api repos/o/r/git/refs -f ref=x` → ask; `gh api graphql -f query='mutation{mergePullRequest}'` → ask; `gh repo sync o/r` → ask; `gh release create v1` → ask; `gh workflow run ci.yml` → ask; `gh issue develop 3` → ask
  - AP: `git push -u origin HEAD` on `feat/x` → allow (systemMessage present, one `hooks.log` INFO line); `git push --no-follow-tags --recurse-submodules=no -u origin HEAD` → allow; `git -C <repo> push origin HEAD` → allow; `git -C sub push origin HEAD` with payload `.cwd` the parent of `<repo>`, where `sub` is `<repo>`'s name (relative `-C` resolved against `.cwd`) → allow; `git push -u origin HEAD` in a repo whose `core.fsmonitor` and `core.hooksPath` point at a script that creates a marker file → allow, and the marker does not exist (the hook ran no repo code); `<fake-home>/.claude/skills/sole-dev-merge/scripts/sdm.sh ship --notes n.md` (the fixture HOME holds a link to a stub sdm.sh) → allow; `~/.claude/skills/sole-dev-merge/scripts/sdm.sh ship` → allow
  - AP, repo-code guard (A9) → ask: `claude-code/skills/sole-dev-merge/scripts/sdm.sh ship` with a stub at that path in the fixture repo; an absolute path to that repo stub; `"/tmp/a b/sdm.sh" ship`; `/tmp/a;b/sdm.sh ship`
  - AP denials, each → ask with a reason containing `git push -u origin HEAD` (and, for `origin/HEAD` unset, `git remote set-head origin -a`): `git push -u origin` + LF + `HEAD`; `git push -u origin HEAD` + CR; `git push`; `git push origin`; `git push origin feat/x`; branch `feat/é` (outside the branch allowlist); `remote.origin.pushurl` set to a different URL than `remote.origin.url`; `url.<other>.pushInsteadOf=<origin url>`; `-C relative-not-a-repo`; `git push origin HEAD:main`; `git push --tags origin HEAD`; `git push --no-verify origin HEAD`; `git push -u origin HEAD && echo done`; on `main`; on detached HEAD; branch `+x`; `remote.origin.mirror=true`; `remote.origin.push` set; `push.followTags=true` (without `--no-follow-tags`); `submodule.recurse=true` (without `--recurse-submodules=no`); two `remote.origin.pushurl`; `origin/HEAD` unset (the reason contains `git remote set-head origin -a`); `-C` dir not a repo; `-C ~/x`; `-C "dir with space"`; `-C d;x`; `sdm.sh finish 12`; `scripts/release.sh minor`; `gh pr merge 5`
  - AP + `{"env":{"CLAUDE_AUTOPILOT":"1"}}` in `$HOME/.claude/settings.json` → ask with systemMessage naming the file and one `hooks.log` WARN line; AP + a `<repo>/.claude/settings.json` that is not valid JSON → ask naming that file; AP + the entry in `$HOME/.claude/settings.local.json` → ask; AP + the entry in `<repo>/.claude/settings.local.json` → ask; AP + `CLAUDE_CONFIG_DIR=<dir>` holding the entry in `<dir>/settings.json` → ask naming it; AP + `CLAUDE_PROJECT_DIR=<dir>` holding the entry in `<dir>/.claude/settings.json` → ask naming it; AP + `$HOME/.claude/settings.json` a symlink to a FIFO → ask naming it (not read: the row runs the hook under `timeout 5` and asserts status is not 124); AP + a 2 MiB `$HOME/.claude/settings.json` → ask naming it; `git push -u origin HEAD` without AP → ask
  - Failure paths: PATH without `jq` (link into a temp bin only the tools the hook calls, minus `jq`, as `security-static-check.bats:273` does) + `git push` → ask; same + `ls` → none; stdin `not json` → ask only when it contains `push`; each writes a `hooks.log` WARN line
  - `AA_MA_HOOKS_DISABLE=1` + `git push` → ask (master switch ignored)
  - E1/E2, each → ask, also under AP: `glab mr create --fill`; `glab mr close 4`; `glab mr delete 4`; `glab release create v1`; `glab api -X POST projects/1/repository/branches`; `glab api graphql -f query='mutation{x}'`; `uv publish`; `twine upload dist/*`; `npm publish`; `docker push r/i:1`; and → none: `glab mr view 4`, `glab api projects/1`, `uv build`, `docker build .`
  - Output hygiene: the sentinel row (ER2 criterion); the no-new-sanitiser grep; the ask-log, secret-masking and unwritable-log rows (D10 criterion)
  - `push-gate.sh --autopilot-status` (all four rows tagged `autopilot`, since status mode is built in Step 2.3) → `off` without AP; `on` with AP; `ignored <path>` with AP plus a settings `env` entry; `ignored <path>` with AP plus an unparseable settings file
  - glab rows for `mr merge` (`glab mr merge 4` → ask), `release upload` and `repo …` are written only if Step 2.1's docs check confirms the name (K4); otherwise they are omitted and the name goes to the header's not-caught list
- `tests/hooks/session-start.bats` (6 cases): AP → stdout contains `Autopilot session: ON`; AP + `AA_MA_HOOKS_DISABLE=1` → the line still prints; AP + a settings `env` entry → stdout contains `Autopilot session: IGNORED`; no AP → no `Autopilot session` line; AP with the session-start hook copied into a temp dir that has `lib/` but no `push-gate.sh` → no `Autopilot session` line and status 0; AP with a stub `push-gate.sh` that prints `{"x":1}` → no `Autopilot session` line (6 cases). In `push-gate.bats`, `PUSH_GATE_FAULT=1` with `--autopilot-status` prints `off` (tagged `autopilot`).
- Step 2.1 first confirms against docs.gitlab.com/cli (Context7 `/websites/gitlab_cli`) the glab names not yet verified (`mr merge` and aliases, `release upload`, `repo delete|archive|create`), and records the result in context-log; a name the docs do not list is dropped from the pattern.
- `tests/skills/test_model_invocation_list.py`: RED adds `test_only_sole_dev_merge_may_set_false`, which scans the real `claude-code/skills/*/SKILL.md` and asserts the set of skills with `disable-model-invocation: false` equals `{"sole-dev-merge"}` (it passes today: a guard, not a RED test); GREEN, in Step 2.2, narrows the `:37` assertion to accept `False` only for `sole-dev-merge`. Both edits are test-file only, so the RED commit still lists only `tests/`.
- **Effort:** 2.0 h · **Complexity:** 45% · **Mode:** AFK · **Acceptance:** the glab context-log entry exists before the matrix is committed; `bats tests/hooks/push-gate.bats` and the new `session-start.bats` cases that expect an `Autopilot session` line fail (hook absent), as does every push-gate row that expects ask or allow; `test_only_sole_dev_merge_may_set_false` passes (a guard); `uv run pytest tests/test_bats_assertions.py` passes; `git show --name-only HEAD` lists only `tests/` files. · **Artefacts:** tests

#### Step 2.2: GREEN part 1: scanner, matching, ask paths
- `claude-code/hooks/push-gate.sh` with `strip_literals <text>` (prints stripped text), `gated <text>` (rc 0 when gated text present), `safe_data_only <stripped>` (rc 0 when every segment starts with a safe-data command), `emit_ask <reason> [systemMessage]`, the command-text whole-word fast path (ER3), reason and notice text from the fixed vocabulary (ER2, D3; reuses `aa_ma_sanitize_lines` and the logger), the no-`jq`/bad-JSON paths with command-string extraction (ER6), the `LC_ALL=C` scan and 16 KiB cap (ER5), the `EXIT` trap with `DECIDED`, predicate statuses 0/1/2 and the four `PUSH_GATE_FAULT` seams (V1), the git alias read, `fast_path_skip` and the sourceable `main` guard; no Autopilot yet (every gated command asks). The same commit adds the `AA_MA_HOOKS` row `"PreToolUse|Bash|push-gate.sh|5|"`, so `hook-headers.bats` checks the new header against the table from the start.
- **Effort:** 1.5 h · **Complexity:** 55% · **Mode:** AFK · **Acceptance:** every untagged row passes (`bats tests/hooks/push-gate.bats --filter-tags '!autopilot'`); `bats tests/hooks/hook-headers.bats tests/hooks/install_dry_run.bats` and `uv run pytest tests/test_hook_table.py tests/skills/test_model_invocation_list.py` pass; `shellcheck` clean; `uv run python scripts/check_conventions.py claude-code/hooks/push-gate.sh` clean. · **Artefacts:** hook, table row, test_model_invocation_list.py

#### Step 2.3: GREEN part 2: Autopilot rules, status mode, session-start line
- `autopilot_form <command> <cwd>` (prints D; rc 1 not the form, 2 could not tell), `git_rules_ok <D>` (rc 0 when rules 1-7, the branch allowlist and origin/HEAD hold; prints the failed rule's vocabulary name on rc 1), `settings_env_set <D>` (prints the first settings file that sets `env.CLAUDE_AUTOPILOT` or cannot be read safely; rc 0 found, 1 none), `emit_allow <form> <branch>`, `autopilot_status` (backs `--autopilot-status`); then the `aa-ma-session-start.sh` Autopilot line (E3), called between the helper source (`:24-35`) and the kill-switch exit (`:37-39`), and its `:5`/`:18` header text.
- **Effort:** 1.3 h · **Complexity:** 50% · **Mode:** AFK · **Acceptance:** `bats tests/hooks/push-gate.bats tests/hooks/session-start.bats tests/hooks/session-start-code-intel.bats` all ok; `shellcheck` clean on both hooks; `uv run python scripts/check_conventions.py` clean on both. · **Artefacts:** hook, session-start hook, session-start-code-intel.bats setup

#### Step 2.4: Regenerate, counts, kill-switch wording
- `scripts/regen-generated.sh`; counts and hook-table rows in the four docs (R2); the R1 kill-switch lines, including the two skill files.
- **Effort:** 0.3 h · **Complexity:** 25% · **Mode:** AFK · **Acceptance:** `scripts/install.sh --dry-run` shows the push-gate registration; `uv run pytest tests/test_doc_counts.py tests/test_hook_table.py tests/codemem/test_plugin_surface.py` and `bats tests/hooks/hook-headers.bats tests/hooks/install_dry_run.bats` pass; `grep -n 'except push-gate\|push gate is not one' <each R1 file>` finds each listed line. · **Artefacts:** golden, architecture doc, counts, R1 lines

#### Step 2.5: Records: CLAUDE.md bypass row, ADR-0020 note, TODOS, CHANGELOG (HITL wording check)
- **Effort:** 0.3 h · **Complexity:** 20% · **Mode:** HITL · **Acceptance:** context-log `## [date] Step 2.5 wording approved` quotes the approved bypass row and ADR note and names the maintainer; the committed text equals the quoted text; TODOS and CHANGELOG entries as in the criteria. · **Artefacts:** CLAUDE.md, ADR-0020, TODOS.md, CHANGELOG.md, context-log

#### Step 2.6: Full suites and review line
- **Effort:** 0.3 h · **Complexity:** 20% · **Mode:** AFK · **Acceptance:** `uv run pytest -q` exits 0; `PATH=.venv/bin:$PATH bats --recursive tests/hooks/` exits 0; `PUSH_GATE_TIMING=1 bats tests/hooks/push-gate.bats` exits 0 and provenance records `TIMING fast=<ms> heredoc3k=<ms> pytest=<ms> scan16k=<ms>` medians; `bats tests/commands/sdm/` exits 0 (unchanged sdm, sanity); the CRITICAL_PATH_REVIEW line is present. · **Artefacts:** provenance

---

### Milestone 3: Go live and live check

- **Goal:** the gate is merged, registered in `~/.claude/settings.json` by `install.sh`, and behaves live as M1 predicted in one normal and one Autopilot session.
- **Effort:** 1.2 h · **Complexity:** 35% · **Mode:** HITL · **Gate:** HARD
- **Audit-Profile:** docs-only · **TDD-Waiver:** docs-only · **Dependencies:** Milestone 2

**Acceptance Criteria:**
- [ ] `feat/push-gate` merged by the maintainer's `/sole-dev-merge`; the gate is not live yet, so this merge is the last publish it does not see; main CI green on the merge commit.
- [ ] `scripts/install.sh` run; `jq '.hooks.PreToolUse[] | select(.hooks[].command | test("push-gate.sh"))' ~/.claude/settings.json` returns one entry with `timeout` 5; `readlink -f ~/.claude/hooks/lib/push-gate.sh` is inside `~/.local/share/codemem-plugin-wt`.
- [ ] Normal session (fresh `claude`, scratch repo with local bare origin): `git push -u origin HEAD` prompts, the prompt's reason starts `push-gate:`, and `hooks.log` gains a `push-gate` ask INFO line at that time (so the prompt came from the gate, not the classifier); `git commit -m "fix push bug"` does not prompt and adds no `push-gate` line.
- [ ] Autopilot session (`CLAUDE_AUTOPILOT=1 claude`, same scratch repo): the session-start context shows `Autopilot session: ON`; `git push -u origin HEAD` runs unprompted with the systemMessage (if M1 P3 = yes) and a `hooks.log` allow INFO line; `git push origin HEAD:main` prompts with a `push-gate:` reason.
- [ ] Context-log `## [date] GATE APPROVAL: Milestone 3: Go live and live check` with `- Gate: HARD`, `- Approved by: <maintainer>`, `- Decision: APPROVED`.
- [ ] Context-log records the docs' notice that auto mode needs Claude Code ≥ 2.1.345 from 2027-02-16 (permission-modes; hooks research header) and the research files' Valid-Through (hooks and gh research 2027-Q1, git research 2027-Q2), as the dates to re-check the gate's assumptions.
- [ ] Close-out records merged from `chore/push-gate-close`.

**Required Artefacts:** merge PR, live-check record, gate approval, close-out PR.

**Tests:** the live checks; `uv run pytest` on `chore/push-gate-close` (fence 3).

**Rollback Strategy:** immediately, remove the push-gate entry from `~/.claude/settings.json` by hand (hooks hot-reload). Durable: run `scripts/uninstall.sh` first, while the row is still in `AA_MA_HOOKS` (it deregisters only rows the table lists, `scripts/uninstall.sh:166-218`), then delete the row on a branch, run `scripts/install.sh`, and revert or amend through a PR.

**Risks:**
1. The live hook prompts for something it should not, every session, in every repo: the rollback is one settings entry; record the command in context-log and fix on a new branch.
2. `install.sh` registers the row but the live worktree is stale: check `readlink -f` and the hook's header in the live worktree matches main.
3. The merge itself is the last publish not gated (the gate goes live after it): accepted; `/sole-dev-merge` is typed by the maintainer.

#### Contract
```text
Audit-Profile: docs-only
Files:
  Modify  TODOS.md   # only if Step 3.2 records a false prompt; else Impact-Explained in tasks.md
```

#### Step 3.0: Merge and install (HITL)
- The maintainer types `/sole-dev-merge` for `feat/push-gate`; then `git switch main && git pull --ff-only`, `scripts/install.sh`, record PR number, merge SHA, main CI result and the `jq`/`readlink` checks; `git switch -c chore/push-gate-close`.
- **Effort:** 0.4 h · **Complexity:** 30% · **Mode:** HITL · **Acceptance:** criteria 1-2 recorded in the Result Log. · **Artefacts:** provenance

#### Step 3.1: Normal-session check (HITL)
- **Effort:** 0.2 h · **Complexity:** 20% · **Mode:** HITL · **Acceptance:** criterion 3 recorded in context-log with the prompt text seen. · **Artefacts:** context-log

#### Step 3.2: Autopilot-session check (HITL)
- **Effort:** 0.3 h · **Complexity:** 25% · **Mode:** HITL · **Acceptance:** criterion 4 recorded with the `hooks.log` line; context-log says either "false prompts: none seen" or lists each, and each listed one is a TODOS entry. · **Artefacts:** context-log, hooks.log excerpt

#### Step 3.3: HARD gate and close-out (HITL)
- GATE APPROVAL in context-log; close-out branch merged via `/sole-dev-merge` from a normal (non-Autopilot) session, so `ship` and `finish` both prompt: the first real use.
- **Effort:** 0.3 h · **Complexity:** 20% · **Mode:** HITL · **Acceptance:** criteria 5-7; the session was started without `CLAUDE_AUTOPILOT` (its start context has no `Autopilot session` line, and `~/.claude/hooks/lib/push-gate.sh --autopilot-status` run in it prints `off`); the two prompts seen at `ship` and `finish`, each with a `push-gate:` reason, recorded. · **Artefacts:** context-log, provenance

## Dependencies & Assumptions

### Dependencies

| Dependency | Class | Notes |
|---|---|---|
| Claude Code ≥ 2.1.345 (installed 2.1.354) | Required | settings-hook allow semantics in auto mode (hooks research §3) |
| `jq`, `git` (2.53.0 installed; the git rules were verified on it), `bats`, `shellcheck` | Required / dev | hook runtime; tests |
| `scripts/install.sh`, live worktree (ADR-0025) | Required | registration and go-live |
| `/sole-dev-merge` (`sdm.sh`) | Required | the only route to main |
| `scripts/regen-generated.sh` | Required | plugin-surface golden and doc (L-066) |

### Assumptions (verified at planning time unless marked)

1. A settings-level hook's `ask` reaches the prompt in auto mode and its `allow` can skip the classifier; `soft_deny` is classifier-only — docs (hooks research §3). Live behaviour UNVERIFIED until M1.
2. Hook failures other than exit 2 fail open; `onFailure: "block"` exists from 2.1.295 — docs (hooks research §2).
3. A saved settings `env` edit reaches the running session; a Bash-tool `export` does not reach hooks — docs say the first; the second is "not stated" (hooks research §5).
4. `git push [-u] origin HEAD` never pushes to another name; the six config rules cover tags, submodules, mirror, refspecs and multiple push URLs — empirical, git 2.53.0 (git research). `url.<base>.pushInsteadOf` was not tested there; rule 7 (fetch URL equals the one push URL, which `git remote get-url --push` reports after rewriting) is the plan's guard, proved by its matrix row.
5. `sdm.sh:251` pushes `-q --no-follow-tags --recurse-submodules=no -u origin HEAD` — read.
6. `tests/test_doc_counts.py` counts `claude-code/hooks/*.sh` (10 today) — Explore report and `ls claude-code/hooks/*.sh`; re-checked at Step 2.4.
7. Under `set -euo pipefail` with `inherit_errexit`, an `EXIT` trap with a `DECIDED` flag turns every fault tried (direct, inside `$(…)`, unbound variable) into exactly one ask at status 0, and predicates returning 2 cover the condition-context case — probes 2026-12-22 (Phase 4.5); the four seam rows re-prove it on the real hook.
8. `CLAUDE_ENV_FILE` (written by SessionStart hooks) sets variables for Bash tool commands, not for Claude Code's own process, so it cannot turn Autopilot on for hooks — UNVERIFIED (docs read, not probed); M1's P2 session does not depend on it.

## 12. Engineering Standards Declaration

| Theme | Applies | Rationale |
|---|---|---|
| 1 Verification & Truth | yes | M1 proves the two load-bearing doc claims live before any build; every other fact is cited to a research file or file:line. |
| 2 Development Principles | yes | The bats matrix is committed alone before the hook (L-082); approach B is the smallest design that keeps commit messages prompt-free without a shell parser. |
| 3 Reasoning & Planning | yes | A 19-question grill with docs, three primary-source research files, an A/B/C approach choice, and a 6-angle verification. |
| 4 Safety & Continuity | yes | The hook runs in every repo, so it fails into an ask, never hard-blocks, and has a one-entry rollback; lessons L-038, L-045, L-058, L-068, L-077, L-079, L-082, L-083 shape the tests and gates. |
| 5 Execution Checklist | yes | PROTOTYPE (M1), hook-modification CRITICAL_PATH_REVIEW and TESTS_VERIFIED/IMPACT_VERIFIED (M2), HARD gate (M3). |
| 6 Sync & Commit Discipline | yes | Per-sub-step Result Logs, signed commits, RED commits alone, one feature branch and one close-out branch. |

## 13. Architecture View

Seed (Step 4.2b): `codemem draw --level L2` over the existing Modify paths (eleven at Phase 4; the Phase 4.5 additions are shell, markdown and bats too) returned 0 nodes / 0 edges (shell, markdown, JSON and a test with no import or call edges into indexed code), so every edge below is prose-labelled.

### Component view
```mermaid
flowchart LR
  PG["claude-code/hooks/push-gate.sh (new)"]
  LIB["claude-code/hooks/lib/aa-ma-parse.sh"]
  LOG["claude-code/hooks/lib/aa-ma-log.sh"]
  TBL["scripts/lib/aa-ma-install-lib.sh"]
  INS["scripts/install.sh"]
  SET["~/.claude/settings.json (live, not in repo)"]
  SDM["claude-code/skills/sole-dev-merge/scripts/sdm.sh"]
  REL["scripts/release.sh"]
  BATS["tests/hooks/push-gate.bats (new)"]
  HH["tests/hooks/hook-headers.bats"]
  MIL["tests/skills/test_model_invocation_list.py"]
  GOLD["tests/golden/plugin-surface.json"]
  ARCH["docs/architecture/plugin-surface.md"]
  REGEN["scripts/regen-generated.sh"]
  CLMD["CLAUDE.md"]
  ES["claude-code/rules/engineering-standards.md"]
  VI["claude-code/skills/verify-impl/SKILL.md"]
  PIR["claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md"]
  DOCS["README.md, SECURITY.md, docs/spec/claude-code-foundations.md, docs/spec/aa-ma-specification.md"]
  ADR["docs/adr/0020-commands-become-skills.md"]
  TODO["TODOS.md"]
  CL["CHANGELOG.md"]
  SS["claude-code/hooks/aa-ma-session-start.sh"]
  SSB["tests/hooks/session-start.bats"]
  SSC["tests/hooks/session-start-code-intel.bats"]
  SS -->|will call --autopilot-status on| PG
  SSB -->|will test the Autopilot line of| SS
  SSC -->|will unset CLAUDE_AUTOPILOT to keep testing| SS
  CLMD -->|will count, and name the kill-switch exception of| PG
  ES -->|will name the kill-switch exception of| PG
  VI -->|will name the kill-switch exception of| PG
  PIR -->|will name the kill-switch exception of| PG
  PG -->|will source| LIB
  LIB -->|sources| LOG
  TBL -->|will list| PG
  INS -->|reads| TBL
  INS -->|will register push-gate in| SET
  PG -->|will ask before running| SDM
  PG -->|will ask before running| REL
  BATS -->|will test| PG
  HH -->|checks header of| PG
  REGEN -->|will rewrite| GOLD
  REGEN -->|will rewrite| ARCH
  DOCS -->|will count| PG
  ADR -->|will record consent via| PG
  MIL -->|will pin sole-dev-merge model-invocable| SDM
  TODO -->|will close PR 118 consent item for| SDM
  CL -->|will announce| PG
```

### Flow view
```mermaid
sequenceDiagram
  participant C as Claude (Bash tool call)
  participant H as push-gate.sh
  participant G as git config (read-only)
  participant P as Permission flow
  C->>H: PreToolUse JSON (command, cwd)
  Note over H: EXIT trap armed. A fault with no decision yet prints one ask, then exit 0
  alt jq missing or stdin not JSON
    H-->>P: ask if the command looks like push, merge, release, publish or upload, else no decision
  else command text has no gated command name (fast path)
    H-->>P: no decision
  else over 16384 bytes
    H-->>P: ask if a gated token appears raw, else no decision
  else scan
    H->>H: strip literals, then look for gated text
    alt no gated text
      H-->>P: no decision
    else gated only inside literals and every segment safe-data
      H-->>P: no decision
    else gated
      alt CLAUDE_AUTOPILOT=1 and no settings env and strict one-line form
        H->>G: branch, origin/HEAD, mirror, push refspec, followTags, submodules, push URL
        alt rules 1-7 hold
          H-->>P: allow and systemMessage (classifier skipped)
        else a rule fails or a read errors
          H-->>P: ask (reason names git push -u origin HEAD)
        end
      else
        H-->>P: ask (prompt to the maintainer)
      end
    end
  end
```

### Milestone graph

```mermaid
flowchart LR
  M1("Milestone 1: Live prototype of hook ask and allow")
  M2("Milestone 2: push-gate hook, tests, registration and records")
  M3("Milestone 3: Go live and live check")
  M1 --> M2
  M2 --> M3
```

## Next Action

**Do this first:** Step 1.0: on `feat/push-gate`, run `uv run pytest -q` and `PATH=.venv/bin:$PATH bats --recursive tests/hooks/`, and record `BASELINE` in provenance.
**Update:** TASKS (Step 1.0 Result Log) and PROVENANCE.

## AA-MA File Mapping

| File | Holds |
|---|---|
| plan.md | this plan |
| reference.md | paths, row, output forms, git rules, gh list, research links, versions |
| context-log.md | grill decisions Q1-Q19, approach B choice, amendments, prototype P1-P4, live checks, gate approval |
| tasks.md | HTP with Status/Mode/Result Log per step |
| provenance.log | BASELINE, PROTOTYPE, CRITICAL_PATH_REVIEW, TESTS_VERIFIED, IMPACT_VERIFIED, merges |

## CEO Review ledger (Phase 4.2, SELECTIVE EXPANSION, 2026-12-21)

> Phase 4.5 note (2026-12-22): everything from here to the end of the file is review history. Rows and tasks it contains (for example O1's 200 chars, S3's "only where they run" and 256 KiB cap, implementation tasks T2/T4) were superseded by Eng ER2-ER7 and verification V1-V3; the plan body above is current.

| ID and owner | Contract and evidence | Current | Proposed | Status | Exact approval and scope |
|---|---|---|---|---|---|
| R1 repair (agent) | README.md:383,385 and CLAUDE.md:137 claim every hook honours `AA_MA_HOOKS_DISABLE`; decision 5 makes push-gate the exception | not in plan | M2 edits those three lines | approved | HOLD check 3: repair needed to keep a stated invariant true |
| R2 repair (agent) | plan cites `CLAUDE.md:172` "Hooks (10)"; grep shows only `CLAUDE.md:58` carries the count (a hook-name list) | cites :58,:172 and a CLAUDE.md hook table | cite :58 only; add push-gate to its list | approved | HOLD check 3: factual correction |
| E1 glab gating (maintainer) | `glab` not installed; all `~/dev/carmen-provenance-labs` remotes are github.com; docs.gitlab.com/cli (Context7 `/websites/gitlab_cli`): `glab mr create --fill` pushes unless `--push=false`; `glab api` GET unless a field or `--method`; `mr close`, `mr delete|del`, `release create|delete` exist | not gated | M2: always ask for `glab mr (create|merge|close|delete|del)`, `glab release (create|delete|upload)`, `glab repo (create|delete|archive)`, `glab api` non-GET/fields/`--input`/`--form`/`graphql`; names not yet confirmed are checked against the docs at Step 2.1 | approved | D2: maintainer chose "Add to this plan" (recommendation was Defer), 2026-12-21 |
| E2 package and image publishing (maintainer) | uv, npm, docker installed; glossary "Push gate" covers anything that publishes work | not gated | M2: always ask (no Autopilot path) for `uv publish`, `twine upload`, `npm publish`, `docker push` | approved | D3: "Add to this plan (recommended)", 2026-12-21 |
| E3 Autopilot visibility (maintainer) | `aa-ma-session-start.sh` prints plain stdout context and honours the kill switch first (`:18`) | none | M2: session start prints `Autopilot session: ON — plain pushes use git push -u origin HEAD; merges and releases still ask` (or `Autopilot session: IGNORED — CLAUDE_AUTOPILOT is set in <file>`), from `push-gate.sh --autopilot-status`, printed before the kill-switch exit | approved | D4: "Add to this plan (recommended)", 2026-12-21 |
| K1 origin/HEAD unset (maintainer) | spec reviewer K1: plan asked, decision 4 said "else main" | decision 4 "else main" | ask when unset (A7) | approved | D5: "Ask when unset (recommended)", 2026-12-21 |
| K2 gh matching method (maintainer) | spec reviewer K2: plan's one-rule matcher differs from A4's raw matching | A4 raw-text gh matching | one rule for git/gh/glab, A4 outcome kept (A8) | approved | D6: "One rule for git and gh (recommended)", 2026-12-21 |
| S1 spec-review clarifications (agent) | reviewer C1-C5, K3-K5, L1-L4, F1-F2 | - | applied: limit stated, 4th session-start case, subagent note, leading boundary, `--permission-mode auto`, spec A5 fixed, glab "as confirmed", `--quiet`/`--notes` noted, `-C` rule, status-mode D, unparseable settings = set, 20-line header, Step 2.2 split (2.2/2.3), 2027-02-16 record | approved | follow from decisions 1, 3, 4, 11, A3, Q19 and the fail-closed rule; no new behaviour |
| K3 sdm.sh allow path (maintainer) | spec review 2 K2: repo-relative or any `/sole-dev-merge/scripts/sdm.sh` would run repo code unasked (L-038) | path patterns | installed copy only, by `readlink -f` (A9) | approved | D7: "Installed copy only (recommended)", 2026-12-21 |
| S2 spec-review-2 clarifications (agent) | reviewer 2 C1-C5, K1, K3-K4, L1-L3 | - | applied: strip-rule and boundary rows, `-C` space/metachar rows, `settings.local.json` rows, INFO-line assert, unparseable-settings status row, not-caught list + TODOS entry, session-start header, AFK/HITL wording, spec pointers at decisions 4 and 14, conditional glab rows, RED/GREEN for the invocation test, redirection `&` rule + row, `$SCRIPT_DIR` wording | approved | follow from decisions 1, 3, 11, A3, A8, Q19, E2 scope and the plan's own L-079 promise; no new behaviour |
| S3 spec-review-3 clarifications (agent) | reviewer 3 C1-C5, K1-K7, F1 | - | applied: R1 widened to engineering-standards.md:123 and aa-ma-specification.md:625 (only lines claiming every hook), `<SDM>` charset + rows, script names gated only where they run (Q8 precision) + rows, reason/WARN asserts, normal-session close-out, A1-A9, ask-with-notice form, guard-test wording, status rows tagged, conditional `mr merge`, `aa_ma_sync` in A8, CEO TODOS line, criteria 5-7, `set -Eeuo pipefail` + `PUSH_GATE_FAULT` seam, 256 KiB cap + rows | approved | follow from Q8, decision 1, A3, A9, L-038, L-079; issues verified 13 of 13 by the orchestrator (cap reached, not re-reviewed) |
| P1 fast path + latency (maintainer) | Section 7: hook runs on every Bash call | jq + scanner on every call | superset fast path on command names; bats median < 50 ms over 20 runs; AMENDED by Eng ER3 (command text only, whole words) | approved | D9: "Fast path + latency check (recommended)", 2026-12-21 |
| O1 ask logging (maintainer) | Section 8: asks not logged | allows + A3 only | INFO line per ask (reason + masked command, 200 chars); log failure never changes the decision | approved | D10: "Log every ask (recommended)", 2026-12-21 |
| S4 section calls (agent) | Sections 2-5 | - | log-write failure keeps the decision; jq --arg for untrusted text; GIT_CONFIG_* in not-caught list; empty/whitespace/CRLF rows; ponytail comment on the scanner | approved | follow from no-silent-failures, decision 1, L-079; no new behaviour beyond D9/D10 |

Approval readiness: PASS (rows R1, R2, S1-S4 follow from cited decisions; E1 D2, E2 D3, E3 D4, K1 D5, K2 D6, K3 D7, P1 D9, O1 D10; documents D8; mode D1).

## CEO Review output (2026-12-21)

> Phase 4.5 note (2026-12-22): this review output is a historical record. Its raw-stdin fast path and 256 KiB cap were superseded by ER3 and ER5, its crash handling by V1; the plan body above is current.

### Reality rows
```
REALITY: premise-table finding unverified=0. CLAUDE.md:172 carried no count; fixed as R2 CLAUDE.md:58
REALITY: already-done pass origin/main has nothing since 2026-12-20 on the named files b043056e
REALITY: surface-check finding kill-switch claims fixed as R1 README.md:383
REALITY: binding-decisions pass 19 grill decisions + A1-A9 binding docs/superpowers/specs/2026-12-21-push-gate-design.md:46
REALITY: numbers pass 10 hooks measured; baseline re-measured at Step 1.0 .claude/dev/active/push-gate/push-gate-plan.md:89
REALITY: deferred-asks pass no linked issue; plan scope section lists none .claude/dev/active/push-gate/push-gate-plan.md:17
REALITY: pr-count pass 2 PRs per precedent (no .gstack/ship-policy.json) .claude/dev/completed/deps-and-hardening/deps-and-hardening-plan.md:30
PLAN_REALITY: phase=ceo rows=7/7 missing=none unverified=0. verdict=complete
```

### NOT in scope
Rejected or out of scope (no TODO): audit item d's code fix (a P3 TODO is written in M2, the fix is not); a release (maintainer's separate call); `onFailure: "block"` (A2, Q16); gh/glab aliases and extensions (Q19); `--settings`/managed `env` (A3, Q17); `gh pr create|review|ready` (Q19 scope); `GIT_CONFIG_*`/`GIT_DIR` env injection (not established).
Deferred to TODOS (written in M2): `docker buildx build --push`, `docker image push`, `cargo|pnpm|poetry publish` (outside E2's approved four, D3).

### What already exists
`aa-ma-commit-signature.sh` (helper resolution `:45-57`, reused), `aa-ma-log.sh` (`log_info`/`log_warn`, `mask_secrets`, reused), `tests/lib/hook_payloads.bash` + `PreToolUse-Bash.json` (reused), bare-origin fixture pattern `tests/hooks/aa-ma-footer.bats:37-55` (reused), no-`jq` PATH pattern `security-static-check.bats:273` (reused), `AA_MA_HOOKS` table + `install.sh` registration (reused), `sdm.sh:251` safe push form (relied on), `soft_deny: Bash(git push:*)` (kept as backstop).

### Dream state delta
After this plan: one deterministic gate for git, gh, glab, sdm, release and four registry publishers; Autopilot visible at session start. Left for the 12-month ideal: the publishers in NOT in scope, aliases/extensions, and a non-bash parser should text matching ever prove too weak.

### Error & Rescue Registry
```
CODEPATH (push-gate.sh)      | FAILURE                        | RESCUED | ACTION                         | USER SEES
-----------------------------|--------------------------------|---------|--------------------------------|------------------------
stdin read / jq parse        | no jq, bad JSON                | Y       | raw match → ask or none        | prompt (or nothing)
strip_literals               | unterminated quote/heredoc     | Y       | keep whole text → may ask      | prompt
strip_literals               | > 256 KiB command              | Y       | skip strip, raw match          | prompt if gated
any function                 | unexpected non-zero (set -E)   | Y       | ERR trap → ask                 | prompt "internal error"
git_rules_ok                 | git config/rev-parse fails     | Y       | ask, reason names allowed form | prompt
git_rules_ok                 | origin/HEAD unset              | Y       | ask, names set-head fix        | prompt
settings_env_set             | settings file unparseable      | Y       | treat as set → ask + notice    | prompt + systemMessage
autopilot_form               | sdm path not installed copy    | Y       | ask (A9)                       | prompt
log write                    | hooks.log unwritable           | Y       | stderr line, decision unchanged| nothing extra
process                      | killed / > 5 s timeout         | N       | fails open (docs); soft_deny   | classifier decides
```

### Failure Modes Registry
```
CODEPATH        | FAILURE MODE            | RESCUED? | TEST? | USER SEES?        | LOGGED?
----------------|-------------------------|----------|-------|-------------------|--------
hook mode       | killed / timeout        | N        | N     | classifier prompt | N
hook mode       | internal error          | Y        | Y     | prompt            | Y (ask)
jq absent       | parse impossible        | Y        | Y     | prompt or nothing | Y (WARN)
autopilot path  | config read error       | Y        | Y     | prompt            | Y (ask)
A3 settings     | env set / bad JSON      | Y        | Y     | prompt + notice   | Y (WARN)
session-start   | push-gate.sh missing    | Y        | Y     | no Autopilot line | N (by design)
```
No CRITICAL GAP: the one RESCUED=N row is backed by `soft_deny` (user sees the classifier, not silence) and is the documented A2 residue.

### Scope Expansion Decisions
Accepted: E1 glab (D2), E2 four registry publishers (D3), E3 Autopilot line (D4). Deferred: other publishers to TODOS (with E2). Skipped: none.

### Diagrams
```
1 System architecture
  Claude Bash call ─▶ PreToolUse hooks ─┬─ aa-ma-commit-signature.sh
                                         ├─ security-static-check.sh
                                         └─ push-gate.sh (new) ─▶ aa-ma-log.sh ─▶ hooks.log
  SessionStart ─▶ aa-ma-session-start.sh ─▶ push-gate.sh --autopilot-status
  install.sh ─▶ AA_MA_HOOKS row ─▶ ~/.claude/settings.json

2 Data flow (with shadow paths)
  stdin ─▶ fast path (no command name? exit) ─▶ jq (fail: raw match) ─▶ 256 KiB cap ─▶ strip ─▶ gated?
     ─▶ none | ask | autopilot checks ─▶ allow | ask        shadow: nil/empty → none; bad JSON → raw; error → ask

3 State machine (strip_literals scan)
  OUT ─'─▶ SQ ─'─▶ OUT      OUT ─"─▶ DQ ─"─▶ OUT (dropped if no $ or `)      OUT ─<<'X'─▶ HEREDOC ─X line─▶ OUT
  end of text in SQ/DQ/HEREDOC ─▶ UNTERMINATED (keep whole text)

4 Error flow
  any failure ─▶ ask (or none when no gated text) ; killed/timeout ─▶ fail open ─▶ soft_deny classifier

5 Deployment sequence
  feat/push-gate ─▶ /sole-dev-merge ─▶ main ─▶ install.sh (live worktree + settings row) ─▶ file watcher ─▶ all sessions gated

6 Rollback
  misfire ─▶ delete settings entry (hot reload, < 1 min) ─▶ remove table row ─▶ uninstall/install ─▶ revert merge via PR
```

### Stale Diagram Audit
`CLAUDE.md:52-70` architecture tree lists "10 hooks" and hook names: updated by M2 (count + push-gate). No other ASCII diagram in touched files.

## Implementation Tasks
Synthesized from this review's findings; each maps to a plan step. Effort ratios: features ~30x, tests ~50x.

- [ ] **T1 (P1, human: ~3h / CC: ~10min)** — push-gate.sh — fast path on command names + latency bats (D9)
  - Surfaced by: Section 7 — hook runs on every Bash call
  - Files: claude-code/hooks/push-gate.sh, tests/hooks/push-gate.bats
  - Verify: Step 2.2 bats; median < 50 ms over 20 runs
- [ ] **T2 (P1, human: ~2h / CC: ~5min)** — push-gate.sh — INFO line per ask, masked, 200 chars (D10)
  - Surfaced by: Section 8 — asks not logged
  - Files: claude-code/hooks/push-gate.sh, tests/hooks/push-gate.bats
  - Verify: bats asserts the line for `git push`
- [ ] **T3 (P1, human: ~2h / CC: ~5min)** — push-gate.sh — Autopilot sdm guard: installed copy only (A9, D7)
  - Surfaced by: spec review 2 K2
  - Files: claude-code/hooks/push-gate.sh, tests/hooks/push-gate.bats
  - Verify: repo-local stub rows ask; installed-path rows allow
- [ ] **T4 (P1, human: ~2h / CC: ~5min)** — push-gate.sh — `set -Eeuo pipefail` + ERR trap + `PUSH_GATE_FAULT` seam
  - Surfaced by: spec review 3 F1
  - Files: claude-code/hooks/push-gate.sh, tests/hooks/push-gate.bats
  - Verify: fault rows ask
- [ ] **T5 (P1, human: ~1h / CC: ~5min)** — docs — kill-switch exception at 5 lines + session-start header (R1)
  - Surfaced by: 0B surface-check; spec review 3 C1
  - Files: README.md, CLAUDE.md, claude-code/rules/engineering-standards.md, docs/spec/aa-ma-specification.md, claude-code/hooks/aa-ma-session-start.sh
  - Verify: Step 2.5 diff review; doc-count test green
- [ ] **T6 (P1, human: ~3h / CC: ~10min)** — push-gate.sh — glab and registry-publisher patterns (E1, E2)
  - Surfaced by: Step 0G cherry-picks
  - Files: claude-code/hooks/push-gate.sh, tests/hooks/push-gate.bats
  - Verify: E1/E2 rows; glab names per Step 2.1 docs check
- [ ] **T7 (P1, human: ~3h / CC: ~10min)** — hooks — `--autopilot-status` + session-start line (E3)
  - Surfaced by: Step 0G cherry-pick
  - Files: claude-code/hooks/push-gate.sh, claude-code/hooks/aa-ma-session-start.sh, tests/hooks/session-start.bats
  - Verify: 4 session-start cases
- [ ] **T8 (P2, human: ~30min / CC: ~5min)** — TODOS.md — P3 entries: uncaught publishers; audit item d
  - Surfaced by: spec review 2 C4; audit
  - Files: TODOS.md
  - Verify: Step 2.5 review
_No new tasks from Sections 1, 9, 10, 11._

### Completion Summary
```
  +====================================================================+
  |            MEGA PLAN REVIEW — COMPLETION SUMMARY                   |
  +====================================================================+
  | Mode selected        | SELECTIVE EXPANSION                         |
  | System Audit         | 2 doc findings (R1 kill switch, R2 :172)    |
  | Step 0               | mode D1; E1-E3 accepted; A7-A9 via D5-D7    |
  | Section 1  (Arch)    | 0 issues found                              |
  | Section 2  (Errors)  | 10 error paths mapped, 0 GAPS               |
  | Section 3  (Security)| 3 issues found, 0 High severity open        |
  | Section 4  (Data/UX) | 3 edge cases mapped, 0 unhandled            |
  | Section 5  (Quality) | 1 issue found                               |
  | Section 6  (Tests)   | Diagram produced, 0 gaps                    |
  | Section 7  (Perf)    | 1 issue found (D9)                          |
  | Section 8  (Observ)  | 1 gap found (D10)                           |
  | Section 9  (Deploy)  | 1 risk flagged (hot reload; M3 covers)      |
  | Section 10 (Future)  | Reversibility: 5/5, debt items: 1           |
  | Section 11 (Design)  | SKIPPED (no UI scope)                       |
  +--------------------------------------------------------------------+
  | NOT in scope         | written (8 items)                           |
  | What already exists  | written                                     |
  | Dream state delta    | written                                     |
  | Error/rescue registry| 10 rows, 0 CRITICAL GAPS                    |
  | Failure modes        | 6 total, 0 CRITICAL GAPS                    |
  | TODOS.md updates     | 2 items (kept in plan as M2 work)           |
  | Scope proposals      | 3 proposed, 3 accepted (SEL)                |
  | CEO plan             | written                                     |
  | Outside voice        | codex: unavailable (not installed; native timed out) |
  | Lake Score           | 1/1 recommendations chose complete option   |
  | Diagrams produced    | 6 (arch, data flow, state, error, deploy, rollback) |
  | Stale diagrams found | 1 (CLAUDE.md tree; updated in M2)           |
  | Unresolved decisions | 0                                           |
  | Reality rows         | 7/7 rows (PLAN_REALITY), 0 unverified       |
  +====================================================================+
```

### Unresolved Decisions
None.

## Eng Review (2026-12-22)

Target: `.claude/dev/active/push-gate/push-gate-plan.md` (named). Scope record: feature answers: none proposed; structure: A "Original arrangement" (D1, 2026-12-22); accepted scope: the plan as approved at the CEO review (18 files, 1 new hook); pending remedies: ER2.

Scope Challenge findings:
1. [INFORMATIONAL] (confidence: 9/10) tests/hooks/session-start.bats:31-33 — `HOME="$BATS_TMP_HOME" run bash "$HOOK"` then `[ -z "$output" ]`: a bats run inside an Autopilot session inherits `CLAUDE_AUTOPILOT=1`, so after E3 this existing test, and every push-gate row "without AP", flips. Required proof of the approved E3/D4 contract: both suites' `setup()` run `unset CLAUDE_AUTOPILOT` and set `HOME` to a temp dir. Disposition: carried forward (no new behaviour).
2. [INFORMATIONAL] (confidence: 7/10) plan Global Constraints (output forms) — the ask reason, allow `systemMessage` and `hooks.log` line embed command text; `9e48db45` "strip control characters in hook messages" set the repo's precedent for other hooks. Disposition: pending, ER2.
3. [INFORMATIONAL] (confidence: 8/10) plan Global Constraints "Output only these forms" — nothing proves every stdout is valid JSON. Required proof of the approved output contract: the bats `decide` helper parses stdout with `jq -e` and fails on invalid JSON. Disposition: carried forward.
4. [INFORMATIONAL] (confidence: 7/10) claude-code/hooks/lib/aa-ma-log.sh:145-163 — `fail_open_notice` already prints the WARN log line plus `systemMessage` (with a no-`jq` fallback); the no-`jq`/bad-JSON path reuses it rather than writing its own. Disposition: carried forward (reuse ladder rung 1).

## Decision ledger

### ER2: strip control characters from command text in hook output
Finding: 2, INFORMATIONAL, 7/10, plan Global Constraints; precedent commit 9e48db45; reviewer: plan-eng-review
Plan baseline: command text reaches reason/systemMessage/log through `jq --arg` only (S4, CEO review); no stripping
Runtime evidence: `jq --arg` escapes control bytes as JSON `\u001b`, which the client may render; behaviour in the Claude Code prompt is unknown (not probed)
Comparison grid:
| Commitment | Current | A | B |
|---|---|---|---|
| ER2 control characters in command text shown or logged | kept (escaped by jq) | removed with `tr -d '\000-\010\013-\037\177'` before use; newline and tab become spaces; one bats row | kept |
| D10 ask log line (approved) | reason + masked command, 200 chars | unchanged, after stripping | unchanged |
| S4 jq --arg (approved) | yes | yes | yes |
Question D2:
D2 — Strip control characters from command text before showing or logging it?
Project/branch/task: aa-ma-forge feat/push-gate; push-gate.sh puts the command text into the prompt reason, the Autopilot message and hooks.log.
ELI10: A command can contain invisible terminal control bytes (colour codes, cursor moves). Shown in the permission prompt or written to the log, they could make the prompt or the log lie about what is being approved. This repo already strips them in other hook messages (commit 9e48db45).
Stakes if we pick wrong: skip it and a crafted command could disguise itself in the very prompt meant to stop it; strip it and a debugging log shows spaces where tabs were.
Recommendation: Strip because the prompt is the gate's only output and must show the command faithfully, and the repo already does this elsewhere.
Completeness: A=10/10, B=6/10
Net: one tr call and one test against a prompt that can be made to lie.
Header: D2 strip
Options:
A) Strip control chars (recommended)
Remove bytes 0x00-0x08, 0x0B-0x1F and 0x7F from command text before it enters the reason, systemMessage or log line; turn newline and tab into spaces. One bats row: a command with an ESC sequence shows no 0x1B in stdout or the log. Effort S (human ~30min / CC ~5min), risk low. ✅ the prompt shows the command as typed, ✅ matches the repo precedent in 9e48db45. ❌ multi-line commands appear on one line in the log.
B) Keep as is
jq --arg escaping only. ✅ no extra code. ❌ control sequences can reach the prompt and the log.
State: approved
Actual answer: A "Strip control chars (recommended)", AskUserQuestion 2026-12-22
Accepted scope: remove 0x00-0x08, 0x0B-0x1F, 0x7F from command text before reason/systemMessage/log; newline and tab to spaces; one bats row (ESC sequence absent from stdout and log)
History: none

### ER3: fast path reads the command text only, whole words (amends D9)
Finding: side-agent note relayed by the maintainer, 2026-12-22 — the D9 fast path checked raw stdin, which carries `cwd` and `transcript_path` (hooks research §6); these sessions' paths contain `github_private`/`-github-private-`, so "git" is always present and the fast path never fires; the timing test used temp dirs and would pass anyway
Plan baseline: D9 "Fast path + latency check (recommended)", raw stdin substring check
Runtime evidence: cwd `/home/.../projects/github_private/aa-ma-forge` (this session); transcript path contains `-github-private-`; both read in this session
Comparison grid: not built; the maintainer gave the remedy directly
State: approved
Actual answer: maintainer instruction, 2026-12-22: "Ask that the shortcut look only at the command text, matching whole words."
Accepted scope: one `jq` extraction of `.tool_input.command`; whole-word match on it only; no fast path without `jq`; proof rows (a)-(c) with a `github_private` cwd, a `/git/` path segment and a git-mentioning description, using the existing `HOOK_DEBUG`/`log_debug` trace
History: D9 as first approved (raw stdin check) superseded by this row

### ER2 (reopened): what the prompt and log show
Finding: Section 2 code quality, INFORMATIONAL, 8/10, claude-code/hooks/lib/aa-ma-log.sh:76-90 — `_aa_ma_log_oneline` turns every control character (C0, DEL, C1 incl. U+009B) into a space and `mask_secrets` redacts secrets in every log line; the Bash permission prompt already shows the command itself; reviewer: plan-eng-review
Plan baseline: ER2 A (D2, 2026-12-22): `tr -d` control bytes from command text before reason/systemMessage/log
Runtime evidence: helper behaviour read at aa-ma-log.sh:76-90; that the Bash prompt displays the full command is observed in every prompt of this session
Comparison grid:
| Commitment | Current (ER2 A) | A | B |
|---|---|---|---|
| reason / systemMessage content | raw command, `tr -d` stripped | fixed vocabulary only: the matched form (`git push`, `gh pr merge`, …) plus branch and remote, each through `aa_ma_sanitize_lines` + `_aa_ma_log_oneline`; never the raw command | raw command, `tr -d` stripped |
| hooks.log ask line (D10) | reason + command 200 chars, masked | unchanged: the logger already masks secrets and control characters | unchanged |
| new helper | `printable` (tr) | none: reuse aa-ma-log.sh / aa-ma-parse.sh | `printable` |
| ESC bats row (ER2) | yes | yes: stdout and log contain no 0x1B | yes |
Question D3:
D3 — ER2 reopened: show only the matched command form in the prompt, and reuse the repo's log sanitiser?
Project/branch/task: aa-ma-forge feat/push-gate; ER2 (D2) planned a new tr-based strip of command text before it is shown or logged.
ELI10: Two facts change the picture. The Bash permission prompt already shows you the full command, so the gate's reason does not need to repeat it. And the repo's logger (aa-ma-log.sh:76-90) already turns every control character into a space and redacts secrets in every log line. So the reason can name just what was matched ("git push", "gh pr merge", with the branch), and the log can rely on the existing sanitiser, with no new helper.
Stakes if we pick wrong: keep the tr helper and you maintain a second, weaker sanitiser (no C1, no secret masking); switch and the reason text is shorter (it names the form, not the whole command).
Recommendation: Fixed vocabulary + reuse because it removes untrusted text from the prompt entirely and reuses a tested sanitiser that also masks secrets.
Completeness: A=10/10, B=7/10
Net: no raw command in the prompt and no new helper, versus a second sanitiser that misses C1 and secrets.
Header: D3 ER2
Options:
A) Fixed vocabulary + reuse (recommended)
Reason and systemMessage name only the matched form from a fixed list plus branch/remote/file names, each passed through aa_ma_sanitize_lines and _aa_ma_log_oneline; hooks.log lines go through the existing logger (control chars to spaces, secrets redacted). No new helper. The ESC bats row stays. Effort S (human ~1h / CC ~5min), risk low. ✅ no untrusted command text in the prompt at all, ✅ reuses a sanitiser that also masks secrets and C1 controls. ❌ the reason no longer quotes the full command (the prompt itself still shows it).
B) Keep ER2 as approved
A new tr-based printable helper strips C0/DEL from the raw command before it is shown or logged. ✅ the reason quotes the whole command. ❌ a second sanitiser that misses C1 controls and does not mask secrets in the prompt.
State: approved
Actual answer: A "Fixed vocabulary + reuse (recommended)", AskUserQuestion 2026-12-22
Accepted scope: stdout never carries the raw command; reason/notice/systemMessage from a fixed vocabulary plus names through aa_ma_sanitize_lines + _aa_ma_log_oneline; hooks.log via the existing logger; no new helper; ESC bats row kept
History: ER2 A approved 2026-12-22 (D2); reopened on evidence aa-ma-log.sh:76-90 and the prompt already showing the command

### Outside voice (native Claude Plan subagent, 2026-12-22; not outside coverage)
8 findings. Carried without a question: 6 (do not pre-cut the command for the ask log; `mask_secrets` caps with an overlap window, aa-ma-log.sh:76-80 — factual correction of D10's order); 7 (`g\it push` joins the header's not-caught list, decision 1); 8 (a test runs every ask/allow matrix command through the fast-path predicate alone and asserts it is never skipped — required proof of ER3's superset claim); 5 (the live-worktree `sdm.sh` can be edited by a model working around the gate: recorded in the header as a limit under decision 1's accident-only threat model). Questions: ER4-ER7.

### ER4: ERR trap inside command substitutions (outside voice 1, CRITICAL, 10/10)

> Superseded at Phase 4.5 (2026-12-22) by V1: probes showed a `set -u` exit skips the `ERR` trap and a fault inside a function used as a condition is ignored, so the hook uses an `EXIT` trap with a `DECIDED` flag and predicate statuses 0/1/2 (Global Constraints "Shell mode"). The maintainer approved V1.
Finding: plan Global Constraints "Shell mode" — probe in scratch: `set -Eeuo pipefail; trap 'emit_ask; exit 0' ERR; s=$(f)` with `f` failing prints `PARENT CONTINUED, s=[{"ask":"internal"}]`, rc 0: the ask lands in the variable and the gate fails open; `x=$(jq …)` failing does the same
Plan baseline: S3 (CEO review): `set -Eeuo pipefail` + `trap 'emit_ask "internal error"; exit 0' ERR`; `PUSH_GATE_FAULT` in a directly called function
Runtime evidence: probe output above (bash on this machine)
Comparison grid:
| Commitment | Current | A | B |
|---|---|---|---|
| decision output channel | stdout | real stdout saved as fd 3 at start; emit_* write to fd 3 only | stdout |
| trap in a subshell | prints ask into the variable, exit 0 | `[[ $BASHPID != $$ ]]` → `exit 1` silently (the failure reaches the parent's own trap) | no ERR trap; every call's status checked explicitly |
| fault seams | one (direct function) | two: direct, and inside `$(strip_literals …)` and `$(jq …)` | per-call checks tested per call |
Question D4:
D4 — ER4: make the crash path fail closed inside $(…) too?
Project/branch/task: aa-ma-forge feat/push-gate; the plan's ERR trap prints an ask and exits 0.
ELI10: I tested it: when the failure happens inside $(…), the trap runs in that inner shell, so the "ask" text is captured as a variable's value and the hook carries on as if nothing happened. Result: no decision, so the push goes through. The fix keeps the real output on a separate channel (fd 3) and makes an inner shell just fail, so the outer shell's trap asks once.
Stakes if we pick wrong: keep it and any error inside the scanner or a jq call silently lets a publish through.
Recommendation: fd 3 + BASHPID guard because it closes the hole for every $(…) at once and keeps one decision per call.
Completeness: A=10/10, B=7/10
Net: two lines of plumbing and one test against a silent fail-open in the gate's error path.
Header: D4 trap
Options:
A) fd 3 + BASHPID guard (recommended)
Save stdout as fd 3 at start; emit_ask/emit_allow write only to fd 3; the ERR trap, when BASHPID differs from $$, exits 1 without printing, so the parent's trap asks exactly once. A second fault seam fails inside $(strip_literals …) and $(jq …); bats asserts exactly one ask JSON on stdout. Effort S (human ~1h / CC ~5min), risk low. ✅ every $(…) fails closed, ✅ never two JSON objects. ❌ fd plumbing a maintainer must understand (commented).
B) No ERR trap, explicit checks
Drop set -e and the trap; check every call's exit status by hand. ✅ no trap subtleties. ❌ every new call must remember its check, the fail-open bug class this repo's history keeps hitting.
State: approved
Actual answer: A "fd 3 + BASHPID guard (recommended)", AskUserQuestion 2026-12-22
Accepted scope: exec 3>&1 at start; emit_* to fd 3 only; ERR trap exits 1 silently when BASHPID != $$; second fault seam inside $(strip_literals …); bats asserts exactly one ask JSON
History: none

### ER5: scan cost (outside voice 2, CRITICAL, 10/10)
Finding: plan "256 KiB cap" — probe: a per-character bash loop over N bytes takes C.UTF-8 16 KiB 1.44 s, 64 KiB 24.90 s; LC_ALL=C 16 KiB 0.28 s, 64 KiB 6.43 s (quadratic); a command under 256 KiB can pass the 5 s timeout and fail open; the 300 KiB rows skip the scan and cannot catch it
Plan baseline: S3: 256 KiB cap, over it raw match
Runtime evidence: the timings above, this machine
Comparison grid:
| Commitment | Current | A | B |
|---|---|---|---|
| scan locale | caller's | `LC_ALL=C` inside the scanner | `LC_ALL=C` inside awk |
| cap | 256 KiB | 16 KiB (over it: raw match, as now) | 256 KiB |
| scanner | bash loop | bash loop | one awk state machine (linear) |
| timing row | none under the cap | 16 KiB - 1 byte command decides in under 1 s | 250 KiB command decides in under 1 s |
Question D5:
D5 — ER5: keep the quote scanner fast enough that it can never hit the 5 s timeout?
Project/branch/task: aa-ma-forge feat/push-gate; the scanner walks the command one character at a time in bash.
ELI10: I timed it. Bash's per-character loop gets slower and slower with length: 64 KiB takes 25 s in UTF-8 and 6 s even in the plain C locale. Anything past the 5 s timeout fails open. Either keep the bash loop but lower the cap to 16 KiB (0.3 s measured) and force the C locale, or rewrite the scanner in awk, which is linear.
Stakes if we pick wrong: keep 256 KiB and a big heredoc command silently skips the gate.
Recommendation: C locale + 16 KiB cap because it is the smallest change, measured safe, and big commands still get the raw-match check.
Completeness: A=9/10, B=10/10
Net: a lower cap with a coarser check for huge commands, versus a second language in the hook.
Header: D5 scan
Options:
A) C locale + 16 KiB cap (recommended)
Run the scanner under LC_ALL=C; commands over 16 KiB skip stripping and ask if a gated name appears anywhere (false prompts possible for huge heredocs that mention one). Timing row: a 16 KiB - 1 byte command decides in under 1 s. Effort S (human ~30min / CC ~5min), risk low. ✅ measured 0.28 s at 16 KiB, ✅ stays pure bash. ❌ huge heredoc file writes that mention git push will prompt.
B) awk scanner, keep 256 KiB
One awk program does the quote/heredoc scan under LC_ALL=C in linear time. Timing row at 250 KiB under 1 s. Effort M (human ~3h / CC ~15min), risk medium (a second language, ported tests). ✅ no false prompts on big heredocs, ✅ linear. ❌ two languages in one hook; the scanner and its tests get harder to read.
State: approved
Actual answer: A "C locale + 16 KiB cap (recommended)", AskUserQuestion 2026-12-22
Accepted scope: scanner under LC_ALL=C; cap 16 KiB (over it: raw match); timing row 16 KiB - 1 byte under 1 s; 17 KiB rows
History: none

### ER6: no-jq fallback reads raw stdin (outside voice 3, INFORMATIONAL, 8/10)
Finding: plan "Without jq … ask if the raw stdin matches push|merge|release|sdm.sh" — raw stdin carries cwd, transcript_path and description (hooks research §6); a cwd such as `release-tools` or a description "push the fix" makes every command ask while jq is missing; temp-dir fixtures hide it
Plan baseline: CEO A2/Q16 fallback: raw stdin match
Runtime evidence: the same mechanism as ER3 (cwd/transcript paths observed in this session)
Comparison grid:
| Commitment | Current | A | B |
|---|---|---|---|
| no-jq input | raw stdin | the JSON `"command"` string, extracted with a bash regex that honours `\"` escapes; if extraction fails, raw stdin | raw stdin |
| row | `ls` → none (temp dirs) | cwd containing `release` and description "push the fix" + `ls` → none | as now |
Question D6:
D6 — ER6: when jq is missing, look only at the command string?
Project/branch/task: aa-ma-forge feat/push-gate; the no-jq fallback greps the whole hook input.
ELI10: Same trap as the fast path: the hook input also carries the folder path and a description. If jq is missing and the folder is called release-tools, every single command would prompt. A small bash regex can pull out just the command string even without jq; if that fails, fall back to the whole input as now.
Stakes if we pick wrong: keep it and a broken jq install makes every command prompt in some folders.
Recommendation: Extract the command string because it fixes the same flaw ER3 fixed, and still fails closed when extraction fails.
Completeness: A=9/10, B=6/10
Net: one regex against prompt storms on a broken install.
Header: D6 no-jq
Options:
A) Extract command string (recommended)
Without jq, take the value of "command" with a bash regex that honours escaped quotes; match only that; if it cannot be extracted, match the raw stdin as now. New row: cwd with release, description "push the fix", command ls, no jq: no decision. Effort S (human ~1h / CC ~5min), risk low. ✅ no prompt storms in odd folder names, ✅ still asks when extraction fails. ❌ a hand regex over JSON (fallback path only).
B) Keep raw stdin
As planned. ✅ simplest. ❌ with jq missing, folder names or descriptions can make every command prompt.
State: approved
Actual answer: A "Extract command string (recommended)", AskUserQuestion 2026-12-22
Accepted scope: no-jq path extracts the JSON command value by bash regex; raw stdin only if extraction fails; row with cwd release-tools + description push the fix + ls: none
History: none

### ER7: slow-path latency bound (outside voice 4, INFORMATIONAL, 7/10)
Finding: plan fast-path proof (c) times only `ls`; in this repo most commands contain the whole word git or uv, so the slow path is the common path and has no bound
Plan baseline: P1/D9 + ER3: one timing assertion (`ls`, median < 50 ms)
Runtime evidence: unknown (hook not built); scan cost per ER5 probe
Comparison grid:
| Commitment | Current | A | B |
|---|---|---|---|
| slow-path timing rows | none | median of 20 runs < 150 ms for a 3 KiB `git commit -F - <<'EOF'` heredoc and for `uv run pytest -q` | none |
Question D7:
D7 — ER7: add a latency bound for the common slow path?
Project/branch/task: aa-ma-forge feat/push-gate; the only timing test covers ls, which takes the fast path.
ELI10: In this repo most commands mention git or uv, so they take the full check, not the shortcut. Nothing bounds how long that takes. Two more timing rows would catch a change that makes every git command slow.
Stakes if we pick wrong: skip it and a slow scanner change could add delay to most commands unnoticed.
Recommendation: Add the two rows because the slow path is the common path here and the cost is two tests.
Completeness: A=9/10, B=6/10
Net: two timing tests against unbounded delay on most commands.
Header: D7 latency
Options:
A) Add slow-path bounds (recommended)
Median of 20 runs under 150 ms for a 3 KiB commit heredoc and for uv run pytest -q, HOOK_DEBUG off. Effort S (human ~30min / CC ~5min), risk low (timing tests can be noisy; the median limits that). ✅ guards the common path, ✅ catches regressions in the scanner. ❌ two more timing-sensitive tests.
B) No extra bounds
Only the ls fast-path timing. ✅ fewer timing tests. ❌ the common path is unmeasured.
State: approved
Actual answer: A "Add slow-path bounds (recommended)", AskUserQuestion 2026-12-22
Accepted scope: medians of 20 runs under 150 ms for a 3 KiB commit-message heredoc command and for uv run pytest -q
History: none

Approval readiness: PASS (ER2 reopened D3, ER3 maintainer instruction 2026-12-22, ER4 D4, ER5 D5, ER6 D6, ER7 D7; structure D1; Scope Challenge findings 1, 3, 4 and outside-voice 5-8 carried as required proof, factual corrections or stated limits under decision 1).

## Eng Review output (2026-12-22)

### Reality rows
```
REALITY: premise-table pass unverified=0; CEO-phase corrections R1/R2 applied .claude/dev/active/push-gate/push-gate-plan.md:116
REALITY: already-done pass origin/main has nothing since 2026-12-20 on the named files b043056e
REALITY: surface-check pass bats 1.13 --filter-tags, claude --settings/--permission-mode, aa-ma-sync --aa-ma-only verified tests/hooks/session-start.bats:16
REALITY: binding-decisions pass A1-A9 + D1-D10 binding docs/superpowers/specs/2026-12-21-push-gate-design.md:46
REALITY: numbers pass 18 changed files counted from the Contract .claude/dev/active/push-gate/push-gate-plan.md:145
REALITY: deferred-asks pass no linked issue .claude/dev/active/push-gate/push-gate-plan.md:17
REALITY: pr-count pass 2 PRs per precedent .claude/dev/completed/deps-and-hardening/deps-and-hardening-plan.md:30
PLAN_REALITY: phase=eng rows=7/7 missing=none unverified=0 verdict=complete
```

### NOT in scope (Eng additions)
- An awk scanner (ER5 B, declined via D5): commands over 16 KiB use the raw-match check instead.
- Hardening the live-worktree `sdm.sh` against in-place edits (outside-voice 5): deliberate circumvention, outside decision 1's threat model; stated in the header.
- `g\it push` and other backslash-split names (outside-voice 7): stated limit.

### What already exists (Eng additions)
- `aa-ma-log.sh` `_aa_ma_log_oneline` / `mask_secrets` (`:76-90`) and `aa-ma-parse.sh` `aa_ma_sanitize_lines` (`:583`): reused for every displayed or logged name (D3); no new sanitiser.
- `aa-ma-log.sh` `fail_open_notice` (`:145-163`) and `log_debug` with `HOOK_DEBUG` (`:140-143`): reused for the no-`jq` notice and the fast-path proof.

### Diagrams (Eng update to CEO diagram 2)
```
stdin ─▶ jq extract .tool_input.command ─┬─ jq missing/bad JSON ─▶ regex-extract "command" (else raw) ─▶ ask | none (+WARN)
                                          └─ ok ─▶ fast path: no gated name as a whole word in the command? ─▶ none
                                                   └─▶ > 16 KiB? ─ yes ─▶ raw match ─▶ ask | none
                                                                  └ no ─▶ LC_ALL=C strip ─▶ gated? ─▶ none | ask | autopilot checks ─▶ allow | ask
errors anywhere ─▶ ERR trap: in $(…) exit 1 ─▶ parent trap ─▶ one ask on fd 3
```

### Failure modes (Eng additions)
| New path | Realistic failure | Test | User sees |
|---|---|---|---|
| fault inside `$(…)` | jq or scanner fails in a substitution | `PUSH_GATE_FAULT=subst` row, exactly one ask | prompt |
| long command | 15.9 KiB heredoc | under-cap timing row (< 1 s) | normal decision |
| no `jq`, odd folder name | cwd `release-tools` | no-`jq` `release-tools` row | nothing (no storm) |
| fast path in a github folder | cwd and description mention git | proof rows (a)-(d) | nothing; slow path only when the command names a tool |
Critical gaps: 0.

### Worktree parallelization strategy
Sequential implementation, no parallelization opportunity: one primary module (`claude-code/hooks/`), and every step depends on the bats matrix committed in Step 2.1.

## Implementation Tasks (Eng review)
Synthesized from this review's findings. Effort ratios: features ~30x, tests ~50x.

- [ ] **E1 (P1, human: ~1h / CC: ~5min)** — push-gate.sh — fd 3 output and BASHPID-guarded ERR trap, second fault seam (ER4, D4)
  - Surfaced by: Outside voice 1 — trap inside `$(…)` fails open (probe confirmed)
  - Files: claude-code/hooks/push-gate.sh, tests/hooks/push-gate.bats
  - Verify: `PUSH_GATE_FAULT=subst` row yields exactly one ask JSON
- [ ] **E2 (P1, human: ~30min / CC: ~5min)** — push-gate.sh — LC_ALL=C scan, 16 KiB cap, under-cap timing row (ER5, D5)
  - Surfaced by: Outside voice 2 — quadratic scan (64 KiB 6.43 s in C, 24.9 s UTF-8)
  - Files: claude-code/hooks/push-gate.sh, tests/hooks/push-gate.bats
  - Verify: 16 KiB - 1 byte row under 1 s; 17 KiB rows
- [ ] **E3 (P1, human: ~1h / CC: ~5min)** — push-gate.sh — fast path on command text, whole words, plus proof rows (ER3)
  - Surfaced by: maintainer-relayed side-agent note; Outside voice 8
  - Files: claude-code/hooks/push-gate.sh, tests/hooks/push-gate.bats
  - Verify: proof rows (a)-(d)
- [ ] **E4 (P1, human: ~1h / CC: ~5min)** — push-gate.sh — fixed-vocabulary reason and message; reuse log sanitiser (ER2, D3)
  - Surfaced by: Code Quality — duplicate sanitiser
  - Files: claude-code/hooks/push-gate.sh, tests/hooks/push-gate.bats
  - Verify: ESC row; stdout never holds the raw command
- [ ] **E5 (P2, human: ~1h / CC: ~5min)** — push-gate.sh — no-`jq` command-string extraction (ER6, D6)
  - Surfaced by: Outside voice 3
  - Files: claude-code/hooks/push-gate.sh, tests/hooks/push-gate.bats
  - Verify: `release-tools` row
- [ ] **E6 (P2, human: ~30min / CC: ~5min)** — tests — slow-path latency bounds (ER7, D7)
  - Surfaced by: Outside voice 4
  - Files: tests/hooks/push-gate.bats
  - Verify: medians under 150 ms
- [ ] **E7 (P1, human: ~30min / CC: ~5min)** — tests — isolate both suites from CLAUDE_AUTOPILOT and HOOK_DEBUG; jq -e on every stdout
  - Surfaced by: Scope Challenge findings 1 and 3
  - Files: tests/hooks/push-gate.bats, tests/hooks/session-start.bats
  - Verify: suites pass when run with CLAUDE_AUTOPILOT=1 exported
_No new tasks from Architecture review._

### Unresolved decisions (Eng review)
None.

### Completion summary (Eng review)
- Step 0: Scope Challenge — scope accepted as-is (structure D1: original arrangement)
- Reality rows: 7/7 applicable rows emitted (PLAN_REALITY complete), 0 unverified premises
- Architecture Review: 0 issues found
- Code Quality Review: 1 issue found (duplicate sanitiser; resolved D3)
- Test Review: diagram produced, 0 gaps identified
- Performance Review: 0 issues found (fast-path flaw handled as ER3 before this section)
- NOT in scope: written
- What already exists: written
- TODOS.md updates: 0 items proposed to user
- Failure modes: 0 critical gaps flagged
- Unresolved decisions: 0 in this review
- Outside voice: codex unavailable (not installed); native Claude Plan fallback completed (8 findings: 4 resolved by D4-D7, 4 carried); no outside coverage
- Parallelization: 0 lanes, 0 parallel / 7 sequential
- Lake Score: 2/3 (eligible: ER2 via its latest answer D3, ER4 D4, ER5 D5; D3 and D4 chose the 10/10 option; D5 chose 9/10 over the awk rewrite; D6 and D7 offered no 10/10 option)

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 1 | CLEAR | 3 proposals, 3 accepted, 0 deferred |
| Outside Review | codex (`/plan-ceo-review` and `/plan-eng-review` outside voice) | Independent 2nd opinion | 2 | unavailable | codex not installed; CEO-phase native fallback timed out (no findings credited); Eng-phase native fallback completed: 8 findings (native, not outside coverage); 8 resolved; 0 unresolved |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 1 | ISSUES OPEN | 1 issues, 0 critical gaps (the issue is resolved in the plan by D3; status is issues_open because issues_found > 0) |
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | — | — |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | — | — |

- **OUTSIDE COVERAGE:** codex, plan-review phase, unavailable twice (not installed). CEO phase: native fallback stopped at the five-minute limit. Eng phase: native Claude Plan fallback completed with 8 findings, all dispositioned (D4-D7 approved; 5-8 carried); native results are not outside coverage.
- **VERDICT:** CEO CLEARED. Eng review completed with all findings resolved and 0 unresolved decisions; its log status is ISSUES OPEN by rule (issues_found = 1), so eng review required by the dashboard rule.

NO UNRESOLVED DECISIONS


---

## Scope change 2026-12-23: Autopilot allow-path hardening (Milestone 3)

Recorded, not rewritten: the sections above are the plan as approved. During Milestone 3 an allow-path effects audit (security-auditor, verified by the lead) found that the Autopilot allow could push a default branch when the local origin/HEAD is stale or moved, could publish any readable file into a PR body via `sdm.sh ship --notes`, could publish committed credentials unscanned (neither form scanned for credentials), and let session env switch off ship's scans; plus origin URL rewrites, long-lived non-default branches and CI-config pushes. A9 had pinned only the command's shape. Ste chose (AskUserQuestion) to harden before go-live and to allow only `sdm.sh ship`, which gains a credential scan. Sub-steps 3.4-3.7 in tasks.md (drafted as 3.0a-3.0d) carry the criteria; Milestone 3 becomes Audit-Profile full with Critical-Path hook-modification. Plain `git push -u origin HEAD` asks in every session from then on.

### Scope change 2026-12-23 (second): Autopilot removed

Recorded, not rewritten. After Steps 3.5-3.6, Ste asked whether the new hooks were needed, safe or counterproductive. Measured: Autopilot was ~250 of push-gate's 1,284 lines and 81 of its 272 bats rows, and the only part that could be less safe than no hook; a security review then showed the Step 3.5 CI-config check missed workflow changes from a subfolder cwd and in merge-only commits. Ste's answers (AskUserQuestion): step-away runs happen sometimes; when work is ready the session should stop and wait; remove Autopilot. push-gate becomes ask-only. The credential scan in `private_terms.py` (Step 3.6) stays. Old Step 3.7 splits into 3.7 (remove Autopilot, test first) and 3.8 (review, merge, install); 3.2 now checks that `CLAUDE_AUTOPILOT=1` changes nothing.
