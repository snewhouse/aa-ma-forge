# Advanced Agentic Memory Architecture (AA-MA) — Specification

> **Version:** 2.1 (2026-04-05: Added HARD/SOFT gate classification, optional tests.yaml, CHECKPOINT format, plan approval gate, actionable Quality Standards. Inspired by Helix.ml spec-driven workflow research.)
> **Canonical reference** for the AA-MA system. Referenced by CLAUDE.md, skills, and commands.
> **Quick reference:** [aa-ma-quick-reference.md](aa-ma-quick-reference.md)
> **Team guide:** [aa-ma-team-guide.md](aa-ma-team-guide.md)

---

## I. Executive Summary

The Advanced Agentic Memory Architecture (AA-MA) provides a structured external memory system for Claude, designed for long-horizon software and data development. It explicitly manages task context, history, and state to prevent context drift and LLM amnesia. Use AA-MA when developing complex systems, running multi-step analyses, or maintaining continuity across sessions.

---

## II. File Taxonomy

The system uses five specialised documents to segment knowledge, ensuring Claude can efficiently retrieve and prioritise facts, state, and history.

| File Name               | Purpose                                                                                           | Citation |
| ----------------------- | ------------------------------------------------------------------------------------------------- | -------- |
| `[task]-plan.md`        | Core strategy, rationale, and high-level constraints.                                             | [2]      |
| `[task]-reference.md`   | **Strict, immutable facts** (APIs, file paths, constants, finalised specs). High-priority memory. | [2]      |
| `[task]-context-log.md` | Summarised history of architectural decisions, trade-offs, and unresolved bugs (via Compaction).  | [1]      |
| `[task]-tasks.md`       | Hierarchical execution roadmap, dependencies, and persistent state tracking (HTP).                | [6]      |
| `[task]-provenance.log` | Machine-readable log of execution history and Git activity (Telemetry).                           | [7]      |
| `[task]-tests.yaml`     | **Optional.** Machine-readable test definitions linked to milestone acceptance criteria.           | [8]      |
| `[task]-verification.md` | **Optional.** Adversarial verification audit trail from 6 independent angles.                     | [9]      |
| `[task]-impl-review.md` | **Optional.** Post-impl adversarial review report (Phase 6.8; ADR-0005).                          | [9]      |
| `[task]-map.md`         | **Optional.** Pre-plan charting map imported by `/aa-ma-plan --from-map` (typed decision tickets; ADR-0013). | [10]     |

How the files feed each other (load order for a cold agent: `reference.md` first, `tasks.md` second):

```mermaid
flowchart LR
  PLAN[plan.md — strategy, §13 Architecture View] --> REF[reference.md — immutable facts, load FIRST]
  PLAN --> TASKS[tasks.md — HTP roadmap, load SECOND]
  TASKS --> LOG[context-log.md — decisions, gate approvals]
  TASKS --> PROV[provenance.log — commits, checkpoints]
  PLAN -. optional .-> VER[verification.md]
  TASKS -. optional .-> TESTS[tests.yaml]
  PROV -. optional .-> IMPL[impl-review.md]
  MAP[map.md — charting tickets from /aa-ma-chart]
  MAP -. optional .-> PLAN
```

### Optional: Adversarial Verification Report

The `[task]-verification.md` file stores the results of structured adversarial verification run against the plan before execution begins. It is produced by the `/verify-plan` command or Phase 4.5 of the `/aa-ma-plan` workflow.

**When it exists:**
- Documents findings from 6 independent verification angles (ground-truth audit, assumption challenge, impact analysis, acceptance criteria falsifiability, fresh-agent simulation, specialist domain audit)
- Classifies each finding as CRITICAL, WARNING, or INFO
- Records the overall verdict (PASS, FAIL, or PASS WITH WARNINGS)
- Tracks revision history when the plan is revised to address findings

**When it is absent:**
- The user chose to skip verification, or verification has not been run yet
- No execution commands are blocked — verification is advisory, not a gate

**Structure:**

```markdown
# Verification Report: [task-name]
Generated: [ISO-8601 timestamp] | Mode: [automated|interactive] | Revision: [N]

## Summary
- CRITICAL: [N] findings ([M] resolved)
- WARNING: [N] findings
- INFO: [N] findings
- Overall: [PASS | FAIL | PASS WITH WARNINGS | SKIPPED]

## Angle 1: Ground-Truth Audit
### Findings
- [SEVERITY] Claim: "X" | Reality: "Y" | Source: file:line
[or "No findings — all claims verified."]

## Angle 2: Assumption Extraction & Challenge
### Assumptions Identified
1. [VERIFIED|WARNING|CRITICAL] "assumption text" — evidence/risk

## Angle 3: Impact Analysis on Proposed Changes
### Files Affected
- [SEVERITY] file.py — [risk level]: [description]

## Angle 4: Acceptance Criteria Falsifiability
### Criteria Audit
- [OK|WARNING] M[n]-S[n]: "criterion text" → assertion or rewrite
### Score: [N]/[M] falsifiable ([X]%)

## Angle 5: Fresh-Agent Simulation
### Implementation Barriers
- [SEVERITY] "[description of gap or ambiguity]"

## Angle 6: Specialist Domain Audit
### Specialists Dispatched: [list or "None — no domain keywords detected"]
- [SEVERITY] [domain] risk/concern: "[description]"

## Revision History
- v[N]: [date] — [summary: N CRITICAL, N WARNING → result]
```

**Design principles:**
- Each angle runs independently and catches a categorically different class of error
- Findings are de-duplicated across angles (the most specific version is kept)
- In automated mode, CRITICAL findings block plan artifact creation; in interactive mode, all findings are report-only
- Revision history provides a full audit trail of plan improvements
- The file is optional — its absence never blocks execution

### Optional: Post-Impl Adversarial Review Report

The `[task]-impl-review.md` file stores the results of post-execution adversarial review run after implementation lands and before user authorization. It is produced by Phase 6.8 of the `/execute-aa-ma-milestone` command (and `/execute-aa-ma-full` via delegation) via the new `/verify-impl` skill. Symmetric to `[task]-verification.md` but operates on the implementation diff, not the plan. Introduced in v0.8.0; see [ADR-0005](../adr/0005-post-impl-adversarial-review.md).

**When it exists:**
- Generated when a milestone with `Created: >= v0.8.0` release tag and a populated `Audit-Profile` field reaches its close gate
- Documents findings from up to 5 parallel audit agents (code-reviewer, security-auditor, tdd-sequence-auditor, context7-evidence-auditor, future-proofing-auditor) per the milestone's `Audit-Profile` (`full | code-only | docs-only | infra | custom`)
- Classifies each finding as CRITICAL (blocks user approval), WARNING (logged only), or INFO (suppressed unless `--verbose`)
- Records user-override decisions (accept / dispute / defer) per CRITICAL finding
- Tracks budget-mode invocations when `AA_MA_AUDIT_BUDGET={low,off}` is set

**When it is absent:**
- The milestone's plan has `Created: < v0.8.0` release tag (grandfathered — §6.8 does not fire)
- The milestone has no `Audit-Profile` declaration (caught by plan-verification Angle 6 structural check for post-v0.8.0 plans)
- `AA_MA_AUDIT_BUDGET=off` was set for this milestone (logged to `provenance.log` as `[ts] AUDIT_BUDGET=off — bypassed §6.8`)
- `AA_MA_HOOKS_DISABLE=1` was set (master kill switch)

**Structure:**

```markdown
# Impl Review Report: [task-name] / Milestone [N]
Generated: [ISO-8601 timestamp] | Audit-Profile: [profile] | Budget: [normal|low]

## Summary
- CRITICAL: [N] findings ([M] accepted, [P] disputed, [Q] deferred)
- WARNING: [N] findings
- INFO: [N] findings
- Overall: [BLOCKED | PASS WITH WARNINGS | PASS]

## Code Review (code-reviewer agent)
### Findings
- [SEVERITY] [pattern]: file:line — impact: "X" — suggested fix: "Y"
[or "No findings — code review clean."]

## Security (security-auditor agent)
### Mechanical pre-check (security-static-check.sh): [PASS|BLOCKED]
### Semantic findings
- [SEVERITY] [OWASP class]: file:line — impact: "X" — suggested fix: "Y"

## TDD Sequence (tdd-sequence-auditor agent)
### Verdict: [PASS | FAIL | WAIVED]
### Evidence
- First tests/ commit: <sha> at <timestamp>
- First src/ commit: <sha> at <timestamp>
- TDD-Waiver: [value or "(none)"]

## External Library Evidence (context7-evidence-auditor agent)
### New PyPI dependencies in milestone diff
- [package@version]: [PASS — Context7 evidence at provenance.log line N | WARNING — no Context7 evidence found]
### Major version bumps in milestone diff
- [package: old → new]: [PASS | WARNING]

## Future-Proofing (future-proofing-auditor agent)
### Findings
- [SEVERITY] [hardcoded count|magic number|pinned version|premature abstraction]: file:line — suggested fix: "X"

## User Override Decisions
| Severity | Finding | Decision | Rationale |
|---|---|---|---|
| CRITICAL | [summary] | accept | [user note] |
| CRITICAL | [summary] | dispute | [user note — fed back to next run as convention learned] |
| CRITICAL | [summary] | defer | [new backlog task: tasks.md Step N.M] |
```

**Design principles:**
- Each agent runs independently and catches a categorically different class of post-impl issue (symmetric to plan-verification's 6 angles)
- Findings require **file:line + concrete impact + suggested fix** or auto-downgrade to WARNING (prevents agent waffle)
- CRITICAL findings surface via `AskUserQuestion` accept/dispute/defer panel BEFORE §7.3 user authorization
- Disputes are logged as "convention learned for this project" and fed back to next-run agent prompts to reduce false-positive rate over time
- `Audit-Profile` per milestone caps token cost — `docs-only` runs 1 agent (future-proofing); `full` runs all 5
- Grandfathered by `Created:` date (mirrors v0.5.0 cutover for Engineering Standards Declaration element #12)
- The file is optional — absent on grandfathered plans, present on v0.8.0+ plans with non-bypassed `Audit-Profile`

**Phase 6.8 anatomy (in `skills/execute-aa-ma-milestone/references/post-impl-review.md`; SKILL.md keeps the §6.8 heading):**

| Phase | Location | What runs |
|---|---|---|
| §6.7 Engineering Standards HARD Gate | heading `### 6.7 Engineering Standards HARD Gate` | Fence 1: git-clean, zero-PENDING, Critical-Path / Prototype evidence — every reading from `aa-ma-gate` (ADR-0009). Fence 2: §13 sigil edges hold in the code (ADR-0015). Fence 3: runs the merge-base `Test-Command:` (optional `Test-Command-Pass-Regex:`) and writes `TESTS_VERIFIED` (ADR-0023). Fence 4: `aa-ma-impact` — every changed file predicted by the Contract or `Impact-Explained:`, every API break `API-Break:`, every derived Critical-Path reviewed; writes `IMPACT_VERIFIED` (ADR-0027) |
| **§6.8 Post-Impl Adversarial Review** | (NEW — inserted between §6.7 and §7.1) | Invoke `/verify-impl` with current milestone's `Audit-Profile`; aggregate findings; surface CRITICAL via AskUserQuestion |
| §7.1 Integrity Check | heading `### 7.1 Integrity Check` | HARD-gate approval artifact check (asks `aa-ma-gate` itself; requires `Decision: APPROVED`) |
| §7.3 User Authorization | heading `### 7.3 User Authorization` | Existing approval gate (now post-§6.8) |

**Bypass mechanisms (auditable):**
- `AA_MA_HOOKS_DISABLE=1` — master switch; skips ALL aa-ma gates including §6.8 (the push gate is not one: it ignores the switch)
- `AA_MA_AUDIT_BUDGET=off` — skips §6.8 specifically; logged to `provenance.log`
- `AA_MA_AUDIT_BUDGET=low` — downgrades parallel→sequential and trims agent context for context-pressured sessions
- `TDD-Waiver: <canonical-value>` per milestone — bypasses tdd-sequence-auditor with documented reason

### Immutable Reference Store

The `[task]-reference.md` file is Claude's **high-priority fact memory** — non-negotiable truths that do not change during normal execution. When context is constrained, this file loads first (see Section IV).

**Purpose:** Prevent hallucination of facts (URLs, paths, versions) by grounding agents in verified, extracted data rather than recalled knowledge.

**Categories:**

| Category | Examples |
|----------|----------|
| API Endpoints | `https://api.example.com/v1/targets` |
| File Paths | `src/pipeline/core.py`, `tests/integration/` |
| Configuration | `DATABASE_URL=postgres://...`, `MAX_RETRIES=3` |
| Dependencies | `pydantic>=2.0`, `httpx==0.27.0` |
| Constants | Thresholds, limits, magic numbers from design decisions |
| Schema Definitions | Field names, types, and constraints from API specs or data models |

**Extraction rules** (applied by the AA-MA Scribe during artifact creation):
- API endpoints: any URL with a path component (not bare domains)
- File paths: strings matching `src/`, `tests/`, `.claude/`, or containing `/` with a file extension
- Configuration: `KEY=value` patterns, environment variable references
- Dependencies: `package==version` or `package>=version` patterns
- Constants: numeric thresholds or limits stated as design decisions

**When to update:**
- At plan creation (initial extraction from the approved plan)
- After plan revision (new facts from scope changes)
- After research or implementation discovers new immutable facts
- Never during routine task execution — facts are **append-only** unless correcting an error

**Temporal Validity Markers (optional):**

Facts may include optional date markers to express when they were established or when they became obsolete. Entries without markers are assumed always-valid (backward compatible).

| Format | Meaning | Example |
|--------|---------|---------|
| `[valid: YYYY-MM-DD]` | Fact valid from this date onward | `[valid: 2026-04-10]` |
| `[valid: YYYY-MM-DD to YYYY-MM-DD]` | Fact valid within a date range | `[valid: 2026-03-01 to 2026-04-15]` |
| `[superseded: YYYY-MM-DD by task-name]` | Fact replaced by a newer task | `[superseded: 2026-04-10 by api-migration]` |

**Usage guidance:**
- The AA-MA Scribe applies `[valid: YYYY-MM-DD]` when extracting facts during artifact creation
- When a fact becomes obsolete, add `[superseded: ...]` rather than deleting it — this preserves the audit trail
- Cross-task search (`/aa-ma-search`) can use these markers to filter stale results in future enhancements
- These markers are pure markdown conventions — no tooling change required

### Decision & Context History

The `[task]-context-log.md` file captures the **reasoning trail** behind the plan's evolution — architectural decisions, trade-offs, gate approvals, and compaction summaries.

**Purpose:** Enable any agent (or future session) to understand *why* the system is in its current state, not just *what* state it is in. Prevents re-litigating settled decisions after context compaction.

**Entry types and formats:**

**Decision (architectural or design):**
```markdown
## [YYYY-MM-DD] Decision AD-NNN: [Title]
- **What:** [What was decided]
- **Rationale:** [Why this option was chosen]
- **Alternatives considered:** [Other approaches evaluated]
- **Trade-offs:** [What was gained and what was sacrificed]
```

**Gate Approval (milestone boundary):**
```markdown
## [YYYY-MM-DD] GATE APPROVAL: [Milestone Title]
- Gate: HARD | SOFT
- Approved by: [user]
- Criteria verified: [X/X]
- Decision: APPROVED | REJECTED
```

**Compaction Summary (context window management):**
```markdown
## [YYYY-MM-DD] Compaction Summary
- Key decisions since last compaction: [list]
- Bugs resolved: [list or "None"]
- Remaining issues: [list or "None"]
- Active step at compaction: [step-id]
```

**Milestone Completion:**
```markdown
## [YYYY-MM-DD] Milestone Complete: [Title]
- Criteria: [X/X] verified
- Commit: [hash]
- Key outcomes: [1-2 line summary]
```

**Bug Discovery / Research Finding:**
```markdown
## [YYYY-MM-DD] Bug: [Title] | Research: [Title]
- Description: [What was found]
- Impact: [How it affects the plan]
- Resolution: [Action taken or "OPEN"]
```

**When to update:**
- After every architectural or design decision
- At every gate boundary (HARD or SOFT)
- During context compaction (mandatory — this is the compaction target)
- After milestone completion, bug discovery, or significant research findings

### Execution Audit Trail

The `[task]-provenance.log` file is an **immutable, append-only** log providing a machine-readable record of every significant execution event. It exists for debugging, auditing, and reliable session resume.

**Purpose:** Answer "what happened and when" without relying on conversation history or context-log summaries. The CHECKPOINT entries (defined in Section XII) are the primary mechanism for cross-session continuity.

**Entry types and exact formats:**

```text
# Initialization
[YYYY-MM-DD HH:MM:SS] Task initialized via /aa-ma-plan command
[YYYY-MM-DD HH:MM:SS] Project: /path/to/project
[YYYY-MM-DD HH:MM:SS] Status: READY FOR EXECUTION

# Commit (after every git commit during execution)
[YYYY-MM-DD HH:MM] Commit [hash] — [conventional commit description]

# Compaction (when context window is compacted)
[YYYY-MM-DD HH:MM] Context compacted — [1-line summary of what was preserved]

# Checkpoint (session boundary — see Section XII for full format)
[YYYY-MM-DD HH:MM] CHECKPOINT — ActiveStep: [id] — NextAction: "[desc]" — ContextLoaded: [files] — TokenUsage: [%]

# Milestone Complete
[YYYY-MM-DD HH:MM] MILESTONE COMPLETE — [name] — Commit [hash] — Criteria: [N/N] verified

# Engineering-standards evidence. PROTOTYPE and CRITICAL_PATH_REVIEW are read by
# /execute-aa-ma-milestone §6.7; each names the milestone heading (the text after
# `## `, as `aa-ma-gate` prints it) byte-for-byte so the check is milestone-scoped.
# verdict-changes-plan: YES when the verdict changes the plan (scope, files, design); YES
# triggers a plan-verification Angle-3 impact check on the decision delta before work goes on.
[ts] PROTOTYPE — <milestone heading> — <verdict>[; branch=prototype/<name>] — verdict-changes-plan: YES|NO
[ts] CRITICAL_PATH_REVIEW — <milestone heading> — <Critical-Path value> — <evidence>
# Written by §6.0 at each milestone boundary; names the pre-commit HEAD (a file cannot name its own commit)
[ts] CODE_INTEL_REFRESH — <milestone heading> — codemem=<sha|skipped(codemem not installed)> graphify=<sha|WARN reason>
# Written by §6.7 fence 2 when §13 carries a sigil edge (ADR-0015)
[ts] DIAGRAM_VERIFIED — <milestone heading> — edges=N checked=C phantom=0 unknown=K
# Written by §6.7 fence 3 on rc 0 plus a readable pass count (ADR-0023); with no origin/HEAD the
# value is prefixed `inputs: local <ref> (no origin/HEAD) — `; `Test-Command: none` with its GATE APPROVAL writes the second form
[ts] TESTS_VERIFIED — <milestone heading> — passed=N cmd=<TEST_CMD>
[ts] TESTS_VERIFIED — <milestone heading> — skipped: <reason>
# Written by §6.7 fence 4 (plans Created: >= IMPACT_CUTOVER; ADR-0027); grandfathered plans print "not applicable"
[ts] IMPACT_VERIFIED — <milestone heading> — changed=N predicted=P cochange=C unexplained=0 api_diff=<summary>
# Advisory (not gate-read): evidence for a HITL live criterion
[ts] LIVE_CHECK — <milestone heading> — <key>=<value>…
# Advisory: written only by `aa-ma-chart-guard.sh import` when /aa-ma-plan --from-map moves a charting map in
[ts] MAP_IMPORTED effort=<effort> tickets=<N>

# Session Resume
[YYYY-MM-DD HH:MM] Session resumed — ActiveStep: [id] — From: CHECKPOINT
```

**When to update:**
- At task initialization (automatic via AA-MA Scribe)
- After every commit during plan execution
- At every context compaction event
- At session boundaries (CHECKPOINT on exit, session resume on entry)
- At milestone completion

**Immutability rule:** Entries are never edited or deleted. Corrections are appended as new entries with a note referencing the original.

### Optional: Executable Test Definitions

The `[task]-tests.yaml` file provides machine-executable test stubs that bridge prose acceptance criteria in `tasks.md` with actual verification. When present, `/execute-aa-ma-milestone` Step 6.4 will auto-detect and run these tests.

```yaml
# [task]-tests.yaml — Optional executable test definitions
milestone_1:
  - name: "Registration returns 201"
    command: "curl -s -o /dev/null -w '%{http_code}' -X POST localhost:8000/register -d '{\"email\":\"t@t.com\"}'"
    expected: "201"
  - name: "Auth tests pass"
    command: "pytest tests/auth/ -q --tb=short"
    expected_pattern: "passed"
  - name: "No regressions"
    command: "pytest tests/ -q --tb=short"
    expected_pattern: "passed"

milestone_2:
  - name: "Protected endpoint requires auth"
    command: "curl -s -o /dev/null -w '%{http_code}' localhost:8000/api/protected"
    expected: "401"
```

**Design principles:**
- Each test has a `name`, `command`, and either `expected` (exact match) or `expected_pattern` (regex)
- Tests are scoped to milestones, matching the HTP structure in `tasks.md`
- The file is optional — if absent, Step 6.4 falls back to existing test execution behavior
- Commands run in the project root directory, not the AA-MA task directory

---

## III. Starting Large Tasks

When exiting plan mode with an accepted plan:

1. **Create Task Directory & Files:**

```bash
mkdir -p .claude/dev/active/[task-name]/
cd .claude/dev/active/[task-name]/
touch [task-name]-plan.md [task-name]-reference.md [task-name]-context-log.md [task-name]-tasks.md [task-name]-provenance.log
```

2. **Bootstrap References:** Immediately extract all non-negotiable facts (e.g., API endpoints, core function signatures) from the plan and write them to `[task]-reference.md`. This is Claude's **actionable memory store** for facts.

---

## IV. Context Injection Standard

Always load the five documents and wrap them in explicit delimiters (XML tags) to clearly indicate distinct boundaries and prevent context contamination. Anthropic models respond well to this structure.

* **Check Active Task:** Check `.claude/dev/active/` for existing tasks.

* **Inject Delimited Context:** Prioritise injecting `REFERENCE` and `TASKS` for immediate execution context.

  ```xml
  <REFERENCE>
  (Contents of [task-name]-reference.md: Strict Facts. Treat as non-negotiable.)
  </REFERENCE>

  <TASKS>
  (Contents of [task-name]-tasks.md: HTP Roadmap and Current Step. Defines your required next action.)
  </TASKS>

  <CONTEXT_LOG>
  (Contents of [task-name]-context-log.md: Summarised Decisions. Provides historical context.)
  </CONTEXT_LOG>
  (Include PLAN and PROVENANCE if tokens allow)
  ```

* **Update Immediately:** Mark tasks complete in `[task]-tasks.md` and write any new finalised facts to `[task]-reference.md` **before** moving to the next step.

---

## V. Sync Discipline

When following AA-MA workflow, you **MUST**:

1. **Update AA-MA docs immediately** after completing every task and milestone:
   - Mark task COMPLETE in `[task]-tasks.md`
   - Extract facts to `[task]-reference.md`
   - Document decisions in `[task]-context-log.md`
   - Log to `[task]-provenance.log`

2. **Commit and push** all changes:
   - `git add .`
   - `git commit -m "feat([task]): [description]"`
   - `git push`

**Never proceed to next task until current task is fully synced and pushed.**

> **Note on `plan.md`:** The plan file is deliberately excluded from post-task sync. It is a historical record of the original strategy, set once during planning and only updated if the plan is formally revised (e.g., scope change or verification findings). The Finalization Protocol (Section VII, Step 2) confirms: `plan.md: No change (historical record)`. Only 4 files are actively synced after each task.

---

## VI. Commit Signature for Active Plans

When an AA-MA plan is active in `.claude/dev/active/`, ALL commits MUST include a plan signature as the last line of the commit message footer.

**Signature Format:**
```
[AA-MA Plan] {task-name} .claude/dev/active/{task-name}
```

**Example:**
```
feat(api): add rate limiting middleware

- Implement token bucket algorithm
- Add Redis backend for distributed limiting

[AA-MA Plan] api-hardening .claude/dev/active/api-hardening
```

**Detection rule** (implemented by `emit_aa_ma_footer`, `claude-code/hooks/lib/aa-ma-footer.sh`):
1. No task directory under `.claude/dev/active/` → `[ad-hoc]` (no plan signature needed).
2. Exactly one → that task's name is `{task-name}`.
3. Several → the plan the branch changed: a tracked change (committed or not) under its `.claude/dev/active/<task>/` since the merge-base with `origin/HEAD` (`origin/main` when that is unset), or a plan directory not yet in git. If no plan or more than one plan was changed, write `[ad-hoc]` and print a warning. Never guess: parallel plans on one main are normal, and each milestone branch carries its own plan's files.

**Enforcement:** the `aa-ma-commit-signature.sh` PreToolUse hook accepts the footer of **any** active plan it can see from the session's working directory. It also accepts the `[ad-hoc]` line, and a helper-built commit: after `set -e`, a line that is only `FOOTER=$(emit_aa_ma_footer)`, then a line that is only `git commit -m "…${FOOTER}"`. The helper is then the footer's only source, and an undefined helper stops the shell before the commit. It does not check that the plan matches the branch; the detection rule above does that. The session-start banner lists plans alphabetically. That is display order only, a separate rule.

**Applies To:**
- All AA-MA execution commits (`/execute-aa-ma-milestone`, `/execute-aa-ma-full`)
- All general commits while a plan is active (`/commit-and-push`, which takes the footer from `aa-ma-footer.sh`)
- Manual commits during plan execution

---

## VII. Finalization Protocol

Before marking any AA-MA milestone COMPLETE, follow this 4-step protocol:

**Step 1: Integrity Check**
Verbally confirm each acceptance criterion is met:
```
Acceptance Criteria Verification:
- [Criterion 1]: Confirmed - [brief evidence]
- [Criterion 2]: Confirmed - [brief evidence]
All [X] criteria verified.
```

**Step 2: Documentation Auto-Update**
Claude automatically updates all 5 AA-MA files:
- `tasks.md`: Mark milestone `Status: COMPLETE`, fill `Result Log:`
- `reference.md`: Add any new immutable facts discovered
- `context-log.md`: Append completion summary
- `provenance.log`: Append completion entry with timestamp + commit hash
- `plan.md`: No change (historical record)

**Step 3: User Authorization**
Use AskUserQuestion to get explicit approval:
```
Finalization Review
Milestone: [Title]
Acceptance Criteria: [X/X] verified
Ready to mark COMPLETE?
- Approve: Proceed with commit
- Review First: Show detailed verification
- Reject: Keep as ACTIVE
```

**Step 4: Confirmation**
After approval, display minimal confirmation:
```
Milestone marked COMPLETE: [Title]
```

**Applies To:**
- `/execute-aa-ma-milestone` (at milestone boundary)
- `/execute-aa-ma-full` (at each milestone boundary)

**Note:** `/execute-aa-ma-step` does NOT trigger finalization (steps accumulate until milestone).

---

## VIII. Archival

When ALL milestones are complete, archive the plan:
```
/archive-aa-ma {task-name}
```

This moves the task directory from `active/` to `completed/` with completion headers added to each file. Archives are local only (not committed to git).

---

## IX. Hierarchical Task Planning (HTP)

Replace the simple checklist in `[task]-tasks.md` with structured HTP using nested Markdown headers to model dependencies and control flow.[3, 4]

* **High-Level Node Structure:**
  `## Milestone N: Title`

  * `Status:` (PENDING/ACTIVE/COMPLETE)
  * `Dependencies:` (List required prerequisite Task IDs)
  * `Complexity:` [0-100%] (Use 80%+ to signal the need for deep reasoning/Chain-of-Thought) [5]
  * `Gate:` (HARD/SOFT — default SOFT) [8]

* **Low-Level Action:**
  `### Sub-step N.M: [Action]`

  * `Result Log:` (Placeholder for agent output)

### Gate Classification

Milestones may declare a **gate type** that controls how the finalization protocol enforces human approval:

| Gate | Enforcement | When to Use |
|------|-------------|-------------|
| `SOFT` (default) | Convention-based — agent is instructed to seek approval | Reversible changes, low-risk milestones, AFK tasks |
| `HARD` | Artifact-enforced — execution commands **refuse to advance** without a signed approval entry in `context-log.md` | Irreversible actions, architectural decisions, external API integrations, production deployments |

**HARD gate approval artifact format** (must exist in `[task]-context-log.md`):
```markdown
## [YYYY-MM-DD] GATE APPROVAL: [Milestone Title]
- Gate: HARD
- Approved by: [user]
- Criteria verified: [X/X]
- Decision: APPROVED
```

The `/execute-aa-ma-milestone` finalization protocol (Step 7.1) checks for this artifact when `Gate: HARD` is set. If absent, the milestone cannot be marked COMPLETE.

---

## X. Advanced Procedures

### Context Compaction

When the message history nears the token limit, use Compaction to distil the context without performance degradation:[1, 2]

1. **Prompt Summary:** Instruct Claude to "Summarise the key architectural decisions and unresolved bugs from the history. Aggressively discard redundant tool outputs."
2. **Update Log:** Prepend the summary to `[task]-context-log.md`.
3. **Reset Session:** Start a new chat, reloading the five updated files.

### Automated Provenance (Recommended via Git Hooks)

Use local Git hooks to automate state synchronisation and ensure data freshness:

* **Logging (`post-commit`):** Automatically append the commit hash, timestamp, and active Task ID to `[task]-provenance.log`. This creates debugging telemetry.
* **Freshness (`pre-commit`):** Automatically update a "Last Updated" timestamp field in the five documents before the commit is finalised.

---

## XI. Planning Standard

When asked to **PLAN** something you **MUST** follow this standard. Plans must be deliberate, explicit, and immediately actionable so they can be converted into AA-MA artefacts (`[task]-plan.md`, `[task]-tasks.md`, `[task]-reference.md`).

> **Core behaviour:** Take time to reason carefully; perform deep, structured analysis; and produce a stepwise implementation plan that a team (or an agent) can execute with minimal additional clarification.

### Required Outputs (Every Plan)

1. **Executive summary (1-3 lines)** — concise objective and success criteria.
2. **Stepwise implementation plan** — ordered steps required to reach the objective.
3. **Milestones** — named checkpoints with measurable goals and suggested dates (or relative durations).
4. **Acceptance criteria** — one clear, testable acceptance criterion for each step/milestone.
5. **Required artefacts** — files, diagrams, APIs, schemas, credentials, or other deliverables needed for each step.
6. **Tests to validate** — unit/integration/manual test descriptions and pass/fail thresholds for each milestone.
7. **Rollback strategy** — explicit rollback or mitigation plan for each risky change.
8. **Dependencies & assumptions** — external services, people, libraries, and any assumptions made.
9. **Effort estimate & complexity** — rough effort (hours/days) per step and a `Complexity` score (0-100%). Mark steps with `Complexity >= 80%` to flag need for deep reasoning or human-in-the-loop review.
10. **Risks & mitigations** — top 3 risks per milestone and proposed mitigations.
11. **Next action** — the single concrete action required now (what to do first), and which AA-MA file to update (`REFERENCE`/`TASKS`).
12. **Engineering Standards Declaration** — declare which themes from [`claude-code/rules/engineering-standards.md`](../../claude-code/rules/engineering-standards.md) materially apply to this plan, with one-sentence rationale per theme. The 6 themes are: (1) Verification & Truth, (2) Development Principles, (3) Reasoning & Planning, (4) Safety & Continuity, (5) Execution Checklist, (6) Sync & Commit Discipline. This element is captured during Phase 2 (Step 2.4) of `/aa-ma-plan` via the `ENG_STANDARDS_DECLARED: themes=[...]` provenance entry, and surfaced in Phase 4 plan output. **Grandfathering:** Plans authored before v0.5.0 (no `Created: YYYY-MM-DD` front-matter on-or-after v0.5.0 release date) are exempt from element #12 — `Skill(plan-verification)` Angle 6 only flags missing #12 for plans `Created:` on-or-after v0.5.0. **Opt-out:** `AA_MA_HOOKS_DISABLE=1` disables gate enforcement and every AA-MA hook except push-gate (push-gate ignores it, so commands that publish still ask while the other hooks are off). Deleting the `~/.claude/rules/engineering-standards.md` symlink (made by `scripts/install.sh`) stops the rule auto-loading, but Angle 6 still checks `Created:` on-or-after v0.5.0 plans; remove the engineering-standards section from `claude-code/skills/plan-verification/SKILL.md` Angle 6 to disable it fully. A project shipping its own `claude-code/rules/` copy takes precedence over the plugin's when both are loaded.
13. **Architecture View** — a `## 13. Architecture View` section holding mermaid diagrams a cold agent reads before the steps. **Component view** (required): the files/modules/hooks the plan touches and their dependency edges; a node label containing a repo path is a claim checked by `aa-ma-lint-views` (plan-architecture-views M2) unless that label ends with `(new)`; labels containing parentheses must use mermaid's quoted form, e.g. `B["src/new.py (new)"]` — an unquoted `(new)` inside `[...]` is a mermaid parse error. **Flow view** (required iff any milestone carries `Critical-Path:`): sequence or flowchart of the critical execution path being added or changed. **Data/State view** (optional): only when a schema or state machine is introduced. The **Milestone graph** is never hand-authored: `/aa-ma-plan` Step 5.5 generates it from `tasks.md` `Dependencies:` (`python -m aa_ma.deps graph`, via the `aa_ma_deps` launcher) and appends it to §13; `aa_ma_deps check` reports `UNRESOLVED_DEPENDENCY` at planning time. The View is required when any milestone has `Audit-Profile ∈ {full, code-only, infra}`; otherwise the plan front-matter carries `**Diagram-Waiver:** <value>` with a canonical value (`none | docs-only | config-only | single-file`). `Diagram-Waiver` is a planning-time field read by `Skill(plan-verification)` via `plan_parsers.parse_diagram_waiver`; it is **not** an execution-gate field. `reference.md` carries one pointer line: `Architecture View: see plan.md §13`. **Contract block:** every milestone with `Audit-Profile ∈ {full, code-only, infra}` carries a `#### Contract` heading followed by ≥1 fenced block pinning file paths, function/CLI signatures, exit codes and field grammar — illustrative snippets are not Contract blocks. A Contract may carry a `Threat-Model:` line (who is trusted, what is out of scope); the security-auditor reads it and otherwise uses its default (`claude-code/agents/security-auditor.md` § Threat model). **Seeding and coverage:** `/aa-ma-plan` Step 4.2b seeds the Component view from `codemem draw --level L2 --scope <path>… --hops 1 --direction both`, so its edges carry checkable `@import`/`@call` sigils; Angle 6 check 8 (`aa-ma-lint-views --coverage`, planning time only) reports `UNDRAWN_PATH` (WARNING) for each Contract `Create`/`Modify` or `# file:` path no §13 node covers — a node naming it, a directory above it, or its `(new)` plan — with `Test`/`Verify` rows, `tests/`, `docs/`, root docs and dependency manifests/lockfiles exempt. **Sigil edges (opt-in):** an edge labelled with a quoted kind sigil — `A -->|"@import"| B`, `-->|"@call"|` (bare `|@import|` is a mermaid parse error — `@` lexes as an edge id) — is a claim `aa-ma-lint-views` checks against the codemem graph: an edge the graph does not hold is `PHANTOM_EDGE`, a mistyped `@` label `LABEL_UNKNOWN` (both exit 1); a claim that cannot be checked yet (a `(new)` endpoint, a plugin sigil `@skill`/`@command`/`@agent`/`@hook`, an unmodelled language, a missing or stale index) prints `UNKNOWN` and never changes the exit code. Unlabelled and prose-labelled edges are never checked — label a true import made inside a function in prose (`-->|imports inside a function|`), because the index holds module-level imports only. At execution, `/execute-aa-ma-milestone` §6.7 makes the sigil edges a HARD item (ADR-0015): it refuses COMPLETE on a phantom edge, an authoring error, or an index that could not check, and otherwise writes `DIAGRAM_VERIFIED — <milestone heading> — edges=N checked=C phantom=0 unknown=K` to `provenance.log`. **Authored, not derived:** the §13 views are *Authored Views* — they may draw planned work; a repo's *Living architecture doc* (`docs/architecture/`, generated by `codemem draw --write`, `--check` in CI) holds *Derived Views* and is never a substitute for §13 (glossary: `CONTEXT.md`). **Grandfathering:** `Skill(plan-verification)` Angle 6 flags a missing #13 / Contract block, or an undrawn Contract path, only for plans `Created:` on-or-after **2026-09-11** (the v0.12.0 cutover date, written literally so the check does not depend on a release tag).

### Format & Mapping into AA-MA

* The plan **must** be written so it can be copied into `[task]-plan.md`.
* Turn each plan step (and its metadata) into an HTP node in `[task]-tasks.md` using the HTP structure: `Status`, `Dependencies`, `Complexity`, `Acceptance criteria`, `Result Log`.
* Immediately extract any immutable facts (API endpoints, config values, file paths) into `[task]-reference.md`.

### Prompt Template for Claude

```
You MUST produce a thorough implementation plan for: <short objective>.
Follow the AA-MA Planning Standard exactly. Provide:

1. Executive summary (<=3 lines).
2. Ordered stepwise implementation plan.
3. Milestones with measurable goals and dates/durations.
4. Acceptance criteria for each step.
5. Required artefacts for each step.
6. Tests to validate each milestone.
7. Rollback strategy for risky steps.
8. Dependencies and explicit assumptions.
9. Effort estimate (hours/days) and Complexity (0-100%) per step — mark steps >=80% Complexity.
10. Risks (top 3) and mitigations per milestone.
11. ONE Next action the agent must perform now, and the AA-MA file(s) to update.
12. Engineering Standards Declaration: themes from `claude-code/rules/engineering-standards.md` that materially apply, with one-sentence rationale per theme.
13. Architecture View: a `## 13. Architecture View` section (Component view; Flow view iff any milestone has `Critical-Path:`) or a canonical `Diagram-Waiver`, and a `#### Contract` block per code milestone.

Format outputs in Markdown. After the plan, provide a 1-2 line mapping instructing
how to convert steps into [task]-tasks.md HTP nodes and which facts to add to
[task]-reference.md.
```

### Plan Approval Gate

Plan approval is a **formal gate** in the AA-MA workflow. No implementation may begin until the plan has been reviewed and approved by the user.

* In Claude Code, this is enforced by **plan mode** — `ExitPlanMode` presents the plan for user approval before execution can begin.
* In other tools, this must be enforced by convention: the user must explicitly approve the plan before any execution commands are run.
* The approval is logged as the first entry in `[task]-context-log.md`:

```markdown
## [YYYY-MM-DD] PLAN APPROVED
- Plan: [task-name]
- Approved by: [user]
- Milestones: [count]
- HARD gates: [list of milestone IDs with Gate: HARD, if any]
```

### Enforcement & Practical Notes

* **Complex steps (Complexity >= 80%)**: flag them and require an explicit human review or a Chain-of-Thought style deep reasoning pass (document the reasoning in `[task]-context-log.md` after compaction).
* **Do not proceed** to implement until `Acceptance criteria` for the first milestone are clear and recorded.
* **Gate classification**: When creating HTP nodes, classify each milestone's gate type. Default is `SOFT`. Use `HARD` for irreversible actions, architectural decisions, or production deployments.
* **Test definitions**: When acceptance criteria can be expressed as executable commands, add them to `[task]-tests.yaml` alongside the plan.
* **Automated flow**: `/aa-ma-plan` -> paste plan into `[task]-plan.md` -> run `/aa-ma-plan-to-tasks` (or a short script) to auto-generate HTP nodes in `[task]-tasks.md` and extract immutable facts to `[task]-reference.md`.

---

## XII. File Templates

### [task]-plan.md

```markdown
# [task-name] Plan

**Objective:** <goal>
**Owner:** <person>
**Created:** <date>
**Last Updated:** <date>

## Executive Summary
<3-line overview>

## Implementation Steps
(see Planning Standard)
```

### [task]-reference.md

```markdown
# [task-name] Reference

Immutable facts and constants:

- API_ENDPOINT: https://api.example.com/v1/
- MODEL_PATH: /models/pten-classifier.pkl
- DATABASE: postgres://user@localhost/db

_Last Updated: <date>_
```

### [task]-context-log.md

```markdown
# [task-name] Context Log

## [YYYY-MM-DD] Compaction Summary
- Key decision: ...
- Bug resolved: ...
- Remaining issue: ...
```

### [task]-tasks.md

```markdown
# [task-name] Tasks (HTP)

## Milestone 1: <title>
- Status: ACTIVE
- Dependencies: None
- Complexity: 45%
- Gate: SOFT
- Mode: AFK
- Acceptance Criteria: ...

### Sub-step 1.1: Execute <action>
- Status: PENDING
- Result Log:
```

### [task]-tests.yaml (Optional)

```yaml
# Machine-executable test definitions linked to milestones
milestone_1:
  - name: "Descriptive test name"
    command: "pytest tests/feature/ -q --tb=short"
    expected_pattern: "passed"
```

### [task]-verification.md (Optional)

```markdown
# Verification Report: [task-name]
Generated: <ISO-8601 timestamp> | Mode: <automated|interactive> | Revision: 1

## Summary
- CRITICAL: 0 findings (0 resolved)
- WARNING: 0 findings
- INFO: 0 findings
- Overall: <PASS | FAIL | PASS WITH WARNINGS | SKIPPED>

## Angle 1: Ground-Truth Audit
### Findings
No findings — all claims verified.

## Angle 2: Assumption Extraction & Challenge
### Assumptions Identified
(numbered list of assumptions with verification status)

## Angle 3: Impact Analysis on Proposed Changes
### Files Affected
(per-file findings with risk level)

## Angle 4: Acceptance Criteria Falsifiability
### Criteria Audit
(per-criterion findings)
### Score: N/M falsifiable (X%)

## Angle 5: Fresh-Agent Simulation
### Implementation Barriers
(findings from fresh-agent perspective)

## Angle 6: Specialist Domain Audit
### Specialists Dispatched: <list or "None — no domain keywords detected">
(per-specialist findings)

## Revision History
- v1: <date> — Initial verification: 0 CRITICAL, 0 WARNING → <result>
```

### [task]-provenance.log

```text
# [task-name] Provenance Log

[2025-10-29 09:32] Commit abc123 — TaskID: step-1
[2025-10-29 09:45] Commit def456 — Context compacted
[2025-10-29 10:15] CHECKPOINT — ActiveStep: 1.3 — NextAction: "Run integration tests" — ContextLoaded: REFERENCE,TASKS — TokenUsage: 68%
[2025-10-29 11:00] MILESTONE COMPLETE — Milestone 1 — Commit ghi789 — Criteria: 3/3 verified
```

### CHECKPOINT Entry Format

When context compaction occurs or a session ends mid-task, write a structured checkpoint to provenance.log:

```
[TIMESTAMP] CHECKPOINT — ActiveStep: [step-id] — NextAction: "[description]" — ContextLoaded: [files] — TokenUsage: [%]
```

This enables reliable session resume: the next session reads the latest CHECKPOINT and knows exactly where to pick up, what to do next, and what context was loaded.

---

## XIII. Cross-Task Search

The `/aa-ma-search` command enables keyword search across all active and completed AA-MA task files.

### Purpose

As tasks accumulate in `.claude/dev/active/` and `.claude/dev/completed/`, finding past decisions, facts, and outcomes becomes increasingly important. Cross-task search provides this capability without adding runtime dependencies.

### Scope

| Flag | Searches | Default |
|------|----------|---------|
| `--active` | `.claude/dev/active/` only | Yes |
| `--completed` | `.claude/dev/completed/` only | No |
| `--all` | Both directories | No |

### Target Files

The command searches three file types per task (chosen for knowledge density):
- `*-reference.md` — immutable facts (APIs, paths, constants)
- `*-context-log.md` — architectural decisions and trade-offs
- `*-tasks.md` — execution state and acceptance criteria

Files excluded from search: `*-provenance.log` (machine telemetry), `*-plan.md` (duplicates reference + tasks content).

### Limitations

This is keyword search (grep-based). It finds exact word matches, not conceptual similarity. For example, searching "authentication" will not find entries about "OAuth2 PKCE flow" unless the word "authentication" appears in the text.

### Future: Semantic Search

When task volume exceeds ~100 files and keyword search becomes noisy, a vector-based semantic search layer may be added. This would use embeddings (e.g., ChromaDB with all-MiniLM-L6-v2) to enable concept-level retrieval. The architectural decision to defer this was made during planning (see Decision AD-003 in the token-stack-integration context log).

---

## Phase Markers (v0.7.0+)

Beginning with v0.7.0, `/aa-ma-plan` writes a structured runtime log
that records every phase as it completes or is legitimately skipped.
The log makes skip behavior **observable** and **falsifiable from
session state** — the safety net against phases being silently skipped
under context pressure.

### What gets written

A runtime log at `~/.claude/runtime/aa-ma-plan-<slug>.log` accumulates
one line per phase boundary:

```
[<ISO8601-timestamp>] PHASE_<id> <STATUS> — <key>=<value> [<key>=<value> ...]
```

- 10 required lines per non-skipping run: `PHASE_0 INIT` plus
  `PHASE_{1, 1.3, 1.5, 2, 3, 4, 4.2, 4.5, 5} DONE`.
- Legitimate skips become `SKIPPED — reason=<token>` markers.
- The em-dash (U+2014) is the canonical separator.

### Lifecycle

- **Phase 0:** `/aa-ma-plan` writes the stub log.
- **Phases 1–4.5:** each phase appends its DONE/SKIPPED marker via
  `bash ~/.claude/hooks/lib/aa-ma-plan-marker.sh`.
- **Phase 5:** `aa-ma-scribe` writes the final `PHASE_5 DONE` line
  and moves the runtime log into the active task directory as
  `<task>-plan-run.log`, where it becomes a permanent AA-MA artifact
  alongside the 5 standard files.

### Advisory hook

The `aa-ma-plan-skip-warn.sh` hook fires on `PreToolUse(ExitPlanMode)`
and `SessionEnd`. It reads the newest runtime log and:

- Warns to stderr if any required phase marker is missing.
- Warns if a `SKIPPED` marker is missing its `reason=<token>` payload.
- Stays silent if every required phase is accounted for (DONE or
  SKIPPED-with-reason).
- Always exits 0 — advisory only. Bypass via existing
  `AA_MA_HOOKS_DISABLE=1` master kill switch.

### Reference

The canonical grammar contract — including the parser API, fingerprint
table for transcript-derived correlation, and slug derivation algorithm —
lives in `docs/spec/plan-marker-grammar.md`.

---

## References

[1] Context compaction and summarisation techniques.
[2] Anthropic context injection best practices.
[3] Hierarchical task decomposition and dependency management.
[4] Chain-of-thought and structured reasoning for LLM orchestration.
[5] Complexity estimation heuristics.
[6] Hierarchical Task Planning (HTP) methodologies.
[7] Provenance and telemetry management in software pipelines.
[8] Inspired by Helix.ml spec-driven workflows (infrastructure-enforced gates, executable test definitions). See research: `.claude/plans/witty-puzzling-sonnet.md`.
[9] Adversarial plan verification. 6-angle structured review derived from PAS-01, PAS-03, PAS-04 (`Skill(plan-authoring-standards)`) and global lessons L-067, L-068, L-069. See skill: `claude-code/skills/plan-verification/SKILL.md`.
[10] Charting — pre-plan decision map with typed tickets, adapted from mattpocock/skills `wayfinder` (concept only, no files forked). See ADR-0013 and skill: `claude-code/skills/aa-ma-chart/SKILL.md`.
