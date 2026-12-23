# Push gate: design (short)

Date: 2026-12-21 · Owner: Ste · Status: approved by Ste 2026-12-21 · Glossary: **Push gate** (`CONTEXT.md`) · **Read A11 first: Autopilot was removed; the gate only asks**

## Intent

Claude must not publish work (push, merge, release) unless Ste asked for it. When Ste chooses an
**Autopilot session**, Claude may push its own feature branches without a prompt. Today the only
control is the auto-mode classifier hint `soft_deny: Bash(git push:*)`, which judges command text
and never sees the pushes inside `sdm.sh` (`:251`, `:346`) or `release.sh` (`:96`), nor the merge
at `sdm.sh:333`. Sources: audit `reports/audit-2026-12-21.md` item a; `TODOS.md:34` (PR #118
consent MEDIUM).

## Goals

- Every publishing command asks, deterministically, outside an Autopilot session.
- In an Autopilot session, a plain feature-branch push to `origin` and `sdm.sh ship` go ahead unasked, visibly.
- Merges, releases, tag pushes, branch deletes, `--no-verify` and anything aimed at the default branch always ask.

## Non-goals

- Stopping a model that is deliberately working around the gate (it is a seatbelt; the header says so).
- Catching pushes inside scripts the gate does not name, `bash -c`, aliases or `eval` beyond "ask".
- Fixing the commit-signature doc errors (audit item d): separate TODOS entry.

## Anti-goals (a failure even if it works)

- An `allow` that carries an unseen second command past the classifier (`git push && rm -rf x`).
- Silent fail-open: the gate cannot run and a push goes through with no prompt and no log line.
- Autopilot that Claude can switch on from inside the session.
- False prompts on ordinary commits (a message that says "push") that make Autopilot sessions unusable.

## Approaches considered

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| A | Broad text match asks; strict full-match allows | ~40 lines, cannot misparse; prompts on any commit message mentioning push/merge/release | rejected: breaks Autopilot flow |
| **B** | **A, plus stripping text bash can only treat as literal before the broad match** | **~80 lines; one test per strip rule (L-079); every unclear case still asks** | **chosen by Ste** |
| C | Python `shlex` tokeniser via system `python3` | fuller quoting, but still not bash (heredocs, `$(…)` in quotes); startup on every Bash call; the only non-bash hook | rejected |
| - | git pre-push hook | cannot prompt; misses `gh pr merge` (API); blocks terminal pushes | rejected |
| - | permission `ask` rules | an ask rule prompts even after a hook `allow`, so Autopilot cannot lift it | rejected |
| - | skill-level hook | its `allow` is ignored in auto mode | rejected |

## Decisions (Ste, grill 2026-12-21)

1. Accident seatbelt only; force pushes stay with the existing deny rules.
2. Global (every repo). Gated: `git push`, `sdm.sh ship|finish`, `gh pr merge`, `gh api …/merge`, `release.sh`, `gh release create`.
3. Switch: `CLAUDE_AUTOPILOT=1` read from the hook's own environment at launch; never from the command text. Documented limit: a settings `env` block sets it for every session.
4. Autopilot allows only: `git push`, `git push [-q] [-u|--set-upstream] origin [HEAD|<current branch>]` (optionally `git -C <dir>`), and `sdm.sh ship`; current branch ≠ default branch (`origin/HEAD`, else `main`). All else asks. **Superseded in part by A1 (forms), A7 (origin/HEAD unset asks) and A9 (installed sdm.sh only).**
5. The gate ignores `AA_MA_HOOKS_DISABLE` (it never hard-blocks, so it needs no emergency off).
6. `/sole-dev-merge` stays model-invocable (ADR-0020 amendment of 2026-12-15 stands); the gate is its consent gate. ADR-0020 gets a note; `tests/skills/test_model_invocation_list.py:37` narrows `false` to `sole-dev-merge` only; `TODOS.md:34` consent MEDIUM closes.
7. Matching (approach B): strip single-quoted strings, double-quoted strings with no `$` or backtick, and quoted-delimiter heredoc bodies; then any remaining `git … push`, `gh … merge`, `sdm.sh`, `release.sh`, `gh release` asks. Anything the strip rules do not cover stays in and can only cause an ask.
8. When the hook cannot run (no `jq`, bad JSON): ask if the raw input mentions push/merge/release/sdm.sh, else exit 0; one `hooks.log` line either way.
9. Each Autopilot allow emits a one-line `systemMessage` and a `hooks.log` line.
10. Keep `soft_deny: Bash(git push:*)`.
11. Subagents follow the same rules.
12. No ADR; the two surprising choices (ignores the master switch; fails into an ask) go in the hook header and `CLAUDE.md`.
13. Ships on `feat/push-gate`, merged via `/sole-dev-merge`, then the live worktree and `install.sh`; a final hands-on milestone checks one normal and one Autopilot session. Release is Ste's separate call.
14. Hook count 10 → 11 in the five count docs; a `CLAUDE_AUTOPILOT` row in `CLAUDE.md` Hook Bypasses. **Superseded by A5 (four docs; `CLAUDE.md:58` only).**
15. Prototype first: confirm live that a settings hook's `ask` prompts in auto mode and its `allow` skips the classifier (Claude Code 2.1.353).

## Amendments after Phase 3 research (Ste, 2026-12-21)

Research files: `docs/research/push-gate-claude-code-pretooluse-semantics.md`,
`docs/research/push-gate-git-push-target-resolution.md`, `docs/research/push-gate-gh-publishing-subcommands.md`.

- **A1 (amends 4; Q18):** a bare `git push`, `git push origin` or `git push origin <branch>` can publish
  `main` under `push.default=matching|upstream` or a `remote.origin.push` refspec (git research R1-R7, B1-B2,
  U1-U4). Autopilot allows only `git [-C <dir>] push [-q] [-u|--set-upstream] [--no-follow-tags]
  [--recurse-submodules=no] origin HEAD` and `sdm.sh ship`, and only when all of the git research's rules
  1-6 hold (named, non-default branch not starting `+`; no `remote.origin.mirror`; no `remote.origin.push`;
  `push.followTags` not true unless `--no-follow-tags`; no submodule recursion unless
  `--recurse-submodules=no`; at most one `remote.origin.pushurl`). Every config read that fails asks.
  The ask reason names the allowed form.
- **A2 (amends 8; Q16):** a crash, timeout, exit other than 0/2 or invalid JSON fails open (hooks research
  §2). Registration `timeout` 5 s; a fault prints the `ask` decision (an `EXIT` trap since V1, below); no `onFailure: "block"` (a broken
  gate must not stop all Bash). The residual fail-open is a killed process; `soft_deny` backs it.
- **A3 (amends 3; Q17):** a saved settings `env` edit reaches the running session (hooks research §5), so
  the hook ignores `CLAUDE_AUTOPILOT` when any readable user/project/local settings file's `env` block sets
  it, and says so in one `systemMessage`. Not checked: `--settings` files, managed settings.
- **A4 (amends 2 and 7; Q19):** gh is matched on the raw command text, before literal stripping, because
  `gh api graphql` mutations live inside quotes (gh research). Asks: `gh pr (merge|close|update-branch|revert)`,
  `gh repo (sync|create|edit|delete|rename|archive)`, `gh release (create|edit|upload|delete|delete-asset)`,
  `gh issue develop`, `gh workflow run`, and any `gh api` with `-X/--method` other than GET,
  `-f/-F/--field/--raw-field/--input`, or the `graphql` path. Not caught: gh aliases and extensions.
- **A5 (corrects 14; corrected again at the CEO review, R2):** four docs carry tested hook counts
  (`CLAUDE.md:58`, a hook-name list; `README.md:383`; `SECURITY.md:14`, a list;
  `docs/spec/claude-code-foundations.md:172`, a heading over a table; `tests/test_doc_counts.py`);
  `CLAUDE.md:172` carries no count; each list or table gains push-gate; `scripts/regen-generated.sh` refreshes the plugin-surface golden
  and `docs/architecture/plugin-surface.md`.
- **A6 (amends 6):** `sdm.sh:251` already pushes `--no-follow-tags --recurse-submodules=no -u origin HEAD`
  and refuses a split fetch/push URL (`f8dfefaf`), so `sdm.sh ship` meets A1's rules by construction; the
  gate still runs rules 1-6 on it.
- **A7 (amends 4; CEO review D5):** when `refs/remotes/origin/HEAD` is unset the default branch is
  unknown, so Autopilot asks (the reason names `git remote set-head origin -a`); "else `main`" is dropped.
- **A8 (amends A4's method; CEO review D6):** one matching rule for git, gh and glab: gated text in the
  literal-stripped command asks; gated text found only inside stripped literals asks unless every command
  segment starts with a safe-data command (`git commit|tag|log`, `echo`, `printf`, `grep`, `rg`, `cat`, `jq`,
  `aa-ma-sync` or its shell-function form `aa_ma_sync`). A4's outcome stands: `gh api graphql` sits outside the quotes, so it always asks.
- **CEO review additions (E1-E3, D2-D4):** `glab` publishing commands and `uv publish`, `twine upload`,
  `npm publish`, `docker push` always ask; `push-gate.sh --autopilot-status` feeds a session-start line
  showing when Autopilot is on. README and CLAUDE.md kill-switch wording names push-gate as the exception (R1).
- **A9 (narrows 4; CEO review D7):** Autopilot runs `sdm.sh ship` only when the given path resolves (`readlink -f`) to the installed copy `~/.claude/skills/sole-dev-merge/scripts/sdm.sh`; a repo-relative or any other `sdm.sh` asks (L-038).
- **A10 (narrows 4, A1 and A9; M3 scope change 2026-12-23, approved by Ste):** Autopilot allows only the
  installed `sdm.sh ship [--notes P]`; a plain `git push` asks. The allow also needs: a branch with a
  feature prefix (`feat|feature|fix|bugfix|chore|docs|refactor|test|perf|ci|build|style|revert|claude|expt/…`);
  the `origin/HEAD` target ref present; `--notes` a regular file of at most 64 KiB directly in a `tmp.*`
  folder under `$TMPDIR` that the user owns with mode 700; `SDM_PRIVATE_TERMS`, `SDM_ALLOW_BINARY` and
  `AA_MA_PRIVATE_TERMS` unset; `GH_HOST` unset or `github.com`; `remote.origin.url` as configured equal to its `insteadOf`-rewritten form and
  on github.com; no unpushed commit touching `.github/workflows` or `.github/actions`. `sdm.sh ship` scans
  for credentials as well as private terms (M3 Step 3.6). Source: the allow-path effects audit (context-log
  2026-12-23).
- **A11 (supersedes every Autopilot part: decisions 3, 4 and 9, A1, A3, A7, A9, A10, V2, V3, the
  Autopilot goals, the "Constraint added" on `permissions.ask` rules below and `allow` in Constraints; Ste, 2026-12-23):** Autopilot is removed before any release (PR #144 merged it; no tag holds it). The hook emits `ask` or no
  decision, never `allow`; `CLAUDE_AUTOPILOT`, `--autopilot-status` and the session-start line are gone.
  Reason: the allow path was the only part that could be less safe than no hook, two reviews in one day
  found gaps in it, and Ste wants a finished session to stop and wait. The credential scan in `sdm.sh ship`
  stays.
- **V1-V3 (plan verification, Phase 4.5, 2026-12-22; approved by the maintainer):**
  - V1 (crash path): an `EXIT` trap with a `DECIDED` flag, `inherit_errexit`, and predicates returning
    0/1/2 (2 = could not tell, which asks) replace the `ERR` trap of the Eng review (ER4), which probes showed
    misses `set -u` exits and faults inside functions used as conditions. The hook still exits 0 always.
  - V2 (stated limit, decision 1): a `CLAUDE_AUTOPILOT` added to a settings file and then removed stays set
    for the running session, so A3 cannot see it; deliberate, so outside the threat model.
  - V3 (stated limit, decision 1): between the gate's check and git's push a concurrent branch switch could
    change what `HEAD` names; the hook does not rewrite the command.
  - Hardening carried without a question: allow forms are single-line (spaces and tabs only); push URL must
    equal fetch URL (rule 7, as `sdm.sh` checks); settings files read only when regular and at most 1 MiB,
    from `CLAUDE_CONFIG_DIR` and `CLAUDE_PROJECT_DIR` when set; git aliases and every git global option are
    recognised; `release.sh`/`sdm.sh` count except as arguments of named viewers (fail closed).
- **Constraint added:** never add a `permissions.ask` rule matching `git push`; it would override the
  autopilot `allow` (hooks research §4).

## Constraints

- Bash + `jq` plus the existing hook helper libraries (no new runtime dependency); executables from PATH, never from the repo being worked in (L-038).
- Registered through the `AA_MA_HOOKS` table (`scripts/lib/aa-ma-install-lib.sh`); header carries `Event / Mode / Exit / Fail-open` (`tests/hooks/hook-headers.bats`).
- Bats checks must be able to fail (L-045, L-068): no bare `! cmd`, no `a && b` assertions.
- Hook output: `hookSpecificOutput.permissionDecision` ∈ {`ask`, `allow`}; no decision (exit 0, no output) for unrelated commands.

## Left to the builder

Function layout inside the hook, the exact regexes, log wording, and bats fixture shape (temp git
repos with an `origin` whose `HEAD` is set).
