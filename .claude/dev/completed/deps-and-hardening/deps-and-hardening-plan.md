<!-- ARCHIVED: 2026-12-18 13:54 -->
<!-- Plan: deps-and-hardening - COMPLETE -->
<!-- Total Milestones: 5 | Duration: 2026-12-17 to 2026-12-18 -->

# deps-and-hardening Plan

**Objective:** Clear the three pip-audit ignores before they expire on 2027-01-12, fix three confirmed silent-failure bugs, merge the open Dependabot PRs, triage TODOS.md against the code, and release.
**Owner:** the maintainer + AI
**Created:** 2026-12-17
**Last Updated:** 2026-12-17 (revision 2: Phase 4.5 Wave 1 findings folded in)
**Diagram-Waiver:** none

## Executive Summary

The locked fastmcp 2.14.7 carries advisories, and the audit ignores covering it expire on 2027-01-12; after that date `tests/security/test_deps_audit.py` and the CI `deps` job fail on every push. M2 moves codemem to `fastmcp>=3.4.10,<4`, which drops diskcache from the tree and clears all three ignores, while keeping today's one-call-at-a-time tool execution. Around it: M1 fixes three silent-failure bugs test-first (and gives M2 a CI-equal local baseline), M3 merges the Dependabot PRs through `sdm.sh`, M4 triages TODOS.md against the code with maintainer approval, and M5 cuts a release behind a HARD gate.

## Scope (settled in the 2026-12-17 grill; decisions in context-log)

In scope:
- **M1** (one PR): `aa-ma-sync` looks for the security hook where `install.sh` links it (`hooks/lib/`); pytest runs isolated from the developer's global and system git config; the private-terms list is read BOM-tolerant.
- **M2** (own branch `deps/fastmcp-3`): `fastmcp>=3.4.10,<4`, prototype first; tools keep running inline (`run_in_thread=False`), as in fastmcp 2.x; `mcp` follows what fastmcp 3.x allows (`<2`), so Dependabot PR #105 (mcp 2.3, which would also pull fastmcp 4.2.8) is closed as superseded and Dependabot is told to skip mcp and fastmcp majors; all three `.pip-audit-ignore` entries removed.
- **M3**: `@dependabot rebase`, then `sdm.sh finish <n>` from a separate worktree for #102, #103, #106, #107, #108; #104 (ruff 0.15→0.17) only after its ruff gate passes, else close it and bump on an own branch. AA-MA records go on a log branch, never on a Dependabot branch.
- **M4**: full TODOS.md triage by 5 read-only agents → verdict table → maintainer approval → one PR. DONE/OBSOLETE entries move to `## Completed` with a reason and evidence; format and sections kept.
- **M5**: release via `scripts/release.sh`, HARD gate.

Out of scope (each becomes a TODOS entry in M4): replacing fastmcp with the official `mcp` SDK server (option B); git-config isolation for the bats suites; switching CI's pip-audit to the OSV service (PyPI's feed misses PYSEC-2026-338, which OSV lists — verified 2026-12-17); raising the root `watchfiles` floor to `>=1.0` (the lock already has 1.3.0); any other TODOS fix.

## Branching and AA-MA records

- **Go-live is the next milestone's Step N.0** (the pattern adopt-local-skills used): a milestone's own gate runs on its branch before merge; Step N.0 of the next milestone has the maintainer type `/sole-dev-merge` for it, runs `scripts/install.sh` (refreshes the live worktree `~/.local/share/codemem-plugin-wt`, ADR-0025), records the post-merge checks (PR MERGED, main CI, live checks), then `git pull --ff-only` and cuts the new branch. Step 1.0 does only the pull, install and branch. M4 goes live at Step 5.0; M5 goes live at its own Step 5.2.
- M1, M2, M4: AA-MA records are committed on the milestone branch. Post-merge checks of milestone N are recorded on milestone N+1's branch.
- M3: the main checkout sits on `chore/deps-and-hardening-m3-log` for all AA-MA records; each Dependabot branch is checked out in its own worktree (`git worktree add ../aa-ma-forge-dep-<n> <branch>`), `sdm.sh finish <n>` runs there, and nothing is ever committed on a Dependabot branch.
- M5: the approval record merges before the cut (Step 5.0); post-release evidence goes on `chore/deps-and-hardening-m5-close`, merged via `/sole-dev-merge` (Step 5.2).
- **Fence 4 for M3 and M5.** Their real changes reach main through other commits (Dependabot merges; the release commit), so the log and close-out branches' own window holds only `.claude/dev/**` (excluded). Each such milestone therefore (1) runs a retro check `uv run aa-ma-impact <plan> <tasks> --milestone <N> --base <main sha right after the milestone's N.0 go-live merge> --head <main sha after its last change>` and records its output in provenance (`unexplained=0` required), and (2) carries one `Impact-Explained: <path> — changed on main by <PR/commit sha>; retro aa-ma-impact recorded <ts>` line per Contract row in tasks.md, so the gate's own empty-window run passes for a stated reason.
- **Commits.** Test-first commits are made by hand (`git commit` of the test files only), so a RED commit holds nothing else; the sub-step's Result Log then goes in with `aa-ma-sync <task> <N.M> --aa-ma-only --result …`. Fix commits use `aa-ma-sync` as normal (ADR-0029).
- The AA-MA files (reference, context-log, tasks, provenance, verification) are created by `/aa-ma-plan` Phase 5, before Step 1.0. In tasks.md each sub-step gets one canonical `Mode:` (HITL or AFK) and each milestone a `Gate:` line of its own.
- `CRITICAL_PATH_REVIEW` lines use the exact tasks.md milestone heading and name each file as a whole token (no trailing `.` or `:`).

## Implementation Steps

### Milestone 1: Three silent-failure fixes (sync hook path, test git-config isolation, BOM)

- **Goal:** each bug has a failing test committed alone, then a fix; local `uv run pytest` gives the same result with and without the developer's global git config.
- **Effort:** 1.3 h · **Complexity:** 35% · **Mode:** AFK (1.0 HITL) · **Gate:** SOFT
- **Baseline:** full suite on main run twice: as-is (expect 1 failure, `test_crlf_preserved`) and with `GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1` (expect 0 failures; measured 4116 passed / 5 skipped on 48bf3c8d during verification)
- **Critical-Path:** hook-modification

**Acceptance Criteria:**
- [ ] `src/aa_ma/sync.py::_security_check` resolves `$CLAUDE_HOME/hooks/lib/security-static-check.sh` (CLAUDE_HOME defaulting to `~/.claude`), only that path; when absent it still prints `aa-ma-sync: security check not run: <path> not found` to stderr and continues.
- [ ] `tests/test_sync.py` installs its fake hook at `hooks/lib/` (today `:102-103` use `hooks/`, which hid the bug); `test_security_check_ignores_hook_outside_lib` proves a hook placed only at `hooks/security-static-check.sh` is NOT run (its marker file is absent).
- [ ] `tests/conftest.py::pytest_configure` sets `os.environ["GIT_CONFIG_GLOBAL"]` to `os.devnull` (revised at the §6.6 review: a shared writable file could carry a stray `--global` write between tests) and `os.environ["GIT_CONFIG_NOSYSTEM"]="1"` (next to the existing `XDG_*` lines, so module-scoped fixtures are covered too); a test that sets its own `GIT_CONFIG_GLOBAL` (e.g. `tests/analysis/test_stamp.py:589`) still wins.
- [ ] `tests/test_git_isolation.py::test_global_git_config_is_isolated` points `HOME` (monkeypatch) at `tmp_path`, writes `tmp_path/.gitconfig` with `core.autocrlf=input`, and asserts `git config core.autocrlf` in a fresh repo exits 1 (unset). It never touches the real `~/.gitconfig`.
- [ ] `uv run pytest -q` exits 0 both as-is and with `GIT_CONFIG_GLOBAL=/dev/null` (the `test_crlf_preserved` failure is gone).
- [ ] `claude-code/skills/sole-dev-merge/scripts/private_terms.py:129` reads with `encoding="utf-8-sig"` and removes U+FEFF anywhere in a line (`t.replace("\ufeff", "").strip()`, revised at the §6.6 review: a trailing mark also failed open); `test_bom_prefixed_terms_file_matches_first_term` writes `\ufeff<term>\n` and asserts the scan reports a hit for `<term>`.
- [ ] The RED commit lists only files under `tests/` (`git show --name-only <red-sha>`) and precedes the fix commit (L-082).
- [ ] CHANGELOG `### Fixed` gains 3 bullets; the sync bullet says `aa-ma-sync` can now be refused by the security hook and that `[security-bypass: <reason>]` on its own line in the message lets it through (`claude-code/hooks/security-static-check.sh:32,53`).
- [ ] `CRITICAL_PATH_REVIEW — Milestone 1 … — hook-modification: claude-code/skills/sole-dev-merge/scripts/private_terms.py` in provenance, also reviewing the sync hook behaviour change (the hook now runs, and scans staged, unstaged and untracked `.py` files: 9 known sites, none in this plan's files).

**Required Artefacts:** the three fixes, their tests, CHANGELOG bullets.

**Tests:** `tests/test_sync.py`, `tests/test_git_isolation.py` (new), `tests/skills/test_private_terms_helper.py`; full suite twice; `bats tests/commands/sdm/` (private_terms runs inside `sdm.sh ship`).

**Rollback Strategy:** revert the merge commit and re-run `scripts/install.sh`; each fix is independent.

**Risks:**
1. A test relies on the developer's git config: verified not the case (full suite green under isolation); committing tests set identity via `GIT_AUTHOR_*` or `-c user.*`.
2. A subprocess passes `env={...}` without `**os.environ` and escapes the isolation: grep `env={` without `os.environ` in tests; the sampled cases override `HOME` to a temp dir and are safe.
3. The hook now runs during `aa-ma-sync` and can refuse a sync with a dirty flagged file: intended; documented in CHANGELOG with the bypass marker.

#### Contract
```text
Audit-Profile: full
Critical-Path: hook-modification
Files:
  Modify  src/aa_ma/sync.py
  Modify  tests/test_sync.py
  Modify  tests/conftest.py
  Create  tests/test_git_isolation.py
  Modify  claude-code/skills/sole-dev-merge/scripts/private_terms.py
  Modify  tests/skills/test_private_terms_helper.py
  Modify  CHANGELOG.md
  Create  docs/research/deps-and-hardening-fastmcp-3-migration.md   # planning research, committed at Step 1.0 (not in IMPACT_EXCLUDE)
  Create  docs/research/deps-and-hardening-mcp-sdk-2-server.md
  Test    tests/test_sync.py
  Test    tests/test_git_isolation.py
  Test    tests/skills/test_private_terms_helper.py
```

#### Step 1.0: N.0 routine, branch, baseline, plan artefacts (HITL)
- `git switch main && git pull --ff-only`, `scripts/install.sh`, then `git switch -c fix/deps-and-hardening-m1`; commit the AA-MA artefacts and the two `docs/research/deps-and-hardening-*.md` files; run both baseline suites; record `BASELINE as-is passed=<n> failed=<n> | isolated passed=<n> failed=<n>` in provenance.
- **Effort:** 0.3 h · **Complexity:** 15% · **Acceptance:** BASELINE line matches `BASELINE.*passed=[0-9]+.*failed=[0-9]+.*isolated`; `git status --porcelain` empty. · **Artefacts:** provenance

#### Step 1.1: RED — four failing tests, committed alone
- `test_security_check_runs_hook_from_hooks_lib` (hook only at `hooks/lib/` → its marker file exists), `test_security_check_ignores_hook_outside_lib`, `test_global_git_config_is_isolated`, `test_bom_prefixed_terms_file_matches_first_term`.
- Committed by hand; the `tests/test_sync.py` fixture stays at `hooks/` in this commit, so the existing hook tests keep passing.
- **Effort:** 0.4 h · **Complexity:** 35% · **Acceptance:** in the as-is run (developer's global config present), `uv run pytest -rf -q` fails exactly these 5: the 4 new tests with AssertionError (a hook at `hooks/` is run today, so `..._ignores_hook_outside_lib` is RED too) plus the pre-existing `test_crlf_preserved` with `subprocess.CalledProcessError` (its `git commit -qam` has nothing to commit under `core.autocrlf=input`); every other test passes; `git show --name-only HEAD` lists only `tests/` files. · **Artefacts:** tests

#### Step 1.2: GREEN — the three fixes
- The `tests/test_sync.py:102-103` fixture moves to `hooks/lib/` in this (GREEN) commit, with the `sync.py` change it mirrors.
- **Effort:** 0.3 h · **Complexity:** 25% · **Acceptance:** the four tests and `test_crlf_preserved` pass; `grep -n 'hooks/lib' tests/test_sync.py` hits the fixture. · **Artefacts:** sync.py, conftest.py, private_terms.py, test_sync.py

#### Step 1.3: Suite twice, sdm bats, CHANGELOG, review line
- **Effort:** 0.3 h · **Complexity:** 25% · **Acceptance:** `uv run pytest -q` and `GIT_CONFIG_GLOBAL=/dev/null uv run pytest -q` both exit 0; `PATH=.venv/bin:$PATH bats tests/commands/sdm/` exits 0; `git diff --quiet main -- uv.lock` exits 0 (local uv 0.13.10 must not have rewritten the lock); the Result Log lists each `env={` site in `tests/` that lacks `os.environ` and why it is safe; the CRITICAL_PATH_REVIEW line is present. · **Artefacts:** CHANGELOG, provenance

---

### Milestone 2: codemem on fastmcp 3.x; all three audit ignores removed

- **Goal:** `uv.lock` resolves `fastmcp>=3.4.10,<4` with no diskcache; `.pip-audit-ignore` has no entries; codemem's MCP server answers a stdio round-trip with tools still run one at a time and its `tools/list` contract unchanged but for `additionalProperties: false`. (Go-live and closing #105 happen at Step 3.0.)
- **Effort:** 4 h · **Complexity:** 65% · **Mode:** AFK (2.0, 2.5 HITL) · **Gate:** HARD
- **Baseline:** main after M1, full suite and `uv run pytest tests/codemem -q` green
- **Prototype-Required:** YES
- **Critical-Path:** hook-modification

**Acceptance Criteria:**
- [ ] Prototype on `prototype/fastmcp-3` (Skill(prototype)), measured: (a) `tests/codemem` result; (b) a stdio round-trip through `.mcp.json`'s launch command returns a `tools/list` result with the same tool names as main; (c) the `test_concurrent_cold_calls_build_one_valid_index` harness (below) run against a repo with **no index** and against a warm index, with and without `run_in_thread=False`, each reporting success/failure and whether a third call then returns `stale: false`; (d) whether `server.tool(fn, name=..., run_in_thread=False)` is accepted. (e) the exact `fastmcp` and `fastmcp-slim` versions it ran (the re-lock resolves the newest 3.x, not the 3.4.10 floor). Verdict line `PROTOTYPE — Milestone 2 … — <verdict> — verdict-changes-plan: YES|NO`.
- [ ] `packages/codemem-mcp/pyproject.toml`: `fastmcp>=3.4.10,<4`. Root `pyproject.toml:158` dev pin `mcp>=1.29.1,<2` unchanged.
- [ ] `uv.lock` re-locked with local uv (`uv lock --upgrade-package fastmcp`) and proven CI-compatible with `uvx --from 'uv==0.12.3' uv lock --check` and `uvx --from 'uv==0.12.3' uv sync --locked` (both rc 0) (revised after the M2 prototype, 2026-12-17: uv 0.12.3 `uv lock` rewrites `revision = 5`→`3`; context-log Step 2.0); `diff <(git show main:uv.lock | head -3) <(head -3 uv.lock)` is empty; every package added or removed in the lock diff appears in `uv tree --package fastmcp` on main or on the branch; `uv tree` shows no `diskcache`, `pydocket` or `fakeredis`.
- [ ] `claude-code/codemem/mcp/server.py`: every tool and alias registers with `run_in_thread=False` (fastmcp 2.x ran sync tools inline; codemem's cold build uses a fixed `<db>.rebuild` temp name and a `fcntl.lockf` lock that does not exclude threads of one process, `journal/lock.py:87-90`, `incremental.py:436-438`); `run(transport="stdio", show_banner=False)` (this also stops fastmcp's PyPI update check, which runs only inside the banner). `git diff main -- claude-code/codemem/mcp/server.py` touches only the `server.tool(` calls and the `run(` line.
- [ ] `tests/codemem/test_mcp_server.py:163-165` use `list_tools()` and iterate the returned list (no `.items()`); all `tests/codemem` pass.
- [ ] `tests/codemem/test_fastmcp3_upgrade.py`:
  - `test_lock_has_no_vulnerable_fastmcp_or_diskcache`: locked fastmcp version ≥ 3.4.10 and no `name = "diskcache"` in `uv.lock`;
  - `test_stdio_server_writes_no_banner`: spawn the server over stdio, `initialize` + `tools/list`; the tool-name set equals the set recorded from main at Step 2.1; stderr contains no `FastMCP` banner text and no box-drawing characters (U+2500–U+257F) — a `Starting MCP server` log line is allowed;
  - `test_tools_list_contract_unchanged`: over stdio `tools/list`, per tool `(inputSchema minus additionalProperties, outputSchema, description)` equals a snapshot recorded from main at Step 2.1; and every `inputSchema.get("additionalProperties") is False` (the one expected 3.x change, asserted explicitly);
  - `test_error_dict_convention`: `tools/call search_symbols {"query": "a;b"}` returns `isError` false and `structuredContent` keys equal `{error, matches, index_sha, head_sha, stale, stale_reason}`;
  - `test_concurrent_cold_calls_build_one_valid_index`: in a `tmp_path` git repo with one committed `.py` file, `CODEMEM_REPO_ROOT` set to it and `XDG_CACHE_HOME` an empty temp dir (no index), `asyncio.gather` two `(await server.get_tool("search_symbols")).run({"query": "<a symbol in the file>"})` calls on `build_server()`; both results carry `error` None (`search_symbols` always returns the key — prototype finding); a third call returns `error` None and `stale` is `false`.
- [ ] `.pip-audit-ignore` holds only its header comments (`grep -vcE '^\s*(#|$)' .pip-audit-ignore` prints 0); `uv run pytest tests/security/test_deps_audit.py` and `uv export --frozen --no-emit-workspace --no-emit-project -o req.txt && uv run pip-audit --disable-pip --require-hashes --strict -r req.txt` both exit 0.
- [ ] `.github/dependabot.yml`: the `uv` ecosystem ignores `version-update:semver-major` for `mcp` and `fastmcp` (syntax checked against GitHub's docs via Context7 at the step, cited in reference); `test_dependabot_watches_actions_and_uv_weekly_with_a_cooldown` still passes.
- [ ] CHANGELOG `### Security` has a bullet containing `fastmcp 3.4.10`; `git grep -nE 'PYSEC-2026-24(47|75|76)' -- ':!docs/adr' ':!docs/research' ':!.claude/dev/completed' ':!TODOS.md'` prints nothing (ADR-0022:73 is a frozen decision record and stays; TODOS:528-530 closes in M4).
- [ ] At Step 2.4, the OSV querybatch is re-run over the branch's `uv export` and provenance records `OSV new-lock packages=<N> vulns=0`.
- [ ] tasks.md carries `Impact-Explained: tests/security/test_deps_audit.py — run unchanged as the deps gate` and, for each conditional Contract test row left unchanged, one such line after the prototype.
- [ ] `CRITICAL_PATH_REVIEW — Milestone 2 … — hook-modification: .github/dependabot.yml`.

**Required Artefacts:** prototype verdict, pin + lock, server.py change, tests, emptied ignore file, dependabot.yml, CHANGELOG.

**Tests:** `tests/codemem/` (incl. test_mcp_server, test_mcp_server_integration, test_x2_envelope), `tests/codemem/test_fastmcp3_upgrade.py`, `tests/security/test_deps_audit.py`, full suite, local pip-audit.

**Rollback Strategy:** revert the merge (pin, lock and server change revert together) and re-run install.sh. The rollback window closes on 2027-01-12: a revert after that date restores ignores that have already expired, so it must also renew their dates (with a reason) in the same commit.

**Risks:**
1. fastmcp 3.x rejects `run_in_thread=False` on `server.tool(...)`: the prototype (d) checks it first; if rejected, wrap `_build_if_missing` in a process-local `threading.Lock` instead (decision recorded in context-log; `packages/codemem-mcp/src/codemem/mcp_tools/__init__.py` joins the Contract).
2. fastmcp 3.x changes what clients see: measured, only `additionalProperties: false` is added to every inputSchema (descriptions, params, outputSchema, structuredContent and text are byte-identical across 2.14.7, 3.4.10, 3.4.16); other defaults (meta namespace `_fastmcp`→`fastmcp`, `get_tool` returns `None` for unknown names) are read by no code. The contract snapshot test pins this; the round-trip, x2-envelope and integration tests compare responses with today's; if `get_tool`/`tool.run`/`structured_content` changed, `test_mcp_server_integration.py` and `test_x2_envelope.py` (already in the Contract) are updated.
3. The re-lock drags unrelated upgrades: `--upgrade-package fastmcp` plus the diff rule above; py-key-value-aio 0.3→0.4 and the removals (diskcache, pydocket, fakeredis, redis, lupa, …) are expected.

#### Contract
```text
Audit-Profile: full
Critical-Path: hook-modification
Files:
  Modify  packages/codemem-mcp/pyproject.toml
  Modify  uv.lock
  Modify  claude-code/codemem/mcp/server.py
  Modify  tests/codemem/test_mcp_server.py
  Modify  tests/codemem/test_mcp_server_integration.py   # only if the prototype finds the get_tool/tool.run API changed
  Modify  tests/codemem/test_x2_envelope.py              # same condition
  Create  tests/codemem/test_fastmcp3_upgrade.py
  Create  tests/codemem/fixtures/tools_list_contract.json
  Modify  .pip-audit-ignore
  Modify  .github/dependabot.yml
  Modify  CHANGELOG.md
  Test    tests/codemem/test_fastmcp3_upgrade.py
  Test    tests/codemem/test_mcp_server.py
  Test    tests/security/test_deps_audit.py
```

#### Step 2.0: M1 go-live; branch; prototype in a worktree (HITL verdict)
- M1 go-live: the maintainer types `/sole-dev-merge` for `fix/deps-and-hardening-m1`; `scripts/install.sh`; record M1 PR MERGED, main CI success and install exit 0 on the new branch.
- Cut `deps/fastmcp-3` from main first (all M2 AA-MA records are committed there); the prototype lives in `git worktree add ../aa-ma-forge-proto -b prototype/fastmcp-3`, is never merged, and is removed (with the maintainer's yes) after the verdict.
- Measure (a)–(e) above; note every failure and fix. Record the PROTOTYPE line and the measurements on `deps/fastmcp-3`; the maintainer sees the verdict.
- **Effort:** 1.4 h · **Complexity:** 60% · **Acceptance:** M1 PR MERGED, latest main CI success, install.sh exit 0, all recorded; provenance matches `PROTOTYPE — Milestone 2 .* — verdict-changes-plan: (YES|NO)`; context-log records (a)–(e) with command output. · **Artefacts:** provenance, context-log

#### Step 2.1: The five tests, committed alone
- Record main's `tools/list` snapshot (names, input schemas minus `additionalProperties`, output schemas, descriptions) into a fixture file under `tests/codemem/fixtures/`.
- **Effort:** 0.6 h · **Complexity:** 45% · **Acceptance:** on the fastmcp 2.14.7 lock, `test_lock_has_no_vulnerable_fastmcp_or_diskcache`, `test_stdio_server_writes_no_banner` (2.14.7 prints its banner by default) and `test_tools_list_contract_unchanged` (2.14.7 has no `additionalProperties` key, and the test requires `False`) fail with AssertionError; `test_error_dict_convention` and `test_concurrent_cold_calls_build_one_valid_index` pass as guards; the commit touches only `tests/`. · **Artefacts:** tests

#### Step 2.2: Pin and re-lock (local uv, checked with CI's uv)
- **Effort:** 0.4 h · **Complexity:** 45% · **Acceptance:** lock test passes; header diff empty; every added/removed package is in fastmcp's tree. · **Artefacts:** pyproject, uv.lock

#### Step 2.3: Server and test API changes
- **Effort:** 0.6 h · **Complexity:** 50% · **Acceptance:** all five new tests and all `tests/codemem` pass; full suite exits 0; `diff <(git show main:uv.lock | head -3) <(head -3 uv.lock)` is still empty (no header rewrite by local uv 0.13.10 runs since Step 2.2). · **Artefacts:** server.py, test_mcp_server.py

#### Step 2.4: Remove the ignores; dependabot.yml; docs; CHANGELOG
- **Effort:** 0.5 h · **Complexity:** 40% · **Acceptance:** deps-audit test and local pip-audit exit 0 with an empty ignore list; the PYSEC grep prints nothing; OSV re-check line written; CRITICAL_PATH_REVIEW written. · **Artefacts:** .pip-audit-ignore, dependabot.yml, CHANGELOG

#### Step 2.5: HARD-gate approval (HITL)
- The milestone gate (§6.7, §6.8) on `deps/fastmcp-3`; GATE APPROVAL for the exact Milestone 2 heading in context-log.
- **Effort:** 0.3 h · **Complexity:** 30% · **Acceptance:** `aa_ma_has_gate_approval` true for the heading; milestone COMPLETE on the branch. · **Artefacts:** context-log

---

### Milestone 3: Dependabot merges

> **Revised in execution (2026-12-17/18, context-log Steps 3.0–3.2):** Dependabot ignored `@dependabot rebase` on every PR and `recreate` on uv PRs, so #106 #107 #132 (#132 replaced #108) landed as own-branch PR #133 and #104 as PR #134, which also adopted ruff 0.17's expanded default rules (the whole-repo gate below fails on main with either ruff; redefined to "touched files clean, no new 0.17 finding"). Three DIFF-CHECK/STATUS pairs for Step 3.1 (#102, #103, #133), plus #134 at Step 3.2 — four in all, not six. #131 (textual 8.x) left out of M3.

- **Goal:** #102, #103, #106, #107, #108 merged through `sdm.sh finish`; #104 merged the same way if ruff 0.17 passes its gate, else closed and redone on an own branch.
- **Effort:** 1.7 h (mostly CI waits) · **Complexity:** 35% · **Mode:** HITL · **Gate:** SOFT
- **Baseline:** main after M2, CI green
- **TDD-Waiver:** tooling-config
- **Critical-Path:** hook-modification

**Acceptance Criteria:**
- [ ] Step 3.0 takes M2 live: the maintainer types `/sole-dev-merge` for `deps/fastmcp-3`; `scripts/install.sh`; the installed server answers a JSON-RPC `initialize` request piped over stdio to `uv --directory ~/.local/share/codemem-plugin-wt run python claude-code/codemem/mcp/server.py` with a response carrying `serverInfo.name == "codemem"`; main CI incl. `deps` concluded success; #105 closed with a comment naming the merged PR (approved outward action; `gh pr view 105 --json state -q .state` prints CLOSED).
- [ ] The main checkout is on `chore/deps-and-hardening-m3-log`; every AA-MA commit of M3 is on it; `git log origin/<dependabot-branch>` shows no commit authored by the maintainer.
- [ ] For each PR, in order, one at a time: `@dependabot rebase` comment (approved); `gh pr view <n> --json headRefOid` differs from the sha before the comment; `gh pr diff <n> --name-only` ⊆ {`pyproject.toml`, `uv.lock`, `.github/workflows/security.yml`}; `uv.lock` header lines unchanged (L-069); every `source =` line the PR adds to `uv.lock` is the PyPI registry (`git diff main..origin/<branch> -- uv.lock | grep -E '^\+.*source = ' | grep -v 'registry = "https://pypi.org/simple"'` prints nothing); for #102/#103, the new action SHA equals `gh api repos/<owner>/<action>/git/ref/tags/<tag>`'s object sha (dereferenced if annotated); CI green; a provenance line `DIFF-CHECK #<n> files=<list> header=unchanged sources=pypi pin=<ok|n/a> ci=green`.
- [ ] Each merge: `git worktree add ../aa-ma-forge-dep-<n> <branch>` (tracking `origin/<branch>`), `sdm.sh finish <n>` run there prints `STATUS: OK`; the printed operator-cleanup commands run only with the maintainer's yes.
- [ ] #104 gate, in its worktree: `uv run ruff check --force-exclude .`, `uv run ruff format --check --force-exclude .`, `uv run ruff check --isolated --select S src packages scripts` (CI's `ruff-security`) and `uv run pytest -q` all exit 0 before finish; otherwise #104 is closed (approved) and the bump lands on its own branch `deps/ruff-0.17` with the lint fixes, reviewed as its own unit by `/sole-dev-merge` (C1/C2), with one `Impact-Explained:` line per changed `src/`, `packages/` or `scripts/` file citing that PR.
- [ ] `CRITICAL_PATH_REVIEW — Milestone 3 … — hook-modification: .github/workflows/security.yml` (setup-uv, setup-node pins; `test_uv_comes_from_pinned_setup_uv_and_syncs_locked` passes).
- [ ] After the last merge: latest main CI run concluded success; `uv sync --locked` exits 0; the retro `aa-ma-impact --milestone 3 --base <main before Step 3.1> --head origin/main` exits 0 with `unexplained=0`, output in provenance; tasks.md carries the `Impact-Explained:` lines for the Contract rows (see Branching). The log branch is merged at Step 4.0.

**Required Artefacts:** merged PRs; DIFF-CHECK and STATUS lines in provenance.

**Tests:** each PR's CI; `tests/security/test_deps_audit.py`; full suite on main after the last merge.

**Rollback Strategy:** `git revert` the single commit of any bad bump on a branch + `/sole-dev-merge`.

**Risks:**
1. Each merge moves main, so the next uv-lock PR conflicts: rebase one at a time, merge, then request the next rebase.
2. Dependabot re-locks with its own uv and changes the lock header: close that PR (approved) and redo the bump locally with local uv on an own branch, proven with uv 0.12.3 `lock --check` + `sync --locked` (revised after the M2 prototype, 2026-12-17: uv 0.12.3 `uv lock` rewrites `revision = 5`→`3`; context-log Step 2.0).
3. The branch delete inside `sdm.sh finish` (a `git push --force-with-lease … :refs/heads/<branch>`) is stopped by the permission check: `STATUS: BRANCH_NOT_DELETED` is reported to the maintainer, who deletes it.

#### Contract
```text
Audit-Profile: infra
Critical-Path: hook-modification
Files:
  Modify  uv.lock
  Modify  .github/workflows/security.yml
  Modify  pyproject.toml
  Test    tests/security/test_deps_audit.py
API-Break: aa_ma.analysis.run.CARGO_BUILD — source text only (dict(...) → dict literal, ruff 0.17 C408 in PR #134); the value is equal (imported and compared before/after)
API-Break: aa_ma.analysis.run.GO — source text only (dict(...) → dict literal, C408, PR #134); value equal
API-Break: aa_ma.analysis.run.REFUSED_ALWAYS — source text only (set("…".split()) → set literal, C405, PR #134); value equal
API-Break: aa_ma.analysis.secrets.PATTERNS — source text only (re.I/re.S → re.IGNORECASE/re.DOTALL, FURB167, PR #134); patterns and flags equal
```

#### Step 3.0: M2 go-live; log branch; rebase requests (HITL)
- **Effort:** 0.5 h · **Complexity:** 30% · **Acceptance:** M2 merged, live `initialize` response carries `serverInfo.name == "codemem"`, #105 CLOSED; log branch checked out; the first PR's DIFF-CHECK line written. · **Artefacts:** provenance

#### Step 3.1: Merge the five small PRs one at a time
- **Effort:** 0.6 h · **Complexity:** 30% · **Acceptance:** five DIFF-CHECK and five `STATUS: OK` lines in provenance. · **Artefacts:** provenance

#### Step 3.2: #104 ruff gate, then merge or redo
- **Effort:** 0.6 h · **Complexity:** 40% · **Acceptance:** `grep -A1 'name = "ruff"' uv.lock` shows `0.17` on main; main CI green; retro impact exit 0. · **Artefacts:** provenance

---

### Milestone 4: TODOS.md triage

- **Goal:** every TODOS entry carries a verdict checked against the code; closed entries sit in `## Completed`; the P1 summary is true.
- **Effort:** 3 h · **Complexity:** 50% · **Mode:** HITL · **Gate:** SOFT
- **Baseline:** TODOS.md at post-M3 main (on 48bf3c8d: 5 `##` sections, 126 `###` entries — 107 open-side, 19 under `## Completed` — no duplicate headings)
- **TDD-Waiver:** docs-only

**Acceptance Criteria:**
- [ ] 5 read-only agents (≤5 concurrent), each a contiguous slice of the open-side entries; per entry: verdict `OPEN | DONE | PARTLY-FIXED | OBSOLETE`, evidence matching `\S+:\d+` or a 7+ char commit sha, proposed priority, one-line reason; the 5 tables recorded in context-log.
- [ ] Before the tables go to the maintainer, context-log holds ≥2 `SPOT-CHECK slice=<k> entry=<heading> cited=<path:line|sha> agree=Y|N` lines per slice (≥10 total), each from reading the cited code (L-081).
- [ ] Context-log holds 5 `APPROVED slice=<k>` records from the maintainer (AskUserQuestion per slice).
- [ ] TODOS.md is rewritten in one commit on the branch (`git log --oneline main..HEAD -- TODOS.md` prints 1 line), and:
  - (a) every DONE/OBSOLETE heading sits under `## Completed` with ` — <reason> (<evidence>)`;
  - (b) every priority changed in `git diff main -- TODOS.md` maps to an approved table row;
  - (c) the headings named by the P1 summary equal the set of open entries carrying `Priority:** P1`;
  - (d) entries for this plan's fixed items are closed, and the new entries exist: option B (official mcp SDK server), bats git-config isolation, CI pip-audit on the OSV service, root `watchfiles>=1.0` floor;
  - (e) the set of `###` heading texts after = the set before + the new entries (no entry lost); every entry whose verdict is OPEN with no approved change is byte-identical to before.
- [ ] The Result Log records `before=<N> after=<M> OPEN=<a> PARTLY=<b> DONE=<c> OBSOLETE=<d> new=<e>`, with `before = a + b + c + d + <already-completed>` and `after = before + e`.

**Required Artefacts:** triage tables, spot-checks and approvals (context-log); rewritten TODOS.md.

**Tests:** `uv run pytest tests/test_doc_counts.py` and the doc-drift checks pass; the heading-set and byte-identity checks above (a short script run at the step, output in the Result Log).

**Rollback Strategy:** revert the single TODOS commit.

**Risks:**
1. An agent marks an open entry DONE from a summary line (L-081): evidence must be code or a commit; spot-checks before approval.
2. An entry body is truncated while moving: the heading-set check plus byte-identity of untouched entries.
3. Triage turns into fixing items: this milestone changes TODOS.md only.

#### Contract
```text
Audit-Profile: docs-only
Files:
  Modify  TODOS.md
```

#### Step 4.0: M3 log branch merged (`/sole-dev-merge`), install.sh; branch; slice TODOS; dispatch 5 agents
- **Effort:** 1.2 h · **Complexity:** 45% · **Acceptance:** M3 log branch PR MERGED, install.sh exit 0 (recorded); 5 verdict tables in context-log, every row with the four fields. · **Artefacts:** context-log

#### Step 4.1: Spot-check; maintainer approval (HITL)
- **Effort:** 1 h · **Complexity:** 45% · **Acceptance:** ≥10 SPOT-CHECK lines and 5 APPROVED records. · **Artefacts:** context-log

#### Step 4.2: Rewrite TODOS.md; checks
- **Effort:** 0.8 h · **Complexity:** 40% · **Acceptance:** checks (a)–(e) and the count equation hold; milestone gate passes on the branch. · **Artefacts:** TODOS.md

---

### Milestone 5: Release

- **Goal:** a tagged release whose CHANGELOG covers M1–M4.
- **Effort:** 1.4 h · **Complexity:** 45% · **Mode:** HITL · **Gate:** HARD
- **Baseline:** main after M4, CI green
- **TDD-Waiver:** docs-only
- **Critical-Path:** version-pipeline

**Acceptance Criteria:**
- [ ] Step 5.0 takes M4 live (`/sole-dev-merge`, install.sh, main CI success) and merges a branch carrying RELEASE-CHOICE and the M5 GATE APPROVAL; that approval states its scope as `go to cut — <k>/<k> pre-cut criteria verified`, and its title equals the tasks.md Milestone 5 heading exactly.
- [ ] Context-log records `RELEASE-CHOICE level=<major|minor|patch> headline="<text>" evals=<run|skip>` from the maintainer; the provenance line for the `release.sh` call matches it.
- [ ] The M5 HARD-gate approval record is on origin/main before `release.sh` runs (L-087); the working tree is clean including untracked files and `HEAD == origin/main` (`release.sh:40-43`).
- [ ] L-076: the Step 5.0 branch records `DATE-CHECK planned=<date> constants=<none|list>`; immediately before the cut `date +%F` (the form `release.sh:55` uses for the CHANGELOG heading) is re-run (no file write, the tree must stay clean) and must equal it, else stop; the observed value goes into the close-out provenance at Step 5.2.
- [ ] The cut runs with local uv (no uv 0.12.3 shim — revised after the M2 prototype, 2026-12-17: uv 0.12.3 `uv lock` rewrites `revision = 5`→`3`; context-log Step 2.0; commitizen's `pre_bump_hooks` run `uv lock`), and after the `--no-push` cut `uvx --from 'uv==0.12.3' uv lock --check` exits 0: `scripts/release.sh <level> --headline "<text>" --dry-run` exits 0, then the same with `--no-push`; the bump commit's `uv.lock` diff is only the project's own version line and its header is unchanged. If not: stop; the maintainer runs the runbook rollback (`git tag -d v<ver>; git reset --hard origin/main`, which this session may not run) and the cause is fixed first.
- [ ] The maintainer approves the push (recorded at Step 5.2 as `MAIN-PUSH APPROVED <ts>`); then the two publish lines `release.sh` skipped under `--no-push` (`release.sh:96-99`): `git push --follow-tags origin main`, and `gh release create v<ver> --title v<ver> --notes-file <the v<ver> CHANGELOG section>`.
- [ ] `git ls-remote --tags origin v<ver>` and `gh release view v<ver>` succeed; latest main CI concluded success; `scripts/install.sh` exit 0.
- [ ] On `chore/deps-and-hardening-m5-close`: `CRITICAL_PATH_REVIEW — Milestone 5 … — version-pipeline: VERSION`, the retro `aa-ma-impact --milestone 5 --base <main right after the Step 5.0 merge> --head v<ver>` output (`unexplained=0`), `Impact-Explained:` lines for the Contract rows citing the bump commit, the Result Logs and TESTS_VERIFIED; merged via `/sole-dev-merge`.

**Required Artefacts:** CHANGELOG version heading, README line, VERSION, uv.lock, tag, GitHub Release.

**Tests:** release.sh dry-run; main CI after the cut.

**Rollback Strategy:** `docs/runbooks/release.md` rollback (delete tag and release, revert the bump commit); the maintainer approves each outward step.

**Risks:**
1. CHANGELOG Unreleased misses an item: each M1–M4 merge's bullet checked before the dry-run.
2. Evals flaky (`aa-ma-plan/artifact-names`, TODOS): the maintainer decides `--skip-evals` or a re-run.
3. The local uv rewrites the lock header in the bump commit: caught by the `--no-push` diff check (local uv keeps `revision = 5`; a uv 0.12.3 shim would rewrite it to 3 — M2 prototype).

#### Contract
```text
Audit-Profile: infra
Critical-Path: version-pipeline
Files:
  Modify  CHANGELOG.md
  Modify  README.md
  Modify  pyproject.toml
  Modify  VERSION
  Modify  uv.lock
```

#### Step 5.0: M4 go-live; release choice and approval record on a branch, merged (HITL)
- **Effort:** 0.5 h · **Complexity:** 25% · **Acceptance:** RELEASE-CHOICE, `DATE-CHECK planned=<date>` and GATE APPROVAL for Milestone 5 on origin/main. · **Artefacts:** context-log

#### Step 5.1: Date re-check, dry-run, no-push cut with local uv, uv 0.12.3 lock check, approved publish (HITL)
- **Effort:** 0.6 h · **Complexity:** 45% · **Acceptance:** tag and release exist; CI green; install.sh exit 0. · **Artefacts:** release

#### Step 5.2: Close-out branch merged
- **Effort:** 0.3 h · **Complexity:** 20% · **Acceptance:** `chore/deps-and-hardening-m5-close` MERGED; latest main CI concluded success; `git status --porcelain` empty. · **Artefacts:** provenance, tasks

---

## Dependencies & Assumptions

### Dependencies

| Dependency | Class | Notes |
|---|---|---|
| `uv` 0.12.3 via `uvx` | Required | CI's pin; checks every lock change (`lock --check`, `sync --locked`); locking itself uses local uv (M2 prototype) |
| `bats`, `shellcheck`, `pip-audit` (dev group) | Dev-only | suites, CI parity |
| `gh` | Required | PR comments, close #105, sdm.sh |
| `/sole-dev-merge` (`sdm.sh`) | Required | the only route to main |
| Dependabot | Required | rebases on request |
| `scripts/install.sh`, live worktree (ADR-0025) | Required | N.0 routine; go-live after each merge |
| `scripts/release.sh` | Required | M5 |

### Assumptions (verified at planning time unless marked)

1. fastmcp 3.x requires `mcp>=1.24.0,<2.0` and has no `[disk]` extra — PyPI `fastmcp-slim` 3.4.16 requires_dist; `docs/research/deps-and-hardening-fastmcp-3-migration.md`.
2. fastmcp 3.4.10 has no OSV advisory; 3.4.9 has GHSA-7xgj-8392-5q4r; after the upgrade the only advisories in the locked tree (diskcache 5.6.3, fastmcp 2.14.7) are gone — OSV API, querybatch over all 151 locked packages.
3. codemem uses only `FastMCP(name=)`, `server.tool(fn, name=)`, `run(transport="stdio")`; tests use `get_tool`, `get_tools` (once, `test_mcp_server.py:163`), `tool.run().structured_content` — grep; `get_tools` removal in fastmcp's upgrade guide (Context7).
4. fastmcp 2.14.7 runs sync tools inline (`fastmcp/tools/tool.py:382`); 3.x defaults to a worker thread; codemem's cold build is not thread-safe within one process (`journal/lock.py:87-90`, `incremental.py:436-438`) — verified by reading; whether `server.tool(..., run_in_thread=False)` is accepted is UNVERIFIED until prototype (d). [Verified 2026-12-17: accepted for all 16 tools — prototype (d), context-log Step 2.0.]
5. `show_banner=False` also stops the update check (`settings.py:360-386`, `transport.py:246` in 3.4.16) — read in the cached 3.4.16 source. fastmcp 2.14.7 also prints the banner and runs the check by default (`fastmcp/server/server.py:597`, `utilities/cli.py:204,258`), so codemem's stderr carries it today.
6. Dependabot's `ignore` syntax for semver-major — UNVERIFIED; Context7 at Step 2.4. [Verified 2026-12-17 via Context7 `/github/docs`; reference.md M2 facts.]
7. The full suite passes under git-config isolation (4116 passed, 5 skipped at 48bf3c8d) — measured.

## 12. Engineering Standards Declaration

| Theme | Applies | Rationale |
|---|---|---|
| 1 Verification & Truth | yes | M2 is prototype-first with a live stdio round-trip and cold concurrent calls; every planning fact was checked against PyPI, OSV, the code or Context7, and the unverified ones are marked. |
| 2 Development Principles | yes | M1 and M2 commit tests alone before fixes (L-082); option A and inline tool execution are the smallest changes that meet the deadline without new concurrency. |
| 3 Reasoning & Planning | yes | A 13-question grill, two primary-source research files, an A/B approach decision with the maintainer, and a 6-angle verification. |
| 4 Safety & Continuity | yes | Non-breaking dependency swap verified by the existing codemem suites; lessons L-069, L-076, L-081, L-082, L-083 and L-087 shape the gates; a rollback window is stated for M2. |
| 5 Execution Checklist | yes | hook-modification and version-pipeline CRITICAL_PATH_REVIEW, the M2 PROTOTYPE line, TESTS_VERIFIED and IMPACT_VERIFIED are HARD. |
| 6 Sync & Commit Discipline | yes | Per-sub-step Result Logs, signed commits, one branch per milestone, a log branch for M3 and M5 so no record lands on a Dependabot branch or a dirty main, HARD gates on M2 and M5. |

## 13. Architecture View

### Component view
```mermaid
flowchart LR
  n1g79hvc["claude-code/codemem/mcp/server.py"]
  nzrc6bq["packages/codemem-mcp/src/codemem/__init__.py"]
  n12ip3u5["packages/codemem-mcp/src/codemem/mcp_tools/__init__.py"]
  n43tqi["packages/codemem-mcp/src/codemem/paths.py"]
  nqxncj["src/aa_ma/__init__.py"]
  n1o3m0ll["src/aa_ma/enforce.py"]
  nxzfv6g["src/aa_ma/gate.py"]
  n1kesimv["src/aa_ma/gitutil.py"]
  n16alvok["src/aa_ma/grammar.py"]
  n1t3wh9y["src/aa_ma/safe_write.py"]
  n8alzuw["src/aa_ma/sync.py"]
  n1g79hvc -->|"@import"| nzrc6bq
  n1g79hvc -->|"@call"| n12ip3u5
  n1g79hvc -->|"@import"| n12ip3u5
  n1g79hvc -->|"@call"| n43tqi
  n1g79hvc -->|"@import"| n43tqi
  n8alzuw -->|"@import"| nqxncj
  n8alzuw -->|"@call"| n1o3m0ll
  n8alzuw -->|"@import"| n1o3m0ll
  n8alzuw -->|"@call"| nxzfv6g
  n8alzuw -->|"@import"| nxzfv6g
  n8alzuw -->|"@call"| n1kesimv
  n8alzuw -->|"@import"| n1kesimv
  n8alzuw -->|"@call"| n16alvok
  n8alzuw -->|"@import"| n16alvok
  n8alzuw -->|"@call"| n1t3wh9y
  n8alzuw -->|"@import"| n1t3wh9y
  HK["claude-code/hooks/security-static-check.sh"]
  n8alzuw -->|will run, from CLAUDE_HOME hooks/lib| HK
  PT["claude-code/skills/sole-dev-merge/scripts/private_terms.py"]
  SDM["claude-code/skills/sole-dev-merge/scripts/sdm.sh"] -->|runs| PT
  CF["tests/conftest.py"] -->|will isolate git config for| TS["tests/test_sync.py"]
  CF -->|will isolate git config for| GI["tests/test_git_isolation.py (new)"]
  TS -->|tests| n8alzuw
  PTH["tests/skills/test_private_terms_helper.py"] -->|tests| PT
  CP["packages/codemem-mcp/pyproject.toml"] -->|pins fastmcp 3.4.10 to 4 for| n1g79hvc
  LK["uv.lock"] -->|locks| CP
  TM["tests/codemem/test_mcp_server.py"] -->|tests| n1g79hvc
  TI["tests/codemem/test_mcp_server_integration.py"] -->|tests| n1g79hvc
  TX["tests/codemem/test_x2_envelope.py"] -->|tests| n1g79hvc
  TF["tests/codemem/test_fastmcp3_upgrade.py (new)"] -->|reads| LK
  TF -->|runs over stdio| n1g79hvc
  TF -->|compares with| TLC["tests/codemem/fixtures/tools_list_contract.json (new)"]
  PAI[".pip-audit-ignore"] -->|read by| TDA["tests/security/test_deps_audit.py"]
  DB[".github/dependabot.yml"] -->|proposes bumps to| LK
  WF[".github/workflows/security.yml"] -->|audits| LK
  PP["pyproject.toml"] -->|declares deps for| LK
  TD["TODOS.md"] -->|tracks follow-ups for| n8alzuw
  RS["scripts/release.sh"] -->|will bump| VER["VERSION"]
  RS -->|will date| CL["CHANGELOG.md"]
  RS -->|will re-lock| LK
  RS -->|will add a line to| RD["README.md"]
  R1["docs/research/deps-and-hardening-fastmcp-3-migration.md (new)"] -->|evidence for| CP
  R2["docs/research/deps-and-hardening-mcp-sdk-2-server.md (new)"] -->|evidence for option B in| TD
```

### Flow view
```mermaid
sequenceDiagram
  participant B as Milestone branch
  participant P as prototype/fastmcp-3
  participant G as Milestone gate
  participant M as main
  participant W as Live worktree
  participant D as Dependabot worktrees
  B->>B: M1 tests alone by hand, then fixes via aa-ma-sync, suite with and without global git config
  B->>G: tests, impact, hook-modification review
  G->>M: sole-dev-merge
  M->>W: install.sh
  M->>P: M2 prototype, lock (local uv, uv 0.12.3 check), stdio round-trip, cold concurrent calls
  P->>B: verdict, then tests, pin, inline tools, no banner
  B->>G: HARD gate approval, deps audit with no ignores
  G->>M: sole-dev-merge, close PR 105
  M->>W: install.sh, initialize check
  M->>D: M3 rebase one at a time, records on the log branch
  D->>M: sdm.sh finish per PR from its worktree
  M->>B: M4 triage, spot-checks, approval, TODOS rewrite
  B->>M: sole-dev-merge
  M->>M: M5 release.sh no-push, lock check, approved push
  M->>W: install.sh
```

### Milestone graph

```mermaid
flowchart LR
  M1("Milestone 1: Three silent-failure fixes (sync hook path, test git-config isolation, BOM)")
  M2("Milestone 2: codemem on fastmcp 3.x; all three audit ignores removed")
  M3("Milestone 3: Dependabot merges")
  M4("Milestone 4: TODOS.md triage")
  M5("Milestone 5: Release")
  M1 --> M2
  M2 --> M3
  M3 --> M4
  M4 --> M5
```

## Next Action

**Do this first:** Step 1.0: `git switch main && git pull --ff-only`, `scripts/install.sh`, `git switch -c fix/deps-and-hardening-m1`, commit the AA-MA artefacts and the two research files, run `uv run pytest -q` as-is and with `GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1`, and record `BASELINE` in provenance.
**Update:** TASKS (Step 1.0 Result Log) and PROVENANCE.

## AA-MA File Mapping

| File | Holds |
|---|---|
| plan.md | this plan |
| reference.md | pins, versions, advisory IDs, paths, research file links |
| context-log.md | grill decisions, A/B decision, prototype measurements, triage tables, spot-checks, approvals, release choice |
| tasks.md | HTP with Status/Mode/Result Log per step |
| provenance.log | BASELINE, PROTOTYPE, DIFF-CHECK, DATE-CHECK, CRITICAL_PATH_REVIEW, TESTS_VERIFIED, IMPACT_VERIFIED, merges |
| verification.md | Phase 4.5 report |
