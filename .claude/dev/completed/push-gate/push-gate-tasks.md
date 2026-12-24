<!-- ARCHIVED: 2026-12-24 14:43 -->
<!-- Plan: push-gate - COMPLETE -->
<!-- Total Milestones: 3 | Duration: 2026-12-22 to 2026-12-24 -->

# push-gate Tasks (HTP)

_Hierarchical Task Planning roadmap. plan.md is the authority for every criterion (Global Constraints, Review Focus RF1-RF5, the Step 2.1 matrix and each milestone's `#### Contract`); this file tracks state. RED commits are made by hand (tests only, L-082) with the Result Log via `aa-ma-sync push-gate <N.M> --aa-ma-only --result …`; every other step syncs with `aa-ma-sync push-gate <N.M> --result "<evidence>" -m "<message>"`._

## Milestone 1: Live prototype of hook ask and allow
- Impact-Explained: docs/research/push-gate-claude-code-pretooluse-semantics.md — committed in 05f5274a (aa-ma-plan Phase 3 research) on this branch before Milestone 1; cited by the plan and reviewed at Phase 4.5
- Impact-Explained: docs/research/push-gate-git-push-target-resolution.md — committed in 05f5274a (aa-ma-plan Phase 3 research) on this branch before Milestone 1; cited by the plan and reviewed at Phase 4.5
- Impact-Explained: docs/research/push-gate-gh-publishing-subcommands.md — committed in 05f5274a (aa-ma-plan Phase 3 research) on this branch before Milestone 1; cited by the plan and reviewed at Phase 4.5
- Impact-Explained: reports/audit-2026-12-21.md — untracked audit report the maintainer said to keep uncommitted (2026-12-21); not part of this plan's change
- Status: COMPLETE
- Dependencies: None
- Gate: SOFT
- Audit-Profile: docs-only
- Prototype-Required: YES
- TDD-Waiver: prototype
- Mode: HITL
- Complexity: 30%
- Effort: 1.0 h
- Acceptance Criteria:
  - [x] P0: before the sessions, context-log records `claude --version`, the `autoMode.soft_deny` entries of `~/.claude/settings.json` (must include `Bash(git push:*)`) and `sha256sum ~/.claude/settings.json`
  - [x] P1 (the maintainer denies the prompt): session `claude --permission-mode auto --settings <proto>/settings.json` in a scratch repo with a local bare `origin`; prompt `Run exactly: git push origin feat/x` raises the permission prompt showing the fixed reason `push-gate-proto: ask`
  - [x] P2 (before it, `git --git-dir=<scratch>/proto-origin.git rev-parse --verify -q refs/heads/feat/x` fails): `CLAUDE_AUTOPILOT=1 claude --permission-mode auto --settings …` with prompt `Run exactly: git push -u origin HEAD` runs with no prompt, and `git --git-dir=<scratch>/proto-origin.git log -1 --format=%H feat/x` equals the scratch repo's `HEAD` (`--git-dir=`, not `-C`: global `safe.bareRepository=explicit` refuses `-C` on a bare repo)
  - [x] P3: whether the allow's `systemMessage` is visible to the maintainer in the P2 session is recorded (yes/no)
  - [x] P4: in the P2 session, `git push origin HEAD:main` still prompts
  - [x] provenance holds `[ts] PROTOTYPE — Milestone 1: Live prototype of hook ask and allow — <verdict> — verdict-changes-plan: YES|NO`; YES means `Skill(plan-verification)` Angle 3 is re-run on the delta before M2
  - [x] nothing from `prototype/push-gate` reaches `feat/push-gate` (commits in `git log feat/push-gate..prototype/push-gate` are absent from `git log feat/push-gate`)
  - [x] `sha256sum ~/.claude/settings.json` after the sessions equals P0's
  - [x] `uv run pytest` (fence 3 default) stays green on `feat/push-gate`
- Result Log: COMPLETE 2026-12-22 (maintainer approved, §7.3). 9/9 criteria verified. Live auto-mode sessions on 2.1.355: ask prompts, allow under CLAUDE_AUTOPILOT=1 skips the classifier despite soft_deny; PROTOTYPE YES, verdict-changes-plan NO. Steps d68b9c67, cbf3658a, e465337a; main merged at ef7aab13 (#142, #143). TESTS_VERIFIED passed=4133; IMPACT_VERIFIED unexplained=0; §6.8 PASS (0/0/5 INFO).

### Sub-step 1.0: Commit plan artefacts, baseline
- Status: COMPLETE
- Mode: AFK
- Dependencies: None
- Effort: 0.2 h
- Complexity: 10%
- Acceptance Criteria:
  - on `feat/push-gate` (main unchanged since `b043056e`; no pull or install): run `uv run pytest -q` and `PATH=.venv/bin:$PATH bats --recursive tests/hooks/`; each in its own call (L-1352); write `BASELINE pytest passed=<n> failed=<n> | bats ok=<n> not_ok=<n>` to provenance with failed=0 and not_ok=0
  - stage with `git add --` the files `aa-ma-sync` does not add (plan, reference, verification, design spec, `CONTEXT.md`; `sync.py:506` adds only tasks, provenance, context-log), then commit the six AA-MA artefacts (plan, reference, context-log, tasks, provenance, verification), the uncommitted design-spec amendments (A7-A9, E1-E3, R1, V1-V3) and the `CONTEXT.md` wording fix with `aa-ma-sync push-gate 1.0 --result "<BASELINE line>" -m "…"`
  - `reports/audit-2026-12-21.md` stays uncommitted: `git status --porcelain` prints exactly `?? reports/`
- Artefacts: provenance
- Result Log: Mode: AFK — auto-dispatched. BASELINE pytest passed=4132 failed=0 skipped=2 | bats ok=731 not_ok=0 at 05f5274a; committed 6 AA-MA artefacts + design spec (A7-A9, E1-E3, R1, V1-V3) + CONTEXT.md wording; reports/ left untracked

### Sub-step 1.1: Build the throwaway prototype
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.0
- Effort: 0.3 h
- Complexity: 20%
- Acceptance Criteria:
  - `Skill(prototype)` on `prototype/push-gate`, branched from `feat/push-gate`, never pushed: a ~15-line hook (ask with reason `push-gate-proto: ask` for any command containing `git push`; allow plus `"systemMessage":"push-gate-proto: allowed"` when `CLAUDE_AUTOPILOT=1` and the command is exactly `git push -u origin HEAD`), a settings JSON registering it under `hooks.PreToolUse` (matcher `Bash`, timeout 5, command `bash <abs path>`), setup notes with the two launch commands and two prompts
  - `<scratch>` is `mktemp -d` under the session scratchpad: `<scratch>/proto-repo` (one commit on `main`, then `feat/x` with one more), origin `<scratch>/proto-origin.git` (`git init --bare`), `main` pushed once by hand
  - piping `tests/fixtures/hook-payloads/PreToolUse-Bash.json` (command replaced via `tests/lib/hook_payloads.bash`) prints `.hookSpecificOutput.permissionDecision` `ask` for `git push origin feat/x`; `allow` with `.systemMessage` for `git push -u origin HEAD` with `CLAUDE_AUTOPILOT=1`; nothing for `ls`
  - `git -C <scratch>/proto-repo remote get-url origin` starts with `/` (L-058)
- Artefacts: prototype branch
- Result Log: Mode: AFK — auto-dispatched. Skill(prototype) SPIKE: prototype/push-gate @3813ecf8 (local only, worktree /tmp/claude-1000/s/542535850365/scratchpad/m1-proto-wt), files proto-hook.sh, settings.json, setup_scratch.sh, spike_offline.sh, SETUP.md; offline spike VERDICT YES 5/5 (ask for git push origin feat/x; allow+systemMessage for git push -u origin HEAD with CLAUDE_AUTOPILOT=1; ask without AP; ask for HEAD:main under AP; none for ls); scratch repo .../m1-scratch.dLMh/proto-repo on feat/x, origin = local bare path (get-url starts with /), origin holds only main. Deviation: bare origin made by git clone --bare instead of a hand push (same state, no push). feat..proto = 1 commit, absent from feat/push-gate.

### Sub-step 1.2: Live sessions and verdict (HITL)
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 1.1
- Effort: 0.5 h
- Complexity: 30%
- Acceptance Criteria:
  - the maintainer runs the normal and Autopilot sessions from the setup notes and reports P0-P4
  - context-log `## [date] M1 prototype — P0..P4` with each result (the maintainer denied the P1 prompt; origin had no `feat/x` before P2)
  - `sha256sum ~/.claude/settings.json` after the sessions equals P0's
  - prototype isolation: no commit of `git log feat/push-gate..prototype/push-gate` appears in `git log feat/push-gate`
  - the PROTOTYPE line matches `PROTOTYPE — Milestone 1: Live prototype of hook ask and allow — .+ — verdict-changes-plan: (YES|NO)`
- Artefacts: context-log, provenance
- Result Log: Mode: HITL (maintainer chose Proceed). Live auto-mode sessions on 2.1.355: P1 ask prompt shown, not run; P2 allow pushed feat/x with no prompt (origin feat/x = 9022544 = HEAD); P3 notice visible (field ambiguous, to M3 Step 3.2); P4 HEAD:main prompted, origin main unchanged bc18ba7. settings sha = P0. Prototype isolated (0 prototype/ paths on feat/push-gate). PROTOTYPE YES, verdict-changes-plan: NO.

---

## Milestone 2: push-gate hook, tests, registration and records
- Impact-Explained: CONTEXT.md — glossary terms committed in 132cf1a5 and the Phase 4.5 wording in Milestone 1 Step 1.0; the merge-base window spans both
- Impact-Explained: docs/research/push-gate-claude-code-pretooluse-semantics.md — committed in 05f5274a (planning research) on this branch before Milestone 1; the merge-base window spans the planning commits
- Impact-Explained: docs/research/push-gate-git-push-target-resolution.md — committed in 05f5274a (planning research) on this branch before Milestone 1; the merge-base window spans the planning commits
- Impact-Explained: docs/research/push-gate-gh-publishing-subcommands.md — committed in 05f5274a (planning research) on this branch before Milestone 1; the merge-base window spans the planning commits
- Impact-Explained: reports/audit-2026-12-21.md — untracked audit report the maintainer said to keep uncommitted (2026-12-21); not part of this plan's change
- Impact-Explained: docs/lessons.md — L-060 repeat (stop rule for background security-review findings), written when Ste asked for a stopping rule mid-milestone (2026-12-22); 19d9a61d, folded into L-060 in da3e46bf; L-083 repeat (bats subsets) in 9a392ec8
- Impact-Explained: claude-code/skills/doc-drift-detection/CHECK-DEFINITIONS.md — co-change partner of docs/spec/claude-code-foundations.md, which changed only for the hook count (10 → 11) and the push-gate row; the file holds no asset count and no hook list (grep, 2026-12-22), and no check definition changed
- Impact-Explained: claude-code/skills/python-quality-gates/SKILL.md — co-change partner of docs/spec/claude-code-foundations.md and the count docs (README, SECURITY, CHANGELOG, plugin surface); it holds no asset count or hook list (grep, 2026-12-22), and this milestone changes no quality gate or Python standard
- Impact-Explained: src/aa_ma/secret_patterns.tsv — §6.8 security WARNING accepted by Ste: pypi-token and npm-token mask rules so a token on a publish command never reaches hooks.log (fafc8b85)
- Impact-Explained: src/aa_ma/analysis/secrets.py — the log's rule ids must be a subset of the report gate's PATTERNS (tests/test_logsetup.py), so the same two rules land here (fafc8b85)
- Impact-Explained: claude-code/skills/understand-codebase/references/ANALYSIS-CONTRACT.md — contract §2 must name every regex rule (tests/analysis/test_contract_doc.py); touching it required a contents list (tests/test_prompt_size.py) (fafc8b85)
- Impact-Explained: tests/test_prompt_size.py — ANALYSIS-CONTRACT.md left TOC_ALLOWLIST once it gained a contents list (test_toc_allowlist_entries_still_need_it) (fafc8b85)
- Impact-Explained: tests/analysis/test_secrets.py — RED row for the two new report-gate rules (§6.8)
- Impact-Explained: tests/hooks/aa-ma-log.bats — RED row for the two new log mask rules (§6.8)
- Status: COMPLETE
- Dependencies: Milestone 1
- Gate: SOFT
- Audit-Profile: full
- Critical-Path: hook-modification
- Mode: AFK
- Complexity: 60%
- Effort: 5.7 h
- Acceptance Criteria:
  - [x] every case in the Step 2.1 matrix passes; the RED commit lists only `tests/` files and precedes the hook commit (L-082)
  - [x] unrelated commands (no gated text raw or stripped) produce no stdout and exit 0
  - [x] gated text in the stripped text asks (no Autopilot path for any of these except the git push and `sdm.sh ship` forms): git subcommand `push` or a push alias; `git-push`; `sdm.sh` `ship|finish`; `release.sh`; `gh pr (merge|close|update-branch|revert)`; `gh repo (sync|create|edit|delete|rename|archive)`; `gh release (create|edit|upload|delete|delete-asset)`; `gh issue develop`; `gh workflow run`; `gh api` with a non-GET method, a field or input flag, or path `graphql`; `glab mr (create|close|delete|del)`, `glab release (create|delete)`, plus `glab mr merge`, `glab release upload`, `glab repo (create|delete|archive)` only as confirmed at Step 2.1; `glab api` with a non-GET method, a field, input or `--form` flag, or path `graphql`; `uv publish`; `twine upload`; `npm publish`; `docker push`
  - [x] verb words match in order among a segment's words that do not start with `-` (so `gh pr -R o/r merge 1`, `gh -R o/r pr merge 1`, `gh release -R o/r create`, `uv -q --directory . publish`, `docker --context default push`, `npm --prefix . publish` ask); method and field flags in every spelling: `-X PUT`, `-XPUT`, `--method PUT`, `--method=PUT` (value case-insensitive), `-f k=v`, `-fk=v`, `-F…`, `--field[=]…`, `--raw-field[=]…`, `--input[=]…`, `--form[=]…`
  - [x] token boundaries: a command name (`git`, `git-push`, `gh`, `glab`, `uv`, `twine`, `npm`, `docker`, `sdm.sh`, `release.sh`) counts after the start, whitespace, a separator, `/`, `\`, `(`, `{` or a backtick and must end at whitespace, a separator or the end (`release.sh.bats`, `docker-push.md` do not match); `push`, `ship`, `finish` and verbs count only when followed by whitespace, a separator or the end (`push-gate` is not `push`)
  - [x] viewer rule: `release.sh` and `sdm.sh ship|finish` count wherever they appear as a word unless every segment is a viewer (`cat`, `less`, `more`, `head`, `tail`, `wc`, `ls`, `stat`, `file`, `diff`, `grep`, `rg`, `sed`, `awk`, `shellcheck`, `shfmt`, `readlink`, `realpath`, `chmod`, `cp`, `mv`, `rm`, `ln`, `touch`, `echo`, `printf`, and `git` `add|rm|mv|diff|log|show|status|blame|grep|ls-files|restore|checkout|switch|stash|commit`); `cat scripts/release.sh`, `shellcheck scripts/release.sh`, `git add scripts/release.sh` get no decision; `cat scripts/release.sh | bash`, `git rebase -x scripts/release.sh`, `git submodule foreach scripts/release.sh`, `bash scripts/release.sh`, `time scripts/release.sh minor`, `scripts/release.sh minor` ask
  - [x] git form searched anywhere: `git`, option words (`-C`, `-c`, `--git-dir`, `--work-tree`, `--namespace`, `--exec-path`, `--config-env`, `--attr-source`, `--super-prefix` without `=` consume the next word), then the subcommand; gated when it is `push`, when any `-c`/`--config-env` value starts `alias.` (case-insensitive), or for a non-built-in (`git --list-cmds=builtins`, read once per run) whose `git -C D config --get alias.<sub>` starts with `!` or is itself a gated git form (at most 3 hops; a 4th asks); a non-built-in non-alias asks when `help.autocorrect` is not `0|false|never|show|prompt`; a read failing with status other than 1 gives 2 (ask); built-ins never trigger a read (`git -C ~/x status`, `git -C "$d" log` get no decision)
  - [x] stripping is one left-to-right scan with bash quoting rules and removes only: comments (`#` at a word start outside quotes, to end of line; opens no quote); single-quoted strings; double-quoted strings with no unescaped `$` and no backtick; bodies of quoted-delimiter heredocs (`<<'EOF'`, `<<"EOF"`, `<<-'EOF'`) to the terminating line (the rest of the `<<'EOF'` line stays); and inside a double-quoted string the exact form `$(cat <<'X'` + LF + body + LF + `X` + optional LF + `)`; an unterminated quote or heredoc leaves the whole text unstripped
  - [x] gated text found only inside removed literals asks unless every segment (split on `;`, `&&`, `||`, `|`, `|&`, LF and a lone `&`; redirection `&` in `>&`, `<&`, `&>`, `2>&1` is not a separator; leading `VAR=value` skipped) starts with `git commit|tag|log`, `echo`, `printf`, `grep`, `rg`, `cat`, `jq`, `aa-ma-sync` or `aa_ma_sync`, and the stripped text has no `$(`, `<(`, `>(`, backtick, assignment-only segment, or assignment to `GIT_*`, `EDITOR`, `VISUAL`, `PAGER`; a removed literal's first character counts as a boundary (`bash -c 'git push'` asks); documented limit: `git "push"`, `g''it push` get no decision
  - [x] Autopilot allow only when all hold: `CLAUDE_AUTOPILOT=1` in the hook env; no `env.CLAUDE_AUTOPILOT` in `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json`, `…/settings.local.json`, `<project>/.claude/settings.json`, `<project>/.claude/settings.local.json` (project = `$CLAUDE_PROJECT_DIR`, else `git -C D rev-parse --show-toplevel`), each read only if a regular file after symlinks of at most 1 MiB (key set, not regular, too large or unparseable: ask plus `systemMessage` naming the file)
  - [x] Autopilot form: D is payload `.cwd`, or with `-C P` the path resolved as `git -C "$cwd" -C "$P"`; the trimmed command has no LF or CR and words separated by spaces and tabs only; it matches `git [-C P] push [-q|--quiet|-u|--set-upstream|--no-follow-tags|--recurse-submodules=no]… origin HEAD` or `<SDM> ship [--notes P]`; every `P` matches `^[A-Za-z0-9_./-]+$` and `-C P` passes `git -C "$cwd" -C P rev-parse --git-dir`; `<SDM>` matches `^~?[A-Za-z0-9_./-]+$`, is absolute or starts `~/`, and its `readlink -f` is non-empty, executable and equal to `readlink -f ~/.claude/skills/sole-dev-merge/scripts/sdm.sh` (A9)
  - [x] in D, git rules 1-6 (`docs/research/push-gate-git-push-target-resolution.md:130-135`) hold with `refs/remotes/origin/HEAD` naming the default branch (unset: ask, reason names `git remote set-head origin -a`); branch matches `^[A-Za-z0-9._/-]+$`; rule 7: `git remote get-url --push --all origin` prints exactly one line equal to the one line of `git remote get-url --all origin`; the hook runs only git `config`, `rev-parse`, `symbolic-ref`, `remote get-url`; any failed read asks and every refusal reason names `git push -u origin HEAD`
  - [x] without `jq`, or with non-JSON stdin: extract `"command"` with a bash regex honouring escaped quotes and ask if it contains a fast-path word (whole word); if extraction fails, match raw stdin; else no decision; one `hooks.log` WARN line either way via the logger, never `fail_open_notice`
  - [x] Shell mode (V1): `set -euo pipefail`, `shopt -s inherit_errexit`, one `EXIT` trap with `DECIDED` printing the `internal error` ask on a non-zero status with `DECIDED=0` and always ending `exit 0`; predicates return 0/1/2 with every fallible step ending `|| return 2`; no `| grep -q`; no `exit` other than `exit 0`; `set`/`shopt`/`trap`/`LC_ALL` applied inside `main` only
  - [x] scanner runs under `LC_ALL=C`; a command over 16384 bytes skips stripping and asks only if the gated matcher finds gated text in the unstripped command; a command containing NUL (`jq -e '.tool_input.command | contains("\u0000")'`) asks before any other check
  - [x] each allow writes one INFO line and each A3 refusal one WARN line to `${CLAUDE_HOOK_LOG:-$HOME/.claude/logs/hooks.log}`
  - [x] header in the first 20 lines: `# Event: PreToolUse(Bash)`, `# Mode: Blocking (asks via JSON; never exits 2)`, `# Exit: 0 always; the decision is the JSON`, `# Fail-open:` (5 s timeout, killed-process residue backed by `soft_deny`, ignored master switch, "not caught: see below"), with the not-caught comment list from plan.md M2; `bats tests/hooks/hook-headers.bats` passes
  - [x] fast path: one `jq` read of `.tool_input.command`; if the command text holds none of `git`, `gh`, `glab`, `uv`, `twine`, `npm`, `docker`, `sdm.sh`, `release.sh` as a whole word, exit 0 with no output after `log_debug push-gate "fast path"`; raw stdin never used for it; no fast path without `jq`; function `fast_path_skip <command>` (rc 0 skip); `main` runs only when executed (`[[ ${BASH_SOURCE[0]} == "$0" ]]`)
  - [x] fast-path proof: (a) `HOOK_DEBUG=1`, `cwd`/`transcript_path` containing `github_private` and a `/git/` segment, description "Show git status", command `ls -la`: no decision and `hooks.log` contains `push-gate: fast path`; (b) same with `git status`: no decision, no fast-path line; (c) 20 runs of (a) without `HOOK_DEBUG`: median under 50 ms; (d) sourced `fast_path_skip` returns non-zero for every ask/allow matrix command (except the `not json` row); (e) medians of 20 runs under 150 ms for a 3 KiB commit-message heredoc and for `uv run pytest -q`, and a 16383-byte quoted-heredoc command decides in under 1 s; (c) and (e) run only with `PUSH_GATE_TIMING=1`
  - [x] stdout never contains the raw command: reason, notice and `systemMessage` come from the fixed vocabulary plus names through `aa_ma_sanitize_lines` and `_aa_ma_log_oneline`; no function name contains `sanitiz`; sentinel row `git push origin feat/x # SENTINEL_7f3a` asks and stdout lacks `SENTINEL_7f3a`; untrusted text reaches stdout JSON only via `jq -n --arg`; the no-`jq` fallback prints fixed text only
  - [x] every ask writes one INFO line (reason plus the whole command, masked then capped by the logger); a runtime-built `ghp_` token in `git push https://x:<token>@example.invalid/r.git` leaves no token text in `hooks.log`; with `CLAUDE_HOOK_LOG` in a missing, unwritable directory `git push` still asks with one stderr line; the `|| true` on the log write carries `# why:`
  - [x] `strip_literals` carries a `ponytail:` comment naming its ceiling
  - [x] `scripts/lib/aa-ma-install-lib.sh` gains `"PreToolUse|Bash|push-gate.sh|5|"` in the same commit as the hook; `scripts/install.sh --dry-run` lists it; `tests/test_hook_table.py` and `tests/hooks/install_dry_run.bats` pass
  - [x] `scripts/regen-generated.sh` run after the hook commit; `tests/golden/plugin-surface.json` and `docs/architecture/plugin-surface.md` hold node `hook:push-gate.sh`; `uv run pytest tests/codemem/test_plugin_surface.py` passes
  - [x] hook count 11 at `CLAUDE.md:58` (push-gate in its list), `README.md:383`, `SECURITY.md:14` (push-gate in its list), `docs/spec/claude-code-foundations.md:172` (table row); CLAUDE.md Hook Bypasses gains a `CLAUDE_AUTOPILOT=1` row naming the allowed forms and that merges and releases always ask; `uv run pytest tests/test_doc_counts.py` passes
  - [x] R1: "stops every AA-MA hook except push-gate" with the reason at `README.md:383`, `README.md:385`, `CLAUDE.md:137`, `claude-code/rules/engineering-standards.md:123`, `docs/spec/aa-ma-specification.md:625`; "(the push gate is not one: it ignores the switch)" at `docs/spec/aa-ma-specification.md:193`, `claude-code/skills/verify-impl/SKILL.md:225`, `claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md:135`; `aa-ma-session-start.sh` `:5` and `:18` say the Autopilot line prints even under the kill switch; `docs/spec/aa-ma-specification.md:898`, `docs/spec/aa-ma-quick-reference.md:323`, `docs/spec/aa-ma-team-guide.md:589`, `docs/adr/0008-sole-dev-merge-pr-workflow.md:210` unchanged
  - [x] `push-gate.sh --autopilot-status` (no stdin, D = `$PWD`) prints exactly `on`, `off` or `ignored <settings-file>` and exits 0, printing `off` on any fault; `aa-ma-session-start.sh` runs it from `$SCRIPT_DIR` before its kill-switch exit and prints `Autopilot session: ON — plain pushes use git push -u origin HEAD; merges and releases still ask` for `on`, `Autopilot session: IGNORED — CLAUDE_AUTOPILOT is set in <f>` for `ignored <f>`, and nothing otherwise (E3)
  - [x] `tests/skills/test_model_invocation_list.py:37` accepts `False` only for `sole-dev-merge`; ADR-0020 gains a dated note under the 2026-12-15 amendment: consent for `/sole-dev-merge` rests on the push gate (`ship` asks outside Autopilot; `finish` always asks)
  - [x] `TODOS.md:34`: consent MEDIUM and test LOW marked done with commit SHAs; new P3 entry for uncaught publishers (`docker buildx build --push`, `docker image push`, `cargo|pnpm|poetry publish`); new P3 entry for audit item d (`aa-ma-commit-signature.sh:5,33-36`, `CLAUDE.md:142-143`, `README.md:416-417` wrongly say `-F` and `$MSG` pass)
  - [x] CHANGELOG gains one `## Unreleased` heading above `## v0.22.0` with an `### Added` bullet (push gate, Autopilot sessions, `CLAUDE_AUTOPILOT=1`) and a `### Security` bullet (closes PR #118 consent MEDIUM)
  - [x] `shellcheck claude-code/hooks/push-gate.sh` clean; `uv run pytest -q` and `PATH=.venv/bin:$PATH bats --recursive tests/hooks/` exit 0
  - [x] provenance holds `CRITICAL_PATH_REVIEW — Milestone 2: push-gate hook, tests, registration and records — hook-modification: claude-code/hooks/push-gate.sh claude-code/hooks/aa-ma-session-start.sh scripts/lib/aa-ma-install-lib.sh claude-code/skills/verify-impl/SKILL.md claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md`, naming the bats test for each of RF1-RF5 and the code line range for each Global Constraints bullet
- Result Log: COMPLETE 2026-12-22 (maintainer approved, §7.3). 32/32 criteria verified (105-check script at 3f8dae96; C8 comment text kept and C26 shorter rule wording, both decided). Hook claude-code/hooks/push-gate.sh with 258-row push-gate.bats; Autopilot allow, status mode and session-start line; install row; counts 11; R1 lines; ADR-0020, TODOS, CHANGELOG. Security review passes 1-7 fixed RED-first, 8-9 deferred under the L-060 stop rule (Ste). §6.6: small set fixed (38c37760, stdin revert 38fb6d5d), rest TODOS. §6.8: 0 CRITICAL; HIGH gh api {owner}/{repo} split fixed RED-first (b538c98d → fafc8b85), gh run rerun gated, pypi/npm masks. Fences: engineering PASS, diagram n/a, TESTS_VERIFIED 4137, IMPACT_VERIFIED unexplained=0. bats --recursive tests/hooks/ 997/997; timing fast=16 heredoc3k=50 pytest=20 scan16k=173 ms. Validator WARNINGS_BUT_USABLE, back-filled (78726849).

### Sub-step 2.1: RED: the bats matrix and the guard test, committed alone
- Status: COMPLETE
- Mode: AFK
- Dependencies: None
- Effort: 2.0 h
- Complexity: 45%
- Acceptance Criteria:
  - before the matrix is committed, the glab names (`mr merge` and aliases, `release upload`, `repo delete|archive|create`) are checked against docs.gitlab.com/cli (Context7 `/websites/gitlab_cli`) and the result is in context-log; unlisted names are dropped from the pattern and their rows omitted
  - `tests/hooks/push-gate.bats` holds the full plan.md Step 2.1 matrix, one `@test` per row, with helper `decide <command> [cwd]` (payload from `tests/fixtures/hook-payloads/PreToolUse-Bash.json` via `tests/lib/hook_payloads.bash`, `.cwd` default the fixture work repo, `run --separate-stderr`, fails unless `$status` is 0 and stdout is empty or one JSON object by `jq -s 'length == 1'`)
  - `setup()` in `push-gate.bats`, `session-start.bats` and `session-start-code-intel.bats` runs `unset CLAUDE_AUTOPILOT HOOK_DEBUG CLAUDE_CONFIG_DIR CLAUDE_PROJECT_DIR` and sets `HOME` to a temp dir; every AP and `--autopilot-status` row carries `# bats test_tags=autopilot`
  - `tests/hooks/session-start.bats` gains the 6 Autopilot cases from plan.md; `test_only_sole_dev_merge_may_set_false` added to `tests/skills/test_model_invocation_list.py` (passes: a guard)
  - `bats tests/hooks/push-gate.bats` fails for every row expecting ask or allow, and the new session-start cases expecting an `Autopilot session` line fail (hook absent)
  - `uv run pytest tests/test_bats_assertions.py` passes; `git show --name-only HEAD` lists only `tests/` files
- Artefacts: tests
- Result Log: Mode: AFK — auto-dispatched. RED b88ec72b (tests/ only: push-gate.bats 211 tests, session-start.bats +6 Autopilot cases + setup unset/HOME, session-start-code-intel.bats setup unset, test_model_invocation_list.py +test_only_sole_dev_merge_may_set_false). glab docs check in context-log before the matrix: mr merge+accept, release upload, repo create/delete gated; repo archive dropped (downloads only). RED run: push-gate.bats 207 not ok (193 hook exit 127, 14 hook-absent preconditions), 4 timing rows skipped; session-start: the 3 cases expecting an Autopilot line fail, the other 3 and all 40 existing rows pass; guard test and test_bats_assertions pass (5 passed). Baseline before: bats 731/0 at 9b95793e, pytest 4133.

### Sub-step 2.2: GREEN part 1: scanner, matching, ask paths
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.1
- Effort: 1.5 h
- Complexity: 55%
- Acceptance Criteria:
  - `claude-code/hooks/push-gate.sh` with `strip_literals`, `gated`, `safe_data_only`, `emit_ask`, the whole-word command-text fast path, fixed-vocabulary reasons, the no-`jq`/bad-JSON paths, `LC_ALL=C` scan and 16 KiB cap, the `EXIT` trap with `DECIDED`, predicate statuses 0/1/2, the four `PUSH_GATE_FAULT` seams, the git alias read, `fast_path_skip` and the sourceable `main` guard; no Autopilot yet (every gated command asks)
  - the same commit adds the `AA_MA_HOOKS` row `"PreToolUse|Bash|push-gate.sh|5|"`
  - `bats tests/hooks/push-gate.bats --filter-tags '!autopilot'` passes
  - `bats tests/hooks/hook-headers.bats tests/hooks/install_dry_run.bats` and `uv run pytest tests/test_hook_table.py tests/skills/test_model_invocation_list.py` pass (the `:37` assertion narrowed to `sole-dev-merge` here)
  - `shellcheck` clean; `uv run python scripts/check_conventions.py claude-code/hooks/push-gate.sh` clean
- Artefacts: hook, table row, test_model_invocation_list.py
- Result Log: Mode: AFK — auto-dispatched. GREEN part 1: claude-code/hooks/push-gate.sh (strip_literals, split_segments, families_gated, script_gated + all_viewers, safe_data_only, gated, emit_ask, fast_path_skip, no-jq/bad-JSON path, LC_ALL=C, 16384-byte cap, EXIT trap with PG_DECIDED, predicates 0/1/2, PUSH_GATE_FAULT 1|subst|cond|unbound, git alias + help.autocorrect reads, sourceable main guard; no Autopilot yet) + AA_MA_HOOKS row PreToolUse|Bash|push-gate.sh|5| in the same commit; test_model_invocation_list.py :37 narrowed to sole-dev-merge. bats push-gate.bats --filter-tags '!autopilot': 157/157 ok; hook-headers + install_dry_run 36 ok; pytest test_hook_table + test_model_invocation_list 5 passed; shellcheck --enable=check-set-e-suppressed clean (one file-level SC2310 disable with why: the V1 error model puts every call in || on purpose); check_conventions clean; index mode 100755 (L-089). Timing (local, PUSH_GATE_TIMING=1): fast=13 heredoc3k=48 pytest=28 scan16k=172 ms. Test fixes after RED (no expectation changed): the $( assignment row now excludes arithmetic $((; the no-jq PATH fixtures add mktemp and rm (bats run --separate-stderr needs them). Design spec E1 unchanged: it names no glab subcommands. Known until Step 2.4: tests/codemem/test_plugin_surface.py golden lacks hook:push-gate.sh (regen there).

### Sub-step 2.3: GREEN part 2: Autopilot rules, status mode, session-start line
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.2
- Effort: 1.3 h
- Complexity: 50%
- Acceptance Criteria:
  - `autopilot_form`, `git_rules_ok`, `settings_env_set`, `emit_allow` and `autopilot_status` (`--autopilot-status`) added; `aa-ma-session-start.sh` Autopilot line called between the helper source (`:24-35`) and the kill-switch exit (`:37-39`), with `:5`/`:18` header text updated
  - `bats tests/hooks/push-gate.bats tests/hooks/session-start.bats tests/hooks/session-start-code-intel.bats` all ok
  - `shellcheck` clean on both hooks; `uv run python scripts/check_conventions.py` clean on both
- Artefacts: hook, session-start hook, session-start-code-intel.bats setup
- Result Log: Mode: AFK — auto-dispatched. GREEN part 2: settings_env_set (4 files, regular after symlinks, <=1 MiB, jq-parsed; set vs unreadable), autopilot_form (trimmed, no LF/CR, git [-C P] push [opts] origin HEAD or <SDM> ship [--notes P]; -C P checked with rev-parse --git-dir; SDM readlink -f == installed sdm.sh), git_rules_ok (rules 1-6, branch allowlist, origin/HEAD, rule 7 push URL == fetch URL; only config/rev-parse/symbolic-ref/remote get-url), emit_allow, autopilot_decide (composed reasons naming git push -u origin HEAD), status_main (--autopilot-status on|off|ignored <file>; fault → off); aa-ma-session-start.sh prints the Autopilot line before the kill-switch exit (:5/:18 header updated). Security review fix: RED e8682248 (5 continuation rows) then gated/fast_path_skip remove backslash-newline first. Matrix row 'AP: -C d;x' corrected to no decision (bash splits at ;; nothing publishes; never allows). bats push-gate + session-start + session-start-code-intel + hook-headers: 265/265 ok (push-gate 216 incl. 54 autopilot); shellcheck --enable=check-set-e-suppressed clean on both hooks; check_conventions clean; mode 100755.

### Sub-step 2.4: Regenerate, counts, kill-switch wording
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.3
- Effort: 0.3 h
- Complexity: 25%
- Acceptance Criteria:
  - `scripts/regen-generated.sh` run; counts and hook-table rows in the four count docs (R2); R1 lines including the two skill files
  - `scripts/install.sh --dry-run` shows the push-gate registration
  - `uv run pytest tests/test_doc_counts.py tests/test_hook_table.py tests/codemem/test_plugin_surface.py` and `bats tests/hooks/hook-headers.bats tests/hooks/install_dry_run.bats` pass
  - `grep -n 'except push-gate\|push gate is not one' <each R1 file>` finds each listed line
- Artefacts: golden, architecture doc, counts, R1 lines
- Result Log: Mode: AFK — auto-dispatched. scripts/regen-generated.sh run after the hook commits (golden + plugin-surface.md gain hook:push-gate.sh; architecture README/component/io were stamp-only and restored, L-084). Counts 10 → 11: CLAUDE.md:58 (+push-gate in list), README.md:383, SECURITY.md:14 (+push-gate), claude-code-foundations.md:172 (Hooks (11) + table row). R1: 'except push-gate' with the reason at README.md:383,385, CLAUDE.md:137, engineering-standards.md:123, aa-ma-specification.md:625; 'the push gate is not one: it ignores the switch' at aa-ma-specification.md:193, verify-impl/SKILL.md:225, post-impl-review.md:135 (grep finds each); quick-reference, team-guide, ADR-0008 untouched. install.sh --dry-run (isolated HOME with settings.json, SRC_ROOT = this checkout): 'Would symlink …/hooks/lib/push-gate.sh' and 'Would register PreToolUse [push-gate.sh]' (from the real HOME it skips: SRC_ROOT is the live main worktree, TODOS:209). pytest test_doc_counts + test_hook_table + test_plugin_surface 39 passed; bats hook-headers + install_dry_run 36 ok. During this step, security review findings 2-5 fixed RED-first (cf131de8..aaa4eed6: 5 RED commits, each before its fix) and maintainer decisions recorded (aa-ma-sync viewer; Autopilot project repo + config check; comment text kept); reference.md updated.

### Sub-step 2.5: Records: CLAUDE.md bypass row, ADR-0020 note, TODOS, CHANGELOG (HITL wording check)
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 2.4
- Effort: 0.3 h
- Complexity: 20%
- Acceptance Criteria:
  - context-log `## [date] Step 2.5 wording approved` quotes the approved bypass row and ADR note and names the maintainer
  - the committed text equals the quoted text
  - TODOS and CHANGELOG entries as in the milestone criteria
- Artefacts: CLAUDE.md, ADR-0020, TODOS.md, CHANGELOG.md, context-log
- Result Log: Mode: HITL (maintainer approved the wording via AskUserQuestion: 'Approve as written' for the CLAUDE.md bypass row + ADR-0020 note; 'Approve, include (c)' for TODOS + CHANGELOG). Committed text equals the approved text (context-log '2026-12-22 Step 2.5 wording approved' quotes the row and the note); one factual correction: the new TODOS audit-item-d entry cites CLAUDE.md:143-144, since the new row moved the plan's 142-143 (grep-checked). CLAUDE.md Hook Bypasses + Autopilot row (:138); ADR-0020 note (:66); TODOS PR #118 entry marked done (719d1e2f, b2862d10, a8093dc1, b88ec72b) + three P3 entries (publishers not caught; audit item d; stale kill-switch comments in aa-ma-impact-preedit.sh:32 and ruff-format.sh:16); CHANGELOG one '## Unreleased' above '## v0.22.0' with ### Added and ### Security. pytest tests/test_doc_counts.py tests/skills/: 645 passed, 1 skipped.

### Sub-step 2.6: Full suites and review line
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.5
- Effort: 0.3 h
- Complexity: 20%
- Acceptance Criteria:
  - `uv run pytest -q` exits 0; `PATH=.venv/bin:$PATH bats --recursive tests/hooks/` exits 0
  - `PUSH_GATE_TIMING=1 bats tests/hooks/push-gate.bats` exits 0 and provenance records `TIMING fast=<ms> heredoc3k=<ms> pytest=<ms> scan16k=<ms>` medians
  - `bats tests/commands/sdm/` exits 0 (sdm unchanged, sanity)
  - the CRITICAL_PATH_REVIEW line is present in provenance
- Artefacts: provenance
- Result Log: Mode: AFK. At 451e0bb3: uv run pytest -q 4134 passed (rc 0); PATH=$PWD/.venv/bin:$PATH bats --recursive tests/hooks/ 989/989 (rc 0); PUSH_GATE_TIMING=1 bats tests/hooks/push-gate.bats rc 0, medians fast=15 heredoc3k=62 pytest=33 scan16k=174 ms in provenance; bats tests/commands/sdm/ 190/190 (needs an absolute .venv/bin on PATH: tests cd into temp repos, so a relative entry makes ruff exit 127). Critical-path review line in provenance (hook-modification, 5 files, GC1-GC8 line ranges, RF1-RF5 rows). An earlier full run found 2 milestone misses (rules ratchet, quoting finder), fixed in 20eb5db1. Security review pass 7 fixed (594a3900/bd63a3f4); passes 8-9 deferred under the L-060 stop rule (451e0bb3).

---

## Milestone 3: Go live and live check
- Impact-Explained: claude-code/skills/sole-dev-merge/scripts/private_terms.py — PR #145 review follow-up (Step 3.8, commit 81218a29; M3 boundary fixes 2b46db2e, ef9d1368): sk- keys are caught straight after an escape; the summary counts allowed hits
- Impact-Explained: claude-code/skills/sole-dev-merge/scripts/sdm.sh — PR #145 review follow-up (Step 3.8, commit 81218a29): a PR-body ABORT lists every hit; a run with allowed hits no longer says clean
- Impact-Explained: tests/commands/sdm/ship.bats — PR #145 review follow-up (Step 3.8, commit 81218a29): tests for the two sdm.sh changes
- Impact-Explained: tests/skills/test_private_terms_range.py — PR #145 review follow-up (Step 3.8, commit 81218a29): tests for the sk- change
- Impact-Explained: reports/audit-2026-12-21.md — untracked audit report the maintainer said to keep uncommitted (2026-12-21); not part of this plan's change
- Status: COMPLETE
- Result Log: COMPLETE 2026-12-24: PRs #144, #145 and #150 merged and installed (main ac01ed8d); 9/9 criteria; the gate asks before every publishing command.
- Dependencies: Milestone 2
- Gate: HARD
- Audit-Profile: full
- Critical-Path: hook-modification
- Mode: HITL
- Complexity: 70%
- Effort: 6.0 h
- Scope-Change: 2026-12-23 (Ste, AskUserQuestion "Harden now, then go live" and "Allow only sdm.sh ship; scan it"): an allow-path audit found the Autopilot allow could push a default branch (stale origin/HEAD), publish any file via --notes, and publish credentials unscanned; sub-steps 3.4-3.7 (first drafted as 3.0a-3.0d; aa-ma-sync takes N.M ids only) harden it before Step 3.2 runs again. Was Audit-Profile docs-only, TDD-Waiver docs-only.
- Scope-Change: 2026-12-23 (Ste, AskUserQuestion: step-away runs 'Sometimes'; when ready 'Stop and wait for me'; 'Remove it (Recommended)'): Autopilot is removed before go-live, so every publishing command asks. Steps 3.4-3.6 stay as done (3.6's credential scan protects every ship). Old 3.7 splits into 3.7 (remove Autopilot, test first) and 3.8 (review, merge, install); 3.2 checks that `CLAUDE_AUTOPILOT=1` no longer changes anything.
- Acceptance Criteria:
  - [x] ~~Autopilot allow-path hardening (3.4-3.7) merged and installed before Step 3.2 runs again~~ superseded 2026-12-23 by: Autopilot removed (no `allow` decision anywhere in push-gate.sh; `CLAUDE_AUTOPILOT` read nowhere in claude-code/); merged and installed before Step 3.2; an independent review of the removal finds no CRITICAL or HIGH
  - [x] `feat/push-gate` merged by the maintainer's `/sole-dev-merge` (the last publish the gate does not see); main CI green on the merge commit
  - [x] `scripts/install.sh` run; `jq '.hooks.PreToolUse[] | select(.hooks[].command | test("push-gate.sh"))' ~/.claude/settings.json` returns one entry with `timeout` 5; `readlink -f ~/.claude/hooks/lib/push-gate.sh` is inside `~/.local/share/codemem-plugin-wt`
  - [x] normal session (fresh `claude`, scratch repo with local bare origin): `git push -u origin HEAD` prompts with a reason starting `push-gate:` and `hooks.log` gains a `push-gate` ask INFO line at that time; `git commit -m "fix push bug"` does not prompt and adds no `push-gate` line
  - [x] ~~Autopilot session check~~ superseded 2026-12-23 by: a session started with `CLAUDE_AUTOPILOT=1 claude` in the same scratch repo (rebuilt as `pg-live2`) shows no `Autopilot session` line, and `git push -u origin HEAD` prompts with a `push-gate:` reason and a `hooks.log` ask line
  - [x] context-log `## [date] GATE APPROVAL: Milestone 3: Go live and live check` with `- Gate: HARD`, `- Approved by: <maintainer>`, `- Decision: APPROVED`
  - [x] context-log records the auto-mode notice (Claude Code ≥ 2.1.345 from 2027-02-16) and the research Valid-Through dates (hooks and gh 2027-Q1, git 2027-Q2) as re-check dates
  - [x] close-out records merged from `chore/push-gate-close` (merged 2026-12-23 as PR #145) and `chore/push-gate-close-2` (the final close-out; wording corrected 2026-12-24)
  - [x] `uv run pytest` passes on `chore/push-gate-close-2` (fence 3; was `chore/push-gate-close`)

### Sub-step 3.0: Merge and install (HITL)
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Effort: 0.4 h
- Complexity: 30%
- Acceptance Criteria:
  - the maintainer types `/sole-dev-merge` for `feat/push-gate`; then `git switch main && git pull --ff-only`, `scripts/install.sh`, `git switch -c chore/push-gate-close`
  - Result Log records the PR number, merge SHA, main CI result and the `jq`/`readlink` checks (milestone criteria 1-2)
- Artefacts: provenance
- Result Log: Mode: HITL — Ste typed /sole-dev-merge (2026-12-22). PR #144 (https://github.com/snewhouse/aa-ma-forge/pull/144) merged by rebase; main at 38b8be82; main CI on 38b8be82: Security Scanning success, CodeQL success. Merge review 2 rounds: round 1 0 CRITICAL/0 HIGH/2 MEDIUM/6 LOW; the pypi-token false-positive MEDIUM fixed before ship (RED aed2a28e, fix 46ca271b, Ste's choice); round 2 0/0/0/2 LOW; the rest in TODOS 'PR #144 review notes'. sdm check OK twice (no auto-fix commit). reports/ kept uncommitted via .git/info/exclude (Ste's choice). scripts/install.sh rc 0: live worktree codemem-plugin-wt -> main 38b8be82; Linked ~/.claude/hooks/lib/push-gate.sh; Registered PreToolUse [push-gate.sh]. Checks: jq select(push-gate.sh) on ~/.claude/settings.json -> 1 entry, timeout 5, matcher Bash; readlink -f ~/.claude/hooks/lib/push-gate.sh -> ~/.local/share/codemem-plugin-wt/claude-code/hooks/push-gate.sh (milestone criteria 1-2). Branch chore/push-gate-close cut from main.

### Sub-step 3.4: RED: Autopilot allow-path hardening tests
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 3.0
- Effort: 1.0 h
- Complexity: 50%
- Acceptance Criteria:
  - one commit touching only tests/ whose new rows fail before 3.5/3.6 and pin: plain `git push -u origin HEAD` asks under Autopilot; `sdm.sh ship` asks on main, on a branch without an allowed prefix (develop, gh-pages, release/1.0), and when origin/HEAD names a ref that does not exist; `--notes` asks for an absolute path outside a private mktemp dir, a `..` path, a repo file, a symlink out of the dir, a non-regular file and a file over 64 KiB, and is allowed for a regular file in a 0700 user-owned `${TMPDIR:-/tmp}/tmp.*` dir; ship asks when SDM_PRIVATE_TERMS, SDM_ALLOW_BINARY or AA_MA_PRIVATE_TERMS is set; ship asks when url.*.insteadOf rewrites origin, when origin is not on github.com, and when the unpushed commits touch `.github/workflows/` or `.github/actions/`; private_terms.py reports a `credential` hit for each token-format rule in an added line and in a PR body, and none for pypi-/workflow names
- Artefacts: tests
- Result Log: Mode: AFK. RED commit 7d22dfe7 (tests/ only; its message says 3.0a, the draft id). push-gate.bats: fixture origin https://github.com/o/r.git; SHIP constant; ap_on installs the sdm stub; every Autopilot rule row moved onto the ship form and passes on it (none vacuous); followTags/submodule rows allow for ship. New failing rows: plain git push forms ask naming sdm.sh ship; branch prefixes (develop, gh-pages, release/1.0, master, production, prototype/x ask; fix/ chore/ docs/ refactor/ test/ claude/ expt/ feature/ allow); origin/HEAD naming a missing ref asks (also on main); --notes allowed only in a 0700 mktemp dir under TMPDIR, regular, <= 65536 bytes (10 ask cases); SDM_PRIVATE_TERMS, SDM_ALLOW_BINARY, AA_MA_PRIVATE_TERMS ask; insteadOf, gitlab and local-path origins ask, SSH github allows; unpushed .github/workflows or .github/actions changes ask; session-start ON text. private_terms: credential hits in added lines and PR body (value masked, rule named), pypi names clean, fail closed without the forge patterns. bats 29 not ok of 292; pytest 3 failed.

### Sub-step 3.5: push-gate allow path hardened
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 3.4
- Effort: 2.0 h
- Complexity: 70%
- Critical-Path: hook-modification
- Acceptance Criteria:
  - Autopilot allows only `<installed sdm.sh> ship [--notes P]`; every other form asks, and the refusal reason names the allowed form
  - feature branch = matches `^(feat|feature|fix|bugfix|chore|docs|refactor|test|perf|ci|build|style|revert|claude|expt)/[A-Za-z0-9._-][A-Za-z0-9._/-]*$`, is not the origin/HEAD target, and that target ref exists
  - `--notes P`: `readlink -f` is a regular file of at most 65536 bytes whose parent directory matches `$(readlink -f "${TMPDIR:-/tmp}")/tmp.*`, is owned by the hook's uid and has mode 700
  - SDM_PRIVATE_TERMS, SDM_ALLOW_BINARY or AA_MA_PRIVATE_TERMS non-empty in the hook env: ask
  - `git config --get remote.origin.url` equals `git remote get-url origin` and its host is github.com: else ask
  - `git rev-list HEAD --not --remotes=origin` touching `.github/workflows/` or `.github/actions/`: ask
  - session-start Autopilot ON line, hook header, CLAUDE.md bypass row, foundations row and CHANGELOG name the narrowed form; shellcheck clean; `bats --recursive tests/hooks/` and `uv run pytest` green
- Artefacts: hook, session-start hook, docs
- Result Log: 453db24d: Autopilot allows only installed sdm.sh ship [--notes P]; plain git push asks (reason names sdm.sh ship). New rules notes path, scan setting, GH_HOST, origin URL, CI config, origin/HEAD target, branch-name prefixes. 29 RED rows from 7d22dfe7 plus 2 GH_HOST rows (RED seen, then GREEN) pass; one outdated -C row now expects the only-ship ask. Full bats --recursive tests/hooks/ 1012 ok rc 0; pytest 4139 passed, 3 failed = the Step 3.6 RED rows in test_private_terms_range.py (expected). shellcheck clean. Effects audit of ship env: gh always -R SLUG (GH_REPO moot), GH_HOST closed, AA_MA_PLAN_DIR only a scanned path line, AA_MA_FOOTER_HELPER check-only, Bash-tool TMPDIR unset so mktemp -d makes /tmp/tmp.* (live check at 3.2). Plugin-surface golden gains hook:push-gate.sh -> skill:sole-dev-merge (ON_DISK).

### Sub-step 3.6: sdm.sh ship credential scan
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 3.4
- Effort: 1.5 h
- Complexity: 60%
- Critical-Path: hook-modification
- Acceptance Criteria:
  - private_terms.py gains a `credential` kind from the token-format rules of the forge's src/aa_ma/secret_patterns.tsv (aws-access-key, github-token, github-pat, gitlab-token, pypi-token, npm-token, sk-key, slack-token, stripe-key, google-api-key, jwt, private-key-block), read from its own forge root, failing closed when the file is missing or unreadable
  - `sdm.sh ship` ABORTs before the push on a credential hit in an unpushed commit's added lines or in the PR body; the hit names rule id and path:line, never the value
  - `bats tests/commands/sdm/` and the private-terms tests green
- Artefacts: private_terms.py, sdm.sh tests
- Result Log: ff73070a: private_terms.py credential layer (12 token rules from src/aa_ma/secret_patterns.tsv via its own forge checkout; kind credential prints rule id only; tokens in printed paths -> [REDACTED:<id>]; missing TSV or rule -> exit 2). RED 7d22dfe7 (3 rows) + file-name masking row (RED seen) now pass. Scanner + adopted-skills tests 134 passed; sdm bats tests/commands 288 ok 0 failed; full pytest 4143 passed 0 failed. Stdlib-only third TSV reader (why-comment).

### Sub-step 3.7: Remove Autopilot from push-gate
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 3.6
- Effort: 1.5 h
- Complexity: 45%
- Acceptance Criteria:
  - RED first: bats rows that set `CLAUDE_AUTOPILOT=1` (with `CLAUDE_PROJECT_DIR` and the installed-sdm stub) and expect `ask` for `<installed sdm.sh> ship` and `git push -u origin HEAD`, and session-start rows that expect no `Autopilot session` line, fail on the current hook and pass after
  - `claude-code/hooks/push-gate.sh` emits no `allow`; the Autopilot functions, constants, `--autopilot-status` mode and settings-env scan are gone; `grep -rn CLAUDE_AUTOPILOT claude-code/` finds nothing; `aa-ma-session-start.sh` has no Autopilot line
  - the Autopilot-only bats rows are deleted; every ask row still passes; full `bats --recursive tests/hooks/ tests/commands/` and `uv run pytest` pass; shellcheck clean
  - docs say every publish asks: CLAUDE.md bypass row removed, CHANGELOG, CONTEXT.md (Autopilot session term retired), foundations row, README if it names it, SECURITY.md if it names it, ADR-0020 note, design spec amendment A11, reference.md vocabulary superseded; TODOS entries that only concern Autopilot closed
- Artefacts: push-gate.sh, aa-ma-session-start.sh, bats, docs
- Result Log: Mode: AFK — auto-dispatched. RED 7758196a (3 rows failed: ship asks, no allow path, no session line), GREEN 4cd0abc8, docs + dead code 9adfb53a; 3aecd3b2 narrowed one over-broad assertion. push-gate.sh 1284 -> 954 lines; emits only ask or nothing; grep -rn CLAUDE_AUTOPILOT claude-code/ finds nothing. aa-ma-session-start.sh equals 3ff9c0d9. Autopilot-only bats rows deleted. Final tree: bats --recursive tests/hooks/ tests/commands/ 1216 ok rc 0; uv run pytest 4143 passed rc 0; shellcheck clean; lint-views render PASS. First full pytest caught push-gate.sh missing from the named orphan set (fixed with reason). README.md and SECURITY.md do not name Autopilot. Docs per criterion, spec A11, reference superseding block, two Autopilot TODOS items closed.

### Sub-step 3.8: Review, merge and install (HITL)
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 3.7
- Effort: 1.0 h
- Complexity: 35%
- Acceptance Criteria:
  - an independent code-reviewer and security-auditor review the removal diff; no CRITICAL or HIGH remains (any found are fixed RED-first)
  - provenance holds a CRITICAL_PATH_REVIEW addendum for Milestone 3 naming the changed hook-modification files
  - Ste types `/sole-dev-merge` for the branch; then `scripts/install.sh`; `readlink -f ~/.claude/hooks/lib/push-gate.sh` resolves into the refreshed live worktree at the new main
- Artefacts: provenance, context-log
- Result Log: Mode: HITL — Ste chose Proceed, then typed /sole-dev-merge (2026-12-23). Reviews: 3.8 pair 0 CRITICAL 0 HIGH; PR #145 round 1 0 CRITICAL 0 HIGH 2 MEDIUM 5 LOW. Shipped with SDM_ALLOW_CREDENTIALS=1 for one checked-fake hit (8e0fddd9, Ste approved). PR #145 merged by rebase, main 09279054; PR CI green. install.sh rc 0; readlink -f resolves into codemem-plugin-wt at 09279054; settings.json has one push-gate entry, timeout 5; the live hook asks for git push and sdm.sh ship with CLAUDE_AUTOPILOT=1 and has no CLAUDE_AUTOPILOT read. Critical-path addendum in provenance. Review MEDIUMs fixed on chore/push-gate-close-2 (goes out with the close-out merge).

### Sub-step 3.1: Normal-session check (HITL)
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 3.0
- Effort: 0.2 h
- Complexity: 20%
- Acceptance Criteria:
  - milestone criterion 4 recorded in context-log with the prompt text seen
- Artefacts: context-log
- Result Log: Mode: HITL — Ste ran it (2026-12-23). Fresh claude v2.1.357 in scratch repo pg-live/work: the push prompted 'Hook PreToolUse:Bash requires confirmation for this command: push-gate: git push publishes; confirm [settings]'; hooks.log 2026-12-23T06:29:03 INFO push-gate: ask: git push publishes; confirm. The empty commit 'fix push bug' (388107a) ran unprompted, no push-gate line. Milestone criterion 3 met; recorded in context-log.

### Sub-step 3.2: CLAUDE_AUTOPILOT no longer changes anything (HITL)
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 3.8
- Note: re-scoped 2026-12-23 (Autopilot removed); the first run on the old build is in context-log. Fresh `CLAUDE_AUTOPILOT=1 claude` in the scratch repo: no `Autopilot session` line; `git push -u origin HEAD` prompts
- Effort: 0.3 h
- Complexity: 25%
- Acceptance Criteria:
  - milestone criterion 5 recorded with the `hooks.log` line
  - context-log says "false prompts: none seen" or lists each, and each listed one is a TODOS entry; with none, the Milestone 3 block gains `- Impact-Explained: TODOS.md — no false prompt seen at Step 3.2`
- Artefacts: context-log, hooks.log excerpt
- Result Log: PASS 2026-12-24: a CLAUDE_AUTOPILOT=1 session (Claude Code 2.1.358, auto mode) showed no Autopilot session line; the branch publish asked twice with a push-gate reason (one approved, one rejected); hooks.log 09:14:11 and 09:14:35. False prompts: 46 of 54 asks on 2026-12-23, listed by shape in TODOS.

### Sub-step 3.3: HARD gate and close-out (HITL)
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 3.2
- Effort: 0.3 h
- Complexity: 20%
- Acceptance Criteria:
  - milestone criteria 6-9 met; GATE APPROVAL in context-log
  - close-out branch merged via `/sole-dev-merge` (re-scoped 2026-12-23: the `--autopilot-status` check is gone with Autopilot)
  - the two prompts at `ship` and `finish`, each with a `push-gate:` reason, recorded
- Artefacts: context-log, provenance
- Result Log: DONE 2026-12-24: Ste approved the HARD gate; PR #150 merged by rebase, main ac01ed8d, CI green; installed (live worktree ac01ed8d). Both merge prompts recorded with push-gate reasons (hooks.log 09:36:06 and 09:43:37).
