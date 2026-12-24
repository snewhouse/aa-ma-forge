<!-- ARCHIVED: 2026-12-24 14:43 -->
<!-- Plan: push-gate - COMPLETE -->
<!-- Total Milestones: 3 | Duration: 2026-12-22 to 2026-12-24 -->

# push-gate Reference

Test-Command: uv run pytest

## Immutable Facts and Constants

_These are non-negotiable facts extracted from the plan, the design spec and the three research files. All `[valid: 2026-12-22]` unless marked._

### Branches and commits
- Work branch `feat/push-gate`, cut from main `b043056e`; holds `132cf1a5` (design spec + CONTEXT.md glossary terms) and `05f5274a` (Phase 3 research + amendments A1-A6). [valid: 2026-12-22]
- Prototype branch `prototype/push-gate` (M1, from `feat/push-gate`, never pushed, never merged). [valid: 2026-12-22]
- Close-out branches: `chore/push-gate-close` (merged 2026-12-23 as PR #145) and `chore/push-gate-close-2` (the final close-out, cut from 09279054). [valid: 2026-12-24]
- Commit signature (last footer line): `[AA-MA Plan] push-gate .claude/dev/active/push-gate` [valid: 2026-12-22]
- Sync forms: `aa-ma-sync push-gate <N.M> --result "<evidence>" -m "<message>"` (ADR-0029); RED commits by hand, then `aa-ma-sync push-gate <N.M> --aa-ma-only --result …`. [valid: 2026-12-22]

### File paths
- Hook (new): `claude-code/hooks/push-gate.sh`; suite (new): `tests/hooks/push-gate.bats`. [valid: 2026-12-22]
- Installed hook path: `~/.claude/hooks/lib/push-gate.sh`, which must `readlink -f` into the live worktree `~/.local/share/codemem-plugin-wt` (ADR-0025). [valid: 2026-12-22]
- Installed sdm.sh (the only Autopilot `ship` path, A9): `~/.claude/skills/sole-dev-merge/scripts/sdm.sh`, compared by `readlink -f`. Repo copy: `claude-code/skills/sole-dev-merge/scripts/sdm.sh` (asks under Autopilot). [valid: 2026-12-22]
- Registration table: `scripts/lib/aa-ma-install-lib.sh` (`AA_MA_HOOKS`); `scripts/install.sh`; `scripts/uninstall.sh:166-218` deregisters only rows still in the table. [valid: 2026-12-22]
- Helpers: `claude-code/hooks/lib/aa-ma-parse.sh` (`aa_ma_sanitize_lines` `:575-593`, `:583`); `claude-code/hooks/lib/aa-ma-log.sh` (`_aa_ma_log_oneline`/`mask_secrets` `:76-105`, `log_debug` `:140-143`, `fail_open_notice` `:145-163`, prints stdout at `:153,159`, never used by push-gate); helper resolution pattern `aa-ma-commit-signature.sh:45-57`. [valid: 2026-12-22]
- Session-start hook: `claude-code/hooks/aa-ma-session-start.sh` (header `:5` Fail-open, `:18` comment; helper source `:24-35`; kill-switch exit `:37-39`). [valid: 2026-12-22]
- Contract Modify paths (M2): `tests/hooks/session-start.bats`, `tests/hooks/session-start-code-intel.bats`, `claude-code/skills/verify-impl/SKILL.md`, `claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md`, `tests/skills/test_model_invocation_list.py`, `tests/golden/plugin-surface.json`, `docs/architecture/plugin-surface.md`, `CLAUDE.md`, `claude-code/rules/engineering-standards.md`, `docs/spec/aa-ma-specification.md`, `docs/superpowers/specs/2026-12-21-push-gate-design.md` (only if Step 2.1's glab check changes E1), `README.md`, `SECURITY.md`, `docs/spec/claude-code-foundations.md`, `docs/adr/0020-commands-become-skills.md`, `TODOS.md`, `CHANGELOG.md`. [valid: 2026-12-22]
- Other tests named: `tests/hooks/hook-headers.bats` (`header_field` reads `head -n 20`; exit check `:58-60`), `tests/hooks/install_dry_run.bats`, `tests/test_hook_table.py`, `tests/test_doc_counts.py`, `tests/codemem/test_plugin_surface.py`, `tests/test_bats_assertions.py`, `tests/commands/sdm/`. [valid: 2026-12-22]
- Regeneration: `scripts/regen-generated.sh` (rewrites the plugin-surface golden and doc; node `hook:push-gate.sh`). [valid: 2026-12-22]
- Untracked and never committed: `reports/audit-2026-12-21.md` (the maintainer's instruction). [valid: 2026-12-22]

### Test fixtures
- Payload fixture `tests/fixtures/hook-payloads/PreToolUse-Bash.json` (its `/tmp/capture/work` cwd does not exist), built via `tests/lib/hook_payloads.bash`. [valid: 2026-12-22]
- Bare-origin fixture pattern `tests/hooks/aa-ma-footer.bats:37-55`; no-`jq` PATH pattern `tests/hooks/security-static-check.bats:273`; runtime-built token `"ghp_""$(printf 'a%.0s' {1..36})"` as `tests/hooks/aa-ma-log.bats:17`. [valid: 2026-12-22]
- Exact-output tests guarded by `setup()` unsets: `tests/hooks/session-start.bats:31-33`, `tests/hooks/session-start-code-intel.bats:40,110,116,123`. [valid: 2026-12-22]
- Git fixture env: `GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1`, `HOME="$BATS_TEST_TMPDIR"`; fixture repo: work clone on `feat/x`, bare `origin.git`, `origin/HEAD` → `main`. [valid: 2026-12-22]
- Bats: `bats_require_minimum_version 1.5.0`; negatives via `run !`; no bare `! cmd` (L-045, L-068); Autopilot rows tagged `# bats test_tags=autopilot`. [valid: 2026-12-22]

### Registration
- Row exactly `"PreToolUse|Bash|push-gate.sh|5|"` (timeout 5 s, A2). [valid: 2026-12-22]
- Live check: `jq '.hooks.PreToolUse[] | select(.hooks[].command | test("push-gate.sh"))' ~/.claude/settings.json` returns one entry with `timeout` 5. [valid: 2026-12-22]
- Never add a `permissions.ask` rule matching `git push` (overrides the Autopilot allow; hooks research §4). Keep `soft_deny: Bash(git push:*)`. [valid: 2026-12-22]

### SUPERSEDING FACT: Autopilot removed (M3 Step 3.7, spec A11)
- Every fact in this file about Autopilot, the `allow` output, ask notices (`systemMessage` on a scanned ask), `--autopilot-status`, the `Autopilot session:` line, `CLAUDE_AUTOPILOT`, the settings-file check, the Git rules used for the allow, the `autopilot …` reason strings and the ban on a `permissions.ask` rule for `git push` is history: none of it is in the code. [valid: 2026-12-23]
- Live contract: `push-gate.sh` prints nothing or one `ask`; reasons are `<form> publishes; confirm`, `jq unavailable or bad input; asking`, `internal error`. `emit_ask <reason>` is the only scanned decision; only the no-jq ask carries a `systemMessage`. [valid: 2026-12-23]
- `private_terms.py` credential layer (Step 3.6): 12 token rules by id from `src/aa_ma/secret_patterns.tsv` in the script's own checkout; missing file or rule exits 2. [valid: 2026-12-23]

### Output forms (one JSON object at most; exit 0 always)
- No decision: no stdout. [valid: 2026-12-22]
- Ask: `{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"push-gate: <reason>"}}` [valid: 2026-12-22]
- Ask with notice: the ask form plus top-level `"systemMessage":"push-gate: <notice>"`. [valid: 2026-12-22]
- Allow: the same with `"allow"`, plus top-level `"systemMessage":"push-gate: autopilot allowed <form> (<branch> → origin)"`. [valid: 2026-12-22]
- M3 Step 3.5 ON line: `Autopilot session: ON — sdm.sh ship runs unprompted on a feature branch; plain git push, merges and releases still ask` (supersedes the ON line below). [valid: 2026-12-23]
- Status mode: `push-gate.sh --autopilot-status` prints exactly `on`, `off` or `ignored <settings-file>`; never JSON; `off` on any fault. [valid: 2026-12-22]
- Session-start lines: `Autopilot session: ON — plain pushes use git push -u origin HEAD; merges and releases still ask`; `Autopilot session: IGNORED — CLAUDE_AUTOPILOT is set in, or could not be read from, <f>`. [valid: 2026-12-22]

### Reason and notice vocabulary (fixed strings; `<…>` slots sanitised)
- `<form> publishes; confirm` [valid: 2026-12-22]
- `autopilot allows only git push -u origin HEAD on a feature branch` [valid: 2026-12-22]
- `autopilot: origin/HEAD unset; run git remote set-head origin -a` [valid: 2026-12-22]
- `autopilot: <rule> blocks the allow`, `<rule>` ∈ `detached HEAD`, `default branch`, `branch name`, `remote.origin.mirror`, `remote.origin.push`, `push.followTags`, `submodules`, `push URL`, `-C path`, `sdm.sh path`, `git read failed`, plus `project repo`, `bare repository`, `repo config` (added M2, security review) [valid: 2026-12-22]
- M3 Step 3.5 supersedes the `autopilot allows only …` line above: `autopilot allows only sdm.sh ship on a feature branch`; new `<rule>` values `notes path`, `scan setting`, `GH_HOST` (set to a host other than github.com), `origin URL`, `CI config`, `origin/HEAD` (its target ref missing); `push.followTags`, `submodules` and `-C path` are gone (no git push form is allowed; `sdm.sh:251` pushes with `--no-follow-tags --recurse-submodules=no`). [valid: 2026-12-23]
- `CLAUDE_AUTOPILOT is set in <file>; Autopilot ignored` [valid: 2026-12-22]
- `<file> unreadable; Autopilot ignored` [valid: 2026-12-22]
- `jq unavailable or bad input; asking` [valid: 2026-12-22]
- `internal error` [valid: 2026-12-22]

### Gated list (always ask)
- git subcommand `push` or a push alias; dashed `git-push`; `sdm.sh ship|finish`; `release.sh`. [valid: 2026-12-22]
- `gh pr (merge|close|update-branch|revert)`; `gh run rerun` (M2 §6.8, Ste); `gh repo (sync|create|edit|delete|rename|archive)`; `gh release (create|edit|upload|delete|delete-asset)`; `gh issue develop`; `gh workflow run`; `gh api` with non-GET method, field/input flag, or path `graphql`. [valid: 2026-12-22]
- `glab mr (create|close|delete|del|merge|accept)`, `glab release (create|delete|upload)`, `glab repo (create|delete)`, `glab api` (non-GET, field/input/`--form`, `graphql`); confirmed at Step 2.1: `repo archive` dropped (it only downloads), `mr accept` added (context-log). [valid: 2026-12-22]
- `uv publish`, `twine upload`, `npm publish`, `docker push` (E2). [valid: 2026-12-22]
- Safe-data segment heads: `git commit`, `git tag`, `git log`, `echo`, `printf`, `grep`, `rg`, `cat`, `jq`, `aa-ma-sync`, `aa_ma_sync`. [valid: 2026-12-22]
- Script-name viewer rule: `release.sh`, and `sdm.sh` followed by `ship|finish`, count anywhere unless every segment is a viewer: `cat`, `less`, `more`, `head`, `tail`, `wc`, `ls`, `stat`, `file`, `diff`, `grep`, `rg`, `sed`, `awk`, `shellcheck`, `shfmt`, `readlink`, `realpath`, `chmod`, `cp`, `mv`, `rm`, `ln`, `touch`, `echo`, `printf`, `aa-ma-sync`, `aa_ma_sync`, `git` with `add|rm|mv|diff|log|show|status|blame|grep|ls-files|restore|checkout|switch|stash|commit` (maintainer decisions 2026-12-22; `aa-ma-sync`/`aa_ma_sync` added during M2 Step 2.4 so a commit message naming release.sh or sdm.sh ship gets no decision). [valid: 2026-12-22]
- Not caught (header list): gh/glab aliases and extensions; unnamed scripts; quote- or backslash-split names; in-place edit of the live sdm.sh; `--settings`/managed `env`; `gh pr create|review|ready`; `docker buildx build --push`, `docker image push`, `cargo|pnpm|poetry publish`; `GIT_CONFIG_*`/`GIT_DIR` injected into the Bash tool only; `include.path`/`includeIf`; V2 set-then-remove; V3 HEAD race; repo alias after `cd X &&`; a viewer-listed program made to run a script in a way the list did not foresee; bidi in `hooks.log`. [valid: 2026-12-22] Added in M2: quoting crafted to mislead the scanner (stop rule, e.g. a comment with a lone `"` before a quoted -C value naming a git built-in); `git subtree push`, `git lfs push`, `podman push` (§6.8). [valid: 2026-12-22]

### Git rules (Autopilot allow, in D)
- Rules 1-6 from `docs/research/push-gate-git-push-target-resolution.md:130-135`: (1) `git -C D symbolic-ref --short -q HEAD` succeeds, branch is not the default branch and does not start with `+`; (2) `remote.origin.mirror` unset or false; (3) `remote.origin.push` has no values; (4) `push.followTags` not true unless `--no-follow-tags`; (5) `push.recurseSubmodules` unset/`no`/`check` and `submodule.recurse` not true, unless `--recurse-submodules=no`; (6) at most one `remote.origin.pushurl`. [valid: 2026-12-22]
- Default branch from `refs/remotes/origin/HEAD`; unset → ask naming `git remote set-head origin -a` (A7). Branch allowlist `^[A-Za-z0-9._/-]+$`. [valid: 2026-12-22]
- Rule 7 (plan's own, V-security, as `sdm.sh:162-168`): `git remote get-url --push --all origin` prints exactly one line equal to the one line of `git remote get-url --all origin` (catches `pushurl` and `url.<base>.pushInsteadOf`). Not the research file's own item 7 (bare forms). [valid: 2026-12-22]
- Git subcommands the hook may run: `config`, `rev-parse`, `symbolic-ref`, `remote get-url` (none runs repo code). [valid: 2026-12-22]
- Project-repo rules (security review 2026-12-22; maintainer chose "project repo + config check"), checked first in D: `CLAUDE_PROJECT_DIR` set, else ask (`project repo`); D not bare (`bare repository`); `rev-parse --path-format=absolute --git-common-dir` of D equals that of `CLAUDE_PROJECT_DIR` after `readlink -f` (linked worktrees match; else `project repo`); D's `--local` config (and `--worktree` when `extensions.worktreeConfig` is true) sets none of `core.sshCommand`, `core.gitProxy`, `credential.helper`, `credential.<url>.helper`, `remote.origin.receivepack`, `remote.origin.vcs` (else `repo config`). The project's own push hooks (`core.hooksPath`, pre-push) still run on an allow: header not-caught list. [valid: 2026-12-22]
- M3 Step 3.5 additions (effects audit 2026-12-23): branch matches `PG_AP_BRANCH_RE` (feature prefixes, hook constants); `git rev-parse -q --verify refs/remotes/<origin/HEAD target>`; `remote.origin.url` as configured (one value) equals `get-url` and matches `https://github.com/*`, `ssh://git@github.com/*` or `git@github.com:*`; `git log --no-show-signature --format= --name-only HEAD --not --remotes=origin -- .github/workflows .github/actions` prints nothing. `git log` joins the subcommands the hook may run. `--notes P`: `readlink -e`, a regular file of at most `PG_NOTES_MAX`=65536 bytes, parent directly under `readlink -e ${TMPDIR:-/tmp}` and named `tmp.?*`, parent `stat -c '%u %a'` equal to `$EUID 700`. [valid: 2026-12-23]
- Option words consuming the next word (without `=`): `-C`, `-c`, `--git-dir`, `--work-tree`, `--namespace`, `--exec-path`, `--config-env`, `--attr-source`, `--super-prefix`. Alias hops at most 3 (4th asks); `help.autocorrect` safe values `0`, `false`, `never`, `show`, `prompt`. [valid: 2026-12-22]
- `sdm.sh:251` pushes `-q --no-follow-tags --recurse-submodules=no -u origin HEAD`; `--notes` per `sdm.sh:215`. [valid: 2026-12-22]

### Autopilot allow forms
- `git [-C P] push [-q|--quiet|-u|--set-upstream|--no-follow-tags|--recurse-submodules=no]… origin HEAD` [valid: 2026-12-22]
- `<SDM> ship [--notes P]`, `<SDM>` matching `^~?[A-Za-z0-9_./-]+$`, absolute or `~/`-prefixed, `readlink -f` equal to the installed sdm.sh. [valid: 2026-12-22]
- Every `P` matches `^[A-Za-z0-9_./-]+$`; `-C P` must pass `git -C "$cwd" -C P rev-parse --git-dir`; the trimmed command has no LF or CR and words separated by spaces and tabs only. [valid: 2026-12-22]

### Settings files checked (A3; regular file after symlinks, at most 1 MiB)
- `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.json` [valid: 2026-12-22]
- `${CLAUDE_CONFIG_DIR:-$HOME/.claude}/settings.local.json` [valid: 2026-12-22]
- `<project>/.claude/settings.json` [valid: 2026-12-22]
- `<project>/.claude/settings.local.json`, project = `$CLAUDE_PROJECT_DIR`, else `git -C D rev-parse --show-toplevel` [valid: 2026-12-22]

### Configuration (env vars, Contract Interface block)
- `CLAUDE_AUTOPILOT` (`=1` enables Autopilot; read from the hook's own environment). [valid: 2026-12-22]
- `CLAUDE_HOOK_LOG` (log path; default `$HOME/.claude/logs/hooks.log`). [valid: 2026-12-22]
- `HOOK_DEBUG` (`=1` writes `DEBUG push-gate: fast path`). [valid: 2026-12-22]
- `CLAUDE_CONFIG_DIR` (user settings dir, default `$HOME/.claude`); `CLAUDE_PROJECT_DIR` (project settings dir); `HOME`; `PATH`. [valid: 2026-12-22]
- Test-only: `PUSH_GATE_FAULT` (`1|subst|cond|unbound`); `PUSH_GATE_TIMING` (`=1` runs timing rows). [valid: 2026-12-22]
- Ignored: `AA_MA_HOOKS_DISABLE` (decision 5). Set internally: `LC_ALL=C`. [valid: 2026-12-22]

### Fault seams (each can only force an ask; read after the fast path)
- `PUSH_GATE_FAULT=1`: `false` in a directly called function. [valid: 2026-12-22]
- `subst`: fault inside `$(strip_literals …)`. [valid: 2026-12-22]
- `cond`: fallible step inside a helper `gated` calls (returns 2). [valid: 2026-12-22]
- `unbound`: reads an unset variable. [valid: 2026-12-22]
- Each gives exactly one ask JSON with reason `push-gate: internal error`, status 0; with `--autopilot-status`, `PUSH_GATE_FAULT=1` prints `off`. [valid: 2026-12-22]

### Constants
- Command cap: 16384 bytes; over it, no stripping, gated matcher on the raw command (ER5). [valid: 2026-12-22]
- Settings file size limit: 1 MiB. [valid: 2026-12-22]
- Registration timeout: 5 s. [valid: 2026-12-22]
- Fast-path word set (whole word, command text only): `git`, `gh`, `glab`, `uv`, `twine`, `npm`, `docker`, `sdm.sh`, `release.sh`; any backslash-newline sends the command to the slow path. [valid: 2026-12-22]
- Line continuations (security review 2026-12-22): the scanner removes backslash-newline only outside comments, single quotes and quoted heredoc bodies, judges a comment's word start on that joined text, reads each removed literal also joined (inner shells join), and a command holding a continuation is read a second time fully joined; over the cap, a continuation that matches nothing asks. [valid: 2026-12-22]
- Comments (maintainer decision 2026-12-22, deviating from plan.md's stripping rule): a comment stops quote and heredoc parsing but its text is kept in the stripped text, so a comment naming a publisher asks; a `#` starts a comment only at a word start judged on the joined text and not right after an escaped pair. [valid: 2026-12-22]
- Timing bounds (20-run medians, `PUSH_GATE_TIMING=1`): fast path under 50 ms; 3 KiB commit heredoc and `uv run pytest -q` under 150 ms; a 16383-byte quoted-heredoc command under 1 s. [valid: 2026-12-22]
- Scan cost probe (ER5): per-character bash scan 16 KiB 0.28 s, 64 KiB 6.43 s under `LC_ALL=C` (quadratic). [valid: 2026-12-22]
- Header fields within the first 20 lines: `# Event: PreToolUse(Bash)`, `# Mode: Blocking (asks via JSON; never exits 2)`, `# Exit: 0 always; the decision is the JSON`, `# Fail-open:`. [valid: 2026-12-22]
- Hook count 10 → 11. [valid: 2026-12-22]

### Count sites (R2)
- `CLAUDE.md:58` (hook-name list), `README.md:383`, `SECURITY.md:14` (list), `docs/spec/claude-code-foundations.md:172` (heading over a table); tested by `tests/test_doc_counts.py`. [valid: 2026-12-22]

### R1 kill-switch lines
- "every AA-MA hook except push-gate": `README.md:383`, `README.md:385`, `CLAUDE.md:137`, `claude-code/rules/engineering-standards.md:123`, `docs/spec/aa-ma-specification.md:625`. [valid: 2026-12-22]
- "(the push gate is not one: it ignores the switch)": `docs/spec/aa-ma-specification.md:193`, `claude-code/skills/verify-impl/SKILL.md:225`, `claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md:135`. [valid: 2026-12-22]
- Header text: `claude-code/hooks/aa-ma-session-start.sh:5,18`. [valid: 2026-12-22]
- Unchanged: `docs/spec/aa-ma-specification.md:898`, `docs/spec/aa-ma-quick-reference.md:323`, `docs/spec/aa-ma-team-guide.md:589`, `docs/adr/0008-sole-dev-merge-pr-workflow.md:210`. [valid: 2026-12-22]

### Records touched in M2
- `tests/skills/test_model_invocation_list.py:37` (narrow `False` to `sole-dev-merge`); `TODOS.md:34` (PR #118 consent MEDIUM); `CHANGELOG.md` `## Unreleased` above `## v0.22.0` (`scripts/release.sh:44` requires exactly one); audit item d sites `aa-ma-commit-signature.sh:5,33-36`, `CLAUDE.md:143-144` (moved by the bypass row; 142-143 at planning), `README.md:416-417`. [valid: 2026-12-22]

### Dependencies (versions at planning)
- Claude Code 2.1.354 installed (research reviewed on 2.1.353); auto mode needs ≥ 2.1.345 from 2027-02-16. [valid: 2026-12-22]
- git 2.53.0 (git rules verified on it); bats 1.13.0; jq 1.8.1; gh 2.46.0 (gh research baseline). [valid: 2026-12-22]
- No new runtime dependency: bash + `jq` + existing helpers (`aa_ma_sanitize_lines` uses `python3 -I -S` with a `sed` fallback). [valid: 2026-12-22]

### Research files
- `docs/research/push-gate-claude-code-pretooluse-semantics.md`: how a settings-level PreToolUse Bash hook behaves (output, failures, auto mode, precedence, environment). Valid-Through 2027-Q1. [valid: 2026-12-22]
- `docs/research/push-gate-git-push-target-resolution.md`: which refs a candidate `git push` publishes, and whether a hook can know without the network. Valid-Through 2027-Q2. [valid: 2026-12-22]
- `docs/research/push-gate-gh-publishing-subcommands.md`: which gh subcommands and `gh api` calls publish to GitHub. Valid-Through 2027-Q1 (or sooner if gh leaves 2.46.0). [valid: 2026-12-22]
- Design spec: `docs/superpowers/specs/2026-12-21-push-gate-design.md` (decisions 1-15, A1-A9, V1-V3 binding). [valid: 2026-12-22]

### M1 live findings (Claude Code 2.1.355, auto mode, `--settings` hook)
- A settings PreToolUse(Bash) `ask` raises the permission dialog in auto mode, shown as `Hook PreToolUse:Bash requires confirmation for this command:` then `<permissionDecisionReason> [settings]`; Claude Code appends ` [settings]`. [valid: 2026-12-22]
- A settings PreToolUse(Bash) `allow` skips the auto-mode classifier despite `soft_deny Bash(git push:*)`: the push ran with no prompt. [valid: 2026-12-22]
- The allow showed as `PreToolUse:Bash says: <text>` in the transcript; which of `permissionDecisionReason` / `systemMessage` rendered was open; the first Step 3.2 run (2026-12-23) showed the systemMessage. Historical: the hook no longer allows anything. [valid: 2026-12-23]
- Prototype: local branch `prototype/push-gate` @3813ecf8, never pushed. [valid: 2026-12-22]

### M2 boundary facts (2026-12-22)
- Review findings on this heuristic gate are triaged by the L-060 repeat (docs/lessons.md): reproduce; fix only forms Claude plausibly types or anything that allows; list the rest in the hook's not-caught header and TODOS. [valid: 2026-12-22]
- `split_segments … strict` splits at `{`/`}` only as whole words (brace groups); gh's `{owner}/{repo}/{branch}` placeholders stay in their word (fafc8b85). [valid: 2026-12-22]
- `gh run rerun` is gated (`PG_FORM='gh run rerun'`), Ste's decision; `gh run view|list` get no decision. [valid: 2026-12-22]
- Mask rules `pypi-token` (`pypi-[0-9A-Za-z_-]{16,}`) and `npm-token` (`npm_[0-9A-Za-z]{36,}`) live in src/aa_ma/secret_patterns.tsv and src/aa_ma/analysis/secrets.py; log rule ids must be a subset of the report gate's (tests/test_logsetup.py). [valid: 2026-12-22]
- Session start prints `Autopilot session: IGNORED — CLAUDE_AUTOPILOT is set in, or could not be read from, <file>` for status `ignored <file>`. [valid: 2026-12-22]
- Hooks read their payload with `cat`, never the stdin device: tests/hooks/ruff-format.bats fails on any `/dev/stdin` text in claude-code/hooks (ENXIO on a socket). [valid: 2026-12-22]
- After any change under claude-code/hooks/, run `PATH=$PWD/.venv/bin:$PATH bats --recursive tests/hooks/` (absolute venv path; sdm tests cd into temp repos) — cross-hook guards live in other files (L-083 repeat). [valid: 2026-12-22]
- Medians after M2 (PUSH_GATE_TIMING=1): fast=16 heredoc3k=50 pytest=20 scan16k=173 ms at 6ed8275a (after the last hook change, fafc8b85); worst case at the 16384-byte cap ~1 s (TODOS speed entry). [valid: 2026-12-22]
- The installed hooks (`~/.claude/hooks/lib/*.sh`) currently link into `~/.local/share/codemem-plugin-wt`, not this checkout; its commit-signature hook accepts only a signature in the command text (`-F` messages are refused), so commits here use `-m` with the signature as the last `-m`. Step 3.0's install decides what push-gate links to. [valid: 2026-12-22]

_Last Updated: 2026-12-24_

Architecture View: see plan.md §13
