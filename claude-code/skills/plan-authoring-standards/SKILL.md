---
name: plan-authoring-standards
description: "Enforceable checks for authoring and reviewing AA-MA plans: API integration contracts, dependency classification, schema completeness, falsifiable acceptance criteria, py.typed deliverables, precision-claim scope boundaries, Pydantic polymorphism, state-machine completeness, vertical slicing, cross-session coordination. Use when writing, verifying, or reviewing any AA-MA plan."
---

# Plan Authoring Standards

Eleven checks, PAS-01 to PAS-11, distilled from a multi-round plan verification. Cite them by
PAS ID in plan findings.
These are enforceable checks, not style guidelines. Apply during plan authorship and plan review.

## API Integration Contracts (PAS-01)

When a plan contains any external API call, the plan MUST include:
- Exact authentication scheme and header name (e.g., `X-API-Key`, not `Authorization: Bearer`) — verified against the OpenAPI spec, not inferred from memory
- Base URL and environment variants — verified against the spec
- At least one complete sample request

Do not rely on prior project knowledge or similar-looking headers. Embed these facts in the reference file so implementing agents cannot guess.

## Dependency Classification (PAS-02)

Every dependency in a plan must be classified before the plan is signed off:

| Class | Install | Criteria |
|-------|---------|----------|
| Required | Always | Core value is unavailable without it |
| Optional extra | `pip install pkg[extra]` | Gates a specific opt-in feature |
| Dev-only | Not shipped | Test/lint/build tools |

Test for required vs optional: "Can a user use the library's core value without this package?" If yes, it is optional. Mark it optional in the plan's `pyproject.toml` block.

## Schema Documentation Completeness (PAS-03)

Before writing a schema definition in a plan, count fields in the actual data source (golden file, OpenAPI spec, API example). The documentation must cover ALL fields.

Mandatory check: "Schema says N fields — source has M fields — document M fields."

If the full schema is unknown at plan time, mark the section explicitly:
`> INCOMPLETE — verify against golden data before implementing`

Partial schema documentation creates false confidence and is more dangerous than no documentation.

## Falsifiable Acceptance Criteria (PAS-04)

Acceptance criteria must be falsifiable. Each criterion must satisfy: "Given [input X], system produces [output Y] / raises [error Z] / emits [event E]."

If you cannot write a single-line pytest assertion from a criterion, the criterion is not specific enough. Banned phrases in acceptance criteria:
- "handles edge cases gracefully"
- "validates input correctly"
- "works as expected"
- "behaves correctly for"

Run a falsifiability audit over all acceptance criteria before signing off on any plan with more than 5 tasks.

## py.typed Deliverable (PAS-05)

Any task that creates a typed Python package with a public API MUST include `src/<package>/py.typed` (zero-byte PEP 561 marker) in its Required Artefacts list.

Plan review checklist item: "Is this a typed library? If yes, is `py.typed` in Task 1's deliverables?"

## CLAUDE.md Content Specification (PAS-06)

When a plan task requires creating a `CLAUDE.md`, the plan or reference file MUST specify the required sections. Minimum required sections:

1. Project description (one-line summary)
2. Package manager and install command
3. Test command with marker tiers (fast/full/live)
4. Lint and type check commands
5. One or two architectural constraints critical enough to govern every coding decision
6. Pointer to the architecture doc

"Create CLAUDE.md" without content specification is an incomplete task deliverable.

## Precision Claims Require Scope Boundaries (PAS-07)

Any claim that a system makes a class of error "impossible" or "structurally prevented" must specify:
- The exact error class that IS prevented (with a concrete example)
- A concrete adversarial case that is NOT prevented

Banned unqualified claim forms:
- "makes X impossible"
- "structurally prevents Y"
- "eliminates Z"

Required qualified form: "makes **syntactic** X impossible; semantic X remains possible via [mechanism]."

## Pydantic Polymorphism (PAS-08)

When a Pydantic v2 model contains `list[BaseClass]` where instances are subclasses with unique fields, the plan MUST specify ONE of:

1. A `type` discriminator field with `Annotated[Union[...], Discriminator("type")]`
2. Explicit documentation that the model is in-memory only (no JSON serialization/deserialization)
3. A custom serializer that preserves subclass type information

Plan review checklist: "Any `list[BaseClass]` where subclasses carry unique fields? If yes, is the serialization strategy specified?"

## State Machine Completeness (PAS-09)

When a plan specifies a state machine (explicit or implicit), require:

- Every non-initial state has at least one incoming transition
- Every non-terminal state has at least one outgoing transition
- Every terminal state is justified: "This state is terminal because [reason]"

A state with no incoming transitions is unreachable (spec gap).
A non-terminal state with no outgoing transitions is a trap (design bug).
Remove dead states at plan review time — they are zero-cost to remove in the plan and expensive to debug in production.

## Vertical Slicing Heuristic, Tracer Bullets (PAS-10)

Prefer **vertical slices** over horizontal slices when decomposing tasks. Each task should cut through all relevant layers end-to-end (data model → business logic → API → tests), producing a **demoable or verifiable outcome** on its own.

**Vertical slice (preferred):**
```
Task 1.1: User registration end-to-end (model + endpoint + validation + test)
Task 1.2: User login end-to-end (auth logic + endpoint + token + test)
Task 1.3: Password reset end-to-end (flow + email + endpoint + test)
```

**Horizontal slice (avoid for features):**
```
Task 1.1: Create all data models
Task 1.2: Create all API endpoints
Task 1.3: Write all tests
```

**When horizontal slicing IS appropriate:** Infrastructure setup, dependency installation, CI/CD configuration, environment provisioning — work that is genuinely one-layer and must complete before vertical slices can begin.

**Rule of thumb:** If you can't demo or verify a task's output in isolation, it's probably a horizontal slice. Restructure into vertical slices where each produces observable value.

## Cross-Session Coordination (PAS-11)

When an AA-MA plan is active:

- While plan verification is in progress: mark relevant tasks in `tasks.md` with status `BLOCKED — verification in progress` to prevent premature implementation
- When implementation IS authorized: the implementing session MUST create a git worktree (`git worktree add .worktrees/task-N branch-name`) to isolate changes from main
- Sessions MUST NOT commit directly to main while a sibling session is active on the same plan

Two sessions sharing a branch guarantee divergence. Divergence creates reconciliation overhead that exceeds the cost of worktree setup.
