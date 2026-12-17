# Impl Review Report: deps-and-hardening / Milestone 1
Generated: 2026-12-17T12:15:00Z | Audit-Profile: full | Budget: normal

## Summary
- CRITICAL: 0 findings (0 accepted, 0 disputed, 0 deferred)
- WARNING: 1 finding (fixed)
- INFO: 12 findings
- Overall: PASS WITH WARNINGS

Window: 48bf3c8d..6f7cabf6 (merge-base with origin/main .. HEAD at dispatch). Unpredicted files: none.

---

## Code Review (code-reviewer agent)

### Findings
- [WARNING] [duplicated fact]: src/aa_ma/sync.py:36 — the `HOOK_TIMEOUT_S` comment copied the hook's `MAX_PY_FILES=250` (claude-code/hooks/security-static-check.sh:188) by hand. **Fixed:** the comment now names the hook's `MAX_PY_FILES` instead of the number.
- [INFO] [overlapping mechanisms]: claude-code/skills/sole-dev-merge/scripts/private_terms.py:129,136 — `utf-8-sig` and the per-line `replace` both handle U+FEFF. **Applied:** the `# why:` now says which covers what.
- [INFO] [unpredicted]: none.

Scope discipline, mechanism duplication, schema-breaking output, dead code, magic numbers: clean.

---

## Security (security-auditor agent)

### Mechanical pre-check (security-static-check.sh): PASS (ran from `hooks/lib/` on every sync after 670f50e5)

### Semantic findings
- [INFO] src/aa_ma/sync.py:424 — a missing hook lets the sync continue with one stderr line (pre-existing, logged).
- [INFO] src/aa_ma/sync.py:443,451 — OSError or a non-0/2 hook exit continues with a stderr line; exit 2 refuses; a timeout fails closed.
- [INFO] src/aa_ma/sync.py:421-423 — the executed script comes from `$CLAUDE_HOME` or `~/.claude`, both operator-trusted; fixed argv, no shell, scrubbed env.
- [INFO] private_terms.py:136 — other zero-width characters (U+200B, U+2060) in the operator's own terms file would still hide a term; trusted input, out of scope.

The added lines carry no secrets, home paths or e-mails.

---

## TDD Sequence (tdd-sequence-auditor agent)

### Verdict: PASS

### Evidence
- Milestone window: 48bf3c8d .. 6f7cabf6
- First `tests/` commit: 9d08a8ec at 2026-12-17T11:51:44Z (tests only)
- First `src/` commit: 670f50e5 at 2026-12-17T11:52:39Z
- Second behaviour change: f72646db RED (tests only) → 374a2ddb fix
- TDD-Waiver: (none)

### Per-file pairing (informational only)
- src/aa_ma/sync.py → tests/test_sync.py ✅ paired
- claude-code/skills/sole-dev-merge/scripts/private_terms.py → tests/skills/test_private_terms_helper.py ✅ paired
- tests/conftest.py (git isolation) → tests/test_git_isolation.py ✅ paired

INFO: both fix commits also touch tests/ (fixture moved to `hooks/lib/` with the path fix; the approved §6.6 review fixes); private_terms.py lives under claude-code/, checked by hand.

---

## External Library Evidence (context7-evidence-auditor agent)

No new PyPI dependency or MAJOR bump in this milestone (pyproject, uv.lock untouched). The fastmcp 3 / mcp research applies to M2, where this audit re-runs.

---

## Future-Proofing (future-proofing-auditor agent)

- [INFO] src/aa_ma/sync.py:36 — same `250` copy as the code-review WARNING (fixed).
- [INFO] the path `hooks/lib/security-static-check.sh` appears in sync.py and twice in test_sync.py; the tests pin the installer's contract on purpose. Optional constant not taken (YAGNI).
- [INFO] reference.md cites line numbers (`pyproject.toml:158`, `:26`, codemem `:25`, security.yml pins); all correct at HEAD; frozen record, re-check `pyproject.toml:158` before M2.

Checks #1–#5: clean.

---

## User Override Decisions

None — no CRITICAL findings.

---

# Impl Review Report: deps-and-hardening / Milestone 2
Generated: 2026-12-17T14:45:00Z | Audit-Profile: full | Budget: normal

## Summary
- CRITICAL: 0 findings
- WARNING: 1 finding (fixed, 4a676c4d)
- INFO: 10 findings
- Overall: PASS WITH WARNINGS

Window: d32733ba..50d5bb2d (merge-base with origin/main .. HEAD at dispatch). Unpredicted files: none.

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 0 | 2 | PASS |
| security-auditor | 0 | 0 | 3 | PASS |
| tdd-sequence-auditor | 0 | 0 | 2 | PASS |
| context7-evidence-auditor | 0 | 0 | 0 | PASS |
| future-proofing-auditor | 0 | 1 | 3 | PASS WITH WARNINGS |
| TOTAL | 0 | 1 | 10 | PASS WITH WARNINGS |

## Code Review (code-reviewer)
- Scope: all 9 changed files are Contract rows; the conditional rows (integration, x2-envelope) unchanged with Impact-Explained lines. Mechanism duplication, schema regression (only the declared `additionalProperties: false`), dead code, magic numbers: clean.
- [INFO] CHANGELOG.md:10 — the client-visible schema change sits under `### Security` only. Left as is (one entry for one change).
- [INFO] uv.lock — the lock delta matches plan Risk 3; no other major moves.

## Security (security-auditor)
- Mechanical layer PASS. Lock sources: 137 PyPI registry + 2 workspace editables; no other source. fastmcp 3.x adds no listener for stdio; the update check runs only inside the banner (off); opentelemetry-api only, no exporter. Tests: tmp index, tmp trust store, tmp cwd, no real `.env`.
- [INFO] dependabot.yml:17-23 — could the major ignore block security PRs? **Resolved:** GitHub's docs (Context7 `/github/docs`, controlling-dependencies-updated): "`update-types` only affects version updates, not security updates. Security updates will always be created regardless of the `update-types` setting." CI pip-audit (empty ignores) also catches any new advisory.
- [INFO] uv.lock — fastmcp 3.4.16 was uploaded 2026-12-15, inside Dependabot's 7-day cooldown; hashed, PyPI, known publisher. Raised at the HARD gate.
- [INFO] fastmcp reads `.env` from the server's cwd (unchanged from 2.x; cannot change the transport). No action.

## TDD Sequence (tdd-sequence-auditor)
- PASS: RED 5356d6a1 (tests only, 14:12:07Z) precedes the first implementation commit 99f34682 (14:12:40Z); all later implementation commits follow it.
- [INFO] 9a197ba3 edits test_mcp_server.py (get_tools→list_tools API migration, not a behaviour test).
- [INFO] Prototype-Required: YES without a waiver; test-first held anyway.

## Context7 Evidence (context7-evidence-auditor)
- PASS: fastmcp major bump backed by Context7 `/prefecthq/fastmcp` (context-log:31, before the code) and the measured prototype; dependabot syntax by Context7 `/github/docs` (reference.md). Suggested standard `CONTEXT7 —` provenance line not added: it would carry a back-dated timestamp.

## Future-proofing (future-proofing-auditor)
- [WARNING] tests/codemem/fixtures/tools_list_contract.json — no documented regeneration path. **Fixed (4a676c4d):** module docstring states the snapshot's shape and when/how to regenerate it, and that removing the `blast_radius` alias removes its entry.
- [INFO] MIN_FASTMCP repeats the pyproject floor. **Applied:** comment says it moves with the pin.
- [INFO] `stderr[:300]` twice — left.
- [INFO] TODOS.md:528-530 (fastmcp migration entry) is now done → closes in M4 (planned); add the fixture note to the `blast_radius` removal entry in M4.

## User Override Decisions
None (no CRITICAL findings).
