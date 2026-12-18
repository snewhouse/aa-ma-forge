<!-- ARCHIVED: 2026-12-18 13:54 -->
<!-- Plan: deps-and-hardening - COMPLETE -->
<!-- Total Milestones: 5 | Duration: 2026-12-17 to 2026-12-18 -->

# deps-and-hardening Reference

## Immutable Facts and Constants

### Deadline
- `.pip-audit-ignore` entries PYSEC-2026-2475, PYSEC-2026-2476 (fastmcp <3.2) and PYSEC-2026-2447 (diskcache) expire **2027-01-12**; `tests/security/test_deps_audit.py` fails expired entries; CI `deps` job (`.github/workflows/security.yml:51-80`) passes them as `--ignore-vuln`.

### Versions (planning baseline, main 48bf3c8d)
- Locked: fastmcp 2.14.7, mcp 1.30.0, watchfiles 1.3.0, diskcache 5.6.3 (via `py-key-value-aio[disk]` 0.3.0), ruff 0.15.9. `uv.lock` header `version = 1`, `revision = 5`.
- Target: `fastmcp>=3.4.10,<4` (3.4.9 carries GHSA-7xgj-8392-5q4r; 3.4.10 and 3.4.16 have no OSV advisory; latest 3.x = 3.4.16; fastmcp 3.x is a metapackage over `fastmcp-slim[client,server]==<same>`).
- fastmcp-slim 3.x requires `mcp<2.0,>=1.24.0` and `py-key-value-aio[filetree,keyring,memory]<0.5.0,>=0.4.4` (no `[disk]` → no diskcache); Python ≥3.10 (repo ≥3.11).
- Root dev pin `pyproject.toml:158` `mcp>=1.29.1,<2` stays; `pyproject.toml:26` `watchfiles>=0.21,<2.0`.
- codemem pin today: `packages/codemem-mcp/pyproject.toml:25` `fastmcp>=2.0`.
- CI uv: `version: '0.12.3'` (`security.yml:42` and 7 more); local uv 0.13.10. uv 0.12.3 `uv lock` rewrites the lock header `revision = 5`→`3` (measured in the M2 prototype); main has carried revision 5 since 01acbcea and CI's 0.12.3 accepts it. Lock with local uv, then prove with `uvx --from 'uv==0.12.3' uv lock --check` and `uv sync --locked` (L-069 narrowed).
- PyPI's advisory feed misses PYSEC-2026-338 / GHSA-vv7q-7jx5-f767 (fastmcp <3.2.0) that OSV lists — CI pip-audit (default PyPI service) cannot see OSV-only advisories (TODOS entry, M4).
- diskcache 5.6.4 released 2026-12-15, no OSV record against it (moot once diskcache leaves the tree).

### Paths
- Sync hook bug: `src/aa_ma/sync.py:421-424` builds `$CLAUDE_HOME/hooks/security-static-check.sh`; `scripts/install.sh` links hooks into `$CLAUDE_HOME/hooks/lib/` (`:162-168`, generic loop `:486`); test fixture `tests/test_sync.py:102-103`, assertion `:866`.
- Hook bypass marker: `[security-bypass: <reason>]` on its own line (`claude-code/hooks/security-static-check.sh:32,53`).
- Git isolation: `tests/conftest.py::pytest_configure` already sets `XDG_STATE_HOME` (`codemem-test-state-`) and `XDG_CACHE_HOME`; `tests/analysis/test_stamp.py:589` sets its own `GIT_CONFIG_GLOBAL`. Measured: full suite under `GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1` = 4116 passed, 5 skipped (48bf3c8d); as-is fails `tests/test_sync.py::test_crlf_preserved` (`:501-503`, CalledProcessError).
- BOM bug: `claude-code/skills/sole-dev-merge/scripts/private_terms.py:129` `read_text(encoding="utf-8")`; `str.strip()` does not remove U+FEFF.
- MCP server: `claude-code/codemem/mcp/server.py` — `from fastmcp import FastMCP` (:30), `FastMCP(name="codemem")` (:97), `server.tool(wrapped, name=canonical|alias)` (:327, :330), `build_server().run(transport="stdio")` (:351). Launched by `.mcp.json`: `uv --directory ${PWD} run python claude-code/codemem/mcp/server.py`, env `CODEMEM_REPO_ROOT=${PWD}`.
- Server test API: `tests/codemem/test_mcp_server.py:67,76` `get_tool`, `:163-165` `get_tools().items()` (only use); `test_mcp_server_integration.py:56-58`, `test_x2_envelope.py:38-39` `get_tool` + `tool.run(kwargs).structured_content`.
- Cold-build race: `packages/codemem-mcp/src/codemem/journal/lock.py:87-90` (`fcntl.lockf`, per process), `incremental.py:436-438` (fixed `<db>.rebuild`), `mcp_tools/__init__.py:299` `_build_if_missing`; fastmcp 2.14.7 runs sync tools inline (`fastmcp/tools/tool.py:382`); 3.x defaults `run_in_thread=True`; `FastMCP.tool(fn, *, name=..., run_in_thread: bool = True)` exists in fastmcp-slim 3.4.10 (`server/server.py:1793`).
- Banner: fastmcp 2.14.7 prints a banner and runs a PyPI version check by default (`server.py:597`, `utilities/cli.py:204,258`); in 3.4.16 the check runs only inside `log_server_banner`, so `show_banner=False` stops both.
- Measured MCP contract (2.14.7 vs 3.4.10 vs 3.4.16): 16 tools (14 canonical + `find_references`, `find_dead_code`); identical descriptions, params, defaults, outputSchema, structuredContent and text; only change: `inputSchema.additionalProperties: false`.
- sdm: `claude-code/skills/sole-dev-merge/scripts/sdm.sh` `cmd_finish` requires PR head == local branch (:314), same repo (:315), PR head oid == HEAD (:318); merge strategy rebase; deletes the remote branch with `--force-with-lease`.
- Release: `scripts/release.sh <major|minor|patch> --headline "<text>" [--dry-run] [--no-push] [--skip-evals]`; preconditions on main, clean incl. untracked, HEAD == origin/main (:40-43); heading date `date +%F` (:55); `--no-push` exits at :93; publish = `git push --follow-tags origin main` + `gh release create` (:96-99). commitizen `pre_bump_hooks = ["uv lock --quiet"]` (pyproject:129); `VERSION` held `__version__ = "0.21.0"` at planning; v0.22.0 since the M5 release (bump 5994da01, tag v0.22.0).
- Fence 4: `src/aa_ma/impact.py`, `IMPACT_EXCLUDE` (:73-79) covers `.claude/dev/**`, `docs/architecture/**`, `tests/golden/**`, `uv.lock`, `CHANGELOG.md` — not `docs/research/**`; `aa-ma-impact <plan> <tasks> --milestone N --base SHA [--head REF]`; `Impact-Explained: <path> — <reason>` in tasks.md.
- Critical-Path globs: `src/aa_ma/plan_parsers.py:101-124` (`.github/dependabot.yml`, `.github/workflows/**`, `claude-code/skills/sole-dev-merge/**` → hook-modification; `VERSION`, `scripts/release.sh` → version-pipeline; `src/aa_ma/sync.py` in none).
- Dependabot PRs open (2026-12-09): #102 setup-uv 10.4.0→10.4.2, #103 setup-node 7.1.0→7.2.0, #104 ruff 0.15.9→0.17.6, #105 mcp 1.30.0→2.3.0 (lock also moves fastmcp → 4.2.8), #106 griffe 2.3.2→2.4.1, #107 commitizen 4.19.1→4.20.1, #108 hypothesis 6.170.14→6.170.27. CI workflows: only `security.yml` (push, pull_request, schedule; `contents: read`; no secrets).
- TODOS.md (48bf3c8d): 5 `##` sections, 126 `###` entries (107 open-side, 19 under `## Completed`), no duplicate headings.

### Research files
- docs/research/deps-and-hardening-fastmcp-3-migration.md — what changes moving codemem from fastmcp 2.14.7 to >=3.2,<4 (Valid-Through: see file header)
- docs/research/deps-and-hardening-mcp-sdk-2-server.md — can codemem drop fastmcp for the official mcp 2.3.0 server (option B, not chosen) (Valid-Through: see file header)

### Key symbols (codemem, HEAD 48bf3c8d)
- `aa_ma.sync._security_check(run, msgfile)`; `codemem_mcp_server.build_server() -> FastMCP`; `_with_autobuild` / `_ensure_fresh` in server.py; `codemem.mcp_tools._build_if_missing(db_path, repo_root, cap)`.

### Facts established in Milestone 1
- `aa-ma-sync` resolves the hook at `$CLAUDE_HOME/hooks/lib/security-static-check.sh` only (sync.py:421-423). The hook scans staged, modified and untracked `.py` (cap `MAX_PY_FILES=250`, security-static-check.sh:188; 250 × 2.1k lines ≈ 30 s), so a stray flagged `.py` refuses a sync (TODOS entry due in M4).
- `tests/conftest.py::pytest_configure` sets `GIT_CONFIG_GLOBAL=os.devnull`, `GIT_CONFIG_NOSYSTEM=1`; full suite 4124 passed both with and without the developer's config (HEAD be357339).
- `aa-ma-sync --result` refuses text containing a gate evidence token (e.g. `CRITICAL_PATH_REVIEW`).
- Edit/Write tool parameters decode `\uXXXX` into the literal character; write escapes in source from a script.

Architecture View: see plan.md §13

### Facts established in Milestone 2
- Lock: local uv 0.13.10 `uv lock --upgrade-package fastmcp` keeps `revision = 5`; uv 0.12.3 `uv lock` rewrites it to 3; uv 0.12.3 `lock --check` and `sync --locked` accept revision 5 (rc 0). Branch lock = fastmcp 3.4.16, fastmcp-slim 3.4.16, mcp 1.30.0, py-key-value-aio 0.4.6; no diskcache/pydocket/fakeredis/redis.
- fastmcp 3.4.16: `server.tool(fn, name=..., run_in_thread=False)` accepted; default `run_in_thread=True` breaks codemem's cold concurrent build (`index.db.rebuild` FileNotFoundError / `disk I/O error`); `run(transport="stdio", show_banner=False)` leaves only an INFO "Starting MCP server" line on stderr; `tools/list` differs from 2.14.7 only by `inputSchema.additionalProperties: false`; `get_tools()` gone, `list_tools()` returns a list; `get_tool`/`tool.run`/`structured_content` unchanged.
- `search_symbols` always returns an `error` key (None on success).
- Dependabot `ignore` syntax: `- dependency-name: <name>` + `update-types: ["version-update:semver-major"]` (GitHub dependabot-options-reference, via Context7 `/github/docs`).
- Local env: the uv-managed CPython 3.13.5 and 3.11.13 lack the `venv` stdlib module, so `uv run pip-audit` fails to import locally; run the locked version as `uvx --python /usr/bin/python3 --from 'pip-audit==2.10.1' pip-audit …`. CI is unaffected (fresh setup-uv Python). **Fixed 2026-12-17 (M3, maintainer request):** `uv python install --reinstall 3.13.5 3.11.13`; both import `venv`; `uv run pip-audit` from the repo `.venv` exits 0. The uv-managed 3.14.0b3 still lacks `venv` (not used by this repo). Cause unconfirmed: `Lib/venv` was missing from all three installs while the rest of the stdlib was present.
- Advisory aliases: PYSEC-2026-2475 = GHSA-m8x7-r2rg-vh5g, PYSEC-2026-2476 = GHSA-rww4-4w9c-7733, PYSEC-2026-2447 = GHSA-w8v5-vhqr-4h9v.

### Facts established in Milestone 3
- Main after M3: 16c12be8. Locked: astral-sh/setup-uv v10.4.2 (36300bab3f61b84e19f32b6bd26b7897f3c7e951, 8 pins), actions/setup-node v7.2.0 (8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce), griffe 2.4.1 (exact pin), commitizen 4.20.1, hypothesis 6.170.40, ruff 0.17.6; CI uv `version: '0.12.3'` unchanged.
- Dependabot here: `@dependabot rebase` got no response on any PR; `@dependabot recreate` worked for github_actions PRs (~6–15 min) but not for uv PRs (nothing in 35 min); the full uv version-update job fails on the workspace member (`uv lock --upgrade-package codemem-mcp==0.1.0` → no solution); Dependabot alerts and security updates are disabled in repo settings. Detection of uv advisories is CI pip-audit (push/PR + weekly cron, empty ignore list).
- ruff 0.17 enables an expanded default rule set (412 rules vs 59; changelog 0.15.2); old defaults = `select = ["E4","E7","E9","F"]`. ruff 0.17's formatter also formats Python code blocks in Markdown (pre-commit hooks pass `types: [python]` only). ruff skips EXE rules on WSL — EXE001/EXE002 surface only in CI.
- `sdm.sh` runs bare `ruff` from PATH (here a conda env, 0.15.4); the `ruff-format.sh` edit hook uses the forge `.venv` (the plugin worktree). An older ruff with --fix strips 0.17-only noqa via RUF100. Run sdm with the repo `.venv/bin` first on PATH until fixed.
- `uv lock` after the M3 bumps: header unchanged (revision 5); uv 0.12.3 `lock --check`/`sync --locked` rc 0 on main.

## Facts established in Milestone 4
- TODOS.md after triage (cb7177e7): 140 `###` entries (104 open-side, 36 under `## Completed`); open P1s: "Understand density" and "Review other measured-HIGH sources for refuter bypass".
- `codemem/mcp/server.py` is loaded by path in 6 test files (`grep -rln spec_from_file_location tests`), not 4.
- A future-proofing check on TODOS edits catches counts written wrong at write time; dated counts ("as of <date>") are records.

## Facts established in Milestone 5
- v0.22.0 released 2026-12-18: bump 5994da01, annotated tag v0.22.0 (object 36763fca), GitHub Release not draft, notes = the CHANGELOG v0.22.0 section.
- release.sh with local uv keeps uv.lock at `revision = 5` (bump diff = project version line only); uv 0.12.3 `lock --check` accepts it.
- release.sh bump commits carry `[ad-hoc]`, not the plan signature; cite the bump SHA directly in plan records.

_Last Updated: 2026-12-18_
