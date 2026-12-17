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
- M5 cut runs with a uv 0.12.3 shim and `--no-push`; the maintainer approves the publish and owns any rollback.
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
