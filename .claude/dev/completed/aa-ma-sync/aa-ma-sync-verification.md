# Verification Report: aa-ma-sync
Generated: 2026-12-14 | Mode: automated | Revision: 3

## Summary
- CRITICAL: 17 findings, all resolved (13 Wave 1 in revision 2, 4 Wave 2 in revision 3)
- WARNING: 65 raised; material ones folded into revisions 2 and 3, rest noted below
- Overall: PASS WITH WARNINGS (0 open CRITICAL). Revision 3 has not had a full re-run; its fixes were checked against the code by me, and §13 lint passes (`aa-ma-lint-views --coverage` rc 0).

## Wave 1: angles 1-4
Counts: Angle 1 ground truth 2 CRITICAL / 6 WARNING; Angle 2 assumptions 5 / 12; Angle 3 impact 4 / 4; Angle 4 falsifiability 2 / 23. Overlapping CRITICALs were merged; each was checked against the code before fixing. Fixes in revision 2:
- `gitutil.git` disables hooks and has a 10 s timeout: the commit is now its own subprocess (300 s).
- Steps have no ACTIVE status and the gate counts only PENDING: steps complete from PENDING or IN_PROGRESS; pending check conditional.
- `sanitize` offsets cannot be mapped back to raw text: masked raw locator.
- Targets were checked after writing: now checked before any write.
- "AA-MA files must be clean" clashed with milestone §5.1/§5.2 and the pre-compact hook: Stephen chose to include them.
- `.importlinter` and `docs/architecture` regen were missing: added.
- Other repos need a launcher: `aa_ma_sync` added.
- Python floor is 3.11, not 3.12.

## Wave 2: angles 5-6
Counts: Angle 5 fresh-agent simulation 2 CRITICAL / 11 WARNING; Angle 6 specialist (security, engineering standards) 2 / 9. Fixes in revision 3:
- `<!--` in `--result` hid later milestones while the gate still passed (reproduced by the simulation agent): comment markers and fence runs refused; milestone list compared before and after.
- Staged set differed from the checked and restored set: S only.
- `--context` newlines could forge a GATE APPROVAL block: both inputs flattened; evidence tokens refused.
- 3.3 CRITICAL_PATH_REVIEW template had `SKILL.md:`, which fence 4's tokeniser keeps attached to the path: fixed.
- Structural checks: #12 present (6 themes); Critical-Path values canonical (data-xform, hook-modification); Audit-Profile on every milestone; Architecture View and Contract blocks present; check 8 clean.

## Warnings carried (not blocking)
- Check-then-write race: same ceiling as the bash helper; documented.
- Agents bypass Claude-side signature and drift hooks via the tool; both redundant by construction; recorded in ADR-0029.
- Step skill and tasks template still say ACTIVE for steps until M3.

## Revision history
- v1: 2026-12-13 — draft (92754e4).
- v2: 2026-12-13 — Wave 1: 13 CRITICAL fixed (3933e6b).
- v3: 2026-12-14 — Wave 2: 4 CRITICAL fixed, decision 7 added → PASS WITH WARNINGS.
