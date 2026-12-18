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

---

# Impl Review Report: deps-and-hardening / Milestone 3
Generated: 2026-12-18T06:13:21Z | Audit-Profile: infra | Budget: normal

## Summary
- CRITICAL: 0 findings
- WARNING: 5 findings (3 record fixes applied; 2 tooling items → M4 TODOS / maintainer choice)
- INFO: 10 findings
- Overall: PASS WITH WARNINGS

Window: main a3ee7fd0..16c12be8 (the milestone's changes reached main through PRs #102, #103, #133, #134) plus the log branch records. Unpredicted files: none. PR-level C1/C2 reviews already covered #133 and #134.

| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 3 | 5 | PASS WITH WARNINGS |
| security-auditor | 0 | 0 | 1 | PASS |
| future-proofing-auditor | 0 | 2 | 4 | PASS WITH WARNINGS |
| TOTAL | 0 | 5 | 10 | PASS WITH WARNINGS |

## Code Review (code-reviewer)
- Verified: #102/#103 pins = upstream tag commits (8 setup-uv, 1 setup-node), no other workflow line changed; #133 lock lines only; PR states (merged/closed/open #131) as recorded; the 4 API-Break values equal; CRITICAL_PATH_REVIEW files = the derived set; retro impact re-run exit 0.
- [WARNING] tasks.md Impact-Explained for docs/lessons.md claimed a change by #134 — **fixed**: reworded as an unchanged co-change partner.
- [WARNING] deviations after the Step 3.2 decision were only in provenance/Result Log — **fixed**: context-log "Step 3.2 follow-ups and M3 boundary notes".
- [WARNING] log branch unpushed and rebased without a note — **noted** in context-log; push at §7.3 with the maintainer's yes.
- [INFO] RETRO line count 137 vs 139 Impact-Explained lines — corrected in context-log; [INFO] API-Break wording `set("…".split())` — fixed; [INFO] IMPACT_VERIFIED on the log branch is vacuous by design — the RETRO line is the evidence; [INFO] plan deviations all recorded; regen ran, stamp-only; [INFO] the C901 why defers rather than justifies — accepted at Step 3.2.

## Security (security-auditor)
- #102/#103: SHAs = tag commits (lightweight tags); release notes tighten behaviour (setup-uv mirror flag, setup-node no longer sends mirror-token to GitHub); permissions/triggers/secrets unchanged.
- [INFO] uv dependency fixes are manual: Dependabot alerts and security updates are disabled in repo settings and the uv version-update job fails on the workspace member; detection holds (pip-audit on push/PR and the weekly cron, empty ignore list). → M4 TODOS (codemem-mcp Dependabot ignore); repo settings are the maintainer's call.

## Future-proofing (future-proofing-auditor)
- [WARNING] pyproject.toml:156 `ruff>=0.4` — the code now depends on 0.17 rule semantics; an older ruff with --fix strips 0.17-only suppressions (happened in M3). Suggested `ruff>=0.17,<0.18`.
- [WARNING] sdm.sh:102-109 runs PATH's ruff, not the locked one. Suggested: run the repo's locked ruff.
- [INFO] griffe exact pin comment accurate; action SHA pins and comment tags match; C901 why comments stay true; logging-and-comments skill text "verified on ruff 0.15.4" worth re-checking on 0.17.6.

## User Override Decisions
None (no CRITICAL findings).

# Impl Review Report: deps-and-hardening / Milestone 4
Generated: 2026-12-18 | Audit-Profile: docs-only | Window: origin/main 97c374fd..HEAD (TODOS.md only)

## Summary
| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| future-proofing-auditor (check #1 only) | 1 | 0 | 1 | BLOCKED → fixed |
| TOTAL | 1 | 0 | 1 | PASS after fix |

## Future-proofing (future-proofing-auditor)
- [CRITICAL] count drift at write: new entry "codemem tests: one server.py module loader, not four copies" — six test files load server.py by path (adds tests/codemem/test_location.py:129, tests/codemem/test_x2_envelope.py:28). Confirmed by the lead: `grep -rln … | xargs grep -ln spec_from_file_location` lists 6.
- [INFO] "two P1 entries are open" (TODOS.md:6) is correct now but undated.
- Dated triage tallies ("all five MEDIUMs", "the nine LOWs", …) checked against their entries; records, not findings.

## User Override Decisions
- CRITICAL count drift: **Accept — fix now** (maintainer, AskUserQuestion 2026-12-18). Heading → "…not per-file copies", What lists all six files plus the grep; the P1 count dated "as of 2026-12-18" (the INFO). Folded into the single TODOS commit (non-interactive autosquash of unpushed commits) → cb7177e7.

# Impl Review Report: deps-and-hardening / Milestone 5
Generated: 2026-12-18 | Audit-Profile: infra | Window: 614a7a8f (main after the Step 5.0 records merge) .. close-out HEAD, incl. bump 5994da01 (v0.22.0)

## Summary
| Agent | CRITICAL | WARNING | INFO | Verdict |
|---|:-:|:-:|:-:|---|
| code-reviewer | 0 | 0 | 4 | PASS |
| security-auditor | 0 | 0 | 1 | PASS |
| future-proofing-auditor (#1, #3) | 0 | 0 | 1 | PASS |
| TOTAL | 0 | 0 | 6 | PASS |

## Code Review (code-reviewer)
- Bump 5994da01 = the 5 Contract files, one line each, all 0.22.0; uv.lock project line only, header unchanged; README line = RELEASE-CHOICE headline; CHANGELOG heading dated 2026-12-18 = DATE-CHECK. Retro impact re-run identical (unexplained=0).
- [INFO] TODOS.md unpredicted — the PR #137 MEDIUM fix; Impact-Explained recorded; hint lists all six loader files.
- [INFO] provenance not in time order (STEP COMPLETE 5.1 appended before the earlier-stamped MAIN-PUSH APPROVED line); content correct.
- [INFO] two fence lines uncommitted at review time — committed before the boundary closes.
- [INFO] release.sh bump commits carry `[ad-hoc]`, not the plan signature (as at v0.21.0); records cite 5994da01 directly.

## Security (security-auditor)
- Annotated tag 36763fca → 5994da01 on origin; Release v0.22.0 not draft; release body byte-identical to the CHANGELOG v0.22.0 section; no secrets or personal data in the window.
- [INFO] the tag's tagger field carries the maintainer's git e-mail — standard metadata already on every public commit.

## Future-proofing (future-proofing-auditor)
- [INFO] "Six test files" (TODOS.md:660) is right today; the entry carries the grep that re-derives it.
- No new dependency pin; dated CHANGELOG figures are records.

## User Override Decisions
- None (no CRITICAL).
