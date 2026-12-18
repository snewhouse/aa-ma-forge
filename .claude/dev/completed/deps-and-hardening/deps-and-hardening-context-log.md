<!-- ARCHIVED: 2026-12-18 13:54 -->
<!-- Plan: deps-and-hardening - COMPLETE -->
<!-- Total Milestones: 5 | Duration: 2026-12-17 to 2026-12-18 -->

# deps-and-hardening Context Log

## [2026-12-17] Initial Context

**Feature Request:** From the backlog review at main 48bf3c8d: (1) the fastmcp 3.x migration together with Dependabot #105; (2) one PR fixing the aa-ma-sync hook path, test git-config isolation and the private-terms BOM; (3) a TODOS cleanup; (4) the low-risk Dependabot merges. Run the full /aa-ma-plan with /rigor rules.

**Key Decisions (grill, with-docs mode, 13 questions, maintainer's answers):**
- Q1 Order: bugs first (M1), then fastmcp (M2), Dependabot (M3), TODOS (M4) — M1's git-config isolation gives M2 a CI-equal local baseline.
- Q2 Pins: fastmcp `>=3.2,<4` (raised to `>=3.4.10` by research: GHSA-7xgj-8392-5q4r); mcp follows fastmcp; close #105 + Dependabot ignore if mcp 2.x is not allowed (it is not).
- Q3 #105: own branch `deps/fastmcp-3`, close #105 as superseded.
- Q4 diskcache ignore: remove the dependency if possible, else renew 90 days (it leaves the tree with fastmcp 3).
- Q5 Dependabot: `@dependabot rebase` + `sdm.sh finish` per PR; #104 gated on ruff + full suite.
- Q6 TODOS: full triage. Q11: 5 read-only agents + maintainer approval per slice. Q12: closed entries move to Completed with evidence, format kept.
- Q7 Release: M5, HARD gate.
- Q8 Git isolation: conftest-level, pytest only (bats → TODOS). Q9 hook path: `hooks/lib/` only. Q10 task name `deps-and-hardening`. Q13 Prototype-Required: YES for M2.
- Approach (brainstorm): A = fastmcp 3.4.10+ chosen over B = drop fastmcp for the official mcp 2.3.0 `MCPServer` (B researched: works, needs `add_tool`, `dict[str, Any]` returns and test rewrites; recorded as a TODOS entry in M4).
- Engineering standards: all six themes apply.

**Decisions from verification (Phase 4.5, automated, 2 revise loops):**
- Tools register with `run_in_thread=False` (keeps fastmcp 2.x inline execution; codemem's cold build is not thread-safe within one process). Fallback if rejected: a process-local `threading.Lock` around `_build_if_missing`.
- Go-live of milestone N happens at Step (N+1).0; M3 records on a log branch, Dependabot branches merged from separate worktrees; M5 close-out branch.
- Fence 4 for M3/M5: retro `aa-ma-impact --base --head` plus `Impact-Explained:` lines.
- Git isolation in `pytest_configure`, not an autouse fixture (module-scoped fixtures run git).
- Dependabot ignores semver-major for both mcp and fastmcp.
- M5 cut runs with a uv 0.12.3 shim and `--no-push`; the maintainer approves the publish and owns any rollback. [Superseded 2026-12-17 by the M2 prototype: no uv 0.12.3 shim — local uv, then uv 0.12.3 `lock --check`; see Step 2.0 below.]
- `README.md` of codemem does not cite the ignores (checked); ADR-0022:73 stays as a frozen record.

**Research Findings:**
- docs/research/deps-and-hardening-fastmcp-3-migration.md — fastmcp 3.x keeps `FastMCP(name=)`, `server.tool(fn, name=)`, `run(transport=)`; `get_tools()` → `list_tools()` (list); mcp `<2`; no diskcache; fixes PYSEC-2026-2475/2476 in 3.2.0.
- docs/research/deps-and-hardening-mcp-sdk-2-server.md — option B feasible (stdio round-trip with structured output measured).
- Context7 (/prefecthq/fastmcp): upgrade guide confirms `get_tools` removal, `run_in_thread` default, `show_banner`.
- Measured during verification: MCP contract identical across 2.14.7/3.4.10/3.4.16 except `additionalProperties: false`; full suite green under git isolation; PyPI feed misses PYSEC-2026-338.

**Skill assessment (Theme 3):** grill-with-docs/grilling (scope), superpowers:brainstorming (approach), aa-ma-research (2 researchers), writing-plans, plan-verification (6 angles + 2 re-verify loops); execution will use prototype (M2), impact-analysis, sole-dev-merge, python-quality-gates.

**Remaining Questions:**
- Whether Dependabot's uv support edits workspace-member pins (`packages/codemem-mcp/pyproject.toml`) — observed during M3.
- The user had one more item to add to the plan but could not recall it (2026-12-17); add it if it resurfaces.

## [2026-12-17] Milestone 1 §6.6 review decisions

- Reviews (reuse, quality, efficiency): 0 CRITICAL, 4 WARNING, 15 INFO. The maintainer chose "Fix now".
- Fixed: U+FEFF had been written as an invisible literal in code and test (the Edit tool decodes `\ufeff`); now an escape, and removed anywhere in a line (a trailing mark also hid a term — RED f72646db). `repo` fixture installs the stub through `_claude_home_with_hook`. conftest uses `GIT_CONFIG_GLOBAL=os.devnull` (repo convention; no shared writable file). Comment fixes in sync.py.
- Acknowledged: the security hook scans unstaged and untracked `.py` too (not only what `aa-ma-sync` commits), so a stray flagged file blocks every sync and >250 untracked `.py` refuses it; changing that is a hook-contract decision → TODOS entry in M4. The plan-named tests stay (one overlaps the fixture; one name is narrower than its two assertions).
- Lesson candidate: Edit/Write tool parameters turn `\uXXXX` into the literal character; write escape sequences in source through a script.

## [2026-12-17] Milestone Completion: Milestone 1: Three silent-failure fixes (sync hook path, test git-config isolation, BOM)
- Status: COMPLETE (pending the maintainer's approval at §7.3; merge at Step 2.0)
- Key outcome: aa-ma-sync now runs the installed security hook from hooks/lib/; the suite is isolated from the developer's git config (local = CI); private-terms tolerates U+FEFF anywhere in a line.
- Artifacts: src/aa_ma/sync.py, tests/conftest.py, claude-code/skills/sole-dev-merge/scripts/private_terms.py, tests/test_sync.py, tests/test_git_isolation.py (new), tests/skills/test_private_terms_helper.py, CHANGELOG.md, docs/research/deps-and-hardening-*.md, impl-review.md.
- Tests: 4124 passed as-is and isolated; sdm bats 190/190; fences diagram/tests/impact PASS; §6.8 PASS WITH WARNINGS (0 CRITICAL).

- Count note: the planning-time "4116 passed, 5 skipped" (reference, plan M1 Baseline) came from a verification agent running `pytest tests --ignore=tests/perf` under isolation; BASELINE uses the default `uv run pytest` (4120 passed, 2 skipped at 89b5f73b). Different selections, not a regression.

_This log will be updated via context compaction as the task progresses._

## [2026-12-17] Step 2.0 — M1 go-live and fastmcp-3 prototype (a)–(e)

**M1 go-live:** PR #129 (`fix/deps-and-hardening-m1`) MERGED 2026-12-17T13:29:21Z; main d32733ba CI: Security Scanning success (run 50064163053), CodeQL success (50064161438); `scripts/install.sh` exit 0 (82 symlinks; live worktree at d32733ba). Branch `deps/fastmcp-3` cut from d32733ba.

**Prototype:** worktree `../aa-ma-forge-proto`, branch `prototype/fastmcp-3` (local, never merged), commit 8cf5ff50: pin `fastmcp>=3.4.10,<4`, re-lock, spike `claude-code/codemem/mcp/spike_fastmcp3.py` + run outputs. server.py unchanged in the prototype; the spike patches `FastMCP.tool` to inject `run_in_thread=False`.

- **(e) versions:** `fastmcp=3.4.16 fastmcp-slim=3.4.16 mcp=1.30.0 py=3.13.5` (the re-lock resolves the newest 3.x).
- **(a) tests/codemem on 3.4.16, server unchanged:** `1 failed, 1200 passed, 1 skipped, 2 deselected` — the one failure is `test_mcp_server.py:163` `AttributeError: 'FastMCP' object has no attribute 'get_tools'` (planned). `test_mcp_server_integration.py` and `test_x2_envelope.py` pass unchanged: `get_tool`/`tool.run`/`structured_content` are unchanged in 3.4.16.
- **(b) stdio round-trip through `.mcp.json`'s command** (`uv --directory <dir> run python claude-code/codemem/mcp/server.py`, `CODEMEM_REPO_ROOT=<dir>`): proto serverInfo `codemem 3.4.16`, main `codemem 2.14.7`; `proto tools=16 main tools=16 same=True`. Banner: default run prints it (box-drawing, "FastMCP") on both; with `run(transport="stdio", show_banner=False)` stderr is 162 chars, box-drawing=False, 'FastMCP' absent, only `INFO Starting MCP server 'codemem' with transport 'stdio'`.
- **(c) concurrency harness** (tmp git repo with one committed `.py`, empty `XDG_CACHE_HOME`, `asyncio.gather` of n `search_symbols` calls via `get_tool(...).run`, then a third call; 5 repeats each):
  - default `run_in_thread=True`, cold, n=2: **0/5 ok** — `build failed: OperationalError: disk I/O error` / `FileNotFoundError` (also one `UntrustedIndex` warning); n=8: 0/5 ok. Third call afterwards: no error, `stale=False` (self-heals, but the concurrent calls return errors).
  - default, warm, n=2 and n=8: 5/5 ok.
  - `run_in_thread=False`, cold and warm, n=2 and n=8: **5/5 ok each** (40/40), third call `stale=False`, matches=1.
- **(d)** `server.tool(fn, name=..., run_in_thread=False)` accepted: 16 tools registered, `run_in_thread` values `{False}`. Risk 1's fallback (threading.Lock in `mcp_tools/__init__.py`) is not needed; the Contract stays as planned.
- **VERDICT: YES** — `b=True d=True inline-concurrency-all-ok=True default-thread-concurrency-all-ok=False` (the default thread mode reproduces the cold-build race; `run_in_thread=False` removes it).

**Findings that change the plan (verdict-changes-plan: YES):**
1. **Lock recipe.** `uvx --from 'uv==0.12.3' uv lock --upgrade-package fastmcp` rewrites the header `revision = 5` → `3` (main has carried `revision = 5` since 01acbcea, 2026-10-27, and CI's uv 0.12.3 accepts it). Local uv 0.13.10 `uv lock --upgrade-package fastmcp` gives a byte-identical body and keeps the header; `uvx --from 'uv==0.12.3' uv lock --check` rc 0 and `uv sync --locked` rc 0. Step 2.2 therefore locks with local uv and proves CI-compatibility with uv 0.12.3 `lock --check` + `sync --locked`; the header-unchanged criterion stays. This narrows L-069 (the rule assumed the lock header matched CI's uv's own revision).
2. **Harness wording.** `search_symbols` always returns an `error` key (None on success), so "both results carry no `error` key" can never hold; the test asserts `error` is None (falsy) instead.
3. **Package diff:** 22 packages added/removed/updated, all in `uv tree --universal --package fastmcp` on main or the branch (async-timeout via redis, tzdata marker-gated); `uv tree` on the branch has no diskcache/pydocket/fakeredis.
4. **Impact-Explained** for the two conditional Contract rows (integration, x2-envelope): unchanged, API holds.

**Maintainer decision (2026-12-17, Step 2.0 HITL):** verdict accepted; the three plan changes above adopted (lock with local uv + uv 0.12.3 `lock --check`/`sync --locked`, header kept; concurrency test asserts `error` is None; Impact-Explained for the integration and x2-envelope rows). Prototype worktree removed; local branch `prototype/fastmcp-3` (8cf5ff50) kept, never pushed or merged. Angle-3 plan-verification check on the delta dispatched before Step 2.2.

## [2026-12-17] Step 2.4 decisions
- PYSEC grep: the plan's exclusion list omits `.claude/dev/active/` (it excludes `.claude/dev/completed`, where these records go at archive); the two hits there (reference.md deadline fact, context-log research summary) are history and stay. With `':!.claude/dev/active'` added the grep prints nothing. CHANGELOG and the test docstring cite the GHSA aliases instead of the PYSEC IDs.
- Local pip-audit runs on /usr/bin/python3 (3.14.4) with the locked pip-audit 2.10.1, because the uv-managed CPython lacks `venv` (environmental, pre-existing; reference.md M2 facts).
- No workflow change: an empty `.pip-audit-ignore` gives an empty `--ignore-vuln` list in the deps job (verified with the job's own loop under `bash -eo pipefail`).

## [2026-12-17] Milestone 2 §6.6 review decisions
- Reviews (reuse, quality, efficiency): 0 CRITICAL, 7 WARNING, 14 INFO. The maintainer chose "Fix now".
- Fixed (950f2939, tests only): stdio child env drops `FASTMCP_*` and `CODEMEM_DB`, `cwd` = tmp repo; `asyncio.wait_for` 60 s per stdio session; deterministic `run_in_thread is False` check on every tool; index holds `spike_target`; error dict is the input rejection. Each new guard was seen failing against a temporarily reverted server.py (banner with `FASTMCP_SHOW_SERVER_BANNER=false`; run_in_thread). `MIN_FASTMCP` comment on its own line.
- Declined: `packaging.version` (packaging is only transitive in the lock; a test would rely on an undeclared dependency). Merging the banner and contract stdio tests (saves ~0.9 s; kept separate for clear failures).
- Correction to the quality review: the cold-concurrency test is not vacuous under threads — it failed at Step 2.2 and 10/10 in the prototype; the attribute check makes the guard deterministic.
- **Criterion deviation (maintainer decision):** server.py gains a 4-line `# why:` comment above the registration loop (inline execution, the thread-unsafe cold build, the ping/cancel cost). The criterion "git diff main -- server.py touches only the server.tool( calls and the run( line" no longer holds literally; the code change is still those three lines.
- Deferred → TODOS (M4): the server.py loader is copied in 4 test files (test_mcp_server, _integration, test_doc_counts, test_fastmcp3_upgrade); lift one into tests/codemem/conftest.py. Also note for M4: fastmcp 3 rejects `timeout=` together with `run_in_thread=False`.
- §6.7 fence 2 observation: after §6.0 `CODE_INTEL_REFRESH` reported codemem at 996463e0, `aa-ma-lint-views` still returned `index-unknown=16` ("6 file(s) changed since indexing", M1 files). A full `uv run codemem build` (1.3 s) cleared it: edges=16 checked=16 phantom=0. Refresh and lint disagree on what "indexed" means → TODOS candidate (M4).

## [2026-12-17] GATE APPROVAL: Milestone 2: codemem on fastmcp 3.x; all three audit ignores removed
- Gate: HARD
- Approved by: Ste (AskUserQuestion, 2026-12-17)
- Criteria verified: 11/11 checkable before approval (this approval is the 12th)
- Evidence: TESTS_VERIFIED passed=4129 (re-run after 4a676c4d); IMPACT_VERIFIED changed=7 predicted=12 unexplained=0; DIAGRAM_VERIFIED edges=16 phantom=0; PROTOTYPE YES verdict-changes-plan YES (Angle 3 PASS WITH WARNINGS, applied a9a2665e); CRITICAL_PATH_REVIEW hook-modification (.github/dependabot.yml); OSV new-lock packages=137 vulns=0; §6.6 21 findings fixed/deferred; §6.8 PASS_WITH_WARNINGS (0 CRITICAL, 1 WARNING fixed 4a676c4d)
- Accepted as is: server.py carries a 4-line why-comment beyond the tool/run lines (maintainer decision at §6.6); the PYSEC grep excludes .claude/dev/active (plan records); fastmcp 3.4.16 kept although uploaded 2026-12-15, inside Dependabot's 7-day cooldown (hashed, PyPI, known publisher; pip-audit and OSV clean); server.py loader DRY and the refresh/lint index mismatch go to M4 TODOS
- Decision: APPROVED

## [2026-12-17] Milestone Completion: Milestone 2: codemem on fastmcp 3.x; all three audit ignores removed
- Status: COMPLETE (approved by the maintainer at §7.3, 2026-12-17; merge at Step 3.0)
- Key outcome: codemem's MCP server runs on fastmcp 3.4.16 with tools still run one at a time and no banner; the lock no longer contains diskcache, and pip-audit passes with no ignores.
- Artifacts: packages/codemem-mcp/pyproject.toml, uv.lock, claude-code/codemem/mcp/server.py, tests/codemem/test_mcp_server.py, tests/codemem/test_fastmcp3_upgrade.py (new), tests/codemem/fixtures/tools_list_contract.json (new), .pip-audit-ignore, .github/dependabot.yml, CHANGELOG.md, impl-review.md (M2 section); prototype on local branch prototype/fastmcp-3 (8cf5ff50).
- Tests: full suite 4129 passed / 0 failed; tests/codemem 1206 passed; fences diagram/tests/impact pass; §6.8 PASS WITH WARNINGS.
- Lesson candidates (need the maintainer's approval via /extract-lessons): L-069 narrowing (lock with local uv, prove with CI's uv `lock --check`); aa-ma-sync refuses Result Logs containing gate tokens (already in reference, M1).

## [2026-12-17] Step 3.0 — M2 go-live and M3 scope
- **M2 go-live:** PR #130 (`deps/fastmcp-3`) MERGED by `sdm.sh finish 130` (rebase) → main a3ee7fd0 (the first `finish` aborted on a GitHub HTTP 503 before any merge; re-run of check/ship/finish at the same HEAD succeeded). Main CI on a3ee7fd0: Security Scanning success incl. `Dependency audit (pip-audit)` with an empty ignore list (run 50089528679), CodeQL success. `scripts/install.sh` run by the maintainer (exit 0; live worktree → a3ee7fd0). Live `initialize` piped to `uv --directory ~/.local/share/codemem-plugin-wt run python claude-code/codemem/mcp/server.py` → `serverInfo {'name': 'codemem', 'version': '3.4.16'}`; stderr carries no banner.
- **Dependabot uv run failed on a3ee7fd0 (pre-existing):** Dependabot runs `uv lock --upgrade-package codemem-mcp==0.1.0` (the workspace member) → `No solution … split (python_full_version >= '3.14' and sys_platform == 'win32') — cause: your workspace requires codemem-mcp`. Reproduced identically on d32733ba (before M2) and a3ee7fd0 with uv 0.13.7 (Dependabot's version). The job carries on with other packages. This answers the plan's open question: Dependabot's uv support does try to update the workspace member. → TODOS candidate (M4): a `uv` ignore entry for `codemem-mcp` in dependabot.yml.
- **#105:** Dependabot closed it itself at 15:32 ("mcp is no longer being updated", the new ignore rule). The maintainer approved a comment naming #130; posted (issuecomment-7812162863); `gh pr view 105 --json state` → CLOSED.
- **Scope (maintainer, Step 3.0 HITL):** #108 was superseded by #132 (hypothesis 6.170.14 → 6.170.40) — #132 takes its place. #131 (textual 0.89.1 → 8.2.8, pin `<1.0` → `<9.0`, a 7-major TUI framework jump) is out of M3: left open; TODOS entry in M4 for a planned textual migration. Merge order: #102, #103, #106, #107, #132, then #104's gate.
- **Validator pre-M3 (WARN) decisions:** retro-impact base pinned to a3ee7fd0 (main tip right after the Step 3.0 go-live merge, before Step 3.1); the first DIFF-CHECK (#102, written at 3.0) counts toward Step 3.1's five; if #104 takes the `deps/ruff-0.17` fallback with `src/`/`packages/`/`scripts/` lint fixes, record a `refactor` TDD-Waiver note for that change.

## [2026-12-17] Step 3.1 — Dependabot does not act on the uv PRs; own branch (maintainer)
- github_actions PRs: `@dependabot rebase` got no response twice (25 min on #102, 8 min on #103); `@dependabot recreate` worked on both (new heads within ~6–15 min). #102 and #103 merged via `sdm.sh finish` (STATUS: OK), main 8f8c160f.
- uv PRs: on #106 (griffe) neither `rebase` (4 min) nor `recreate` (35 min) produced a job or a new head; the branch stays 249 commits behind main. A targeted uv job last ran on 2026-12-16 ("uv in / for commitizen"); the full uv job on a3ee7fd0 failed on the workspace member (Step 3.0 entry). Cause of the silence not confirmed.
- **Decision (maintainer):** apply plan Risk 2 to the three small uv bumps together: close #106, #107, #132 with a comment after the replacement merges; bump griffe 2.3.2→2.4.1 (exact pin + its comment), commitizen 4.19.1→4.20.1 and hypothesis 6.170.14→6.170.40 (lock only; range pins) on `deps/dev-bumps` from main, locked with local uv and proven with uv 0.12.3 `lock --check` + `sync --locked`, header unchanged, full suite; merged via `/sole-dev-merge`. Release dates (PyPI first upload): griffe 2.4.1 2026-10-22, commitizen 4.20.1 2026-11-24, hypothesis 6.170.40 2026-12-10 — all outside the 7-day cooldown. #104 (ruff 0.17.6) then goes through its gate the same way on `deps/ruff-0.17`.

## [2026-12-17] Step 3.2 — #104 ruff gate findings and decision
- Gate run on `deps/ruff-0.17` (from main 2fda0b4a, ruff 0.15.9 → 0.17.6, lock only; header unchanged; uv 0.12.3 lock --check/sync --locked rc 0): `ruff check --force-exclude .` 447 errors; `ruff format --check --force-exclude .` 76 files; `--isolated --select S` pass.
- Baseline on the same tree with ruff 0.15.9: 177 errors, 63 .py files unformatted — **the plan's gate ("all exit 0") fails on main with either version** (CI lints only touched files, ADR-0018 / D8).
- Cause (ruff changelog via Context7 /astral-sh/ruff 0.17.6: 0.15.2 preview "expands the default rule set to 412 rules, up from 59"; old defaults via `select = ["E4","E7","E9","F"]`): both versions lint the same 291 files; with `--select E4,E7,E9,F` they report the same 24 findings. Formatter: the same 63 .py files; the 13 extra are .md (0.17 formats Python code blocks in Markdown; the pre-commit hooks pass `types: [python]` only, so no gate sees them).
- New findings: 270 across 135 files (I001 93, FURB167 46, PLW1510 45, RUF059 12, …); those files carry 112 pre-existing findings (mostly D10x/D2xx docstrings, 8 C901) and 41 of them are unformatted — CI's touched-files job enforces all of it once a file is edited.
- **Decision (maintainer): adopt the expanded rule set now**, one behaviour-preserving PR on `deps/ruff-0.17` (TDD-Waiver: refactor — the full suite stays green): safe auto-fixes limited to the 135 files; explicit `check=False` for PLW1510; docstrings for the pre-existing D findings; a named `noqa` + `# why:` where a fix would change behaviour and for the 8 pre-existing C901; `ruff format` on the touched files; regen of generated docs (L-084); C1/C2 review; close #104 with a comment. Gate redefined: every touched file passes `ruff check` + `ruff format --check` (CI's rule), no new 0.17 finding anywhere, S passes, full pytest; the 65 pre-existing findings in untouched files stay main's existing debt.

## [2026-12-18] Step 3.2 follow-ups and M3 boundary notes
- **CodeQL (high, py/bad-tag-filter)** on tests/render/test_explorer_fixture.py:166: a pre-existing test regex entered the PR diff through the FURB167 rename (re.S → re.DOTALL). Maintainer chose "Fix the test": `re.IGNORECASE` added; the test still asserts exactly one inline script.
- **EXE001 on WSL:** CI failed on two bench scripts with a shebang but mode 100644; ruff skips EXE rules on WSL, so the local run passed. Both made 100755 (like their siblings); EXE001/EXE002 checked by hand across the changed files. → lesson/TODOS candidate (M4): EXE rules are invisible locally on WSL.
- **sdm.sh check used PATH's ruff (conda env, 0.15.4)**: its `ruff check --fix` (RUF100) stripped 6 valid 0.17-only suppressions; the maintainer chose "Discard + re-run" with the worktree `.venv/bin` first on PATH. The edit hook (`ruff-format.sh`) had the same effect from the plugin worktree's ruff 0.15.9 until main moved to 0.17. → TODOS (M4): sdm.sh should run the repo's locked ruff; raise the pyproject floor `ruff>=0.4` (future-proofing §6.8 WARNINGs).
- **Privacy:** the pre-push scan found the maintainer's e-mail as test data in tests/codemem/test_schema_v2.py (4 lines, on main since 750d3983). The unpushed commit was rewritten to use an address built at runtime (L-085). Main's history still holds the old lines; removing them needs a force-push to main, which was not done.
- **Generated docs:** `scripts/regen-generated.sh` ran on deps/ruff-0.17; its diff was stamp-only (4 docs/architecture files), so nothing was committed (L-084).
- **Log branch:** cut from a3ee7fd0 (the retro-impact base) and rebased onto main 16c12be8 before the boundary so the fences test the merged code; no AA-MA record cited a pre-rebase SHA. M3's non-breaking evidence is the RETRO line (provenance), not the branch's own IMPACT_VERIFIED (changed=0, as the plan's Branching section expects).
- **Count correction:** the RETRO provenance line says "137 Impact-Explained lines"; tasks.md carries 139 (136 for PR #134 incl. one co-change partner, plus test_deps_audit, security.yml, pyproject.toml).

## [2026-12-18] Milestone Completion: Milestone 3: Dependabot merges
- Status: COMPLETE (approved by the maintainer at §7.3, 2026-12-18; the log branch merges at Step 4.0)
- Key outcome: all approved dependency updates are on main (setup-uv 10.4.2, setup-node 7.2.0, griffe 2.4.1, commitizen 4.20.1, hypothesis 6.170.40, ruff 0.17.6 with its expanded rule set adopted); the stale Dependabot PRs are closed with comments; #131 (textual 8.x) stays open by decision.
- Artifacts: PRs #102, #103, #133, #134; tasks.md Impact-Explained lines; plan.md M3 Contract API-Break lines; impl-review.md (M3 section).
- Tests: main CI green at 16c12be8; full suite 4129 passed on the rebased log branch; bats 1019/1019 on the ruff branch.
- Carried to M4 (TODOS): Dependabot uv job fails on the workspace member (ignore codemem-mcp); Dependabot ignores rebase/recreate for uv PRs; sdm.sh runs PATH's ruff; pyproject ruff floor; EXE rules silent on WSL; textual 8.x migration (#131); test_git_mining weak test; test_bench_harness slow test fails under an empty XDG cache; logging-and-comments "verified on ruff 0.15.4" text.

- §7.3 decision (maintainer, 2026-12-18): the two §6.8 tooling WARNINGs (pyproject `ruff>=0.4` floor; sdm.sh runs PATH's ruff) go to the M4 TODOS triage, not a separate PR now.

## [2026-12-18] Step 4.0 — M3 go-live, branch, triage dispatch
- **M3 log branch merged:** PR #135 (`chore/deps-and-hardening-m3-log`, records only) via `/sole-dev-merge` — C1 0 CRITICAL/HIGH (2 LOW, fixed below), C2 clean (1 LOW) — `sdm.sh finish 135` STATUS: OK → main 97c374fd; main CI Security Scanning + CodeQL success. `scripts/install.sh` exit 0 (live worktree → 97c374fd); the plugin worktree venv synced (`uv sync --locked`), so the ruff-format edit hook now runs ruff 0.17.6.
- **Pre-merge SHAs → main** (rebase merges rewrite them; for readers of provenance): M1 MILESTONE COMPLETE 4386ebdb → 3a262a28; M2 MILESTONE COMPLETE 52cbaf75 → 561ffff8; M2 CODE_INTEL_REFRESH 996463e0 → 7c61e7e8; M3 CODE_INTEL_REFRESH b0556e47 → f090d6c7; M3 MILESTONE COMPLETE a9ac7b29 → 4dcea60e.
- **Branch:** `docs/deps-and-hardening-m4-todos` from main 97c374fd. TODOS.md unchanged since 48bf3c8d (`git diff --quiet 48bf3c8d..origin/main -- TODOS.md`): 5 `##` sections, 126 `###` entries (107 open-side, 19 under `## Completed`), no duplicate headings.
- **Triage:** 5 read-only agents, contiguous slices of the 107 open-side entries (22/22/21/21/21; TODOS lines 5-104, 105-330, 331-511, 512-718, 719-876), brief: verdict, evidence (`path:line` or a 7+ char sha), proposed priority, reason, plus an `overlaps` column against the 18 items M1–M3 carried here.
- **Validator pre-M4 (WARN) decisions:** the carried-item list (18, beyond criterion (d)'s 4) becomes a sixth table "new entries" with proposed priorities for the maintainer's approval at Step 4.1 (W1/W2); edits to existing entries (PARTLY-FIXED body updates, the blast_radius fixture note) go into the approved tables as CHANGE rows, so (e)'s byte-identity applies only to entries with no approved change (W3); (d)'s "fixed items" = the fastmcp 3.x migration entry plus any entry the agents tie to M1–M3 fixes (W4); the carried "weak test" item is tests/codemem/test_git_mining.py::test_repo_root_rejects_outside_path (passes on an unmigrated-DB sqlite3.OperationalError, never reaching the git reject it names) (W7).

## [2026-12-18] Step 4.0 — Triage verdict tables (5 agents, read at origin/main 97c374fd)
- **Totals (107 open-side entries):** OPEN 64, PARTLY-FIXED 27, DONE 15, OBSOLETE 1. Priority changes proposed: 11 P2→P3 (slice 1 #11 #14; slice 2 #4 #6 #21; slice 3 #9 #10 #11 #14; slice 4 #4 #10), no upgrades. Unverified until the Step 4.1 spot-checks; nothing changes in TODOS.md before the 5 APPROVED records.
- **Cross-slice notes:** 8cfbf9af (this plan, M1) closes slice 1 #12, #17, the autocrlf part of #2 and the BOM part of #11. Slice 4 #4 (fastmcp 3.x) is PARTLY-FIXED by 1e194b7d; its residual is the watchfiles floor (carried item), so it is reworded rather than duplicated. Triggers met but work not started: slice 4 #6, #7, #8.

### Slice 1 (TODOS lines 5-104, 22 entries)
| # | heading | verdict | evidence | priority | reason |
|---|---|---|---|---|---|
| 1 | P1 backlog: revisit at a later session (parked 2026-11-11) | PARTLY-FIXED | 5e913f39; packages/codemem-mcp/src/codemem/analysis/git_mining.py:118 | P1 same | pointer list stale: item 1 done (residual = #19); 4 P1s still open |
| 2 | PR #127 review notes: tracked CLAUDE.md (2026-12-16) | PARTLY-FIXED | tests/conftest.py:29-30 (8cfbf9af); tests/test_doc_counts.py:3; CLAUDE.md:27 | P3 same | autocrlf done; docstring personal detail + aa-ma-sync missing from CLAUDE.md open |
| 3 | PR #125 round-2 review notes and the ignored CLAUDE.md (2026-12-16) | PARTLY-FIXED | .gitignore:1; scripts/check_ai_trailers.py:29,40,43 | P3 same | CLAUDE.md question resolved; check_ai_trailers LOWs open |
| 4 | Follow-ups from the AI-trailer and Tier 2 PR review (2026-12-16) | OPEN | scripts/check_codemem_doc_drift.py:230; .github/workflows/security.yml:186 | P3 same | MEDIUM substring check unchanged |
| 5 | PR #122 review notes: adopt-local-skills M7 close-out (2026-12-16) | OBSOLETE | CHANGELOG.md:7 | close | only actionable item done; rest notes on frozen archive |
| 6 | Private-terms scan: residual gaps after adopt-local-skills M4 §6.8 (2026-12-15) | OPEN | claude-code/skills/sole-dev-merge/scripts/private_terms.py:66 | P3 same | all 4 gaps remain |
| 7 | PR #120 review notes: adopt-local-skills 7.0 evidence (2026-12-16) | DONE | .claude/dev/completed/adopt-local-skills/adopt-local-skills-provenance.log:141 | close | fixes landed; leftovers left as is in frozen plan |
| 8 | PR #119 review notes: `/commit-and-push`, `/git-status-smart`, `/please-proceed` (2026-12-16) | OPEN | claude-code/skills/commit-and-push/SKILL.md:31; .../scripts/detect-checks.sh:63-66 | P2 same | 4 MEDIUMs unchanged |
| 9 | PR #118 review notes: model-invocable `/sole-dev-merge` (2026-12-15) | PARTLY-FIXED | docs/adr/0030-promote-local-skills.md:81; claude-code/skills/sole-dev-merge/SKILL.md:3; tests/skills/test_model_invocation_list.py:37 | P2 same | ADR LOW fixed; consent MEDIUM + test LOW open |
| 10 | PR #117 review notes: doc-drift-detection and /doc-sync (2026-12-15) | PARTLY-FIXED | claude-code/skills/doc-drift-detection/references/detection-procedure.md:96,122,137 | P2 same | 1 LOW fixed; 5 MEDIUMs open |
| 11 | PR #116 review notes: private-terms scanner (2026-12-15) | PARTLY-FIXED | 8cfbf9af; private_terms.py:129,137,272,279,300,66 | P2→P3 | fail-open BOM MEDIUM fixed; rest fails closed or LOW |
| 12 | aa-ma-sync never runs the security hook: wrong install path (2026-12-15) | DONE | src/aa_ma/sync.py:423; 8cfbf9af | close | path fixed with test |
| 13 | PR #115 review notes: plan-verification lesson IDs and the env-var-drift snippet (2026-12-15) | OPEN | claude-code/skills/plan-verification/SKILL.md:11,136; claude-code/skills/env-var-drift/SKILL.md:57 | P2 same | nothing addressed |
| 14 | PR #114 review notes: extract-lessons resolve and session-handover (2026-12-15) | PARTLY-FIXED | claude-code/skills/extract-lessons/SKILL.md:63 | P2→P3 | MEDIUM fixed; only LOWs remain |
| 15 | PR #113 review notes: `/double-check` and the private-terms helper (2026-12-15) | OPEN | claude-code/skills/double-check/SKILL.md:153,158 | P2 same | both MEDIUMs open; helper OSError LOW fixed, _HOME_RE LOW = #11 |
| 16 | `/sole-dev-merge` is GitHub-only: add GitLab (2026-12-14) | OPEN | claude-code/skills/sole-dev-merge/scripts/sdm.sh:273 | P2 same | not started |
| 17 | Tests: local runs differ from CI when the global git config sets `core.autocrlf` (2026-12-14) | DONE | tests/conftest.py:29-30; 8cfbf9af; tests/test_git_isolation.py:5 | close | pytest isolated; bats not (carried item 2 still needed) |
| 18 | evals: `aa-ma-plan/artifact-names` is flaky (2 of 4 runs failed, 2026-12-07) | OPEN | scripts/run-evals.sh:45; evals/aa-ma-plan/artifact-names/case.yaml:10 | P2 same | no keep switch, no fix |
| 19 | AA-MA logs written with the Edit/Write tools follow symlinks (2026-12-07) | OPEN | claude-code/hooks/lib/aa-ma-chart-guard.sh:211-214; SECURITY.md:110 | P2 same | not done |
| 20 | codemem resolves a stdlib import to a same-named repo module (2026-12-07) | OPEN | packages/codemem-mcp/src/codemem/resolver.py:83-86 | P3 same | unchanged |
| 21 | CI: the full pytest suite runs inside the job named `codemem smoke test` (2026-11-11) | OPEN | .github/workflows/security.yml:270-274 | P3 same | not renamed |
| 22 | PR #81 (scan-untrusted: extensionless files UNKNOWN) + PR #82 (CI runner image) review notes: 7 LOW (2026-10-31) | OPEN | claude-code/skills/secops/scripts/scan-untrusted.sh:239; tests/security/test_ci_python_pin.py:16,28 | P3 same | LOWs unchanged |
Notes: 8cfbf9af closes #12, #17, autocrlf part of #2, BOM part of #11. #11/#15 share the _HOME_RE gap. Overlap: #17 covers carried item 2 for pytest only (bats still open).

### Slice 2 (TODOS lines 105-330, 22 entries)
| # | heading | verdict | evidence | priority | reason |
|---|---|---|---|---|---|
| 1 | PR #79 (secops: scan-untrusted script) review notes: 2 MEDIUM (1 fixed) + 11 LOW (2026-10-30) | PARTLY-FIXED | claude-code/skills/secops/scripts/scan-untrusted.sh:63,97,106 | P3 same | one MEDIUM fixed; symlink-speed MEDIUM + LOWs open |
| 2 | PR #78 (secops: untrusted-code scans are advisory) review notes: 1 MEDIUM + 4 LOW: all fixed or superseded on `feat/secops-scan-untrusted` (2026-10-30) | DONE | claude-code/skills/secops/SKILL.md:24 | close | superseded by script |
| 3 | secops: a tested scan script for code the operator did not write — DONE (`feat/secops-scan-untrusted`, 2026-10-30) | DONE | scan-untrusted.sh; .github/workflows/security.yml:266-267 | close | script + CI bats in place |
| 4 | PR #77 (secops review steps in the body) review notes: 1 MEDIUM (narrowed; see the untrusted-scan entry) + 4 LOW (2 fixed), deferred under the stop rule | PARTLY-FIXED | claude-code/skills/secops/SKILL.md:26,45-47 | P2→P3 | MEDIUM gone; 2 LOWs |
| 5 | PR #76 (secops trigger) review notes: 3 MEDIUM (fixed, PR #77) + 4 LOW (1 fixed), deferred under the stop rule | PARTLY-FIXED | 041ddaf5; claude-code/rules/coding-standards.md:43 | P3 same | routing-row LOW open |
| 6 | PR #75 (run-evals warning on the summary line) review notes + eval re-check findings | PARTLY-FIXED | scripts/run-evals.sh:96-102 | P2→P3 | P2 part fixed in #76; LOWs + flaky case remain |
| 7 | PR #74 (run-evals clean checkout) review notes: 1 MEDIUM (fixed) + 9 LOW, deferred under the stop rule | PARTLY-FIXED | scripts/run-evals.sh:45,47; .github/workflows/security.yml:254-267 | P2 same | 9 LOWs incl. CI gap |
| 8 | M13 sdm review (PR #72): 4 LOW — fixed before v0.18.0 (M14.0b) | DONE | SECURITY.md:117 | close | record only |
| 9 | M12 sdm C1 review (PR #71): deferred (1 MEDIUM + 3 LOW) | OPEN | claude-code/skills/language-conventions/SKILL.md:23; tests/test_autoload_budget.py:35 | P3 | unchanged |
| 10 | pyproject.toml:74 TODO-format comment (M12 §6.8 INFO) | OPEN | pyproject.toml:76 | P3 | one-line fix; line ref stale |
| 11 | M11 sdm C1/C2 review: deferred (2 MEDIUM + 8 LOW) | OPEN | src/aa_ma/impact.py:100,297,527-543 | P3 same | unaddressed |
| 12 | code-conventions-impact M11 §6.3/§6.6: deferred findings (fence 4) | OPEN | packages/codemem-mcp/src/codemem/mcp_tools/sanitizers.py:40; pyproject.toml:163 | P3 same | open |
| 13 | code-conventions-impact M10 §6.6 review: deferred W6 + efficiency/reuse INFOs | OPEN | measure.py:828; sdm.sh:55 | P3 same | unchanged |
| 14 | PR for code-conventions-impact 10.0 (live worktree, ADR-0025) review notes: 5 LOW + 1 LOW (C2), deferred under the stop rule | OPEN | scripts/install.sh:107,491 | P3 same | LOWs open |
| 15 | PR #65 (M16 codemem index location) review notes: 1 MEDIUM + 2 LOW, deferred under the stop rule | PARTLY-FIXED | code-intel-refresh.sh:73 (82f31c8a); tests/codemem/test_safety_parity.py:183 | P3 same | MEDIUM fixed; 2 LOWs |
| 16 | Hook hot-path and helper tidy-ups (M7 §6.6 review, deferred) | OPEN | claude-code/hooks/ruff-format.sh:63,85-92; aa-ma-log.sh:43,46 | P3 same | unchanged |
| 17 | Move the commit-time security checks into a git pre-commit hook (upgrade path, ADR-0022 amendment) | PARTLY-FIXED | .pre-commit-config.yaml:14-28 (78321f64, 11bcc860); security-static-check.sh | P2 same | pre-commit half done; hook shrink open; overlaps carried item 5 |
| 18 | security-static-check LOWs (split from the PR #30 Stage C entry, 2026-10-13) | PARTLY-FIXED | security-static-check.sh:10-11,119-130,333 | P3 same | 1 of 4 done |
| 19 | Refuse to append AA-MA records through a symlink (all writers, not just fence 3) | DONE | 5e913f39; aa-ma-log.sh:212; tests/test_append_sites.py | close (was P1) | confirmed |
| 20 | Fence 3 (TESTS_VERIFIED) follow-ups from the M9 §6.6 review | PARTLY-FIXED | tests-verified.sh:29,70,147 | P3 same | default-branch helper partly; rest open |
| 21 | Gate scripts: use the installed copy unless the repo is the plugin itself (M9 §6.8) | PARTLY-FIXED | 2097d5e1; tests-verified.sh:179 | P2→P3 | core fix done; Pass-Regex bound remains |
| 22 | Hooks resolve the active plan from $PWD | OPEN | aa-ma-commit-drift.sh:127 + 3 hooks | P2 same | unchanged |
Notes: #1-#4 secops leftovers merge candidate; #6/#7 duplicate run-evals fail-open; #13/#20 same sdm.sh:55 default-branch gap. Overlaps: carried item 5 via #17/#18.

### Slice 3 (TODOS lines 331-511, 21 entries)
| # | heading | verdict | evidence | priority | reason | overlaps |
|---|---|---|---|---|---|---|
| 1 | session-start says "AA-MA ACTIVE" for a milestone that is only next PENDING | OPEN | claude-code/hooks/lib/aa-ma-parse.sh:146 | P3 same | still labels first PENDING as ACTIVE | - |
| 2 | Check the AA-MA commit signature at the `commit-msg` stage, not in the command text | OPEN | claude-code/hooks/aa-ma-commit-signature.sh:155 | P2 same | no commit-msg hook | - |
| 3 | pre-compact: deferred §6.8 M5 INFOs | OPEN | claude-code/hooks/pre-compact-aa-ma.sh:162 | P3 same | none of 5 done | - |
| 4 | pre-compact: deferred M5 live-run-3 findings (MEDIUM/LOW, stop rule) | PARTLY-FIXED | claude-code/hooks/pre-compact-aa-ma.sh:100; f3631904 | P3 same | embedded-gitdir + comment fixed; 6 remain | - |
| 5 | /sole-dev-merge M2 SKILL.md: review-step items (from the stop-rule PR review) | DONE | claude-code/skills/sole-dev-merge/SKILL.md:73 | close | all 5 items in SKILL.md | - |
| 6 | security-auditor threat model: severity list and coverage (fix/auditor-threat-model-scope review) | PARTLY-FIXED | claude-code/agents/security-auditor.md:28 | P3 same | P1 item done; 5 wording/coverage items open | - |
| 7 | `sdm.sh ship`: the CI wait ends at the first registered check | OPEN | claude-code/skills/sole-dev-merge/scripts/sdm.sh:284 | P3 same | re-read not added | - |
| 8 | Stage G2 appear-wait: leading-zero cap and counting (fix/g2-appear-wait-hardening review) | DONE | claude-code/skills/sole-dev-merge/scripts/sdm.sh:238 | close | G2 deleted; fix in sdm.sh | - |
| 9 | sole-dev-merge-simplify plan: review notes for M1 (docs/sole-dev-merge-simplify-plan review) | PARTLY-FIXED | claude-code/skills/sole-dev-merge/scripts/sdm.sh:144 | P2→P3 | only baseRefName pin left | - |
| 10 | sdm.sh M1 §6.8 review notes: 14 WARNING + 15 INFO, deferred under the exit contract | PARTLY-FIXED | claude-code/skills/sole-dev-merge/scripts/sdm.sh:135 | P2→P3 | title and ./-prefix items remain | - |
| 11 | sdm.sh M1 PR review (C1/C2, round 1): 1 MEDIUM + 3 LOW, deferred under the stop rule | PARTLY-FIXED | claude-code/skills/sole-dev-merge/scripts/sdm.sh:61 | P2→P3 | P2 items done; LOWs remain | - |
| 12 | sdm.sh fix/sdm-failure-lines PR #57 review (C1/C2, 2 rounds): 0 CRITICAL/HIGH, 1 MEDIUM fixed, 7 LOW deferred under the stop rule | OPEN | claude-code/skills/sole-dev-merge/scripts/sdm.sh:134 | P3 same | LOWs unchanged | - |
| 13 | sole-dev-merge-simplify M2 §6.8 notes: 10 WARNING + 16 INFO (wrong instructions fixed; the rest here) | OPEN | claude-code/hooks/aa-ma-commit-signature.sh:151 | P3 same | rule 8 neither retired nor justified | - |
| 14 | /sole-dev-merge M2 PR #58 review (C1/C2, round 1): 1 MEDIUM + 2 LOW, deferred under the stop rule | PARTLY-FIXED | claude-code/skills/sole-dev-merge/SKILL.md:46; tests/codemem/test_plugin_surface.py:96 | P2→P3 | MEDIUM + CHANGELOG LOW done; plugin-surface LOW tied to #13 | - |
| 15 | /sole-dev-merge SKILL.md recovery (fix/sdm-skill-recovery review, round 2): 1 MEDIUM + 2 LOW, deferred under the stop rule | OPEN | claude-code/skills/sole-dev-merge/SKILL.md:53 | P2 same | unchanged | - |
| 16 | `measure.py` docstring: "the report-based rule of /sole-dev-merge Stage C" is history | DONE | src/aa_ma/analysis/measure.py:4; ddc87f26 | close | reworded | - |
| 17 | `emit_aa_ma_footer`: reuse CCI's milestone merge-base helper | OPEN | claude-code/hooks/lib/aa-ma-footer.sh:45; claude-code/hooks/lib/aa-ma-parse.sh:629 | P3 same | now actionable (helper on main) | - |
| 18 | /sole-dev-merge: source the repo's own `aa-ma-footer.sh` only inside aa-ma-forge | DONE | claude-code/skills/sole-dev-merge/scripts/sdm.sh:30 | close | resolved by #19 | - |
| 19 | Installed-lib trust: never resolve AA-MA code from the working repo | DONE | 2097d5e1; tests/test_lib_resolution.py:1 | close | merged and tested | - |
| 20 | p1 hardening residuals (deferred from M4.3, 2026-12-07) | OPEN | claude-code/hooks/lib/aa-ma-chart-guard.sh:151 | P2 same | all 4 remain | - |
| 21 | codemem git-config refusal: make it visible, and allow inert keys (2026-12-08) | DONE | e28e6d1d; packages/codemem-mcp/src/codemem/safety.py:319 | close | merged | - |
Notes: 6 DONE (#5 #8 #16 #18 #19 #21); #2/#13/#14 linked (one task); #7 #9 #10 #11 #12 are sdm.sh LOW residuals (merge candidate); no overlaps with the 18 carried items.

### Slice 4 (TODOS lines 512-718, 21 entries)
| # | heading | verdict | evidence | priority | reason |
|---|---|---|---|---|---|
| 1 | A reusable `secops-ci` template for other repos | OPEN | claude-code/skills/secops/SKILL.md | P2 same | not built; may fold into reuse-kit (#9) |
| 2 | security-static-check: per-file forks cap a commit at 250 .py files | OPEN | claude-code/hooks/security-static-check.sh:188 | P3 same | unchanged; partial overlap carried item 5 |
| 3 | Review the security pins Dependabot cannot bump (quarterly; next 2027-01-12) | OPEN | .github/workflows/security.yml:42,93 | P3 same | recurring, next 2027-01-12 |
| 4 | Migrate codemem to fastmcp 3.x (and aa-ma to watchfiles 1.x) before 2027-01-12 | PARTLY-FIXED | packages/codemem-mcp/pyproject.toml:25 (1e194b7d); pyproject.toml:26 | P2→P3 | fastmcp half done (M2); watchfiles floor left = carried item 4 → reword, no duplicate |
| 5 | Refactor the 10 functions M8.2 suppressed with `noqa: C901` / `PLR0913` | OPEN | src/aa_ma/render/mermaid_lint.py:368 | P3 same | suppressions remain |
| 6 | Remove the `AA_MA_PLAN_MARKER_DEBUG` alias | OPEN | claude-code/hooks/aa-ma-plan-skip-warn.sh:45 | P3 same | trigger met (v0.21.0) |
| 7 | Remove the codemem `blast_radius` alias | OPEN | claude-code/codemem/mcp/server.py:141,275; tests/codemem/fixtures/tools_list_contract.json:28 | P3 same | trigger met; fixture note (carried item 9) |
| 8 | Review fence 4 once `IMPACT_CUTOVER` is live | OPEN | src/aa_ma/impact.py:64-67 | P2 same | trigger met (3 post-cutover plans) |
| 9 | Companion plan seed: `reuse-kit` | OPEN | no plan dir | P2 same | not started |
| 10 | Fail the build on a dangling plugin reference | PARTLY-FIXED | packages/codemem-mcp/src/codemem/draw/plugin_surface.py:267; tests/codemem/test_plugin_surface.py:72 | P2→P3 | allowlist + pinned test exist |
| 11 | Fix the `edges` composite PK that never de-duplicates | OPEN | packages/codemem-mcp/src/codemem/storage/schema.sql:67 | P2 same | no migration |
| 12 | codemem: isolate the rest of its git calls from repo config | DONE | 1a74cc20; git_mining.py:99,126,263 | close | confirmed |
| 13 | codemem positioning after kill Signal 4 fired (2026-10-14) | OPEN | docs/codemem/positioning.md:59 | P2 same | rewrite not done |
| 14 | Re-narrow the graphify skill trigger after every graphify upgrade | OPEN | standing procedure | P3 same | recurring manual |
| 15 | codemem freshness follow-ups (M15 §6.6, deferred by Ste 2026-10-14) | OPEN | mcp_tools/__init__.py:111; server.py:293 | P3 same | 4 items open |
| 16 | codemem freshness: §6.8 deferrals (M15, recorded 2026-10-14) | PARTLY-FIXED | tests/codemem/test_freshness.py:225,305; server.py:313 | P3 same | several open |
| 17 | codemem index dir: owner/mode check on the cache dir (M16 background security review, 2026-10-23) | OPEN | packages/codemem-mcp/src/codemem/indexer.py:565 | P3 same | no check |
| 18 | codemem index dir: orphaned cache dirs (M16, 2026-10-23) | OPEN | packages/codemem-mcp/src/codemem/cli.py | P3 same | no gc |
| 19 | X4: graphify tree-sitter call edges as codemem's non-Python fallback | OPEN | indexer.py:58 | P2 same | deferral holds |
| 20 | Make aa-ma-tui runnable from any project | OPEN | pyproject.toml:32 | P3 same | unblocked |
| 21 | install.sh: back up every `hooks/lib/` target it replaces; `lib/aa-ma-footer.sh` is never linked | PARTLY-FIXED | scripts/install.sh:205-206,446-448 | P3 same | footer half done |
Notes: triggers met for #6, #7, #8. #1/#9 overlap. Carried item 4 = #4 residual (reword); item 9 touched by #7; item 8 partly by #16; item 5 partly by #2.

### Slice 5 (TODOS lines 719-876, 21 entries)
| # | heading | verdict | evidence | priority | reason | overlaps |
|---|---|---|---|---|---|---|
| 1 | §6.8 M4 deferred INFOs — README skills-table test; `plan_elements=<N>/12` → `/13` | OPEN | tests/commands/test_aa_ma_share_command.py:76; docs/spec/plan-marker-grammar.md:59 | P3 same | neither part done; /12 sites now also phase-0-runtime-log.md:45, aa-ma-quick-reference.md:317 | - |
| 2 | `/aa-ma-share` refuses `*-map.md` — decide whether charting maps are shareable | OPEN | scripts/aa-ma-share-allow.sh:8 | P3 same | not decided; duplicates #7 | - |
| 3 | Teach fingerprint._phase_1_3 about grilling done in a charting session (`--from-map`) | OPEN | src/aa_ma/plan_markers/fingerprint.py:142 | P3 same | no MAP_IMPORTED disjunct | - |
| 4 | §6.8 M5 deferred INFOs — install.sh lib loop; mawk-shimmed bats; template-count test | OPEN | scripts/install.sh:432 | P3 same | all 3 parts open; lib blocks now 5 | - |
| 5 | Teach fingerprint._phase_3 about Skill(aa-ma-research) / aa-ma-researcher | OPEN | src/aa_ma/plan_markers/fingerprint.py:158 | P3 same | no aa-ma-research disjunct | - |
| 6 | docs/research/README.md with the Valid-Through rule | OPEN | docs/research/skill-ecosystem-audit.md:6 | P3 same | README still missing | - |
| 7 | Let /aa-ma-share publish charting maps | OPEN | scripts/aa-ma-share-allow.sh:8 | P3 same | same work as #2 | - |
| 8 | Retire the dead global ~/.claude/skills/research | OPEN | ~/.claude/skills/research/SKILL.md:21 | P3 same | still installed, outside repo | - |
| 9 | Tighten the render/explorer CSP | OPEN | src/aa_ma/render/html.py:37 | P2 same | unchanged | - |
| 10 | Record function-local imports in codemem | OPEN | packages/codemem-mcp/src/codemem/parser/python_ast.py:144 | P2 same | unchanged | - |
| 11 | TS/TSX/JS calls inside module-scope arrow functions | OPEN | packages/codemem-mcp/src/codemem/parser/rules/typescript.yml:13 | P3 same | unchanged | - |
| 12 | Plugin sigils checked like `@import` | OPEN | src/aa_ma/render/mermaid_lint.py:115 | P3 same | no plugin-surface edges yet | - |
| 13 | Explorer captions | OPEN | src/aa_ma/render/explorer.js:31 | P3 same | not done | - |
| 14 | `cut._neighbourhood` early exit | OPEN | packages/codemem-mcp/src/codemem/draw/cut.py:211 | P3 same | unchanged | - |
| 15 | Incremental assess re-analysis (v2) | OPEN | src/aa_ma/analysis/cli.py:302 | P2 same | not started | - |
| 16 | `unshare -rn` hardening for `aa-ma-analysis run` | OPEN | src/aa_ma/analysis/run.py:8 | P2 same | not implemented | - |
| 17 | `codemem refresh` is still a placeholder | DONE | 196b1572; packages/codemem-mcp/src/codemem/cli.py:93 | close | refresh implemented | - |
| 18 | Understand density: one `path:line` citation per factual unit | OPEN | claude-code/agents/codebase-onboarding-synthesizer.md:41 | P1 same | templates not tightened | - |
| 19 | Collapse measured-secret hits to one finding per file and rule | OPEN | src/aa_ma/analysis/measure.py:460 | P2 same | one finding per hit | - |
| 20 | Review other measured-HIGH sources for refuter bypass | OPEN | src/aa_ma/analysis/measure.py:140 | P1 same | unchanged | - |
| 21 | Smaller assess/understand hardening (M2/M3 backlog) | OPEN | src/aa_ma/analysis/stamp.py:24 | P3 same | ownership bullet open; others unverified | - |
Notes: #2/#7 same work (merge candidates); #1 and #4 now cover more sites than their text; no overlaps with the 18 carried items.


## [2026-12-18] Step 4.1 — Spot-checks (cited evidence read by the lead, not the agents)
SPOT-CHECK slice=1 entry="aa-ma-sync never runs the security hook: wrong install path (2026-12-15)" cited=src/aa_ma/sync.py:423 agree=Y
SPOT-CHECK slice=1 entry="Tests: local runs differ from CI when the global git config sets `core.autocrlf` (2026-12-14)" cited=tests/conftest.py:29 agree=Y
SPOT-CHECK slice=2 entry="Refuse to append AA-MA records through a symlink (all writers, not just fence 3)" cited=claude-code/hooks/lib/aa-ma-log.sh:212 agree=Y
SPOT-CHECK slice=2 entry="pyproject.toml:74 TODO-format comment (M12 §6.8 INFO)" cited=pyproject.toml:76 agree=Y
SPOT-CHECK slice=3 entry="`measure.py` docstring: \"the report-based rule of /sole-dev-merge Stage C\" is history" cited=ddc87f26 agree=Y
SPOT-CHECK slice=3 entry="codemem git-config refusal: make it visible, and allow inert keys (2026-12-08)" cited=e28e6d1d agree=Y
SPOT-CHECK slice=3 entry="Installed-lib trust: never resolve AA-MA code from the working repo" cited=2097d5e1 agree=Y
SPOT-CHECK slice=4 entry="codemem: isolate the rest of its git calls from repo config" cited=packages/codemem-mcp/src/codemem/analysis/git_mining.py:263 agree=Y
SPOT-CHECK slice=4 entry="Migrate codemem to fastmcp 3.x (and aa-ma to watchfiles 1.x) before 2027-01-12" cited=pyproject.toml:26 agree=Y
SPOT-CHECK slice=5 entry="`codemem refresh` is still a placeholder" cited=196b1572 agree=Y
SPOT-CHECK slice=5 entry="Review other measured-HIGH sources for refuter bypass" cited=src/aa_ma/analysis/measure.py:140 agree=Y
SPOT-CHECK slice=5 entry="`/aa-ma-share` refuses `*-map.md` — decide whether charting maps are shareable" cited=scripts/aa-ma-share-allow.sh:8 agree=Y

## [2026-12-18] Step 4.1 — Maintainer approval of the triage (AskUserQuestion)
APPROVED slice=1 — verdicts and priority changes as tabled (4 to Completed; P2→P3 #11, #14)
APPROVED slice=2 — as tabled (4 to Completed; P2→P3 #4, #6, #21)
APPROVED slice=3 — as tabled (6 to Completed; P2→P3 #9, #10, #11, #14)
APPROVED slice=4 — as tabled (1 to Completed; P2→P3 #4, #10)
APPROVED slice=5 — as tabled (1 to Completed; no priority changes)
APPROVED table=new-entries — 14 new entries: P2 bats git-config isolation; CI pip-audit via OSV; CODE_INTEL_REFRESH vs lint-views; Dependabot uv (workspace member + ignores rebase/recreate); ruff tooling (sdm.sh PATH ruff + pyproject floor); weak test_git_mining test. P3 Option B (official mcp SDK); watchfiles floor; shared codemem test module loader; fastmcp timeout= with run_in_thread=False; textual 8.x (#131); EXE rules silent on WSL; bench harness slow test; logging-and-comments ruff text. Fold-ins (CHANGE rows): hook scans unstaged/untracked .py → "Move the commit-time security checks into a git pre-commit hook"; fixture entry → "Remove the codemem `blast_radius` alias".
- **Duplicates:** cross-reference only ("See also" lines), no merges; no heading is removed except by a move to `## Completed`.
- **fastmcp entry (slice 4 #4):** its only residual (watchfiles floor) becomes its own new entry, so the entry moves to `## Completed` with the residual pointer; the approved P2→P3 is moot.
- **CHANGE rows (approved with the slices):** PARTLY-FIXED entries get their done parts marked with the evidence; slice 1 #1 P1 pointer list updated; "See also" lines on the duplicate groups (slice 2 #1–#4, slice 2 #6/#7, slice 3 #7/#9–#12, slice 3 #2/#13/#14, slice 5 #2/#7).

## [2026-12-18] M4 boundary — §6.8 CRITICAL accepted and fixed
- future-proofing check #1 found my new loader entry undercounted (4 vs 6 files); confirmed by grep; maintainer chose "Accept — fix now". Fix folded into the TODOS commit so `git log origin/main..HEAD -- TODOS.md` stays one line: d30d8159 → cb7177e7 (the unpushed branch was rebased with --autosquash; 4.2 sync 122996f9 → 8cdd506d). Provenance lines before the rebase cite the old SHAs and are superseded by the re-run fences below. New-entry heading changed accordingly; checks (a)-(e) re-run: 6/6 PASS ((e) is two checks: e1 heading set, e2 byte identity).

## [2026-12-18] Milestone Completion: Milestone 4: TODOS.md triage
- Status: COMPLETE (approved by the maintainer at §7.3, 2026-12-18: "Approve + push"; merge to main via /sole-dev-merge at Step 5.0)
- Key outcome: all 107 open TODOS entries triaged with evidence; 17 closed, 10 re-prioritised, 26 PARTLY-FIXED annotated, duplicates cross-referenced; the 18 carried items became 14 entries + 2 fold-ins.
- Artifacts: TODOS.md (cb7177e7); context-log triage tables, spot-checks, approvals; impl-review M4.
- Tests: TESTS_VERIFIED passed=4129 (post-fix); checks (a)-(e) 6/6 PASS.

## [2026-12-18] Step 5.0 — M4 go-live, release choice, date check
- **M4 go-live:** PR #136 (`docs/deps-and-hardening-m4-todos`) via `/sole-dev-merge` — C1 0 CRITICAL/HIGH (2 MEDIUM + 4 LOW), C2 0 CRITICAL/HIGH/MEDIUM (2 LOW); `sdm.sh finish 136` STATUS: OK → main 584e4ad0; main CI Security Scanning + Push on main success. `scripts/install.sh` exit 0 (live worktree → 584e4ad0); `uv sync --locked --dry-run` "Would make no changes" for the repo and the plugin worktree.
- **PR #136 review findings, fixed on this branch (L-037):** L-089 cause corrected (ruff skips EXE on WSL; re-checked: a mode-644 shebang file passes `ruff check --isolated --select EXE` on 0.17.6); L-090 callers split (sdm.sh: PATH conda 0.15.4; hook: forge `.venv`, unsynced 0.15.9); L-069 header diff reads `origin/main`; TODOS: two stale priority parentheticals dropped, the loader grep hint narrowed to `mcp/server.py`, the bats entry names the two real options.
- **CHANGELOG:** one `### Changed` bullet for M3 (dependency updates, ruff 0.17 rule set) — the maintainer chose "Proceed + add M3 bullet"; M4 (TODOS triage, lessons) has no user-facing change.
RELEASE-CHOICE level=minor headline="fastmcp 3.x security fix, dependency updates, TODOS triage" evals=skip
DATE-CHECK planned=2026-12-18 constants=none
- DATE-CHECK basis: `date +%F` = `date -u +%F` = 2026-12-18 at 10:10 UTC; `grep -rn '2026-12-1[89]' src packages scripts tests` finds no constant.

## [2026-12-18] GATE APPROVAL: Milestone 5: Release
- Gate: HARD
- Approved by: Ste (AskUserQuestion, 2026-12-18)
- Scope: go to cut — 4/4 pre-cut criteria verified
- Criteria verified: (1) M4 merged (PR #136, main 584e4ad0), main CI success, install.sh exit 0; (2) RELEASE-CHOICE recorded from the maintainer; (3) DATE-CHECK planned=2026-12-18, constants=none; (4) CHANGELOG Unreleased covers M1–M3.
- Not covered by this approval: the push and the GitHub Release (Step 5.1, separate approval, recorded as MAIN-PUSH APPROVED at Step 5.2).
- Decision: APPROVED

## [2026-12-18] M5 boundary — records completed (validator §7.2.5)
- Release-records branch `chore/deps-and-hardening-m5-release-records` merged as PR #137 → main 614a7a8f (main CI Security Scanning + Push on main success); the Step 5.0 Result Log's "PR number recorded at 5.2" is this line.
- Headline: the maintainer's first answer picked the option labelled "Security and maintenance", whose text was "fastmcp 3.x security fix, dependency updates, TODOS triage"; the HARD-gate question and Step 5.1 confirmed the longer text, which the release carries.
- §6.8 (infra): 0 CRITICAL / 0 WARNING / 6 INFO; fences: DIAGRAM edges=16 phantom=0, IMPACT unexplained=0, TESTS passed=4129; retro impact 614a7a8f..v0.22.0 unexplained=0.
- The close-out branch `chore/deps-and-hardening-m5-close` is merged via /sole-dev-merge after this commit; its PR number, main SHA and main CI result are recorded by the archive step (/archive-aa-ma), which runs on the next branch.

## [2026-12-18] Milestone Completion: Milestone 5: Release
- Status: COMPLETE (approved by the maintainer at §7.3, 2026-12-18: "Approve + merge close-out")
- Key outcome: v0.22.0 published — fastmcp 3.x security fix, dependency updates (ruff 0.17 rule set), TODOS triage; main CI green; install.sh exit 0.
- Artifacts: CHANGELOG v0.22.0 heading, README line, VERSION, pyproject.toml, uv.lock (5994da01); tag v0.22.0; GitHub Release v0.22.0.
- Tests: TESTS_VERIFIED passed=4129; main CI success at 614a7a8f and 5994da01.
- All five milestones are COMPLETE; next: merge the close-out branch, then /archive-aa-ma deps-and-hardening.

## [2026-12-18] Archive — close-out merge recorded (L-093)
- Step 5.2's criterion is now met: `chore/deps-and-hardening-m5-close` merged as PR #138 → main b4636e83; main CI (Security Scanning, Push on main) success; `git status` clean; install.sh exit 0.
- Lessons L-091..L-093 merged as PR #139 → main bbaf395c (CI success). Its review notes (2 MEDIUM on L-092's rule, 3 INFO) are fixed on the archive branch; the archive skill gap is a TODOS entry.
- Plan complete: 5/5 milestones; v0.22.0 released.
