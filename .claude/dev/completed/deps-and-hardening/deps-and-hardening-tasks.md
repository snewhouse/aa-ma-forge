<!-- ARCHIVED: 2026-12-18 13:54 -->
<!-- Plan: deps-and-hardening - COMPLETE -->
<!-- Total Milestones: 5 | Duration: 2026-12-17 to 2026-12-18 -->

# deps-and-hardening Tasks (HTP)

_Hierarchical Task Planning roadmap. plan.md is the authority for every criterion; this file tracks state. Sub-step N.0 of each milestone after the first takes the previous milestone live (merge via /sole-dev-merge, install.sh, post-merge checks)._

## Milestone 1: Three silent-failure fixes (sync hook path, test git-config isolation, BOM)
- Status: COMPLETE
- Dependencies: None
- Gate: SOFT
- Audit-Profile: full
- Critical-Path: hook-modification
- Mode: AFK
- Complexity: 35%
- Effort: 1.3 h
- Result Log: Approved by the maintainer at §7.3 (2026-12-17). 9/9 criteria verified; fences diagram/tests (4124)/impact (unexplained=0) PASS; §6.8 PASS WITH WARNINGS (0 CRITICAL, 1 WARNING fixed); §6.6 19 findings, fixes applied (BOM escape + strip anywhere, os.devnull, fixture DRY). Merges at Step 2.0 via /sole-dev-merge.
- Impact-Explained: claude-code/skills/sole-dev-merge/scripts/sdm.sh — co-change partner of private_terms.py; left unchanged on purpose: the BOM fix is internal to _load_terms and sdm.sh only passes the terms path (bats tests/commands/sdm/ 190/190 ok)
- Acceptance Criteria:
  - sync.py `_security_check` resolves only `$CLAUDE_HOME/hooks/lib/security-static-check.sh`; absent → the stderr "security check not run" line, continue
  - test_sync.py fixture at hooks/lib/; `test_security_check_ignores_hook_outside_lib` proves a hook only at hooks/ is not run
  - `pytest_configure` sets GIT_CONFIG_GLOBAL=os.devnull and GIT_CONFIG_NOSYSTEM=1; test overrides still win
  - `test_global_git_config_is_isolated` uses a monkeypatched HOME=tmp_path, never the real ~/.gitconfig
  - `uv run pytest -q` exits 0 as-is and with GIT_CONFIG_GLOBAL=/dev/null
  - private_terms.py reads utf-8-sig and removes U+FEFF anywhere in a line; BOM test (leading and trailing mark, written as escapes) passes
  - RED commit touches only tests/ and precedes the fix (L-082)
  - CHANGELOG ### Fixed: 3 bullets, incl. the sync-can-be-refused + [security-bypass: <reason>] note
  - CRITICAL_PATH_REVIEW for this milestone naming claude-code/skills/sole-dev-merge/scripts/private_terms.py

### Sub-step 1.0: Pull, install, branch, baseline, plan artefacts
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - main pulled, install.sh run, branch fix/deps-and-hardening-m1 cut
  - AA-MA artefacts and the two docs/research/deps-and-hardening-*.md files committed
  - provenance BASELINE line with as-is and isolated pass/fail counts; git status clean
- Result Log: Mode: HITL — approved. Branch fix/deps-and-hardening-m1 from main 48bf3c8d (= origin/main = live worktree; install.sh run by the maintainer). Plan artefacts + 2 research files committed 89b5f73b (pre-commit passed; privacy scan 0 hits). BASELINE: as-is 4119 passed / 1 failed (test_crlf_preserved CalledProcessError) / 2 skipped; isolated 4120 passed / 0 failed. Validator Tier 2 WARN (4 non-M1 warnings, all fixed in plan before commit).

### Sub-step 1.1: RED — four failing tests, committed alone
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.0
- Acceptance Criteria:
  - as-is run fails exactly 5: the 4 new tests (AssertionError) + test_crlf_preserved (CalledProcessError); all else passes
  - committed by hand; `git show --name-only` lists only tests/ files; Result Log via aa-ma-sync --aa-ma-only
- Result Log: Mode: AFK — auto-dispatched. RED committed alone in 9d08a8ec (tests/ only: test_sync.py, test_git_isolation.py new, test_private_terms_helper.py). Targeted: 4 failed, all AssertionError (hook not found at hooks/lib; hooks/ stub run; core.autocrlf=input leaked; BOM hid both terms). Full as-is suite: 5 failed (the 4 + test_crlf_preserved CalledProcessError), 4119 passed, 2 skipped. Fixture stays at hooks/ until GREEN.

### Sub-step 1.2: GREEN — the three fixes
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.1
- Acceptance Criteria:
  - the 4 tests and test_crlf_preserved pass; test_sync.py fixture moved to hooks/lib/ in this commit
- Result Log: Mode: AFK — auto-dispatched. GREEN: sync.py looks only in $CLAUDE_HOME/hooks/lib/; conftest pytest_configure sets GIT_CONFIG_GLOBAL (empty gitconfig in the codemem-test-state- dir) + GIT_CONFIG_NOSYSTEM=1; private_terms reads utf-8-sig and strips U+FEFF per line; test_sync.py fixture moved to hooks/lib/ in this commit. The 4 RED tests + test_crlf_preserved pass; 183 passed across test_sync, test_git_isolation, private_terms helper+range. ruff check/format clean. This sync is the first to run the real security hook from hooks/lib/. [Superseded at the §6.6 review, 374a2ddb: conftest uses GIT_CONFIG_GLOBAL=os.devnull; private_terms removes U+FEFF anywhere in a line (trailing-mark RED f72646db).]

### Sub-step 1.3: Suite twice, sdm bats, CHANGELOG, review line
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 1.2
- Acceptance Criteria:
  - both suite runs exit 0; `PATH=.venv/bin:$PATH bats tests/commands/sdm/` exits 0; `git diff --quiet main -- uv.lock` exits 0
  - Result Log lists each `env={` site in tests/ lacking os.environ and why it is safe
  - CRITICAL_PATH_REVIEW line present
- Result Log: Mode: AFK — auto-dispatched. Full suite as-is 4124 passed / 0 failed; with GIT_CONFIG_GLOBAL=/dev/null 4124 passed / 0 failed; PATH=.venv/bin bats tests/commands/sdm/ 190/190 ok; git diff --quiet main -- uv.lock rc 0. env={ sites in tests/ without os.environ (7 grep hits): test_impact.py:855 (__import__('os').environ), test_check_conventions.py:150/187/199 (run_cli merges os.environ), test_grill_mode_resolver.py:153/162 (_run copies os.environ), test_extract_lessons_resolution.py:39 (HOME=tmp, no global config) — all safe. CHANGELOG ### Fixed +3 bullets. Critical-path review line for hook-modification in provenance.

## Milestone 2: codemem on fastmcp 3.x; all three audit ignores removed
- Status: COMPLETE
- Dependencies: Milestone 1
- Gate: HARD
- Audit-Profile: full
- Critical-Path: hook-modification
- Prototype-Required: YES
- Mode: AFK
- Complexity: 65%
- Effort: 4 h
- Result Log: HARD gate and §7.3 sign-off approved by the maintainer (2026-12-17). 11/11 criteria verified before approval (server.py why-comment and the PYSEC-grep exclusion of .claude/dev/active recorded as deviations). fastmcp 3.4.16 locked (local uv; uv 0.12.3 lock --check/sync --locked rc 0; header unchanged); diskcache/pydocket/fakeredis/redis gone; .pip-audit-ignore empty, pip-audit + OSV (137 packages) clean. Tools inline (run_in_thread=False), banner off. Fences diagram/tests (4129)/impact (unexplained=0) pass; §6.8 PASS WITH WARNINGS (0 CRITICAL, 1 WARNING fixed). Merges at Step 3.0 via /sole-dev-merge.
- Impact-Explained: tests/security/test_deps_audit.py — run unchanged as the deps gate
- Impact-Explained: tests/codemem/test_mcp_server_integration.py — unchanged: prototype (a) shows get_tool/tool.run/structured_content unchanged on fastmcp 3.4.16 (passes as-is)
- Impact-Explained: tests/codemem/test_x2_envelope.py — unchanged: prototype (a) shows get_tool/tool.run/structured_content unchanged on fastmcp 3.4.16 (passes as-is)
- Acceptance Criteria:
  - prototype measured (a)-(e); PROTOTYPE line for this milestone with verdict-changes-plan
  - packages/codemem-mcp/pyproject.toml `fastmcp>=3.4.10,<4`; root mcp dev pin unchanged
  - uv.lock re-locked with local uv, uv 0.12.3 lock --check + sync --locked rc 0 (prototype: 0.12.3 lock rewrites revision 5→3); header unchanged; every added/removed package in fastmcp's tree; no diskcache/pydocket/fakeredis
  - server.py: every tool and alias `run_in_thread=False`; `run(transport="stdio", show_banner=False)`; no other server.py change
  - test_mcp_server.py uses list_tools() as a list
  - test_fastmcp3_upgrade.py: lock, banner, tools/list contract snapshot (additionalProperties is False), error-dict convention, cold concurrent calls
  - .pip-audit-ignore has no entries; deps-audit test and local pip-audit exit 0; OSV re-check line `OSV new-lock packages=<N> vulns=0`
  - dependabot.yml ignores mcp and fastmcp semver-major (syntax checked via Context7); dependabot test passes
  - CHANGELOG ### Security bullet with fastmcp 3.4.10; PYSEC grep (excluding docs/adr, docs/research, .claude/dev/completed, TODOS.md) prints nothing
  - Impact-Explained lines for unchanged conditional Contract test rows, added after the prototype
  - CRITICAL_PATH_REVIEW naming .github/dependabot.yml; GATE APPROVAL in context-log

### Sub-step 2.0: M1 go-live; branch; prototype in a worktree (HITL verdict)
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - M1 merged via /sole-dev-merge, latest main CI success, install.sh exit 0, recorded
  - deps/fastmcp-3 cut; prototype in worktree ../aa-ma-forge-proto on prototype/fastmcp-3 (never merged)
  - PROTOTYPE line + (a)-(e) measurements with command output in context-log; maintainer sees the verdict
- Result Log: Mode: HITL — maintainer approved start; verdict shown and accepted. M1 PR #129 MERGED 13:29Z; main d32733ba CI Security Scanning + CodeQL success; install.sh exit 0. Branch deps/fastmcp-3 from d32733ba. Prototype on prototype/fastmcp-3 (8cf5ff50, local, never merged; worktree removed with the maintainer's yes): fastmcp 3.4.16; tests/codemem 1200 passed / 1 failed (get_tools, planned); 16 stdio tools same as main; show_banner=False leaves no banner; run_in_thread=False accepted, 40/40 concurrent cold+warm ok vs default thread 0/10 cold (disk I/O error / FileNotFoundError). Verdict YES, changes plan: lock with local uv + uv 0.12.3 lock --check/sync --locked (0.12.3 lock rewrites revision 5 to 3); concurrency test asserts error is None; Impact-Explained for integration + x2 rows. (a)-(e) in context-log.

### Sub-step 2.1: The five tests, committed alone
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.0
- Acceptance Criteria:
  - tools/list snapshot recorded from main into tests/codemem/fixtures/tools_list_contract.json
  - on fastmcp 2.14.7: lock, banner and contract tests fail with AssertionError; error-dict and cold-concurrency tests pass
  - commit touches only tests/
- Result Log: Mode: AFK — auto-dispatched. RED committed alone in 5356d6a1 (tests/ only: test_fastmcp3_upgrade.py, fixtures/tools_list_contract.json). Snapshot recorded from main over stdio on fastmcp 2.14.7: 16 tools, no additionalProperties key. On 2.14.7: 3 failed with AssertionError (lock: locked fastmcp 2.14.7; banner: FastMCP banner on stderr; contract: snapshot equal, additionalProperties None not False); error-dict and cold-concurrency pass as guards. ruff clean; private-terms scan 0 hits.

### Sub-step 2.2: Pin and re-lock (local uv, checked with CI's uv)
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.1
- Acceptance Criteria:
  - lock test passes; header diff empty; uv 0.12.3 lock --check and sync --locked rc 0; every added/removed package in fastmcp's tree
- Result Log: Mode: AFK — auto-dispatched. packages/codemem-mcp/pyproject.toml fastmcp>=3.4.10,<4 (root mcp dev pin unchanged). uv.lock re-locked with local uv 0.13.10 (uv lock --upgrade-package fastmcp): fastmcp 2.14.7 -> 3.4.16, +fastmcp-slim 3.4.16, py-key-value-aio 0.3.0 -> 0.4.6, +aiofile +caio, 17 removed incl. diskcache/pydocket/fakeredis/redis/lupa; byte-identical to the prototype lock; all 22 changes in uv tree --universal --package fastmcp (prototype check). Header diff vs main empty; uv 0.12.3 lock --check rc 0, sync --locked rc 0; uv tree has no diskcache/pydocket/fakeredis. New tests: lock + contract pass; banner and cold-concurrency fail until 2.3 (concurrency: index.db.rebuild FileNotFoundError, the race the prototype measured).

### Sub-step 2.3: Server and test API changes
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.2
- Acceptance Criteria:
  - all five new tests and tests/codemem pass; full suite exits 0; uv.lock header still equal to main's
- Result Log: Mode: AFK — auto-dispatched. server.py: both server.tool( calls pass run_in_thread=False; run(transport=stdio, show_banner=False); no other server.py change (diff = 3 lines) [superseded at the §6.6 review, 1df8ffd1: plus a 4-line why-comment, maintainer decision]. test_mcp_server.py: list_tools() iterated as a list. build_server callers: tests + __main__ only, signature unchanged (risk LOW). test_fastmcp3_upgrade.py 5/5 pass; cold-concurrency 5/5 repeats pass; tests/codemem 1206 passed / 0 failed; full suite 4129 passed / 2 skipped / 0 failed (172 s); uv.lock header still equal to main's. Only warning: anyio pytest-plugin CallSpec2 (unrelated).

### Sub-step 2.4: Remove the ignores; dependabot.yml; CHANGELOG
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 2.3
- Acceptance Criteria:
  - deps-audit test and local pip-audit exit 0 with no ignores; OSV re-check line; PYSEC grep empty; CRITICAL_PATH_REVIEW written
- Result Log: Mode: AFK — auto-dispatched. .pip-audit-ignore: header comments only (0 entries). dependabot.yml uv ecosystem ignores mcp + fastmcp semver-major (syntax from GitHub's options reference via Context7). CHANGELOG ### Security bullet names fastmcp 3.4.10 (advisories cited by GHSA alias). deps-audit tests 7 passed; CI deps step run locally under bash -eo pipefail: ignores=0, pip-audit 2.10.1 'No known vulnerabilities found' rc 0 (control on main's lock finds all three IDs). OSV re-check 137 packages, 0 vulns. PYSEC grep prints nothing once .claude/dev/active (plan records, history) is excluded — deviation in context-log. Dependabot critical-path review line in provenance. Local pip-audit runs on /usr/bin/python3 because the uv-managed CPython lacks venv (env defect, reference.md).

### Sub-step 2.5: HARD-gate approval
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 2.4
- Acceptance Criteria:
  - milestone gate passes on deps/fastmcp-3; GATE APPROVAL for the exact Milestone 2 heading in context-log
- Result Log: Mode: HITL — maintainer approved the start and the HARD gate. Boundary on deps/fastmcp-3: code-intel refresh at 996463e0; predicted-vs-actual unpredicted=0; impact overall MEDIUM (dependency upgrade, cascade covered); §6.6 3 reviews 0 CRITICAL / 7 WARNING fixed (950f2939, 1df8ffd1) or deferred to M4; §6.7 conditions pass (4), diagram edges=16 phantom=0 after codemem build, tests 4129 passed, impact unexplained=0 (both re-run after 4a676c4d); §6.8 5 agents 0 CRITICAL / 1 WARNING fixed (4a676c4d) / 10 INFO. Approval record for the exact Milestone 2 heading is in context-log; fastmcp 3.4.16 kept (maintainer).

## Milestone 3: Dependabot merges
- Status: COMPLETE
- Dependencies: Milestone 2
- Gate: SOFT
- Audit-Profile: infra
- Critical-Path: hook-modification
- TDD-Waiver: tooling-config
- Mode: HITL
- Complexity: 35%
- Effort: 1.7 h
- Result Log: Approved by the maintainer at §7.3 (2026-12-18). Merged to main: #102 (setup-uv 10.4.2), #103 (setup-node 7.2.0), #133 (griffe/commitizen/hypothesis; replaces #106 #107 #132), #134 (ruff 0.17.6 + adoption of its expanded default rules in 135 files; replaces #104) → main 16c12be8, CI green. Dependabot ignored rebase on all PRs and recreate on uv PRs (maintainer chose own branches). #105 #108 closed by Dependabot; #131 (textual 8.x) left open (maintainer). Retro aa-ma-impact a3ee7fd0..16c12be8 exit 0, unexplained=0, 4 API-Break lines (values equal). Fences diagram/tests (4129)/impact pass; §6.8 PASS WITH WARNINGS (0 CRITICAL). Log branch merges at Step 4.0.
- Impact-Explained: claude-code/codemem/mcp/server.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: docs/lessons.md — co-change partner left unchanged (PR #134 changed only uv.lock and .py files; the pre-commit ruff hooks pass types: [python] only)
- Impact-Explained: packages/codemem-mcp/src/codemem/aa_ma_integration.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/analysis/git_mining.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/cli.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/diff/symbol_diff.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/draw/io_sinks.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/draw/views.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/incremental.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/indexer.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/journal/lock.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/journal/wal.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/mcp_tools/__init__.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/mcp_tools/queries.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/mcp_tools/sanitizers.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/pagerank.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/parser/ast_grep.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/parser/python_ast.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/resolver.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/safety.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: packages/codemem-mcp/src/codemem/storage/db.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: scripts/bench_codemem.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: scripts/bench_codemem_vs_aider.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: scripts/bench_sweep.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: scripts/check_ai_trailers.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: scripts/check_codemem_doc_drift.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/analysis/cli.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/analysis/finalize.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/analysis/ids.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/analysis/measure.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/analysis/models.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/analysis/report_md.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/analysis/run.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/analysis/secrets.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/analysis/stamp.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/contract_rows.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/deps.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/gate.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/impact.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/render/cli.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/render/coverage.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/render/mermaid_lint.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/tui/app.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/tui/model.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/tui/parser.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/tui/screens/dashboard.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/tui/screens/task_detail.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: src/aa_ma/tui/watcher.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/analysis/conftest.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/analysis/test_contract_doc.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/analysis/test_finalize.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/analysis/test_stamp.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_aa_ma_context.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_ast_grep_parser.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_audit_profile_parser.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_bench_harness.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_callees.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_captions.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_cli_refresh_commits.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_co_changes.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_diagram_waiver_parser.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_doc_drift.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_draw_check.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_draw_cut.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_draw_mermaid.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_file_edges.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_file_impact.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_freshness.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_git_mining.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_hot_spots.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_incremental.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_indexer.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_install_and_cli.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_io_sinks.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_layers.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_location.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_mcp_diagram.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_mcp_server_integration.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_mcp_tools.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_owners.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_pagerank.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_plugin_surface.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_plugin_surface_index.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_python_parser.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_resolver.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_safety_parity.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_sanitize_context_line.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_schema.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_schema_v2.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_symbol_diff.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_symbol_history.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_tdd_waiver_parser.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_trust.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_wal.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_wal_hygiene.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_wal_replay_roundtrip.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_writer_lock.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/codemem/test_x2_envelope.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/perf/test_budgets.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/plan_markers/test_fingerprint.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/plan_markers/test_parser.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/render/test_explorer_fixture.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/render/test_graph.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/render/test_mermaid_lint.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/render/test_milestone_contract_paths.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/render/test_phantom_edge.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/skills/_helpers.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/skills/test_angle6_coverage.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/skills/test_assess_codebase.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/skills/test_doc_drift_split.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/skills/test_doc_drift_tier1.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/skills/test_fence_scaffolding_shared.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/skills/test_fork_manifest.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/skills/test_understand_codebase_rewire.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/skills/test_understand_codebase_v1.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_active_plans_canonical.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_append_sites.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_check_ai_trailers.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_contract_rows.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_deps.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_enforce.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_gate_parity.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_grammar.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_impact.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_impact_codemem_contract.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_prompt_size.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_safe_write_parity.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/test_sync_docs.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/tui/_static_tasks.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/tui/test_app_smoke.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/tui/test_json_output.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/tui/test_parser.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/tui/test_parser_properties.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/tui/test_screens_task_detail.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/tui/test_snapshot.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/tui/test_watcher.py — changed on main by PR #134 (ruff 0.17 adoption, behaviour-preserving; maintainer decision Step 3.2); retro aa-ma-impact a3ee7fd0..16c12be8
- Impact-Explained: tests/security/test_deps_audit.py — run unchanged as the deps gate (7 passed on main 16c12be8)
- Impact-Explained: .github/workflows/security.yml — changed on main by PR #102 (setup-uv 10.4.2) and PR #103 (setup-node 7.2.0); retro aa-ma-impact a3ee7fd0..16c12be8 recorded in provenance
- Impact-Explained: pyproject.toml — changed on main by PR #133 (griffe 2.4.1 pin); retro aa-ma-impact a3ee7fd0..16c12be8 recorded in provenance
- Acceptance Criteria:
  - Step 3.0 takes M2 live: merged, install.sh, live JSON-RPC initialize with serverInfo.name "codemem", main CI incl. deps green, #105 closed with a comment (approved)
  - main checkout on chore/deps-and-hardening-m3-log for all M3 records; nothing committed on a Dependabot branch
  - (revised: see context-log Steps 3.1/3.2) per PR: @dependabot rebase (approved), new head sha, files ⊆ {pyproject.toml, uv.lock, .github/workflows/security.yml}, lock header unchanged, PyPI-only lock sources, action SHA = upstream tag (#102/#103), CI green, DIFF-CHECK line
  - each merge via `sdm.sh finish <n>` in its own worktree → STATUS: OK; operator cleanup only with the maintainer's yes
  - (revised: see context-log Steps 3.1/3.2) #104 gate (ruff check, ruff format --check, ruff --isolated --select S, pytest) passes, else close and redo on deps/ruff-0.17 as its own reviewed unit
  - CRITICAL_PATH_REVIEW naming .github/workflows/security.yml
  - retro aa-ma-impact --milestone 3 unexplained=0 in provenance; Impact-Explained lines for the Contract rows

### Sub-step 3.0: M2 go-live; log branch; rebase requests
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - M2 merged, live initialize response carries serverInfo.name == "codemem", #105 CLOSED
  - log branch checked out; first PR's DIFF-CHECK line written
- Result Log: Mode: HITL — maintainer approved; scope: #132 replaces #108, #131 (textual 0.89→8.2) out of M3, #105 comment approved. M2 go-live: PR #130 MERGED → main a3ee7fd0; main CI Security Scanning (incl. deps job, empty ignores) + CodeQL success; install.sh exit 0 (maintainer); live initialize via the plugin worktree → serverInfo.name codemem, version 3.4.16, no banner. #105 already CLOSED by Dependabot (ignore rule); comment naming #130 posted. Log branch chore/deps-and-hardening-m3-log cut from a3ee7fd0 (retro-impact base). #102: @dependabot rebase got no response in 25 min; @dependabot recreate (approved) gave head d39befe0; first diff-check line written (files=security.yml, pin ok, CI green). Extra (maintainer request): uv-managed CPython 3.13.5/3.11.13 reinstalled — venv restored, uv run pip-audit rc 0.

### Sub-step 3.1: Merge the five small PRs one at a time
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 3.0
- Acceptance Criteria:
  - five DIFF-CHECK and five STATUS: OK lines in provenance
- Result Log: Mode: HITL — maintainer approved the sequence and cleanup. #102 (setup-uv 10.4.2, via @dependabot recreate) merged → 190b4dbd; #103 (setup-node 7.2.0, via recreate) merged → 8f8c160f; both pins equal the upstream tag commits. Dependabot did not act on rebase/recreate for the uv PRs (#106: nothing in 35 min) → maintainer chose an own branch: PR #133 (griffe 2.4.1, commitizen 4.20.1, hypothesis 6.170.40; local uv lock, uv 0.12.3 lock --check/sync --locked rc 0, header unchanged, 91/91 hashes match PyPI, full suite 4129 passed) merged → 2fda0b4a, main CI green; #106 #107 #132 closed with a comment naming #133. Three diff-check and three STATUS: OK lines (not five: three PRs replace five). #131 out of scope (maintainer). Pre-existing slow-test failure found: test_bench_harness e2e (codemem intel does not build a missing index under an empty XDG cache) → M4 TODOS.

### Sub-step 3.2: #104 ruff gate, then merge or redo
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 3.1
- Acceptance Criteria:
  - ruff 0.17 locked on main; main CI green; retro impact exit 0
- Result Log: Mode: HITL — maintainer approved the gate run, then chose to adopt ruff 0.17's expanded default rules. Gate on deps/ruff-0.17: plan's whole-repo gate fails on main with 0.15.9 too (177 findings; CI lints touched files only); 0.17 adds 270 findings in 135 files (expanded default rule set, per ruff changelog). PR #134: lock bump + behaviour-preserving refactor of the 135 files (3 parallel agents + safe auto-fixes), EXE001 file-mode fix, CodeQL test-regex fix; full suite 4129, bats 1019/1019, schemas byte-identical; C1 0 CRITICAL/HIGH, C2 clean. Merged → main 16c12be8, CI green; #104 closed with a comment. ruff 0.17.6 locked on main; retro aa-ma-impact a3ee7fd0..16c12be8 exit 0, unexplained=0.

## Milestone 4: TODOS.md triage
- Status: COMPLETE
- Dependencies: Milestone 3
- Gate: SOFT
- Audit-Profile: docs-only
- TDD-Waiver: docs-only
- Mode: HITL
- Complexity: 50%
- Effort: 3 h
- Acceptance Criteria:
  - 5 read-only agents, one contiguous slice each; every row: verdict, evidence, priority, reason; tables in context-log
  - ≥10 SPOT-CHECK lines (≥2 per slice) before approval; 5 APPROVED slice records
  - one TODOS.md commit meeting checks (a)-(e) of plan.md (Completed moves with evidence; approved priorities only; P1 summary = open P1 set; new entries: option B, bats isolation, CI OSV audit, watchfiles floor; heading set preserved, untouched entries byte-identical)
  - Result Log counts satisfy before = OPEN + PARTLY + DONE + OBSOLETE + already-completed and after = before + new

### Sub-step 4.0: M3 log branch merged; branch; slice TODOS; dispatch 5 agents
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - M3 log branch PR MERGED, install.sh exit 0 (recorded); 5 verdict tables in context-log
- Result Log: PR #135 merged (main 97c374fd, CI green); install.sh exit 0; branch docs/deps-and-hardening-m4-todos; 5 triage tables in context-log (107 entries: OPEN 64, PARTLY-FIXED 27, DONE 15, OBSOLETE 1; 11 P2->P3 proposed)

### Sub-step 4.1: Spot-check; maintainer approval
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 4.0
- Acceptance Criteria:
  - ≥10 SPOT-CHECK lines and 5 APPROVED records
- Result Log: 12 SPOT-CHECK lines (all agree=Y, ≥2 per slice); 5 slice approvals + new-entries table approved by maintainer; duplicates cross-referenced, not merged

### Sub-step 4.2: Rewrite TODOS.md; checks
- Status: COMPLETE
- Mode: AFK
- Dependencies: Sub-step 4.1
- Acceptance Criteria:
  - checks (a)-(e) and the count equation hold; milestone gate passes on the branch
- Result Log: TODOS.md rewritten in one commit (cb7177e7). before=126 after=140 OPEN=64 PARTLY=27 DONE=15 OBSOLETE=1 new=14 (126 = 64+27+15+1+19 already-completed; 140 = 126+14). Checks (a)-(e) PASS: 17 closed under Completed with reason (evidence); 10 priority changes = 10 approved; P1 summary = open P1 set (2); heading set = before + 14 new; 76 untouched entries byte-identical. tests/test_doc_counts.py 7 passed; check_codemem_doc_drift rc 0.

## Milestone 5: Release
- Status: COMPLETE
- Dependencies: Milestone 4
- Gate: HARD
- Audit-Profile: infra
- Critical-Path: version-pipeline
- TDD-Waiver: docs-only
- Mode: HITL
- Complexity: 45%
- Effort: 1.4 h
- Acceptance Criteria:
  - Step 5.0 takes M4 live and merges RELEASE-CHOICE, DATE-CHECK planned and the GATE APPROVAL ("go to cut — k/k pre-cut criteria"; title = this heading)
  - release.sh preconditions: clean tree incl. untracked, HEAD == origin/main
  - `date +%F` re-run before the cut equals the planned date (no file write)
  - cut with local uv (no 0.12.3 shim — M2 prototype: 0.12.3 lock rewrites revision 5→3), then uv 0.12.3 lock --check rc 0: dry-run exit 0, then --no-push; bump commit's uv.lock diff = project version line only, header unchanged; else stop, the maintainer rolls back
  - publish after the maintainer's approval: git push --follow-tags origin main; gh release create (release.sh:96-99)
  - tag and release exist; main CI success; install.sh exit 0
  - close-out branch: CRITICAL_PATH_REVIEW naming VERSION, retro aa-ma-impact --milestone 5 unexplained=0, Impact-Explained lines, MAIN-PUSH APPROVED, observed date, TESTS_VERIFIED; merged

### Sub-step 5.0: M4 go-live; release choice and approval record merged
- Status: COMPLETE
- Mode: HITL
- Dependencies: None
- Acceptance Criteria:
  - M4 merged, install.sh, main CI success; RELEASE-CHOICE, DATE-CHECK planned and GATE APPROVAL on origin/main
- Result Log: M4 merged (PR #136, main 584e4ad0, main CI success); install.sh exit 0; RELEASE-CHOICE minor / evals=skip; DATE-CHECK planned=2026-12-18 constants=none; M5 HARD-gate approval (go to cut, 4/4) in context-log; records branch chore/deps-and-hardening-m5-release-records merged via /sole-dev-merge (PR number recorded at 5.2)

### Sub-step 5.1: Date re-check, dry-run, no-push cut with local uv, uv 0.12.3 lock check, approved publish
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 5.0
- Acceptance Criteria:
  - tag and release exist; CI green; install.sh exit 0
- Result Log: date re-check 2026-12-18 = planned; dry-run rc 0; --no-push cut with local uv: bump 5994da01 + annotated tag v0.22.0; bump uv.lock diff = project version line only, header unchanged (revision 5); uv 0.12.3 lock --check rc 0, sync --locked no changes; maintainer approved publish; git push --follow-tags origin main (614a7a8f..5994da01, tag v0.22.0); gh release v0.22.0 (not draft); ls-remote tag 36763fca; main CI Security Scanning + Push on main success at 5994da01; install.sh exit 0 (live worktree 5994da01)

### Sub-step 5.2: Close-out branch merged
- Status: COMPLETE
- Mode: HITL
- Dependencies: Sub-step 5.1
- Acceptance Criteria:
  - chore/deps-and-hardening-m5-close MERGED; latest main CI success; git status clean
- Impact-Explained: CHANGELOG.md — changed by the release bump commit 5994da01 (`## Unreleased` → `## v0.22.0 (2026-12-18)`), outside this branch's window
- Impact-Explained: README.md — changed by the release bump commit 5994da01 (Current version line), outside this branch's window
- Impact-Explained: pyproject.toml — changed by the release bump commit 5994da01 (version 0.21.0 → 0.22.0), outside this branch's window
- Impact-Explained: VERSION — changed by the release bump commit 5994da01 (`__version__ = "0.22.0"`), outside this branch's window
- Impact-Explained: uv.lock — changed by the release bump commit 5994da01 (project version line only; header unchanged), outside this branch's window
- Impact-Explained: SECURITY.md — co-change partner of VERSION; left unchanged: it carries no version string, and this plan added no skill, agent or hook, so its counts stand (tests/test_doc_counts.py passes)
- Impact-Explained: docs/spec/claude-code-foundations.md — co-change partner of VERSION; left unchanged: no version string, asset counts unchanged in this plan (tests/test_doc_counts.py passes)
- Impact-Explained: TODOS.md — close-out fix of the PR #137 review MEDIUM (the loader grep hint now finds all six files)
- Result Log: chore/deps-and-hardening-m5-close from main 5994da01 (v0.22.0): MAIN-PUSH APPROVED, RELEASE (matches RELEASE-CHOICE), DATE-CHECK observed=2026-12-18, version-pipeline review naming VERSION, retro aa-ma-impact 614a7a8f..v0.22.0 unexplained=0, 8 Impact-Explained lines (bump 5994da01), PR #137 MEDIUM fixed in TODOS; merged via /sole-dev-merge as the milestone's last act (PR number and main CI in the completion report)
