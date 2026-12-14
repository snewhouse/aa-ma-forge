# [task-name] Tasks (HTP)

<!-- AA-MA Tasks Template — Hierarchical Task Planning (HTP) Roadmap
     ================================================================
     This file is the execution roadmap for the task. It models milestones
     as high-level nodes and sub-steps as low-level actions, with explicit
     dependencies, state tracking, and result logging.

     HTP replaces simple checklists with structured hierarchy:
       ## Milestone = High-level goal with acceptance criteria and gate control
       ### Sub-step = Concrete action that produces a verifiable result

     Key principles:
     - All statuses start as PENDING
     - Mark ACTIVE when work begins, COMPLETE when acceptance criteria are met
     - Never proceed to the next task until the current task is fully synced
     - Complexity >= 80% requires human review or Chain-of-Thought reasoning
     - Result Log is MANDATORY after every sub-step — never batch to end of milestone

     Replace all [bracketed placeholders] with actual values.
     Delete these HTML comments once the file is populated.
-->

_Hierarchical Task Planning roadmap with dependencies and state tracking._

## Milestone 1: [Title]

<!-- Milestone = a high-level goal with measurable acceptance criteria.
     Every milestone MUST include ALL of these fields. -->

<!-- Status: PENDING | ACTIVE | COMPLETE
     - PENDING: not yet started
     - ACTIVE: work in progress (only ONE milestone should be ACTIVE at a time)
     - COMPLETE: all sub-steps done and acceptance criteria verified -->
- Status: PENDING

<!-- Dependencies: list prerequisite milestone IDs, or "None" if this is the first.
     Canonical form: "Milestone 1" or "Milestone 1, Milestone 2"; another plan's
     milestone is "<task-slug> Milestone 5". -->
- **Dependencies:** None

<!-- Complexity: 0-100%. Measures implementation difficulty.
     - 0-40%: straightforward, well-understood work
     - 41-79%: moderate complexity, some unknowns
     - 80-100%: HIGH COMPLEXITY — requires human review or deep reasoning
     Append the warning flag when >= 80%: "85% ⚠️ HIGH COMPLEXITY" -->
- **Complexity:** [N%]

<!-- Gate: SOFT | HARD — controls how finalization enforces human approval.
     - SOFT (default): convention-based — agent is instructed to seek approval
     - HARD: artifact-enforced — execution commands REFUSE to advance without
       a signed approval entry in context-log.md (see spec §IX Gate Classification)
     Use HARD for: irreversible actions, architectural decisions, external API
     integrations, production deployments -->
- **Gate:** SOFT

<!-- Mode: HITL | AFK — controls whether the task requires human interaction.
     - HITL (Human In The Loop): pauses for user input, review, or decision
     - AFK (Away From Keyboard): can be fully auto-dispatched to agents
     Use HITL for: architectural decisions, client-facing language, scope changes,
     irreversible actions, external API credential setup
     Use AFK for: implementation from clear specs, test writing, file creation,
     mechanical refactoring, documentation generation -->
- **Mode:** AFK

<!-- Critical-Path: OPTIONAL flag. When set to one of the canonical values
     (auth-flow | data-xform | external-api | version-pipeline | doc-count-drift |
     hook-modification — see claude-code/rules/engineering-standards.md Theme 1),
     the milestone HARD gate requires a [ts] CRITICAL_PATH_REVIEW provenance entry
     before COMPLETE. Omit if no critical path applies.
     Novel values are rejected by Skill(plan-verification) — add new values via
     plan + ADR. Add `- Critical-Path: <value>` only when it applies; an empty
     value is a gate error (exit 2). -->

<!-- Prototype-Required: OPTIONAL flag. When set to YES, the milestone HARD gate
     requires a [ts] PROTOTYPE — <milestone heading> — <verdict> — verdict-changes-plan: YES|NO
     provenance entry before COMPLETE; YES (the verdict changes the plan) triggers a
     plan-verification Angle-3 impact check on the decision delta.
     Use for milestones with material implementation uncertainty where a throwaway
     POC is the right de-risking step. Add `- Prototype-Required: YES` only when
     it applies; an empty value is a gate error (exit 2). A sub-step's YES rolls
     up to the milestone gate. -->

<!-- Acceptance Criteria: measurable, falsifiable conditions that prove the milestone
     is complete. Each criterion MUST be testable — if you cannot write a single-line
     pytest assertion from it, the criterion is not specific enough.
     Banned phrases: "handles edge cases gracefully", "works as expected",
     "validates input correctly", "behaves correctly for" -->
- **Acceptance Criteria:**
  - [Criterion 1 — must be testable and specific]
  - [Criterion 2]

<!-- Impact-Explained: added during execution, one line per file §6.7 fence 4 (IMPACT_VERIFIED,
     ADR-0027) reports as unpredicted, predicted-unchanged or a missed co-change partner:
     `- Impact-Explained: <path> — <reason>`. No reason, no explanation. Runbook:
     claude-code/skills/execute-aa-ma-milestone/references/impact-gate.md -->

### Sub-step 1.1: [Action description]

<!-- Sub-step = a concrete, atomic action that produces a verifiable result.
     Sub-steps live under their parent milestone (### under ##). -->

<!-- Status: PENDING | IN_PROGRESS | COMPLETE | BLOCKED | SKIPPED | DEFERRED -->
- Status: PENDING

<!-- Mode: HITL | AFK — inherited from milestone unless overridden.
     Override when a specific sub-step needs human input even though the
     milestone is AFK, or vice versa. -->
- **Mode:** AFK

<!-- Dependencies: list prerequisite sub-step IDs within this milestone,
     or "None" if this is the first sub-step.
     Canonical form: "Sub-step 1.1" or "Sub-step 1.1, Sub-step 1.2" -->
- **Dependencies:** None

<!-- Critical-Path: OPTIONAL flag at sub-step level. Same enum as milestone.
     Use to flag a single high-stakes sub-step within an otherwise routine milestone;
     its value rolls up to the milestone gate (the milestone's own value wins; sub-steps
     that disagree are a gate error). Add `- Critical-Path: <value>` only when it
     applies; an empty value is a gate error (exit 2). -->

<!-- Prototype-Required: OPTIONAL flag at sub-step level. Same semantics as milestone.
     Use to flag a single uncertain sub-step; its YES rolls up to the milestone
     gate. Add `- Prototype-Required: YES` only when it applies; an empty value
     is a gate error (exit 2). -->

<!-- Acceptance Criteria: specific conditions for THIS sub-step.
     Optional at sub-step level if the milestone criteria are sufficient. -->
- **Acceptance Criteria:**
  - [Specific condition for this sub-step]

<!-- Result Log: MANDATORY after completion. Write specific evidence:
     commit hashes, test pass/fail counts, file paths created, error messages fixed.
     NEVER leave blank after marking COMPLETE.
     NEVER batch Result Log updates to "end of milestone" — this is the #1 cause
     of sub-step drift. Write immediately after each sub-step completes. -->
- **Result Log:**

### Sub-step 1.2: [Action description]
- Status: PENDING
- **Mode:** AFK
- **Dependencies:** Sub-step 1.1
- **Acceptance Criteria:**
  - [Specific condition for this sub-step]
- **Result Log:**

---

## Milestone 2: [Title]
- Status: PENDING
- **Dependencies:** Milestone 1
- **Complexity:** [N%]
- **Gate:** SOFT
- **Mode:** HITL
- **Acceptance Criteria:**
  - [Criterion 1]
  - [Criterion 2]

### Sub-step 2.1: [Action description]
- Status: PENDING
- **Mode:** HITL
- **Dependencies:** None
- **Acceptance Criteria:**
  - [Specific condition for this sub-step]
- **Result Log:**

### Sub-step 2.2: [Action description]
- Status: PENDING
- **Mode:** AFK
- **Dependencies:** Sub-step 2.1
- **Acceptance Criteria:**
  - [Specific condition for this sub-step]
- **Result Log:**
