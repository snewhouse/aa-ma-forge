## Revision Loop (Automated Mode Only)

When result is FAIL:

1. **Present** each CRITICAL finding with:
   - What the plan says (the claim)
   - What reality says (the evidence)
   - Suggested fix
2. **Revise** the plan to address each CRITICAL
3. **Re-run** ONLY the angles that produced CRITICALs (not all 6)
4. **Max 2 revision loops** — if still failing after 2 revisions, escalate to user:
   ```
   Plan still has [N] CRITICALs after 2 revision attempts.
   Manual intervention required. See verification report for details.
   ```
5. **Log** each revision in verification.md Revision History section

## Plan Authoring Standards Checklist

The checks live in one place: `Skill(plan-authoring-standards)`, one PAS ID per check. Load it
for each check's full wording. These are not a 7th angle: they are concrete checks that
strengthen the existing 6. This index says which angle raises each one.

| ID | Standard | Relevant Angle(s) |
|----|----------|-------------------|
| PAS-01 | API Integration Contracts | 1 (Ground-Truth), 6 (Specialist) |
| PAS-02 | Dependency Classification | 2 (Assumptions), 5 (Fresh-Agent) |
| PAS-03 | Schema Documentation Completeness | 1 (Ground-Truth), 6 (Specialist) |
| PAS-04 | Falsifiable Acceptance Criteria | 4 (Falsifiability) |
| PAS-05 | py.typed Deliverable | 5 (Fresh-Agent) |
| PAS-06 | CLAUDE.md Content Specification | 5 (Fresh-Agent) |
| PAS-07 | Precision Claims Require Scope Boundaries | 2 (Assumptions), 4 (Falsifiability) |
| PAS-08 | Pydantic Polymorphism | 6 (Specialist) |
| PAS-09 | State Machine Completeness | 3 (Impact Analysis), 6 (Specialist) |
| PAS-10 | Vertical Slicing Heuristic, Tracer Bullets | 5 (Fresh-Agent) |
| PAS-11 | Cross-Session Coordination | 5 (Fresh-Agent) |

**How to use this checklist:** During each verification angle, scan the plan for elements that trigger the relevant standards (column 3). If a standard applies but the plan does not satisfy the check, raise a WARNING (or CRITICAL if the gap would cause implementation failure). Include the PAS ID (e.g., "PAS-01") in the finding for traceability.

## Integration Points

| Caller | How It Invokes | Mode |
|--------|---------------|------|
| aa-ma-plan Phase 4.5 | After Gate 3, before Phase 5 | User-selected (prompted) |
| `/verify-plan [task]` | Standalone on existing plan | User-selected (prompted) |
| `/execute-aa-ma-milestone` | Pre-execution check | Read-only (warns if missing, doesn't block) |

## Design Reference

Full design rationale: `docs/plans/2026-03-08-aa-ma-plan-verification-design.md`
Evidence base: PAS-01, PAS-03, PAS-04 (`Skill(plan-authoring-standards)`); global lessons L-067, L-068, L-069
