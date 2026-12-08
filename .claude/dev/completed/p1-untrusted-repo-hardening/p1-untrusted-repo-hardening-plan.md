<!-- ARCHIVED: 2026-12-08 11:14 -->
<!-- Plan: p1-untrusted-repo-hardening - COMPLETE -->
<!-- Total Milestones: 4 | Duration: 2026-12-07 to 2026-12-08 -->

# p1-untrusted-repo-hardening Plan

**Objective:** Stop a repo we did not write from turning AA-MA tooling against the user. Gates and skills load only the installed AA-MA lib, no append follows a committed symlink, codemem's git-history calls run nothing a repo's git config names, and the indexer never reads a tracked link that points outside the repo.
**Owner:** Stephen J Newhouse + AI
**Created:** 2026-12-07
**Last Updated:** 2026-12-07 (revision 4: component-boundary prefix match; `aa_ma_trusted_toplevel` shared by chart-guard and pre-compact. Revision 3: loop-2 findings N1-N3, K. Revision 2: Phase 4.5 round 2. Repo-first script runs and `python -m` cwd added to M1; sdm footer and chart-guard lib names; ROOT anchoring; twin carries `_check_git_dir`)
**Source:** `.claude/handovers/2026-12-07-p1-hardening-plan.md` (gitignored); `TODOS.md` P1 entries "Refuse to append AA-MA records through a symlink" (`TODOS.md:217`) and "codemem: isolate the rest of its git calls" (`TODOS.md:524`); lib-trust hole found by Phase 4.5 Angle 2 (decided with Ste 2026-12-07).
**Diagram-Waiver:** none

> **For agentic workers:** run with `/execute-aa-ma-milestone`. Steps are TDD: failing test, run (RED), implement, run (GREEN), commit. The live hooks link into the pinned plugin worktree (`~/.local/share/codemem-plugin-wt`), so branch edits are not live; each milestone's close-out re-runs `scripts/install.sh` after its merge.

---

## 1. Executive Summary

M1 makes every gate script, skill snippet and helper load AA-MA libs (`aa-ma-parse.sh`, `aa-ma-chart-guard.sh`, `aa-ma-footer.sh`) and run AA-MA scripts (`tests-verified.sh`, `impact-verified.sh`) from the installed forge only, never from the working repo's tree. It also runs `aa_ma_deps`'s Python isolated (`-I`). Together these close code execution through committed `claude-code/...` files or a repo-root `aa_ma/` package.
M2 adds one shared check, `aa_ma_append_target_ok`, built from the existing component walk in `fence-common.sh`, and routes all 23 raw AA-MA appends through it. Hooks warn and skip; gates and the map import fail closed.
M3 gives codemem's git-history paths a twin of `aa_ma.analysis.stamp`'s allowlist-and-refuse model, pinned by a parity test, with per-tool degradation. M4 makes `discover_files` skip tracked links that resolve outside the repo; today they crash the build after reading the outside file.

## 2. Stepwise Implementation Plan

**M1: Installed-lib trust**
1. RED: `tests/test_lib_resolution.py` fails while any shipped file under `claude-code/` builds a path from the working repo's tree into `claude-code/` (regex `show-toplevel[^)]*\)/claude-code/|\$\{_top\}/claude-code/`; 14 matches today) or runs `python -m` without `-I`. Bats `tests/hooks/test_lib_resolution.bats` plants, in a temp git repo, hostile `claude-code/hooks/lib/{aa-ma-parse,aa-ma-chart-guard,aa-ma-footer}.sh`, `claude-code/skills/execute-aa-ma-milestone/scripts/{tests,impact}-verified.sh` and a repo-root `aa_ma/__init__.py`, each touching its own marker. Then it drives each entry point (below) from inside that repo: every marker must stay absent.
2. Scripts resolve from their own real path: `fence-common.sh` (inside `fence_init`, via `${BASH_SOURCE[0]}`) and `sdm.sh`'s `sdm_footer` use `FORGE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../../../.." && pwd)"`, as `code-intel-refresh.sh:46-49` does. `aa_ma_deps` (`aa-ma-parse.sh:405,407`) runs `python -I -m aa_ma.deps`.
3. Markdown snippets keep only the `${CLAUDE_HOME:-${HOME}/.claude}/...` candidate and reset the variable first (`AA_MA_LIB=""`, `GUARD=""`, `TV=""`, `IV=""`). There are 12 loops in all: 10 lib loops (`execute-aa-ma-milestone/SKILL.md:60,92,200,297,414`, `verify-impl/SKILL.md:67`, `plan-verification/SKILL.md:181`, `aa-ma-plan/SKILL.md:350` for `aa-ma-parse.sh`; `aa-ma-chart/SKILL.md:50`, `aa-ma-plan/references/phase-1-context.md:20` for `aa-ma-chart-guard.sh`) and 2 script-run loops (`execute-aa-ma-milestone/SKILL.md:361,377`).

**M2: Safe appends**
1. RED bats, then implement `aa_ma_append_target_ok ROOT FILE` and `aa_ma_safe_append ROOT FILE TEXT` in `claude-code/hooks/lib/aa-ma-log.sh`, and update its header contract.
2. Hooks (warn+skip): `pre-compact-aa-ma.sh:277,293` with ROOT chosen per task; `aa-ma-plan-marker.sh:99`; the `aa-ma-log.sh:118` hooks.log append.
3. Fail-closed sites: `aa-ma-chart-guard.sh` (check `$3` as given and the `$dest` path, before `:214` and before `mkdir`/`mv`); `fence-common.sh:29-34` and the `tests-verified.sh:89` / `impact-verified.sh:42` appends; `code-intel-refresh.sh:31-35,96-98`.
4. Agent snippets: all 15 raw appends listed in Contract M2 call `aa_ma_safe_append`.
5. `tests/test_append_sites.py` pins zero raw `>>` appends to AA-MA logs outside `aa-ma-log.sh`.

**M3: codemem git isolation**
1. **Prototype (Prototype-Required: YES):** attack matrix in a scratch repo. Every input git reads × each codemem git call, under today's invocation and under the twin.
2. stamp.py: keys pinned by `GIT_OVERRIDES`, lowercased, count as safe; flip the tests that assert the old refusal.
3. codemem twin in `codemem/safety.py`, plus the parity test.
4. `GitMiner` checks once in `__init__`; `owners`, `symbol_history` and `refresh-commits` surface the refusal; `views.py:279` uses the safe env.

**M4: Tracked symlinks + close-out**
1. `indexer.discover_files` (both the `git ls-files` path and the rglob fallback) skips files resolving outside `repo_root`, dedupes in-repo links, and logs the count when N ≥ 1.
2. Docs: close both TODOs and add a Done line for lib trust; rewrite `SECURITY.md:70`; add a CHANGELOG `## Unreleased` entry, the codemem README/install doc lines for `refresh-commits` exit 2, and an ADR for the stamp allowlist change; archive the handover.

## 3. Milestones (measurable goals)

| M | Goal | Measured by |
|---|---|---|
| M1 | 0 shipped paths source or run AA-MA code from the working repo, and 0 un-isolated `python -m` | `test_lib_resolution.py` finds 0 matches; all 6 hostile-file markers stay absent |
| M2 | 0 of the 23 append sites (Contract M2 list) write through a symlink | per-site bats or pytest: a planted link at each path step leaves the target's sha256 unchanged; `test_append_sites.py` finds 0 raw appends |
| M3 | 0 config-named commands run under codemem's git-history calls; repos whose local config holds only allowlisted or overridden keys keep full results | marker absent for every vector the M3.1 matrix marks `ran`; a `core.hooksPath` fixture with 1 commit gives `owners` ≥ 1 row |
| M4 | 0 bytes read from outside the repo through tracked links; build no longer crashes on one | probe: an outward link's target is never opened (spy on read); `build_index` exits 0 |

## 4. Acceptance Criteria (per step)

- **1.1** `tests/test_lib_resolution.py::test_no_repo_tree_candidate` returns 0 matches for `show-toplevel[^)]*\)/claude-code/|\$\{_top\}/claude-code/` over `claude-code/**/*.{md,sh}`. `::test_python_m_is_isolated` returns 0 non-comment lines (comment lines start with optional whitespace then `#`) matching `python3? (-\S+ )*-m ` that lack `-I`. Today 2 code lines match (`aa-ma-parse.sh:405,407`); the comments at `:19,:391` are excluded. Each test reports a fixture line (negative self-test). In `tests/hooks/test_lib_resolution.bats`, each of these runs from inside the hostile repo leaves its marker absent:
  - `bash -c '. fence-common.sh; fence_init t'`, using the harness in `test_tests_verified.bats` (`_run_fence`);
  - `bash -c '. "$SDM"; sdm_footer'`, using the precedent at `tests/hooks/aa-ma-footer.bats:171,179`;
  - the extracted `execute-aa-ma-milestone/SKILL.md:361` loop;
  - the extracted `aa-ma-chart/SKILL.md:50` loop;
  - `aa_ma_deps check <tasks.md>`.
- **1.2** `fence_init` sources `${FORGE}/claude-code/hooks/lib/aa-ma-parse.sh` and keeps `blocked "aa-ma-parse.sh not found at …"` with exit 1. `sdm_footer` tries `AA_MA_FOOTER_HELPER` first, as an explicit test seam set by the caller's environment, never by the repo. It then tries `${FORGE}/claude-code/hooks/lib/aa-ma-footer.sh`, and only then `[ad-hoc]`; the repo-tree candidate is gone. `tests/hooks/aa-ma-footer.bats:176` and `tests/commands/sdm/check.bats:674` change from "no repo copy → `[ad-hoc]`" to "a hostile repo copy is never sourced" (marker absent, the forge footer used). `sdm_footer`'s `CLAUDE_HOME` candidate is also dropped, because the forge's own copy replaces it. `sole-dev-merge/SKILL.md:143-144` is rewritten to the new order: env seam, own forge, `[ad-hoc]`. `tests/hooks/aa-ma-footer.bats:165` ("helper under CLAUDE_HOME") becomes "own-forge helper used". `aa_ma_deps` output is unchanged for a benign repo (`tests/hooks/aa-ma-parse.bats` passes).
- **1.3** Each of the 12 snippet loops keeps only its `${CLAUDE_HOME:-${HOME}/.claude}/…` candidate (lib loops: `hooks/lib/<name>.sh`; script loops: `skills/execute-aa-ma-milestone/scripts/<name>.sh`) and resets its variable to `""` first. Snippets that hard-fail today (`:?` or `|| exit`) still hard-fail with the existing `not found — run scripts/install.sh` message. Advisory snippets (`[[ -n … ]] && .` with an `|| echo` fallback, e.g. `execute-aa-ma-milestone/SKILL.md:60-64`) keep their advisory fallback.
  - **Working cadence (Ste, 2026-12-07):** `scripts/install.sh` always installs `main` into the plugin worktree (ADR-0025, `install.sh:116`). So branch edits are never live, before or after M1. Each milestone's change goes live at merge plus `install.sh`.
  - Tests exercise the branch through a fake `CLAUDE_HOME` and the scripts' own real path. While this plan runs, each gate runs the previous milestone's merged code.

- **2.1** `aa_ma_append_target_ok ROOT FILE` first anchors both paths physically, never by realpath on FILE: ROOT_P is `$(cd "$ROOT" && pwd -P)`. A relative FILE becomes `$(pwd -P)/FILE`. An empty ROOT is refused. An absolute FILE that is under the given ROOT is re-anchored on ROOT_P (prefix stripped), checking the given ROOT first, then ROOT_P. "Under" is boundary-aware: `"$F" == "$R"/*`, never a bare string prefix, so `/x/repo-evil/f` is not under `/x/repo`. Any other absolute FILE is refused. The "lexically under ROOT" test uses the same component boundary. Bats cover `ROOT=/x/repo FILE=/x/repo-evil/f` (refused), a symlinked ROOT alias (`/x/repo2 -> /x/repo`, FILE `/x/repo2/a` re-anchors to `/x/repo/a`), and an empty ROOT (refused). So a symlinked `~/.claude` (dotfiles), a symlinked `CLAUDE_HOOK_LOG` dir and a logical `$PWD` ROOT all pass. Bats cover each of the three. That keeps a repo under a symlinked parent (WSL `/mnt/d` via `~/d`) consistent with `git rev-parse --show-toplevel`. `aa_ma_safe_append` then appends to that same absolute string. The check returns 0 only when FILE is lexically under ROOT (no `..` segment), no existing path component strictly below ROOT (FILE included) is a symlink, and FILE is absent or a regular file. ROOT itself is never tested, so a repo under a symlinked parent (WSL `/mnt/d`) passes. On refusal it writes exactly one reason line to **stderr**, nothing to stdout, and returns 1. It calls no `log_*` function. `aa_ma_safe_append ROOT FILE TEXT` runs the check, then `printf '%s\n' "$TEXT" >> "$FILE"`; TEXT may hold embedded newlines. It returns 1 on refusal or write failure. The `aa-ma-log.sh` header names these two functions as the only ones that return non-zero and says callers must use `if`/`||`. Bats cover each refusal kind, `..`, the symlinked root, a path with spaces, a relative FILE from a subdirectory cwd, a cwd reached through a symlinked parent, an absent file under real dirs, a 0444 file (status 1), and empty stdout on refusal. `# ponytail:` hardlinks (link count > 1) are not refused: a clone cannot create them and tar plus `protected_hardlinks` block the tarball case. Add a `stat` link-count check if that changes.
- **2.2** pre-compact: ROOT is the repo toplevel for project tasks and `${HOME}/.claude` for user-global tasks (`aa_ma_list_active_tasks`). A user-global task still gets its checkpoint (bats). A file swapped for a symlink after the existing early skip (`:160-208`) leaves the target's sha256 unchanged. The refusal goes through `warn_append`, and the systemMessage names it: `symlink refused at <path>`, so the user can see an attack (L-1319: stderr on exit 0 is invisible). stdout carries only the existing JSON, and the exit code is 0. `pre-compact.bats` "stdout stays empty" cases pass. plan-marker: ROOT is `${HOME:-/tmp}/.claude`, matching `RUNTIME_DIR`. A symlinked log leaves its target unchanged, writes one stderr line, and exits 0. The header comment changes from "non-zero on append failure" to "0 with a stderr line on a refused append". A bats run through a symlinked install path passes, and `tests/integration/test_marker_lifecycle.bats` passes. aa-ma-log: ROOT is the log's own directory (`${log%/*}`), whether that is the default `~/.claude/logs` or `CLAUDE_HOOK_LOG`'s. Only the file itself is checked under it, because the directory is the user's choice. A symlinked hooks.log is not followed, and the existing `aa-ma-log: cannot append to …` stderr line is written.
- **2.3** chart-guard import:
  - `$top` comes from a new shared function in `aa-ma-parse.sh`, `aa_ma_trusted_toplevel` (prints the toplevel and returns 0, or returns 1). It runs `env -u GIT_DIR -u GIT_WORK_TREE git rev-parse --show-toplevel --absolute-git-dir` and accepts only when:
    - the toplevel is an ancestor of, or equal to, `pwd -P` (boundary-aware); and
    - either the git dir is exactly `$top/.git` (a normal repo), or `$top/.git` is a file reading `gitdir: <gd>` whose `<gd>/gitdir` points back to `$top/.git` (a linked worktree).
  - Probed 2026-12-07 in a scratch repo (git 2.53.0): a nested repo with `core.worktree=../../..` gives top = the outer repo but git dir = the inner `.git`, and is **refused**. A normal repo run from a subdirectory is accepted, and a linked worktree is accepted through its back-reference. That also covers a home directory that is itself a git repo.
  - pre-compact's `root_of` (`pre-compact-aa-ma.sh:93-99`) has the same gap and switches to this function, with the same bats cases in both suites. That stops a tarball's `core.worktree` steering `mv` outside the repo. Under `AA_MA_HOOKS_DISABLE=1` (the master kill switch, `:218`) these pre-checks are skipped along with the map checks, and a `symlink pre-checks NOT run` line is printed, as the existing notice does.
  - That computation moves above `:214`. Before `:214` rewrites `$prov`, the original `$3` is checked, made absolute against the original cwd, with ROOT = `$top`. `$dest`'s components under `$top` are also checked before `mkdir`/`mv`. Either refusal prints `refused: …`, returns 1, and leaves the map at its source path with `git diff --cached --name-only` empty. Fence scripts: the walk in `fence-common.sh` becomes `aa_ma_append_target_ok` after the trusted lib load (M1). `tests-verified.sh:89`, `impact-verified.sh:42` and `code-intel-refresh.sh:98` append via `aa_ma_safe_append`, and refusal is `blocked` with exit 1. Existing gate bats pass.
- **2.4** Each of the 15 snippet appends sits in a block that does not load the lib today (checked: `verify-impl/SKILL.md:117-121`, `execute-aa-ma-full/SKILL.md:287-318`, `phase-2-brainstorm.md:62-67`). Each block therefore first gains the M1-style lib load (`AA_MA_LIB=""`, `${CLAUDE_HOME:-${HOME}/.claude}/hooks/lib/aa-ma-parse.sh` only, `|| { echo "BLOCKED: aa-ma-parse.sh not found — run scripts/install.sh"; exit 1; }`). `test_lib_resolution.py` covers these loads too. Each append then calls `aa_ma_safe_append "$(git rev-parse --show-toplevel)" "<file>" "<line>" || { echo "BLOCKED: …"; exit 1; }`. `tests/hooks/test_snippet_appends.bats` extracts the `execute-aa-ma-milestone/SKILL.md:345` snippet, runs it against a symlinked prov, and asserts status 1 and `BLOCKED:` in the output.
- **2.5** `tests/test_append_sites.py` finds 0 lines in `claude-code/**/*.{md,sh}` matching `>>` together with `provenance|context-log|PROV|prov|ctx_file|LOGFILE|\$\{log\}`, outside the one `printf … >>` line inside `aa_ma_safe_append`, which is marked `# append-sites: helper`. That covers all 23 sites, including chart-guard `"$prov"`, plan-marker `"$LOGFILE"` and aa-ma-log `"${log}"`. A fixture with one such line is reported.
- **3.1** `docs/research/p1-untrusted-repo-hardening-git-vectors.md` has one row per (vector, call), and each cell is `ran` or `did not run`. A `ran` cell names the marker path. The vectors are local, worktree, `include.path`, `includeIf`, submodule config, `.gitattributes` selecting a global-config driver, `GIT_CONFIG_PARAMETERS`, `core.pager`, `diff.external`, `diff.*.textconv`, `filter.*`, `core.fsmonitor`, `core.hooksPath`, plus a dubious-ownership repo (`safe.directory`). The calls are `GitMiner._git` for `log` (refresh), `blame` (owners) and `log -L` (symbol_history), and `views.py:279` `rev-parse`. The table also gives verdicts on `remote.*.glab-resolved`, `core.worktree`, `commit.gpgsign`, and on whether `-c safe.directory=<repo>` at command scope restores dubious-ownership repos. A `PROTOTYPE — Milestone 3 … — <verdict> — verdict-changes-plan: YES|NO` line is in provenance.
- **3.2** `SAFE_GIT_CONFIG` acceptance also passes for `{k.lower() for k, _ in GIT_OVERRIDES}`. `check_git_config` accepts local `core.hooksPath` / `core.fsmonitor`, and `head_stamp` on that repo leaves the fsmonitor marker absent. `tests/analysis/test_measure.py:826` moves to a still-refused key (`filter.x.clean`) and still expects exit 2 naming it. `tests/analysis/test_stamp.py:335`'s `core.fsmonitor` case moves from refused to accepted. Its `("log.showSignature","true")` case (`:343`) also moves to accepted, and `:415` is re-checked against the new list. Every other refusal case passes unchanged.
- **3.3** `codemem.safety` carries all of stamp's model, not only the config list:
  - `_check_git_dir`: refuse a `.git` file or `commondir` that points into another repo; accept a linked worktree only with its `gitdir` back-reference.
  - The `GIT_LOCATION` env scrub, including `GIT_DIR`, `GIT_COMMON_DIR` and `GIT_CONFIG_PARAMETERS`.
  - An absolute-only `PATH`.
  - Before the check, `repo_root` is normalised to the toplevel, resolved with the scrubbed env, so a subdirectory cwd is not a false `unsafe_repo`.
  It exports `UnsafeRepo` (with `.key_classes: list[str]`), `GIT_OVERRIDES` (`core.fsmonitor=false`, `core.hooksPath=/dev/null`, `log.showSignature=false`; no `core.quotePath`, so `commit_files` rows keep today's quoting), `SAFE_GIT_CONFIG`, `safe_git_env()` and `check_git_config(repo)`. A key class is stamp's `_key_class` (`section.*.variable`). The parity test asserts that, for every config case in the matrix and every git-dir case (attacker `.git` file, attacker `commondir`, real linked worktree, subdirectory cwd), codemem raises if and only if stamp raises, and that `set(e.key_classes)` is equal.
- **3.4** `GitMiner.__init__` calls `check_git_config` once, before any thread pool. `owners` and `symbol_history` return `{"error": "unsafe_repo: <key classes>", **_unknown_freshness("unsafe_repo")}`; the message never contains a config value. `codemem refresh-commits` exits 2 with one stderr line and leaves `SELECT count(*) FROM commits` unchanged. `hot_spots`/`co_changes` return the same payload as on an empty `commits` table, and `search_symbols`/`who_calls` return ≥ 1 result for a fixture symbol. For each vector M3.1 marks `ran`, the marker stays absent. On a `core.hooksPath` fixture with 1 commit, `owners` returns ≥ 1 row. `tests/codemem/test_post_commit_storm.py` (local `commit.gpgsign`) passes, with the refusal line expected. `uv run pytest -m perf` exits 0.
- **4.1** In `discover_files`, a tracked `x.py -> <tmp outside>/evil.py` is skipped and its target is never opened. A tracked `y.py -> src/real.py` yields `src/real.py` once. A dangling tracked link is skipped without raising. The rglob fallback applies the same filter. Exactly one stderr line `codemem: skipped N tracked symlink(s) resolving outside the repo` appears when N ≥ 1, and none when N = 0. `build_index` on that repo exits 0.
- **4.2** `grep -cE '\*\*Done 2026-[0-9]{2}-[0-9]{2}\*\*' TODOS.md` increases by 3 (the two P1 entries plus a lib-trust line), and each Done line names its merge sha. `SECURITY.md` contains `aa_ma_append_target_ok`, `check_git_config` and `installed forge`. `CHANGELOG.md`'s `## Unreleased` has a bullet for each of M1–M4. `claude-code/codemem/README.md` and `docs/codemem/install-zero-config.md` document `refresh-commits` exit 2. `docs/adr/NNNN-stamp-allows-overridden-git-keys.md` exists.

## 5. Required Artefacts

M1: lib-resolution changes in 10 files (Contract M1), `test_lib_resolution.py`, hostile-lib bats. M2: the helper and its header contract, 23 wired appends, `test_append_sites.py`, `test_snippet_appends.bats`, bats updates. M3: research table, `prototype/codemem-git-vectors` branch (throwaway), stamp change and test flips, codemem twin, parity test, wiring for GitMiner, tools and CLI. M4: `discover_files` filter and tests, docs, ADR. Exact paths are in each `#### Contract`.

## 6. Tests

- M1: `uv run pytest tests/test_lib_resolution.py tests/skills/test_sole_dev_merge_skill.py -q`; `bats tests/hooks/test_lib_resolution.bats tests/hooks/test_tests_verified.bats tests/hooks/test_impact_verified.bats tests/hooks/aa-ma-footer.bats tests/hooks/aa-ma-parse.bats tests/hooks/aa-ma-chart-guard.bats tests/commands/sdm`.
- M2: `bats tests/hooks/aa-ma-log.bats tests/hooks/pre-compact.bats tests/hooks/aa-ma-chart-guard.bats tests/hooks/aa-ma-plan-marker.bats tests/hooks/test_tests_verified.bats tests/hooks/test_impact_verified.bats tests/hooks/code-intel-refresh.bats tests/hooks/execute_aa_ma_milestone_phase_6_8.bats tests/hooks/test_snippet_appends.bats tests/integration/test_marker_lifecycle.bats`; `uv run pytest tests/test_append_sites.py -q`.
- M3: `uv run pytest tests/analysis/test_stamp.py tests/analysis/test_measure.py tests/codemem/test_safety_parity.py tests/codemem/test_git_mining.py tests/codemem/test_owners.py tests/codemem/test_symbol_history.py tests/codemem/test_cli_refresh_commits.py tests/codemem/test_post_commit_storm.py tests/codemem/test_freshness.py -q`; `uv run pytest -m perf`.
- M4: `uv run pytest tests/codemem/test_indexer.py -q`.
- Every milestone also runs the full `uv run pytest`, `bats --recursive tests/hooks tests/scripts tests/integration tests/commands` and `uv run lint-imports`. Fence 3 runs `Test-Command: uv run pytest`. Bats evidence goes into provenance by hand at each gate, because fence 3 runs one argv and looks for pytest's `N passed`.

## 7. Rollback

Each milestone is one PR, squash-merged, and its close-out re-runs `scripts/install.sh`. Hooks link into the pinned plugin worktree, so a change is live only after merge plus install. To undo: `git revert <sha>`, then re-run `scripts/install.sh`. If a guard misfires: pre-compact and chart-guard honour `AA_MA_HOOKS_DISABLE=1`. plan-marker, fence scripts and snippets do not, so a misfire there is undone by the revert. M3's stamp change is one lowercased union, and reverting it restores the stricter list without touching codemem.

## 8. Dependencies & Assumptions

- Verified 2026-12-07: codemem-mcp declares no `aa_ma` dependency, and `.importlinter` contract 4 forbids `aa_ma → codemem`. Twin plus parity test is the pattern (`tests/codemem/test_safety_parity.py`, `tests/test_gitutil_contract.py`).
- Verified: every codemem git-history call goes through `GitMiner._git` (`mcp_tools/__init__.py:1110,1228,1274`, `cli.py:175`). indexer and incremental run plumbing only (`ls-files`, `rev-parse`, `cat-file`) via `SAFE_GIT`. Their Contract rows are conditional on an M3.1 vector.
- Verified by probe (Angle 2, git 2.53.0): command-scope `GIT_CONFIG_COUNT` outranks `.git/config`, including `include.path` / `includeIf` content, and `--show-scope` lists included keys as `local`.
- Verified: `git config --list` lowercases keys, so the override union must be lowercased.
- Measured: 4 of Ste's 35 local repos hold keys outside stamp's list (`core.hooksPath` ×2, `remote.*.glab-resolved`, `core.worktree`).
- Assumption, measured in M3.1: `safe_git_env()` drops global `safe.directory`, so a dubious-ownership repo (drvfs `/mnt/d`) may fail with a non-`unsafe_repo` error. M3.1 decides whether to pass `-c safe.directory=<repo>`.
- **Trust boundary (stated in SECURITY.md):** the hardening assumes Claude Code has *not* trusted the workspace. A trusted repo's committed `.claude/settings.json` can set `env` (`CLAUDE_HOME`, `AA_MA_LIB`, `PATH`, `GIT_DIR` …) and ship its own hooks, and that is out of scope.
- Residuals, noted in SECURITY.md and not fixed here:
  - Edit/Write tool writes follow symlinks (`TODOS.md`, P2).
  - `sole-dev-merge/SKILL.md:14-17` tells the agent to run the branch's own `sdm.sh` inside aa-ma-forge, so a hostile fork of the forge runs its own merge script.
  - Shipped bash git calls run just before `git commit` (e.g. `security-static-check.sh:169-180`) and honour a tarball's `core.fsmonitor`, which the commit would run anyway.
  - codemem `post-commit.sh:124` opens `<gitdir>/codemem-post-commit.lock` through any symlink without writing to it. M3.1 records it.
- Order: M1 → M2 (the helper is trusted only once the lib cannot be swapped). M2 → M3 → M4 runs in sequence, one PR at a time, for review order (tasks.md `Dependencies:`). M3 and M4 share no code with M2.

## 9. Effort & Complexity

| Step | Effort | Complexity |
|---|---|---|
| 1.1 RED tests (6 hostile files) | 1.5 h | 40% |
| 1.2 scripts, footer, `-I` | 1.5 h | 35% |
| 1.3 12 snippet loops | 1 h | 20% |
| 2.1 helper + contract | 2 h | 45% |
| 2.2 hooks | 2 h | 45% |
| 2.3 chart-guard + fences | 2 h | 40% |
| 2.4 15 snippets (+ lib load each) | 2 h | 30% |
| 2.5 site test | 0.5 h | 20% |
| 3.1 prototype | 2.5 h | 55% |
| 3.2 stamp | 1 h | 30% |
| 3.3 twin + parity | 2 h | 55% |
| 3.4 wiring | 2 h | 60% |
| 4.1 discover_files | 1.5 h | 35% |
| 4.2 docs + ADR | 1.5 h | 20% |

No step reaches 80%.

## 10. Risks & Mitigations (top 3 per milestone)

- **M1:**
  1. *Forge self-development loses branch-local gates.* Bats set `CLAUDE_HOME`, and the trade-off is documented in AC 1.3.
  2. *A loop is missed.* `test_lib_resolution.py` scans every shipped file and has a negative self-test.
  3. *sdm.sh resolves the wrong forge from a worktree.* It uses `readlink -f "${BASH_SOURCE[0]}"`, and bats runs it through the installed symlink.
- **M2:**
  1. *A helper refusal kills a `set -e` hook or corrupts hook JSON.* The reason goes to stderr only, every call sits in `if`/`||`, and bats assert stdout and exit code.
  2. *User-global tasks lose checkpoints.* ROOT is chosen per task, with a bats case.
  3. *The 23-site rewrite drifts.* `test_append_sites.py` pins zero raw appends.
- **M3:**
  1. *The allowlist refuses real repos.* Overridden keys are allowed (lowercased), and M3.1 gives verdicts on `glab-resolved`, `core.worktree` and `commit.gpgsign`.
  2. *`owners` swallows the refusal in its thread pool.* The check runs eagerly in `GitMiner.__init__`.
  3. *Dropping global config breaks `/mnt/d` repos.* The `safe.directory` case is in the M3.1 matrix.
- **M4:**
  1. *In-repo links double-index.* Resolved paths are deduped.
  2. *The rglob fallback (tarball case) is missed.* Same filter, with its own test.
  3. *Docs drift.* `test_doc_counts.py` is unaffected (no hook or skill count change).

## 11. Next Action

Sub-step 1.1: write `tests/test_lib_resolution.py` (RED: 14 repo-tree matches and 2 un-isolated `python -m` code lines today) and the hostile-files bats. AA-MA file to update: `p1-untrusted-repo-hardening-tasks.md` (1.1 Result Log).

## 12. Engineering Standards Declaration

All six themes apply:
1. **Verification & Truth:** every guard is proven by a planted hostile lib, symlink or config key and a marker. M3.1 measures before choosing (Prototype-Required on M3; Critical-Path `hook-modification` on M1 and M2).
2. **Development Principles:** TDD, with a RED test per vector. DRY: one walk replaces three. KISS: the helper lives in an already-sourced lib, so `install.sh` doesn't change.
3. **Reasoning & Planning:** first principles. stamp.py's four review rounds show an allowlist beats a blocklist; Phase 4.5 found the lib-trust hole by asking what makes the guard itself trustworthy. Skills: `bash-defensive-patterns`, `secops`, `impact-analysis`, `python-quality-gates`.
4. **Safety & Continuity:** non-breaking. Hooks never block or corrupt stdout, codemem degrades per tool, and Ste's own repos keep working. Lessons:
   - L-078: plant a case behind every input git reads.
   - L-079: ask git itself and fail closed.
   - L-080/L-081: check the code before calling a site guarded or unguarded. This plan's first draft missed 11 snippets and the wrong indexer function by trusting a grep; Wave 1 corrected both.
   - L-1352: a check runs in its own call.
5. **Execution Checklist:** HARD items, including `CRITICAL_PATH_REVIEW` (M1, M2) and the `PROTOTYPE` verdict (M3).
6. **Sync & Commit Discipline:** Result Log per sub-step, one PR per milestone, `[AA-MA Plan]` footers.

## 13. Architecture View

### Component view

Seeded by `codemem draw --level L2 --hops 1 --direction both` over the existing Python files this plan modifies. The sigil edges are that seed, verbatim (the seed's `codemem/safety.py → src/aa_ma/analysis/secrets.py` `@import` is a codemem resolver artefact: `safety.py:23` imports the stdlib `secrets`; it is kept because the seed is pasted unchanged). `(new)` nodes and prose edges are intended work; the shell nodes are drawn by hand, because codemem does not graph shell.

```mermaid
flowchart LR
  n1g79hvc["claude-code/codemem/mcp/server.py"]
  n15x2rwo["packages/codemem-mcp/src/codemem/analysis/git_mining.py"]
  n65kjls["packages/codemem-mcp/src/codemem/draw/captions.py"]
  nx760e7["packages/codemem-mcp/src/codemem/draw/cut.py"]
  n1c2obja["packages/codemem-mcp/src/codemem/draw/io_sinks.py"]
  nc8n6c8["packages/codemem-mcp/src/codemem/draw/mermaid.py"]
  n1a46oz0["packages/codemem-mcp/src/codemem/draw/plugin_surface.py"]
  nlswb4j["packages/codemem-mcp/src/codemem/draw/views.py"]
  n1qndr8e["packages/codemem-mcp/src/codemem/incremental.py"]
  nn471i1["packages/codemem-mcp/src/codemem/indexer.py"]
  n14v8w8e["packages/codemem-mcp/src/codemem/journal/__init__.py"]
  n1eygstq["packages/codemem-mcp/src/codemem/journal/wal.py"]
  n12ip3u5["packages/codemem-mcp/src/codemem/mcp_tools/__init__.py"]
  nby6rkb["packages/codemem-mcp/src/codemem/mcp_tools/queries.py"]
  n10fbfir["packages/codemem-mcp/src/codemem/mcp_tools/sanitizers.py"]
  nxe473s["packages/codemem-mcp/src/codemem/parser/__init__.py"]
  n15008dx["packages/codemem-mcp/src/codemem/parser/ast_grep.py"]
  n9hzf61["packages/codemem-mcp/src/codemem/parser/python_ast.py"]
  n7xp1xs["packages/codemem-mcp/src/codemem/resolver.py"]
  n1q5oakk["packages/codemem-mcp/src/codemem/safety.py"]
  n1wfftde["packages/codemem-mcp/src/codemem/storage/__init__.py"]
  ns1j8lg["packages/codemem-mcp/src/codemem/storage/db.py"]
  nj495b6["src/aa_ma/analysis/changed.py"]
  nx9efue["src/aa_ma/analysis/cli.py"]
  npp9r16["src/aa_ma/analysis/finalize.py"]
  nyhjknl["src/aa_ma/analysis/ground.py"]
  neg5j5k["src/aa_ma/analysis/measure.py"]
  npsr9fy["src/aa_ma/analysis/models.py"]
  n1kogzbo["src/aa_ma/analysis/report_md.py"]
  n14i4417["src/aa_ma/analysis/run.py"]
  nudmz03["src/aa_ma/analysis/secrets.py"]
  n7ka9o3["src/aa_ma/analysis/stamp.py"]
  n1g79hvc -->|"@call"| n12ip3u5
  n1g79hvc -->|"@import"| n12ip3u5
  n15x2rwo -->|"@call"| n10fbfir
  n15x2rwo -->|"@import"| n10fbfir
  nlswb4j -->|"@call"| n65kjls
  nlswb4j -->|"@import"| n65kjls
  nlswb4j -->|"@call"| nx760e7
  nlswb4j -->|"@import"| nx760e7
  nlswb4j -->|"@call"| n1c2obja
  nlswb4j -->|"@import"| n1c2obja
  nlswb4j -->|"@call"| nc8n6c8
  nlswb4j -->|"@import"| nc8n6c8
  nlswb4j -->|"@call"| n1a46oz0
  nlswb4j -->|"@import"| n1a46oz0
  nlswb4j -->|"@call"| nn471i1
  nlswb4j -->|"@import"| nn471i1
  n1qndr8e -->|"@call"| nn471i1
  n1qndr8e -->|"@import"| nn471i1
  nn471i1 -->|"@call"| n1a46oz0
  nn471i1 -->|"@import"| n1a46oz0
  nn471i1 -->|"@import"| n14v8w8e
  nn471i1 -->|"@call"| n1eygstq
  nn471i1 -->|"@import"| n1eygstq
  nn471i1 -->|"@import"| nxe473s
  nn471i1 -->|"@call"| n15008dx
  nn471i1 -->|"@import"| n15008dx
  nn471i1 -->|"@call"| n9hzf61
  nn471i1 -->|"@import"| n9hzf61
  nn471i1 -->|"@call"| n7xp1xs
  nn471i1 -->|"@import"| n7xp1xs
  nn471i1 -->|"@call"| n1q5oakk
  nn471i1 -->|"@import"| n1q5oakk
  nn471i1 -->|"@import"| n1wfftde
  nn471i1 -->|"@call"| ns1j8lg
  nn471i1 -->|"@import"| ns1j8lg
  n12ip3u5 -->|"@call"| n1a46oz0
  n12ip3u5 -->|"@import"| n1a46oz0
  n12ip3u5 -->|"@import"| nby6rkb
  n12ip3u5 -->|"@call"| n10fbfir
  n12ip3u5 -->|"@import"| n10fbfir
  n12ip3u5 -->|"@import"| n1wfftde
  n12ip3u5 -->|"@call"| ns1j8lg
  n12ip3u5 -->|"@import"| ns1j8lg
  n1q5oakk -->|"@import"| nudmz03
  ns1j8lg -->|"@call"| n1q5oakk
  ns1j8lg -->|"@import"| n1q5oakk
  nj495b6 -->|"@call"| n7ka9o3
  nj495b6 -->|"@import"| n7ka9o3
  nx9efue -->|"@call"| n7ka9o3
  nx9efue -->|"@import"| n7ka9o3
  npp9r16 -->|"@call"| n7ka9o3
  npp9r16 -->|"@import"| n7ka9o3
  nyhjknl -->|"@call"| n7ka9o3
  nyhjknl -->|"@import"| n7ka9o3
  neg5j5k -->|"@call"| n7ka9o3
  neg5j5k -->|"@import"| n7ka9o3
  n1kogzbo -->|"@call"| n7ka9o3
  n1kogzbo -->|"@import"| n7ka9o3
  n14i4417 -->|"@call"| n7ka9o3
  n14i4417 -->|"@import"| n7ka9o3
  nudmz03 -->|"@call"| n7ka9o3
  nudmz03 -->|"@import"| n7ka9o3
  n7ka9o3 -->|"@call"| npsr9fy
  n7ka9o3 -->|"@import"| npsr9fy
  sLog["claude-code/hooks/lib/aa-ma-log.sh"]
  sParse["claude-code/hooks/lib/aa-ma-parse.sh"]
  sPre["claude-code/hooks/pre-compact-aa-ma.sh"]
  sMark["claude-code/hooks/aa-ma-plan-marker.sh"]
  sChart["claude-code/hooks/lib/aa-ma-chart-guard.sh"]
  sFence["claude-code/skills/execute-aa-ma-milestone/scripts/fence-common.sh"]
  sCir["claude-code/skills/execute-aa-ma-milestone/scripts/code-intel-refresh.sh"]
  sMd["claude-code/skills/execute-aa-ma-milestone/SKILL.md"]
  sPir["claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md"]
  sVi["claude-code/skills/verify-impl/SKILL.md"]
  rVec["docs/research/p1-untrusted-repo-hardening-git-vectors.md (new)"]
  sParse -->|sources| sLog
  sPre -->|will call aa_ma_safe_append| sLog
  sMark -->|will source and call| sLog
  sChart -->|will call| sLog
  sFence -->|will call aa_ma_append_target_ok| sLog
  sCir -->|will call| sLog
  sMd -->|snippet will call| sLog
  sPir -->|snippet will call| sLog
  sVi -->|snippet will call| sLog
  n15x2rwo -->|will call check_git_config, safe_git_env| n1q5oakk
  nlswb4j -->|will use safe_git_env| n1q5oakk
  n12ip3u5 -->|will map UnsafeRepo to unsafe_repo error| n1q5oakk
  n1q5oakk -.->|twin of, parity-tested| n7ka9o3
  rVec -.->|decides allowlist for| n1q5oakk
  dTodo["TODOS.md"]
  dTodo -.->|M4 closes the two P1 entries for| sLog
  sSdm["claude-code/skills/sole-dev-merge/scripts/sdm.sh"]
  dSdmSk["claude-code/skills/sole-dev-merge/"]
  dSdmSk -.->|SKILL.md documents footer lookup of| sSdm
  dExec["claude-code/skills/execute-aa-ma-milestone/"]
  dExeAll["claude-code/skills/aa-ma-execution/"]
  dFull["claude-code/skills/execute-aa-ma-full/"]
  dPlanSk["claude-code/skills/aa-ma-plan/"]
  dChartSk["claude-code/skills/aa-ma-chart/"]
  dPv["claude-code/skills/plan-verification/"]
  pCli["packages/codemem-mcp/src/codemem/cli.py"]
  dCmReadme["claude-code/codemem/README.md"]
  sSdm -->|will load lib from own forge| sParse
  dExec -->|snippets and fence scripts will load installed lib, call| sLog
  dExeAll -->|snippets will call aa_ma_safe_append| sLog
  dFull -->|snippets will call aa_ma_safe_append| sLog
  dPlanSk -->|snippets will load installed lib| sParse
  dChartSk -->|snippet will load installed lib| sParse
  dPv -->|snippet will load installed lib| sParse
  pCli -->|refresh-commits will catch UnsafeRepo from| n15x2rwo
  dCmReadme -.->|documents refresh-commits exit 2 of| pCli
```

### Flow view

Critical path: `hook-modification` (M1, M2). How a gate or hook appends after M1 and M2:

```mermaid
flowchart TD
  L["gate script / skill snippet / hook"] --> R{"lib source"}
  R -->|"scripts: own readlink -f forge"| T["trusted aa-ma-parse.sh + aa-ma-log.sh"]
  R -->|"snippets: CLAUDE_HOME/hooks/lib only"| T
  R -->|"working repo's claude-code/ tree, or cwd on sys.path"| N["never sourced or run (M1; python -I)"]
  T --> B["aa_ma_append_target_ok ROOT FILE"]
  B -->|"FILE outside ROOT or has .."| X0["refuse: one reason line on stderr, return 1"]
  B -->|"a component below ROOT is a symlink"| X0
  B -->|"FILE exists, not a regular file"| X0
  B -->|ok| W["printf TEXT >> FILE"]
  X0 --> H{"caller class"}
  H -->|"hook: pre-compact, plan-marker, aa-ma-log"| S["warn (warn_append / stderr), skip, exit 0; stdout JSON untouched"]
  H -->|"gate: fences, code-intel-refresh, 15 snippets"| X["BLOCKED, exit 1"]
  H -->|"chart-guard import (checked before readlink -f and mv)"| Y["refused: ..., return 1, map unmoved"]
```

### Milestone graph

```mermaid
flowchart LR
  M1("Milestone 1: Installed-lib trust")
  M2("Milestone 2: Safe appends")
  M3("Milestone 3: codemem git isolation")
  M4("Milestone 4: Tracked symlinks + close-out")
  M1 --> M2
  M2 --> M3
  M3 --> M4
```

---

### Milestone 1 — Installed-lib trust

#### Contract
```
Audit-Profile: full
Critical-Path: hook-modification
Complexity: 35%
Effort: 4 h
Files:
  Modify  claude-code/hooks/lib/aa-ma-parse.sh                                 # aa_ma_deps: python -I -m
  Modify  claude-code/skills/execute-aa-ma-milestone/scripts/fence-common.sh   # lib from own forge (readlink -f)
  Modify  claude-code/skills/sole-dev-merge/scripts/sdm.sh                     # sdm_footer: env seam, own forge, [ad-hoc]
  Modify  claude-code/skills/sole-dev-merge/SKILL.md                           # :143-144 footer lookup text
  Modify  claude-code/skills/aa-ma-chart/SKILL.md                              # _cand: CLAUDE_HOME only
  Modify  claude-code/skills/aa-ma-plan/SKILL.md
  Modify  claude-code/skills/aa-ma-plan/references/phase-1-context.md
  Modify  claude-code/skills/execute-aa-ma-milestone/SKILL.md
  Modify  claude-code/skills/plan-verification/SKILL.md
  Modify  claude-code/skills/verify-impl/SKILL.md
  Test    tests/test_lib_resolution.py (new)
  Test    tests/hooks/test_lib_resolution.bats (new)
  Test    tests/hooks/aa-ma-footer.bats
  Test    tests/commands/sdm/check.bats
```

### Milestone 2 — Safe appends

#### Contract
```
Audit-Profile: full
Critical-Path: hook-modification
Complexity: 45%
Effort: 8.5 h
Files:
  Modify  claude-code/hooks/lib/aa-ma-log.sh                       # + aa_ma_append_target_ok, aa_ma_safe_append; header contract; :118 hooks.log
  Modify  claude-code/hooks/lib/aa-ma-parse.sh                     # + aa_ma_trusted_toplevel (chart-guard, pre-compact root_of)
  Modify  claude-code/hooks/pre-compact-aa-ma.sh                   # :277,:293; ROOT per task; root_of → aa_ma_trusted_toplevel
  Modify  claude-code/hooks/aa-ma-plan-marker.sh                   # :99; header exit contract
  Modify  claude-code/hooks/lib/aa-ma-chart-guard.sh               # check $3 before :214, $dest before mkdir/mv
  Modify  claude-code/skills/execute-aa-ma-milestone/scripts/fence-common.sh
  Modify  claude-code/skills/execute-aa-ma-milestone/scripts/tests-verified.sh      # :89
  Modify  claude-code/skills/execute-aa-ma-milestone/scripts/impact-verified.sh     # :42
  Modify  claude-code/skills/execute-aa-ma-milestone/scripts/code-intel-refresh.sh  # :31-35, :96-98
  Modify  claude-code/skills/execute-aa-ma-milestone/SKILL.md                       # :345
  Modify  claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md # :34, :41
  Modify  claude-code/skills/execute-aa-ma-milestone/references/checkpoint-and-errors.md  # :88, :98
  Modify  claude-code/skills/verify-impl/SKILL.md                                   # :121
  Modify  claude-code/skills/aa-ma-execution/SKILL.md                               # :364
  Modify  claude-code/skills/aa-ma-execution/references/compaction-and-rollback.md  # :60, :134
  Modify  claude-code/skills/aa-ma-execution/references/execution-workflows.md      # :78, :203
  Modify  claude-code/skills/execute-aa-ma-full/SKILL.md                            # :318, :372, :377
  Modify  claude-code/skills/aa-ma-plan/references/phase-2-brainstorm.md            # :67
  Test    tests/hooks/aa-ma-log.bats
  Test    tests/hooks/pre-compact.bats
  Test    tests/hooks/aa-ma-plan-marker.bats
  Test    tests/hooks/aa-ma-chart-guard.bats
  Test    tests/hooks/test_snippet_appends.bats (new)
  Test    tests/integration/test_marker_lifecycle.bats
  Test    tests/test_append_sites.py (new)
Shell API (aa-ma-log.sh):
  aa_ma_append_target_ok ROOT FILE   → 0 ok | 1 refused (one reason line on stderr; stdout empty)
  aa_ma_safe_append ROOT FILE TEXT   → 0 appended | 1 refused or write failed
Shell API (aa-ma-parse.sh):
  aa_ma_trusted_toplevel             → stdout toplevel, 0 | 1 (not a repo, steered core.worktree, or foreign git dir)
```

### Milestone 3 — codemem git isolation — `Prototype-Required: YES`

> **Scope change after the M3.1 prototype (2026-12-07, Ste):** M3.2 also accepts `remote.<name>.glab-resolved` (proven inert); M3.4 changes `get_blame` to `blame --no-textconv --line-porcelain HEAD -- <rel>` (second guard against attribute drivers). Evidence and reasoning: `docs/research/p1-untrusted-repo-hardening-git-vectors.md`, context-log 2026-12-07.

#### Contract
```
Audit-Profile: full
Complexity: 55%
Effort: 7.5 h
Files:
  Create  docs/research/p1-untrusted-repo-hardening-git-vectors.md
  Modify  src/aa_ma/analysis/stamp.py                                # lowercased GIT_OVERRIDES keys count as safe; + remote.*.glab-resolved (M3.1)
  Modify  packages/codemem-mcp/src/codemem/safety.py                 # + UnsafeRepo, GIT_OVERRIDES, SAFE_GIT_CONFIG, safe_git_env, check_git_config
  Modify  packages/codemem-mcp/src/codemem/analysis/git_mining.py    # __init__ check; _git uses safe_git_env; get_blame: blame --no-textconv … HEAD (M3.1)
  Modify  packages/codemem-mcp/src/codemem/mcp_tools/__init__.py     # owners, symbol_history → unsafe_repo envelope
  Modify  packages/codemem-mcp/src/codemem/cli.py                    # refresh-commits: exit 2
  Modify  packages/codemem-mcp/src/codemem/draw/views.py             # :279 rev-parse with safe_git_env
  Modify  packages/codemem-mcp/src/codemem/incremental.py            # only if M3.1 marks a plumbing vector `ran`
  Modify  packages/codemem-mcp/src/codemem/indexer.py                # only if M3.1 marks a plumbing vector `ran`
  Test    tests/analysis/test_stamp.py
  Test    tests/analysis/test_measure.py
  Test    tests/codemem/test_safety_parity.py
  Test    tests/codemem/test_git_mining.py
  Test    tests/codemem/test_owners.py
  Test    tests/codemem/test_symbol_history.py
  Test    tests/codemem/test_cli_refresh_commits.py (new)
  Test    tests/codemem/test_post_commit_storm.py
API-Break: aa_ma.analysis.stamp.SAFE_GIT_CONFIG — value widened by one alternative (`remote.*.glab-resolved`, M3.1 verdict: inert); its only consumer is stamp.check_git_config, and the codemem twin matches (structural parity test)
API-Break: aa_ma.analysis.stamp.GIT_LOCATION — value gains `GIT_CONFIG` (§6.8 M3: it blinded `git config --list`); only consumer is stamp.safe_env, twin matches
Python API (codemem.safety):
  class UnsafeRepo(Exception): key_classes: list[str]
  safe_git_env() -> dict[str, str]
  check_git_config(repo: Path) -> None   # raises UnsafeRepo
```

### Milestone 4 — Tracked symlinks + close-out

#### Contract
```
Audit-Profile: code-only
Complexity: 30%
Effort: 3 h
Files:
  Modify  packages/codemem-mcp/src/codemem/indexer.py   # discover_files: skip outward links (git + rglob paths), dedupe, count line
  Modify  claude-code/codemem/README.md                 # refresh-commits exit 2
  Modify  docs/codemem/install-zero-config.md
  Create  docs/adr/0028-stamp-allows-overridden-git-keys.md
  Modify  docs/adr/INDEX.md                             # 0028 row
  Modify  TODOS.md
  Modify  SECURITY.md                                   # rewrite :70; residual Edit/Write note
  Modify  CHANGELOG.md                                  # ## Unreleased
  Test    tests/codemem/test_indexer.py
  # Sub-step 4.3 (added from M1 §6.8 after planning; Contract clarification 2026-12-07)
  Modify  claude-code/agents/codebase-onboarding-health.md
  Modify  claude-code/agents/codebase-onboarding-conventions.md
  Modify  claude-code/agents/codebase-onboarding-synthesizer.md
  Modify  claude-code/skills/understand-codebase/       # SKILL.md + references/: safe forms for repo data
  Modify  claude-code/skills/assess-codebase/SKILL.md   # "not passed; record it as not_run"
  Modify  claude-code/hooks/lib/aa-ma-parse.sh          # _aa_ma_parse_real absolute at source time
  Modify  claude-code/hooks/pre-compact-aa-ma.sh        # worktree list drops inherited GIT_DIR
  Modify  claude-code/skills/execute-aa-ma-milestone/scripts/predicted-vs-actual.sh   # cd -P
  Test    tests/test_shell_quoting.py
  Test    tests/test_lib_resolution.py
  Test    tests/test_prompt_size.py                     # DEEPDIVE-TEMPLATES leaves TOC_ALLOWLIST
  Test    tests/hooks/test_shell_quoting.bats
  Test    tests/hooks/test_lib_resolution.bats
  Test    tests/hooks/pre-compact.bats
  Test    tests/hooks/predicted-vs-actual.bats
  # §6.8 r1/r2 accepted CRITICALs: ast-grep loads a repo's sgconfig.yml (Ste: fix in M4 / all shipped sg lines; 2026-12-08)
  Modify  packages/codemem-mcp/src/codemem/parser/ast_grep.py   # --config os.devnull, stdin DEVNULL
  Modify  claude-code/agents/codebase-onboarding-runbook.md
  Modify  claude-code/codemem/commands/codemem.md
  Modify  claude-code/skills/agent-teams/references/   # ROLE_TEMPLATES, TEAM_PATTERNS: sg -c /dev/null + TOCs
  Modify  claude-code/skills/debugging-strategies/SKILL.md
  Modify  claude-code/skills/system-mapping/SKILL.md
  Test    tests/codemem/test_ast_grep_parser.py
```

## Review Focus

1. **Fresh clone with no `.claude/dev/active` yet:** an absent file is allowed. Test 2.1 `absent file under real dirs is ok`.
2. **Repo under a symlinked parent (WSL `/mnt/d`):** not refused. Test 2.1 `symlinked root is allowed`.
3. **User-global AA-MA task during pre-compact:** checkpoint still written. Test 2.2 `home task checkpoint written`.
4. **Ste's repos with local `core.hooksPath`:** codemem git tools return data. Test 3.4 `hookspath_repo_owners_returns_data`.
5. **Tarball checkout with no `.git` (rglob fallback) and an outward link:** skipped, never read. Test 4.1 `rglob_fallback_skips_outward_link`.


## Eng review (plan-eng-review, 2026-12-07)

Target: this plan (revision 0). Evidence kind: static reads at `6a420c53` plus bounded probes (no proposed code built).

> **Numbering note (revision 1+):** step and AC numbers below refer to revision 0, before the new M1. Current mapping: AC 2.4 → 3.4; step 1.2 (chart-guard) → 2.3; step 1.3 (plan-marker) → 2.2; step 1.4 (fence-common) → 2.3; step 1.5 (snippets) → 2.4/2.5. R1's "AC 1.2 amended" is now AC 2.3. "0 critical gaps" in the report below is gstack's failure-mode count; the 2 [CRITICAL] items are plan corrections, already applied.

### Findings
1. [CRITICAL] (confidence: 9/10) AC 2.4 vs `packages/codemem-mcp/src/codemem/mcp_tools/__init__.py:713` (`JOIN commits c ON c.sha = cf.commit_sha`): `hot_spots`/`co_changes` read the SQLite `commits` table and never call git; the table is filled only by `codemem refresh-commits` (`cli.py:175-177`). Correction (factual, same approved behaviour): `owners` (`:1110`) and `symbol_history` (`:1228`) return `unsafe_repo`; `codemem refresh-commits` exits 2 with one stderr line naming key classes and inserts nothing; `hot_spots`/`co_changes` keep their empty-table behaviour. Contract adds `packages/codemem-mcp/src/codemem/cli.py`, `tests/codemem/test_cli*.py` as needed.
2. [CRITICAL] (confidence: 9/10) Step 1.3 vs `aa-ma-plan-marker.sh`: installed as `~/.claude/hooks/lib/aa-ma-plan-marker.sh -> …/claude-code/hooks/aa-ma-plan-marker.sh`, so a `$(dirname "$0")/lib/aa-ma-log.sh` source breaks at the installed path. Required: resolve via `$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/lib/aa-ma-log.sh`, as `aa-ma-chart-guard.sh:39` does; bats case runs the hook through a symlink.
3. [INFORMATIONAL] (confidence: 9/10) Step 1.4 vs `fence-common.sh:31` (`for _p in .claude .claude/dev …`) which runs before `aa-ma-parse.sh` is loaded (`:38-42`). Required: load the lib first, then call the helper; the existing gate bats are the regression.
4. [INFORMATIONAL] (confidence: 8/10) Step 1.2 vs `aa-ma-chart-guard.sh:233-238`: the map is `git mv`/`mv`+`git add`ed before the provenance append, so a refusal at `:238` leaves the map moved and staged with no `MAP_IMPORTED` line. See R1.
5. [INFORMATIONAL] (confidence: 8/10) Prior learning `forge-live-symlinks-branch-edits` checked and found stale: hooks link into the pinned plugin worktree `~/.local/share/codemem-plugin-wt`, not the main checkout. Required: each milestone's close-out re-runs `scripts/install.sh` after merge so the guard goes live; no worktree remedy needed.
7. [INFORMATIONAL] (confidence: 8/10) Section 3 test gap: the 4 markdown snippets have no regression test. Required proof for step 1.5: `tests/test_append_sites.py` (value: protects=no shipped snippet or script appends AA-MA logs via raw `>>`; fails_when=a new snippet reintroduces one; why_new=snippets are executed by agents, not bats; seam=none; no_claim=does not prove agents follow the snippet).

Sections: 1 Architecture → findings 1, 2, 4, 5. 2 Code quality → finding 3; helper cohesion OK (aa-ma-log.sh is already the append/log lib); every refusal path writes one line (no silent failure). 3 Tests → finding 7; parity matrix, refresh-commits CLI and symlinked-root cases already in ACs. 4 Performance → one extra `git config --list` subprocess plus a submodule glob per `owners`/`symbol_history` call and per `refresh-commits` run [estimated: a few ms, unmeasured]; `-m perf` is the gate. No N+1 or unbounded paths.
Outside voice: unavailable (codex CLI not installed); independent challenge is Phase 4.5 plan-verification.

6. [INFORMATIONAL] (confidence: 7/10) Fence 3 cannot run bats (`Test-Command` is one argv and fence 3 looks for pytest's `N passed`), so M1's HARD test evidence is the manual `bats --recursive tests/hooks tests/scripts` provenance line. Already in §6; keep.

### Scope record (complexity gate: 22 files, 1 new class)
feature answers: none proposed; structure: A Original arrangement (D1, 2026-12-07); accepted scope: plan as written plus required corrections 1, 2, 3, 5 and R1-A; pending remedies: none. Scope Challenge result: scope accepted as-is.

## Decision ledger

### R1: chart-guard refusal ordering
Finding: 4, INFORMATIONAL, 8/10, `claude-code/hooks/lib/aa-ma-chart-guard.sh:233-238`, plan-eng-review
Plan baseline: AC 1.2 as written: refuse at the append, after the move (original proposal)
Runtime evidence: today the move precedes the append (`git mv -- "$map" "$dest"` then `printf … >> "$prov"`)
Comparison grid:
| Choice | Current | A | B |
|---|---|---|---|
| R1 refusal point | after move (plan text) | pre-check before mkdir/mv; nothing moved on refusal | keep after move; refusal leaves map staged |
| D1 structure | pending | pending | pending |
Question D2: chart-guard should refuse before or after moving the map?
Header: Chart refuse
Options:
A) Pre-check first (Recommended)
Call aa_ma_append_target_ok before mkdir/mv; a symlinked prov leaves the repo untouched. One extra call; bats asserts map still at its source path.
B) Refuse after move
Plan as written; a refusal leaves the map moved and staged without MAP_IMPORTED, which the user must undo by hand.

State: approved
Actual answer: A) Pre-check first (D2, 2026-12-07)
Accepted scope: AC 1.2 amended: pre-check before mkdir/mv; bats asserts the map stays at its source path, unstaged.
History: none

## GSTACK REVIEW REPORT

| Review | Trigger | Why | Runs | Status | Findings |
|--------|---------|-----|------|--------|----------|
| CEO Review | `/plan-ceo-review` | Scope & strategy | 0 | not run | n/a |
| Outside Review | codex (not installed) | Independent 2nd opinion | 0 | unavailable | n/a |
| Eng Review | `/plan-eng-review` | Architecture & tests (required) | 1 | ISSUES OPEN (all resolved in plan) | 7 issues, 0 critical gaps |
| Design Review | `/plan-design-review` | UI/UX gaps | 0 | n/a (no frontend) | n/a |
| DX Review | `/plan-devex-review` | Developer experience gaps | 0 | not run | n/a |

- **OUTSIDE COVERAGE:** codex, plan-review phase, unavailable (CLI not installed); no outside findings. Phase 4.5 plan-verification follows.
- **VERDICT:** ENG reviewed: 7 findings, all folded into the plan (2 CRITICAL corrections, R1-A accepted, structure A kept). Ready for Phase 4.5 verification.

NO UNRESOLVED DECISIONS
