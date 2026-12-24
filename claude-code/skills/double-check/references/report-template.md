# Double-check report template

Copy the block below into the report file and replace every `<…>` placeholder. Keep all headings,
even when a section is empty (write `- none`). Frontmatter values come from the Step 0 stamp
commands, never from memory.

````markdown
---
reviewed_at: <YYYY-MM-DDTHHMMSSZ>          # date -u
target: <review target, one line>
slug: <kebab-case, ≤40 chars>             # stable key across runs; reuse an existing slug for the same target
effort: <quick | standard | deep>
commit: <full SHA | none>
dirty: <true | false>                       # tracked changes only
branch: <name | (detached) | none>
overall_status: <Verified | Partially verified | Unverified | Contradicted>
counts:
  verified: <n>                             # criteria-table rows with this status
  partially_verified: <n>                   # criteria-table rows
  unverified: <n>                           # criteria-table rows
  contradicted: <n>                         # criteria-table rows
  assumption: <n>                           # findings labelled Assumption
  question: <n>                             # findings labelled Question
  refuted: <n>                              # findings refuted before reporting
reviewer:
  model: <model id>
  fresh_subagent: <true | false>
  refutations: <n>
previous_report: <relative path | none>
---

# Double-check — <target>

<the exact verdict block shown in chat: "## Double-check verdict" … completion statement>

## Completion criteria

| Criterion | What would demonstrate it? | Evidence | Status |
|---|---|---|---|
| <criterion> | <demonstration> | <`file:line` / command> | <label> |

## Findings

### <F1> <short title> — <label> · <introduced | pre-existing>
- **Claim / requirement / risk:** <…>
- **Evidence:** <quoted `file:line` or command output — secrets as [REDACTED]>
- **Missing or conflicting evidence:** <…>
- **Impact if real:** <…>
- **Next check or decision:** <…>
- **Refutation:** <not attempted (quick) | survived — <how> | refuted — <how>>

### Optional observations (do not affect the verdict)
- <…>

## Commands run

| # | Command | Exit | Key output (≤5 lines) |
|---|---|---|---|
| 1 | `<command>` | <code> | <excerpt> |

## Delta vs previous report

- **Closed:** <IDs / none>
- **Still open:** <…>
- **Regressed:** <…>
- **New:** <…>

## Resume here

<The single next action a fresh session should take, with the file(s) to open first — 3–5 lines.>

## Accepted

<!-- Items the user explicitly accepts as-is, one per line:
     `- <finding title> — accepted by <name> <date>: <reason> (cites: <repo-relative path>[, <path>…] | none)`
     A later run does not re-raise them unless a cited path changed since this report's `commit`
     (`git diff --quiet <commit> -- <paths>`: only exit 0 means unchanged). Use `(cites: none)` for items tied to no file. -->
- none
````
