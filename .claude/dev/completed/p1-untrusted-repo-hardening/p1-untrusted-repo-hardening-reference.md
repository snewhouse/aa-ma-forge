<!-- ARCHIVED: 2026-12-08 11:14 -->
<!-- Plan: p1-untrusted-repo-hardening - COMPLETE -->
<!-- Total Milestones: 4 | Duration: 2026-12-07 to 2026-12-08 -->

# p1-untrusted-repo-hardening Reference

Test-Command: uv run pytest

Architecture View: see plan.md §13

## Immutable Facts and Constants

_These are non-negotiable facts extracted from the plan (revision 4), the handover and the code at `866d29d4`. Line numbers are as of planning; re-check before editing (L-080/L-081)._

### Trust Boundary

- The hardening assumes Claude Code has **not** trusted the workspace. A trusted repo's committed `.claude/settings.json` can set `env` (`CLAUDE_HOME`, `AA_MA_LIB`, `PATH`, `GIT_DIR` …) and ship its own hooks; that is out of scope. Stated in `SECURITY.md` (M4.2). [valid: 2026-12-07]
- Running the gate still runs the repo's own code where that is the point: fence 3's default `Test-Command` is `uv run pytest` (`tests-verified.sh:79`), which builds the repo and runs its conftest. M1 stops AA-MA's own code (libs, fence scripts, guard, footer, `aa_ma`/`codemem` packages, AA-MA CLIs) from being resolved from the repo; it does not make gating an untrusted repo safe. (§6.8 r1 INFO; SECURITY.md text in M4.2.) [valid: 2026-12-07]
- Hooks warn and skip on a refused append (exit 0, stdout JSON untouched); gates, fence scripts, the 15 snippets and the chart-guard map import fail closed. [valid: 2026-12-07]
- Residuals not fixed here (plan §8): Edit/Write tool writes follow symlinks (`TODOS.md`, P2); `sole-dev-merge/SKILL.md:14-17` runs the branch's own `sdm.sh` inside aa-ma-forge; shipped bash git calls just before `git commit` (e.g. `security-static-check.sh:169-180`) honour a tarball's `core.fsmonitor`; codemem `post-commit.sh:124` opens `<gitdir>/codemem-post-commit.lock` through a symlink without writing. [valid: 2026-12-07]

### Install Cadence

- `scripts/install.sh` always installs `main` into the pinned plugin worktree `~/.local/share/codemem-plugin-wt` (ADR-0025, `install.sh:116`). Branch edits are never live; each milestone goes live at squash-merge plus `scripts/install.sh`. While this plan runs, each gate runs the previous milestone's merged code. [valid: 2026-12-07]
- `aa-ma-plan-marker.sh` is installed as `~/.claude/hooks/lib/aa-ma-plan-marker.sh -> …/claude-code/hooks/aa-ma-plan-marker.sh`; it must source `aa-ma-log.sh` via `$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/lib/aa-ma-log.sh`, as `aa-ma-chart-guard.sh:39` does (eng review finding 2). [valid: 2026-12-07]
- Forge self-resolution pattern: `FORGE="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/../../../.." && pwd)"`, as `code-intel-refresh.sh:46-49` does. [valid: 2026-12-07]

### M1 Outcomes (facts for M2+)

- `aa-ma-parse.sh` `_aa_ma_forge_root` (private, lazy): the forge root for the uv launchers (`_aa_ma_uv_kv_cli`, `aa_ma_deps`, `aa_ma_lint_views`), derived from `_aa_ma_parse_real` with `cd -P`. Without `readlink -f` it yields CLAUDE_HOME's parent and fails closed. M2's snippet lib loads and appends must not add a second root derivation. [valid: 2026-12-07]
- Snippet lib-load shape (enforced by `aa-ma-gate-python.bats` parity, 7 sites): `AA_MA_LIB=""` / `_cand="${CLAUDE_HOME:-${HOME}/.claude}/hooks/lib/aa-ma-parse.sh"` / `if [[ -f "${_cand}" ]]; then AA_MA_LIB="${_cand}"; fi`. M2.4's 15 snippet lib loads use it verbatim. [valid: 2026-12-07]
- `tests/test_lib_resolution.py` deny-list scanners over `claude-code/**/*.{md,sh}`:
  - repo-tree paths (incl. non-own-forge `${VAR}/claude-code/`; own-forge vars `FORGE`, `FORGE_ROOT`, `_forge`, not `REPO_ROOT`)
  - python `-m`/`-c`/`-`/stdin without `-I`
  - `uv run` of AA-MA CLIs/python without `--project`
  - xargs into `sh -c`
  - "single-quote each" without the `'` exclusion; `--cmd "`
  New shipped text must pass all of them. [valid: 2026-12-07]
- The rules autoload ratchet is 20072 bytes; the rules are at 20055 after M1. Any rule addition in M2–M4 must stay within it. [valid: 2026-12-07]
- Follow-ups: the `cd -P` sweep for `code-intel-refresh.sh:42-43` (M2.3), `predicted-vs-actual.sh:51-52` and codemem `post-commit.sh:43-44`. Sub-step 4.3 is the shell-quoting audit of the codebase-analysis skills. [valid: 2026-12-07]

### M2 Outcomes (facts for M3+)

- `aa_ma_append_target_ok ROOT FILE` / `aa_ma_safe_append ROOT FILE TEXT` (`aa-ma-log.sh`) are the only append path for AA-MA logs; `tests/test_append_sites.py` pins 0 raw `>>` appends (deny-list) and `bash -n` on every snippet block. ROOT trailing slashes collapse; an absolute FILE is matched by spelling (under ROOT or its physical path), never resolved. [valid: 2026-12-07]
- 24 append sites, not 23: codemem `post-commit.sh` refresh.log (`log_line`) also goes through the helper (worker-only, after the lib load); its index dir (ROOT) keeps its own `-L` check. [valid: 2026-12-07]
- `aa_ma_trusted_toplevel` (`aa-ma-parse.sh`) refuses submodules as well as steered `core.worktree` / forged `.git` (no back-link); pre-compact then uses $PWD and says "a submodule, or a steered core.worktree". [valid: 2026-12-07]
- chart-guard import prechecks `<map>`, `<provenance>` and `$top/<dest>` before `readlink -f`/`mkdir`/`mv`; under `AA_MA_HOOKS_DISABLE=1` all three are skipped (the final append is still checked). [valid: 2026-12-07]
- plan-marker exits 0 with one stderr line on a refused/failed append (was non-zero); works without `readlink -f` through a one-level (possibly relative) install link. [valid: 2026-12-07]
- Process rule from §6.8 (L-082): RED tests are committed on their own before the implementation commit. [valid: 2026-12-07]

### Shell APIs (new in M2)

| Function | Lib | Signature / contract | Notes |
|---|---|---|---|
| `aa_ma_append_target_ok` | `claude-code/hooks/lib/aa-ma-log.sh` | `aa_ma_append_target_ok ROOT FILE` → 0 ok, 1 refused (exactly one reason line on stderr; stdout empty; calls no `log_*`) | ROOT_P=`$(cd "$ROOT" && pwd -P)`; relative FILE → `$(pwd -P)/FILE`; empty ROOT refused; absolute FILE under ROOT re-anchored on ROOT_P (given ROOT first, then ROOT_P); "under" is boundary-aware (`"$F" == "$R"/*`); no `..`; no symlink component strictly below ROOT (FILE included); FILE absent or regular; ROOT itself never tested. [valid: 2026-12-07] |
| `aa_ma_safe_append` | `claude-code/hooks/lib/aa-ma-log.sh` | `aa_ma_safe_append ROOT FILE TEXT` → 0 appended, 1 refused or write failed | Runs the check, then `printf '%s\n' "$TEXT" >> "$FILE"` (line marked `# append-sites: helper`); TEXT may hold newlines. These two are the only lib functions returning non-zero; callers use `if`/`||`. [valid: 2026-12-07] |
| `aa_ma_trusted_toplevel` | `claude-code/hooks/lib/aa-ma-parse.sh` | `aa_ma_trusted_toplevel` → stdout toplevel, 0 \| 1 (not a repo, steered `core.worktree`, or foreign git dir) | Runs `env -u GIT_DIR -u GIT_WORK_TREE git rev-parse --show-toplevel --absolute-git-dir`; accepts only if toplevel is ancestor-or-equal of `pwd -P` (boundary-aware) and git dir is `$top/.git`, or `$top/.git` is a `gitdir: <gd>` file whose `<gd>/gitdir` points back to `$top/.git`. Used by chart-guard and pre-compact `root_of` (`pre-compact-aa-ma.sh:93-99`). Probed with git 2.53.0. [valid: 2026-12-07] |

ROOT per caller (AC 2.2): pre-compact = repo toplevel for project tasks, `${HOME}/.claude` for user-global tasks; plan-marker = `${HOME:-/tmp}/.claude` (matches `RUNTIME_DIR`); aa-ma-log = `${log%/*}` (the log's own dir). [valid: 2026-12-07]

Hardlinks (link count > 1) are not refused (`# ponytail:` ceiling). [valid: 2026-12-07]

### M3 Outcomes (facts for M4+)

- `codemem.safety.check_git_config(repo)` reads rev-parse and config with `-C <given repo>`; the toplevel is only the containment root (§6.8 M3 security W1). A directory git cannot open passes; a non-regular submodule config is refused. `GitMiner.__init__` runs it once; `_git` uses `safe_git_env()` and `stdin=DEVNULL`; blame is `--no-textconv … HEAD`. [valid: 2026-12-07]
- Twinned facts with `aa_ma.analysis.stamp` are pinned structurally in `tests/codemem/test_safety_parity.py` (allowlist pattern, scopes, submodule keys, isolated config, backref limit, GIT_LOCATION incl. `GIT_CONFIG`). Changing one twin fails that test. [valid: 2026-12-07]
- `views._head_sha` runs with isolated global config: a global `safe.directory` no longer applies there (a foreign-owned repo shows NO_SHA). [valid: 2026-12-07]
- Plugin server: a tool result carrying `stale_reason` overrides only `stale`/`stale_reason`; index shas stay measured. [valid: 2026-12-07]
- Every codemem git subprocess (safety, GitMiner, views, incremental, indexer, gitutil) and `aa_ma.gitutil` / `stamp.run_git` pass `stdin=DEVNULL`; `_module_configs` (twinned verbatim, AST-pinned) refuses a symlinked `modules/`, symlinked dirs or configs, non-regular configs and unreadable dirs. [valid: 2026-12-07]
- Known limit: submodule `config.worktree` files are neither scanned nor link-checked (pre-existing; inert because no codemem/stamp git call enters a submodule). Revisit if one ever does. [valid: 2026-12-07]

### M4 Outcomes (facts for close-out / archive)

- `indexer.discover_files` drops candidates whose resolved path is outside `repo_root` (both ls-files and rglob branches filter by name before `resolve()`), dedupes in-repo links, and warns once per (repo, count) per process (`_WARNED_OUTSIDE`). [valid: 2026-12-08]
- codemem's only ast-grep scan (`parser/ast_grep.py:_invoke_sg`) passes `--config os.devnull` and `stdin=DEVNULL`; ast-grep 0.42.1 has no other config discovery path (§6.8 r2 probe). The flag must follow the subcommand (`sg run -c /dev/null …`). [valid: 2026-12-08]
- Every shipped `sg`/`ast-grep` instruction carries the empty config, and text routing to the declared-external `code-intelligence` / `ast-grep` skills carries the caveat; pinned by `tests/test_shell_quoting.py` (also: xargs NUL, find -exec sh -c, bare repo values, repo tooling, quote-exclusion copies). Behavioural backstop: `tests/hooks/test_shell_quoting.bats`. [valid: 2026-12-08]
- understand-codebase Step 0 runs `aa-ma-analysis stamp` as a safety probe in every tier; any non-zero → no git in the tree, and the no-git state is put in every Explore/worker prompt. [valid: 2026-12-08]
- Quoting helper SSoT: `QUOTE_EACH_RE`, `QUOTE_WINDOW`, `near()` in `tests/test_lib_resolution.py`. [valid: 2026-12-08]
- Residuals in TODOS P2: chart-guard claim/reclaim via symlinked charting dir; cwd in a planted symlink; SAFE_GIT → safe_git_env merge; plugin_surface follows symlinked dirs. [valid: 2026-12-08]

### Python API (new in M3): `codemem.safety`

Module `packages/codemem-mcp/src/codemem/safety.py`. codemem cannot import `aa_ma` (codemem-mcp declares no `aa_ma` dependency; `.importlinter` contract 4 forbids `aa_ma → codemem`); twin plus parity test. [valid: 2026-12-07]

```
class UnsafeRepo(Exception): key_classes: list[str]
GIT_OVERRIDES            # core.fsmonitor=false, core.hooksPath=/dev/null, log.showSignature=false (NO core.quotePath)
SAFE_GIT_CONFIG          # stamp's allowlist + lowercased GIT_OVERRIDES keys
safe_git_env() -> dict[str, str]
check_git_config(repo: Path) -> None   # raises UnsafeRepo
```

- Carries all of stamp's model: `_check_git_dir`, the `GIT_LOCATION` env scrub (incl. `GIT_DIR`, `GIT_COMMON_DIR`, `GIT_CONFIG_PARAMETERS`), absolute-only `PATH`, and `repo_root` normalised to the toplevel with the scrubbed env before the check. [valid: 2026-12-07]
- Key class = stamp's `_key_class` (`section.*.variable`); error messages never contain a config value. [valid: 2026-12-07]
- Tool error payload: `{"error": "unsafe_repo: <key classes>", **_unknown_freshness("unsafe_repo")}` for `owners`, `symbol_history`. `codemem refresh-commits` exits 2 with one stderr line, inserts nothing. `hot_spots`/`co_changes` keep empty-table behaviour (they read SQLite `commits`, `mcp_tools/__init__.py:713`). [valid: 2026-12-07]

### stamp.py Facts (`src/aa_ma/analysis/stamp.py`)

| Fact | Location | Notes |
|---|---|---|
| `class UnsafeRepo(Exception)` | `stamp.py:41` | [valid: 2026-12-07] |
| `GIT_OVERRIDES` | `stamp.py:47-52` | `core.fsmonitor=false`, `core.hooksPath=/dev/null`, `log.showSignature=false`, `core.quotePath=false`; applied at command scope via `GIT_CONFIG_COUNT/KEY/VALUE` (`git_overrides()`, `:85`). [valid: 2026-12-07] |
| `SAFE_GIT_CONFIG` | `stamp.py:56-65` | Regex allowlist, matched with `.fullmatch(k)` on keys from `git config --list` (git lowercases keys) at `:270`. M3.2 adds `{k.lower() for k, _ in GIT_OVERRIDES}` as accepted. [valid: 2026-12-07] |
| `TARGET_SCOPES` / `SUBMODULE_KEYS` | `stamp.py:66`, `:69` | `{"local","worktree"}`; `{"core.worktree"}` exempt in submodule configs only. [valid: 2026-12-07] |
| `GIT_TIMEOUT_S` | `stamp.py:71` | 300 s. [valid: 2026-12-07] |
| `ISOLATED_CONFIG` | `stamp.py:74` | `{"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}`. [valid: 2026-12-07] |
| `GIT_LOCATION` | `stamp.py:95-112` | Scrubbed: `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_COMMON_DIR`, `GIT_OBJECT_DIRECTORY`, `GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_NAMESPACE`, `GIT_CEILING_DIRECTORIES`, `GIT_DISCOVERY_ACROSS_FILESYSTEM`, `GIT_*_PATHSPECS` (4), `GIT_CONFIG_PARAMETERS`. [valid: 2026-12-07] |
| `safe_env()` | `stamp.py:115` | inherited − GIT_LOCATION, absolute-only PATH, overrides, ISOLATED_CONFIG. [valid: 2026-12-07] |
| `_check_git_dir(repo)` | `stamp.py:217-241` | `rev-parse --path-format=absolute --git-dir --git-common-dir`; refuses git/common dir outside repo unless `_is_worktree_of` (`:197`) proves a linked worktree. [valid: 2026-12-07] |
| `_key_class(key)` | `stamp.py:252` | [valid: 2026-12-07] |
| `check_git_config(repo)` | `stamp.py:257` | Local + worktree + every `modules/**/config`. [valid: 2026-12-07] |

Probe-verified (Angle 2, git 2.53.0): command-scope `GIT_CONFIG_COUNT` outranks `.git/config` including `include.path`/`includeIf` content; `--show-scope` lists included keys as `local`. [valid: 2026-12-07]

### File Paths: the 14 repo-tree lib/script lookups (M1, AC 1.1)

Regex `show-toplevel[^)]*\)/claude-code/|\$\{_top\}/claude-code/` over `claude-code/**/*.{md,sh}` — 14 matches today: [valid: 2026-12-07]

| # | Site | Target |
|---|---|---|
| 1 | `claude-code/skills/execute-aa-ma-milestone/SKILL.md:60` | aa-ma-parse.sh (advisory) |
| 2 | `claude-code/skills/execute-aa-ma-milestone/SKILL.md:92` | aa-ma-parse.sh |
| 3 | `claude-code/skills/execute-aa-ma-milestone/SKILL.md:200` | aa-ma-parse.sh |
| 4 | `claude-code/skills/execute-aa-ma-milestone/SKILL.md:297` | aa-ma-parse.sh |
| 5 | `claude-code/skills/execute-aa-ma-milestone/SKILL.md:361` | tests-verified.sh (script run) |
| 6 | `claude-code/skills/execute-aa-ma-milestone/SKILL.md:377` | impact-verified.sh (script run) |
| 7 | `claude-code/skills/execute-aa-ma-milestone/SKILL.md:414` | aa-ma-parse.sh |
| 8 | `claude-code/skills/verify-impl/SKILL.md:67` | aa-ma-parse.sh |
| 9 | `claude-code/skills/plan-verification/SKILL.md:181` | aa-ma-parse.sh |
| 10 | `claude-code/skills/aa-ma-plan/SKILL.md:350` | aa-ma-parse.sh |
| 11 | `claude-code/skills/aa-ma-chart/SKILL.md:50` | aa-ma-chart-guard.sh |
| 12 | `claude-code/skills/aa-ma-plan/references/phase-1-context.md:20` | aa-ma-chart-guard.sh |
| 13 | `claude-code/skills/execute-aa-ma-milestone/scripts/fence-common.sh:38` | aa-ma-parse.sh (`${_top}`, in `fence_init`) |
| 14 | `claude-code/skills/sole-dev-merge/scripts/sdm.sh:26` | aa-ma-footer.sh (`sdm_footer`) |

Sites 1-12 are the 12 markdown loops (10 lib + 2 script-run) fixed in M1.3; 13-14 are fixed in M1.2. Snippet variables reset to `""` first: `AA_MA_LIB`, `GUARD`, `TV`, `IV`.

Un-isolated `python -m` (AC 1.1 `test_python_m_is_isolated`): `claude-code/hooks/lib/aa-ma-parse.sh:405,407` (`aa_ma_deps`; becomes `python -I -m aa_ma.deps`). Comment lines `:19`, `:391` are excluded. [valid: 2026-12-07]

Other M1 sites: `sole-dev-merge/SKILL.md:143-144` (footer lookup text); `tests/hooks/aa-ma-footer.bats:165,171,176,179`; `tests/commands/sdm/check.bats:674`. [valid: 2026-12-07]

### File Paths: the 23 append sites (M2)

Shell (8): [valid: 2026-12-07]

| # | Site | Class |
|---|---|---|
| 1 | `claude-code/hooks/pre-compact-aa-ma.sh:277` (`>> "$prov_file"`) | hook, warn+skip |
| 2 | `claude-code/hooks/pre-compact-aa-ma.sh:293` (`>> "$ctx_file"`) | hook, warn+skip |
| 3 | `claude-code/hooks/aa-ma-plan-marker.sh:99` (`>> "$LOGFILE"`) | hook, warn+skip |
| 4 | `claude-code/hooks/lib/aa-ma-log.sh:118` (`>> "${log}"`, hooks.log) | hook, warn+skip |
| 5 | `claude-code/hooks/lib/aa-ma-chart-guard.sh:238` (`>> "$prov"`, MAP_IMPORTED; pre-check before `:214` and before `mkdir`/`mv` at `:233-238`) | fail closed |
| 6 | `claude-code/skills/execute-aa-ma-milestone/scripts/tests-verified.sh:89` | gate, fail closed |
| 7 | `claude-code/skills/execute-aa-ma-milestone/scripts/impact-verified.sh:42` | gate, fail closed |
| 8 | `claude-code/skills/execute-aa-ma-milestone/scripts/code-intel-refresh.sh:98` (walk at `:31-35`, `:96-98`) | gate, fail closed |

Agent snippets (15, each gains an M1-style lib load first): [valid: 2026-12-07]

| # | Site |
|---|---|
| 9 | `claude-code/skills/execute-aa-ma-milestone/SKILL.md:345` |
| 10-11 | `claude-code/skills/execute-aa-ma-milestone/references/post-impl-review.md:34`, `:41` |
| 12-13 | `claude-code/skills/execute-aa-ma-milestone/references/checkpoint-and-errors.md:88`, `:98` |
| 14 | `claude-code/skills/verify-impl/SKILL.md:121` (block `:117-121`) |
| 15 | `claude-code/skills/aa-ma-execution/SKILL.md:364` |
| 16-17 | `claude-code/skills/aa-ma-execution/references/compaction-and-rollback.md:60`, `:134` |
| 18-19 | `claude-code/skills/aa-ma-execution/references/execution-workflows.md:78`, `:203` |
| 20-22 | `claude-code/skills/execute-aa-ma-full/SKILL.md:318`, `:372`, `:377` (block `:287-318`) |
| 23 | `claude-code/skills/aa-ma-plan/references/phase-2-brainstorm.md:67` (block `:62-67`) |

Related: `fence-common.sh:29-34` component walk (replaced by `aa_ma_append_target_ok` after the trusted lib load); `pre-compact-aa-ma.sh:160-208` existing early skip; `pre-compact-aa-ma.sh:218` `AA_MA_HOOKS_DISABLE` check; `aa-ma-chart-guard.sh:214` `$prov` rewrite. [valid: 2026-12-07]

Site-pin regex (AC 2.5): lines in `claude-code/**/*.{md,sh}` matching `>>` together with `provenance|context-log|PROV|prov|ctx_file|LOGFILE|\$\{log\}`, except the one `# append-sites: helper` line. [valid: 2026-12-07]

### File Paths: codemem git calls (M3/M4)

- All codemem git-history calls go through `GitMiner._git` (`packages/codemem-mcp/src/codemem/analysis/git_mining.py:113`; log `:206,224`, blame `:256`); callers `mcp_tools/__init__.py:1110` (owners), `:1228` (symbol_history), `:1274` (`log -L`), `cli.py:175-177` (refresh-commits). [valid: 2026-12-07]
- `packages/codemem-mcp/src/codemem/draw/views.py:279` — raw `rev-parse`, moves to `safe_git_env`. [valid: 2026-12-07]
- indexer and incremental run plumbing only (`ls-files`, `rev-parse`, `cat-file`) via `SAFE_GIT` (`git -c core.fsmonitor=false -c core.hooksPath=/dev/null`, `safety.py`); changed only if M3.1 marks a plumbing vector `ran`. [valid: 2026-12-07]
- `indexer.discover_files` (git `ls-files` path and rglob fallback) — M4.1 target; `git_tracked_files` resolves tracked symlinks via `(repo_root / rel).resolve()` (`indexer.py:110-118`). [valid: 2026-12-07]
- Docs touched in M4: `SECURITY.md:70`, `TODOS.md:217`, `TODOS.md:524`, `CHANGELOG.md` (`## Unreleased`), `claude-code/codemem/README.md`, `docs/codemem/install-zero-config.md`, `docs/adr/NNNN-stamp-allows-overridden-git-keys.md` (new). [valid: 2026-12-07]

### New Files

| Path | Milestone |
|---|---|
| `tests/test_lib_resolution.py` | M1 |
| `tests/hooks/test_lib_resolution.bats` | M1 |
| `tests/hooks/test_snippet_appends.bats` | M2 |
| `tests/test_append_sites.py` | M2 |
| `docs/research/p1-untrusted-repo-hardening-git-vectors.md` | M3.1 |
| `tests/codemem/test_safety_parity.py` | M3.3 |
| `tests/codemem/test_cli_refresh_commits.py` | M3.4 |
| `docs/adr/NNNN-stamp-allows-overridden-git-keys.md` | M4.2 |

Prototype branch (throwaway): `prototype/codemem-git-vectors`. [valid: 2026-12-07]

### Research Files

- `docs/research/p1-untrusted-repo-hardening-git-vectors.md` — which git inputs run commands under codemem's git calls (Valid-Through: produced by M3.1)

### Configuration

- `AA_MA_HOOKS_DISABLE=1` — master kill switch; pre-compact and chart-guard honour it (symlink pre-checks skipped with a `symlink pre-checks NOT run` line); plan-marker, fence scripts and snippets do not. [valid: 2026-12-07]
- `AA_MA_FOOTER_HELPER` — `sdm_footer` explicit test seam, set by the caller's env, never by the repo; order: env seam, own forge `claude-code/hooks/lib/aa-ma-footer.sh`, `[ad-hoc]`. `CLAUDE_HOME` candidate dropped from `sdm_footer`. [valid: 2026-12-07]
- `CLAUDE_HOME` (default `${HOME}/.claude`) — the only snippet lib candidate after M1. [valid: 2026-12-07]
- `CLAUDE_HOOK_LOG` — hooks.log location; its directory is the user's choice (only the file is checked). [valid: 2026-12-07]
- `GIT_CONFIG_COUNT` / `GIT_CONFIG_KEY_n` / `GIT_CONFIG_VALUE_n` — command-scope overrides. [valid: 2026-12-07]

### Dependencies

- git 2.53.0 (probe version). No new Python or shell dependencies. [valid: 2026-12-07]

### Constants

| Constant | Value | Notes |
|---|---|---|
| Append sites | 23 (8 shell + 15 snippet) | [valid: 2026-12-07] |
| Repo-tree lookups | 14 (12 md loops + fence-common + sdm) | [valid: 2026-12-07] |
| Hostile-file markers (M1 bats) | 6 (3 libs, 2 scripts, `aa_ma/__init__.py`) | [valid: 2026-12-07] |
| Un-isolated `python -m` lines today | 2 | [valid: 2026-12-07] |
| Stamp `GIT_TIMEOUT_S` | 300 | [valid: 2026-12-07] |
| Ste's repos with keys outside stamp's list | 4 of 35 | [valid: 2026-12-07] |
| Outward-link log line | `codemem: skipped N tracked symlink(s) resolving outside the repo` (only when N ≥ 1) | [valid: 2026-12-07] |
| refresh-commits refusal exit | 2 | [valid: 2026-12-07] |

_Last Updated: 2026-12-07_
