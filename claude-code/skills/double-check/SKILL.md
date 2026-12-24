---
name: double-check
description: Run a rigorous, evidence-led Socratic review before declaring a task complete, and write a timestamped markdown report. Use when the user says "double-check", "double check", "verify this", "sanity-check", "are we really done", or before claiming a plan, milestone, fix or deliverable is complete.
argument-hint: "[--quick|--standard|--deep] [task, claim, feature, path, or acceptance criteria]"
---

# Evidence-led double check

Review the work, generated output, and relevant repository or session context. Your purpose is to determine whether the stated goal is supported by evidence—not to provide reassurance or repeat the implementation rationale.

**Write scope.** This review is read-only except for exactly three writes: the report file, its directory's `.gitignore`, and one pointer line in an active AA-MA plan's `provenance.log` (Step 7). Make no other change unless the user explicitly requests remediation after reviewing the findings.

**Secrets.** Never copy a secret value (key, token, password, private key, connection string) into the chat or the report. Cite it as `path:line` and write `[REDACTED]` wherever an evidence excerpt would contain one.

## 0. Pre-flight

Arguments (may be empty): $ARGUMENTS

- **Effort:** `--quick`, `--standard` (default) or `--deep` — see the table below.
- **Target:** the remaining arguments define the review target. If empty, identify the narrowest defensible review target from the current conversation, task, changed files, generated artifacts, and available project context. If no target can be resolved, ask one question and stop.
- **Stamp the run with commands, never from memory** (record the outputs; they go in the report frontmatter):

```bash
date -u +%Y-%m-%dT%H%M%SZ                          # reviewed_at
git rev-parse --show-toplevel 2>/dev/null || pwd    # report root
git rev-parse HEAD 2>/dev/null || echo none         # commit
git branch --show-current 2>/dev/null               # branch ("" = detached)
git status --porcelain --untracked-files=no | head -1   # non-empty = dirty (tracked changes only)
```

| Effort | Angles | Subagents | Refutation of non-Verified findings |
|---|---|---|---|
| `--quick` | ≤3 most material | none | none — mark them unrefuted |
| `--standard` | ≤5 most material | one fresh independent-challenge subagent when the work was authored in this session | you re-check each once (a targeted read or command) |
| `--deep` | every relevant angle | fresh independent challenge + one fresh refutation subagent per finding, ≤5 running at once | by subagent |

## 1. Establish the review target

State:

- **Review target:** What exactly is being evaluated?
- **Stated goal:** What outcome did the user explicitly request?
- **Available evidence:** What can be inspected or executed to assess it?
- **Evidence limits:** What relevant information, environment, criteria, or stakeholder decision is unavailable?

Do not invent requirements. If a missing detail could materially change the conclusion, record it as an open question. Continue with safe, evidence-based checks where possible.

Treat earlier statements in the conversation — including your own summaries ("tests pass", "all checks green") — as claims to re-check, not as evidence.

## 2. Define completion first

Translate the stated goal into concrete, observable completion criteria.

| Criterion | What would demonstrate it? | Evidence available | Status |
|---|---|---|---|
| A specific outcome required by the goal | Observable result, test, inspection, or user confirmation | Files, diff, logs, tests, documentation, or command output | Verified / Partially verified / Unverified / Contradicted |

In this review, "complete" means:

- Every explicit requirement has been addressed.
- The delivered artifact matches the intended scope and interface.
- Important assumptions and scope exclusions are disclosed.
- Relevant edge cases and failure behaviour have been considered.
- Appropriate validation has been run, or its absence is explicitly reported.
- No known blocker remains unresolved.
- Claims about correctness, safety, security, performance, or readiness do not exceed the available evidence.

Do not treat plausible-looking code, a successful edit, or an absence of obvious errors as proof of completion.

## 3. Choose relevant angles

Select only the angles that genuinely apply, within the effort level's limit. Explain why each is relevant, and separately list material angles that cannot be assessed due to missing evidence.

1. **Goal alignment** — Does the result solve the user's explicit request, rather than a convenient interpretation?
2. **Requirements coverage** — Which explicit requirements are met, partly met, or omitted?
3. **Functional behaviour** — Does it work for the intended path?
4. **Boundary and failure cases** — Empty, invalid, missing, unexpected, large, repeated, partial, interrupted, or failed inputs and outcomes.
5. **Integration and contracts** — APIs, consumers, schemas, configuration, dependencies, compatibility, and side effects.
6. **Data correctness** — Validation, transformations, units, types, null handling, deduplication, provenance, and reproducibility where relevant.
7. **Security and privacy** — Authentication, authorisation, input handling, secrets, sensitive data, logging, and exposure risks where relevant.
8. **Reliability and operations** — Error handling, retry behaviour, idempotency, observability, deployment, migrations, rollback, and recovery where relevant.
9. **Performance and scale** — Expected load, resource use, latency, concurrency, cost, and degradation behaviour where relevant.
10. **Maintainability** — Clarity, tests, documentation, coupling, consistency, and future change cost.
11. **User experience** — Correct outputs, understandable errors, workflow impact, accessibility, and documentation where relevant.
12. **Independent challenge** — What is the strongest credible argument that the work is incomplete, incorrect, or unsuitable?

When the work under review was authored in this same session (and effort is `--standard` or `--deep`), run the independent challenge as one fresh, read-only subagent given only the artifacts (paths, diff, acceptance criteria) — not the conversation. Self-review in the authoring context misses what a fresh reader finds; report its findings under this angle.

## 4. Apply Socratic scrutiny

For each material claim, requirement, or completion criterion, ask:

1. What precisely is being claimed?
2. What evidence would be sufficient to support that claim?
3. What evidence is actually available?
4. What alternative explanation could fit that evidence?
5. What would falsify, weaken, or limit the claim?
6. Has disconfirming evidence been actively sought?
7. What assumption is necessary for the conclusion?
8. Is that assumption verified, accepted by the user, or unresolved?
9. What is the smallest next check that would materially reduce uncertainty?

Prefer direct inspection and executable validation over reasoning from appearances.

Never state that a test, command, environment check, user flow, or deployment check occurred unless it was actually performed and its result is available. Log every command you run for the report: the command, its exit code, and ≤5 lines of key output.

## 5. Inspect safely and proportionately

Use only non-destructive checks. When relevant and available, inspect or run:

- Current git status and relevant diff.
- Modified files plus callers, consumers, and dependent configuration.
- Existing tests and the most relevant targeted test suite.
- Type checks, linting, builds, static analysis, and generated artifacts.
- Input validation, error paths, logging, and failure recovery.
- Documentation, examples, API contracts, schemas, and migrations.
- Dependency, permission, secret, configuration, and environment implications.
- Relevant user-facing paths and negative cases.

If a relevant validation cannot be run, state the precise check that would be appropriate, why it was not performed, and what conclusion cannot therefore be made.

## 6. Classify findings

Use only these labels:

- **Verified** — Directly supported by inspected evidence; cite it (`file:line`, or the command run and its key output).
- **Partially verified** — Some evidence exists, but material scope or conditions remain untested.
- **Unverified** — No sufficient evidence is available.
- **Contradicted** — Evidence conflicts with the claim or requirement.
- **Assumption** — A necessary premise not established by evidence.
- **Question** — A decision or information request for the user, domain owner, or stakeholder.

Rules for every finding:

- **Quote gate:** a finding that does not quote its motivating `file:line` or command output is capped at **Unverified**.
- **Criteria only:** only gaps that affect the stated goal or completion criteria count toward the verdict; anything else goes under "Optional observations". A reviewer asked to find gaps will always find some — do not inflate.
- **Origin:** mark each gap **introduced** (by the work under review) or **pre-existing**. Pre-existing gaps are reported but never lower the verdict.
- **Refutation:** before reporting a non-Verified finding, try to disprove it (per the effort table). A refuted finding is listed as refuted and removed from the verdict.

The overall status uses only the first four labels; open **Assumption** or **Question** items make it at best `Partially verified`.

For every item other than **Verified**, state: the claim, requirement, or risk; evidence observed; missing, conflicting, or uncertain evidence; likely impact if the concern is real; and the smallest concrete next check or decision needed.

## 7. Write the report

1. **Directory:** `<report root>/.claude/reports/double-check/`. On first use, create it and write a `.gitignore` there containing `*` (keeps reports out of git; never edit the repo's own `.gitignore`). If that `.gitignore` or any component of the directory path is a symlink, do not write — say so and give the report in chat only.
2. **Slug — the stable key across runs.** Choose it before writing, in this order:
   1. List the `slug:` values already in the directory (`grep -h '^slug:' *.md`). If one names the same review target, **reuse it exactly** and say so in the chat.
   2. Otherwise, if target arguments were given, derive it from them: lowercase, non-alphanumerics → `-`, collapse repeats, trim to ≤40 chars at a `-` boundary.
   3. Otherwise derive it from the inferred target the same way.
   The free-text `target` may be worded differently on each run; the `slug` must not be.
3. **File:** `<reviewed_at>-<slug>.md`. Never overwrite: if the name exists, append `-2`, `-3`, ….
4. **Previous report:** the newest file in that directory (by `reviewed_at`) whose frontmatter `slug` equals this slug — never matched on `target`. If found, set `previous_report`, fill the **Delta** section (closed / still open / regressed / new, by finding title), and do not re-raise items listed under its **Accepted** section unless a path in their `(cites: …)` suffix has changed since that report's `commit` — check with `git diff --quiet <commit> -- <paths>` (only exit 0 means unchanged; exit 1 = changed; covers uncommitted edits). On any other exit (128 when `<commit>` is `none` or missing from this clone) the check did not run: re-raise the item as **Unverified** and quote git's error. `(cites: none)` items are never re-raised by a file change; an accepted line without a `(cites: …)` suffix (older reports) is treated as `(cites: none)` and the chat says so. List re-raised items under **Delta → Regressed** with the changed path, or under **Delta → Still open** with `could not check: <git error>`.
5. **Counts** (frontmatter): `verified`, `partially_verified`, `unverified` and `contradicted` count the rows of the completion-criteria table by status; `assumption` and `question` count findings with those labels; `refuted` counts refuted findings. Findings never add to the four criteria counts.
6. **Content:** follow [references/report-template.md](references/report-template.md) exactly — frontmatter, the same verdict block as the chat, criteria table, findings, commands run, delta, resume-here, accepted.
7. **AA-MA pointer:** if exactly one plan is active (`.claude/dev/active/*/` holds one task directory), append one line to its `<task>-provenance.log`:
   `[<reviewed_at>] DOUBLE_CHECK — status=<overall status> effort=<effort> report=<path>`
   Leave it uncommitted and say so in the chat (it rides on the next AA-MA sync commit).

## 8. Final verdict (chat)

End the chat with exactly this structure (headings and order fixed; replace the placeholders), followed by one line `Report: <path>` (or `Report: not written — <reason>`):

````markdown
## Double-check verdict

**Overall status:** `Verified` / `Partially verified` / `Unverified` / `Contradicted`

**Review target**
- ...

**Goal and completion criteria**
- ...

**Angles assessed**
- ...

**What is directly supported by evidence**
- ...

**Gaps, risks, and unresolved assumptions**
- ...

**Checks not performed and why**
- ...

**Highest-priority next steps**
1. ...
2. ...
3. ...

**Completion statement**
<exactly one of the four statements below>
````

The completion statement is exactly one of:

- "The stated outcome is supported by the available evidence, within the limits described above."
- "The stated outcome is partially supported; the identified gaps should be resolved before declaring completion."
- "The stated outcome cannot be verified from the available evidence."
- "Available evidence contradicts the stated outcome."

Do not say "complete," "correct," "safe," "ready," or "production-ready" without naming the exact criterion, evidence, and scope that justify the claim.
