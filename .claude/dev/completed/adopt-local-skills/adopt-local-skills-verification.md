# Verification Report: adopt-local-skills
Generated: 2026-12-14 | Mode: automated | Revision: 3

## Summary
- CRITICAL: 16 findings (16 resolved in plan rev 2–3)
- WARNING: about 40 findings (the material ones were folded into rev 2–3; the rest are noted below)
- INFO: about 15
- Overall: PASS WITH WARNINGS (rev 3: no open CRITICAL; `aa-ma-lint-views` render PASS, phantom=0, 0 undrawn Contract paths)

## Angle 1: Ground-Truth Audit
Resolved CRITICALs:
1. The bats file under `tests/skills/` would never run in CI. Moved to `tests/commands/commit-and-push-detect-checks.bats`, which CI's `bats tests/commands/*.bats` glob covers.
2. Main was 1 ahead of origin. `f2763d12` was pushed with Ste's yes, so main == origin/main.
3. No test read verification-standards.md, so its criterion was vacuous. Added `tests/skills/test_plan_authoring_ssot.py`.
4. The count sites were wrong: CLAUDE.md "Key Constraints" holds no count. The real sites are listed in reference.md (SECURITY.md:11 plus its name list, foundations:93 and :73, README:214 and :232, CLAUDE.md:55 local).
Open WARNINGs: test_doc_counts does not cover CLAUDE.md (manual, local).

## Angle 2: Assumption Extraction & Challenge
Resolved CRITICALs:
1. shellcheck would fail on `test_tier1.sh` (SC2038, SC2155, SC2015). Fixed in code in M4.
2. "/sole-dev-merge asks before pushing main" was false. Ste types it per milestone (G5).
3. One branch cannot span all milestones, because sdm deletes the branch on merge. Now one branch per milestone, with go-live in step N.0.
4. main ≠ origin/main. Same fix as Angle 1 #2.
5. Retired names have callers outside `commands/`: doc-auto-render and `aa-ma-specification.md:485`. Patched in 5.0 and 6.0; the grep now spans commands, skills, rules, hooks and docs.

Verified: install.sh backs up and replaces real dirs and never touches regular command files; the footer helper is installed; pytest-wraps-bash has precedent; removing the allowlist entry is required.

Open WARNINGs:
- The PROBE proves the frontmatter parses, while readlink proves the link. Both are now required (G6).
- G3 heading and ID quirks (handled: max + 1, category sections).

## Angle 3: Impact Analysis on Proposed Changes
Resolved CRITICALs:
1. `disable-model-invocation: false` in the local rigor and double-check fails `test_the_flag_is_never_spelled_any_other_way`. The key is dropped.
2. The orphan pin would fail for 5 new skills. Each gets a real inbound reference (Ste's choice).
3. The CI bats path. Same fix as Angle 1 #1.
4. CLAUDE.md is gitignored. Removed from Contracts and edited locally.

Folded-in WARNINGs:
- L-ID remaps in 8 forge files (M3);
- README slash list, Skills table and double-check passage;
- foundations tables;
- the SECURITY.md name list;
- the Promotion term versus "Adoption" (CONTEXT.md);
- no provenance comment on double-check (an Adaptation has none, so test_fork_manifest is not triggered);
- dangling names inside fixtures and scripts;
- TOCs for references over 100 lines;
- the xref docstring;
- the python-quality-gates "automatically enforced" claim.

## Angle 4: Acceptance Criteria Falsifiability
- rev 1: 49/67 falsifiable (73%).
- rev 3: the 18 rewrites are applied. PROBE is defined once in reference.md; the 14 sources are enumerated; the shingle method is defined; grep-based negatives replace prose; regen is checked with `git diff --exit-code`; the release dry-run review has an artefact; the "Use when" literal is used.
- Remaining judgement criterion: "rule semantics unchanged" in G1 (mitigated by a saved `diff -r` reviewed per milestone).

## Angle 5: Fresh-Agent Simulation
Resolved CRITICALs, all about the G1 design (term list, tokeniser, plaintext home, helper location): a plaintext local list with a substring match, plus `tests/skills/_private_terms.py` and its test, added to the M0 Contract.

Folded-in WARNINGs:
- per-file md5 (G7);
- shingle file path and normalisation;
- slash-count meaning;
- sdm TODOS.md and auto-fix commits explained via `Impact-Explained:`;
- the ops-mode Quick Commands row;
- the rigor description rewrite (Ste: broad triggers);
- the triage usage-count method.

## Angle 6: Specialist Domain Audit
Specialists dispatched: Engineering Standards Auditor (always) and Security/Privacy.

Structural checks: #12 present; Critical-Path, Audit-Profile and TDD-Waiver values canonical (parsed); RED step per code milestone; §13 lint PASS.

Resolved:
- [CRITICAL] Unsalted digests in a public repo are reversible. Replaced by a local plaintext list that CI skips with a stderr line (Ste).
- [WARNING] CRITICAL_PATH_REVIEW was missing in M1–M5. Added per milestone.
- [WARNING] VERSION was missing from the M6 Contract. Added and drawn.
- [WARNING] The maintainer name versus the G1 list. The name is not private (already public in git and ADR-0019); the nickname as addressee is caught by the public regex.
- [INFO] Footer helper resolution is now skill-relative, then `~/.claude`, with `[[ -r ]]`, failing closed.
- [INFO] The tarball is chmod 600.
- [INFO] Global lesson IDs are labelled "global lesson".

Fence-4 derivation: only M6 derives a value (version-pipeline, via VERSION), and it is declared. No milestone touches the hook-modification globs.

## Revision History
- v1: 2026-12-14 — wave 1: 11 CRITICAL, about 30 WARNING → FAIL.
- v2: 2026-12-14 — rev 2 plan; wave 2: 5 CRITICAL (G1 design ×4, digests reversible), about 10 WARNING → FAIL.
- v3: 2026-12-14 — rev 3: all 16 CRITICALs resolved; lint PASS, coverage 0 undrawn → PASS WITH WARNINGS.
