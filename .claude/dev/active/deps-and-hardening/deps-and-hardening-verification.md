# Verification Report: deps-and-hardening
Generated: 2026-12-17 | Mode: automated | Revision: 3 (2 revise loops)

## Summary
- CRITICAL: 7 findings (6 resolved, 1 disputed)
- WARNING: 33 findings (folded into the plan or recorded as out of scope; 0 open)
- INFO: 25 findings
- Overall: PASS WITH WARNINGS (final loop); the loop-2 warnings and notes were then applied to the plan

## Angle 1: Ground-Truth Audit
### Findings
- No CRITICAL. 24 claims confirmed against the code (sync.py:422, install.sh hooks/lib, test_sync.py:102-103, private_terms.py:129, server.py:30/97/327/330/351, pyproject pins, uv.lock versions, .pip-audit-ignore, security.yml uv 0.12.3, sdm.sh cmd_finish, release.sh flags, VERSION).
- WARNING: `test_mcp_server.py:165` iterates `.items()`, so it needs more than a rename (fixed: list iteration).
- WARNING: `tests/security/test_deps_audit.py` pins dependabot.yml and setup-uv (fixed: in the M2/M3 Tests).
- WARNING: `src/aa_ma/sync.py` is in no Critical-Path glob (noted: the M1 review covers the hook behaviour change).

## Angle 2: Assumption Extraction & Challenge
### Assumptions Identified
1. CRITICAL (resolved): per-call SQLite connections were assumed to make fastmcp 3's worker threads safe. Contradicted: the cold build uses a fixed `<db>.rebuild` name and an `fcntl.lockf` lock that does not exclude threads (journal/lock.py:87-90, incremental.py:436-438). Fix: `run_in_thread=False`, plus a cold-concurrency test.
2. CRITICAL (resolved): the plan assumed AA-MA commits could follow every sub-step in M3 and M5. They would land on Dependabot branches or a dirty main. Fix: a log branch, Dependabot worktrees, and a close-out branch.
3. WARNING (fixed): git-config isolation must run in `pytest_configure` so module-scoped fixtures are covered.
4. VERIFIED: the full suite passes under isolation (4116 passed, 5 skipped at 48bf3c8d).
5. VERIFIED: diskcache leaves the tree; an OSV querybatch over all 151 locked packages found advisories only in diskcache 5.6.3 and fastmcp 2.14.7.
6. WARNING (fixed): #105 would also pull fastmcp 4.2.8, so Dependabot now ignores fastmcp majors too.
7. VERIFIED: PyPI's feed misses PYSEC-2026-338, which only OSV lists (moved to TODOS).
8. WARNING (fixed): research files must be committed; TODOS has 5 `##` sections (heading-set check); the M2 rollback window closes 2027-01-12.

## Angle 3: Impact Analysis on Proposed Changes
### Files Affected
- No CRITICAL. A full suite run under process-wide isolation: 4116 passed, 0 failed.
- `src/aa_ma/sync.py`, MEDIUM: the hook now runs and can refuse a sync; 9 flagged sites today, none in plan files. Fix: CHANGELOG note plus the `[security-bypass: …]` marker.
- `tests/conftest.py`, MEDIUM: a function-scoped fixture misses module-scoped fixtures. Fixed via `pytest_configure`.
- `claude-code/codemem/mcp/server.py`, MEDIUM: loaded in 6 places; the integration and x2 tests are now conditional Contract rows.
- M5, MEDIUM: commitizen `pre_bump_hooks` run `uv lock`. `uv.lock` is now in the Contract, with a uv 0.12.3 shim and a `--no-push` diff check.
- Missing step added: run `install.sh` after each merge (go-live at the next milestone's N.0).

## Angle 4: Acceptance Criteria Falsifiability
### Criteria Audit
- 15 warnings: actions that leave no artefact (spot-checks, date check, diff check), undefined quantities ("aliases as today", "declared files", "counts reconcile"), and Step 1.1's test count. All rewritten with a recorded line or a command and its pass condition (SPOT-CHECK, DIFF-CHECK, DATE-CHECK, RELEASE-CHOICE, MAIN-PUSH APPROVED; the count equation; the heading-set check).
- Safety: the git-isolation RED test uses a temp HOME, never the real `~/.gitconfig`.
### Score: 38/53 falsifiable at revision 1 (72%); 53/53 after revision 2. Banned terms: none.

## Angle 5: Fresh-Agent Simulation
### Implementation Barriers
- CRITICAL disputed: "AA-MA files missing". Phase 5 creates them after verification, by design.
- CRITICAL resolved: `test_security_check_ignores_hook_outside_lib` fails today, so it is RED, not a guard.
- CRITICAL resolved: "every other test passes" cannot hold in either run. Step 1.1 now names the as-is run, with 4 AssertionError plus the `test_crlf_preserved` CalledProcessError.
- WARNINGs fixed:
  - The fixture moves in the GREEN commit.
  - RED commits are made by hand, then `aa-ma-sync --aa-ma-only`.
  - The research files are in the M1 Contract, since fence 4 does not exclude `docs/research`.
  - The banner test is RED on 2.14.7.
  - Step 2.0 records go on `deps/fastmcp-3`, and the prototype runs in a worktree.
  - The concurrency test harness is specified.

## Angle 6: Specialist Domain Audit
### Specialists Dispatched: Engineering Standards (always), API Contract (MCP tool surface), Security
- **Engineering standards:**
  - All enums are canonical (checked with the parsers); Critical-Path declared equals derived for every milestone; §13 lint is clean.
  - CRITICAL ×2 resolved: fence 4 has an empty window for M3 and M5. Fix: a retro `aa-ma-impact --base --head` run plus `Impact-Explained:` lines.
  - WARNINGs fixed: post-merge evidence moves to the next N.0; the M2 `Impact-Explained` lines; the #104 fallback is its own reviewed unit; the M5 approval scope is "go to cut".
  - INFO applied: one canonical Mode per sub-step in tasks.md; exact CRITICAL_PATH_REVIEW tokens; §13 nodes for the research docs and README.md.
- **API contract** (measured on 2.14.7, 3.4.10 and 3.4.16):
  - The 16 tools' names, descriptions, parameters, outputSchema, structuredContent and text are byte-identical.
  - The only change is `additionalProperties: false` on every inputSchema. A snapshot test plus an error-dict test now pin this.
  - `server.tool(fn, name=, run_in_thread=False)` exists in 3.4.10+.
- **Security:** no CRITICAL or HIGH.
  - MEDIUM fixed: the OSV re-check runs on the new lock.
  - LOWs fixed: PyPI-only lock sources in Dependabot PRs; action SHA checked against the upstream tag; U+FEFF stripped on every terms line.
  - The plan and research files contain 0 private-term hits, 0 home paths and 0 e-mails.

## Revision History
- v1: 2026-12-17. Wave 1 had 2 CRITICAL and 28 WARNING; Wave 2 had 5 CRITICAL (1 disputed) and 20 WARNING → FAIL.
- v2: 2026-12-17. Loop 1: 6 CRITICALs resolved, 1 new CRITICAL (M5 DATE-CHECK vs clean tree) → FAIL.
- v3: 2026-12-17. Loop 2: all resolved; 2 WARNING + 5 INFO → PASS WITH WARNINGS. The warnings (PYSEC grep pathspec; contract-snapshot RED) and the INFOs were applied afterwards.

## Re-check: Angle 3 on the M2 prototype decision delta (2026-12-17)
Trigger: `PROTOTYPE — Milestone 2 … — YES — verdict-changes-plan: YES`. One impact agent, read-only.
- Result: **PASS WITH WARNINGS** — 0 CRITICAL, 10 WARNING, 2 INFO.
- OK: CI (`setup-uv 0.12.3`, `uv sync --locked`, `uv export --frozen`) has accepted `revision = 5` since 01acbcea; commitizen `pre_bump_hooks` and `release.sh` read only the version line; no test reads the lock header; integration + x2-envelope tests use only `get_tool`/`tool.run`/`structured_content` (unchanged in 3.4.16); Contract unchanged (Risk 1 fallback not taken); Step 2.1 RED/GREEN split unaffected.
- WARNINGs fixed in the plan/tasks/reference the same day: M2 lock criterion and Step 2.2 criterion (local uv + uv 0.12.3 `lock --check`/`sync --locked`); harness wording (`error` None); M3 Risk 2 and M5 cut (no uv 0.12.3 shim — it would rewrite the header and trip M5's stop rule); reference.md lock fact; deps table and §13 Flow wording; Impact-Explained lines (already in 20c7cf50).
- Open (flagged, not fixed here): `docs/lessons.md` L-069 prescribes locking with CI's uv; it needs narrowing (lesson candidate for the maintainer's approval).
