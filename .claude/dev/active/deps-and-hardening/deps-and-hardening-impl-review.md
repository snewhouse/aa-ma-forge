# Impl Review Report: deps-and-hardening / Milestone 1
Generated: 2026-12-17T12:30:00Z | Audit-Profile: full | Budget: normal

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
