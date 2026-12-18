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
