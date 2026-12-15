---
name: doc-sync
description: Runs the documentation drift checks of doc-drift-detection and reports stale version strings, CHANGELOG gaps, README and CLAUDE.md drift, unindexed ADRs, hardcoded counts and AA-MA sync; with --fix it applies the fixable items after the user approves each one. Use when docs may be out of date, before a release, after a milestone, or when /commit-and-push --full's doc check warns or blocks.
argument-hint: "[--quick] [--fix] [--aa-ma]"
---

# Documentation Sync

The front end of `Skill(doc-drift-detection)`: it runs the checks, shows one report, and with
`--fix` repairs what can be repaired mechanically. The check rules, severities and the
enforcement matrix live in that skill's `CHECK-DEFINITIONS.md`; this skill never restates them.

## Modes

| Invocation | Detection | Fixes |
|------------|-----------|-------|
| `/doc-sync` | full (every tier + AA-MA) | none: report only |
| `/doc-sync --quick` | quick (Tier 1-2) | none |
| `/doc-sync --fix` | full | Tier 1 and Tier 7, each after approval |
| `/doc-sync --quick --fix` | quick | Tier 1, after approval |
| `/doc-sync --aa-ma` | Steps 1 and 8 only (baseline + AA-MA sync) | none |

Default is detect and report. Nothing is edited, staged or committed without `--fix` and a yes.

## Step 1: Detect

Invoke `Skill(doc-drift-detection)` with the mode from the table. When the project reads
environment variables (Python `os.getenv`/`os.environ`) and full mode is on, also run
`Skill(env-var-drift)` for Tier 7 (this skill owns that call; the detector does not make it).
Tier 6 runs the project's `.claude/doc-counts.sh`: show it and ask before the first run in a
repository, and in one the user did not write skip Tier 6 without that yes (set
`DOC_COUNTS_APPROVED=1` only after it). Gather every finding, and every step the detector
skipped with the input it lacked.

## Step 2: Report

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DOC SYNC REPORT (mode: full|quick|aa-ma)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
CRITICAL: [N]   WARNING: [N]   INFO: [N]
Skipped:  [step — missing input], …

--- CRITICAL ---
[CRITICAL] Tier 1: Stale Version String
  README.md:15 references "0.1.0" but pyproject.toml says "0.2.0"
  Fix: auto-fixable → /doc-sync --fix

--- WARNING ---
[WARNING] Tier 2: CHANGELOG Behind
  3 feat/fix commits since v0.1.0 with no CHANGELOG entry
  Fix: manual — write the entries under ## Unreleased

--- INFO ---
[INFO] Tier 4: CLAUDE.md Architecture May Be Stale
  Directory "new_module" not mentioned in CLAUDE.md
  Fix: manual review
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Auto-fixable: [N] → /doc-sync --fix   Manual: [N]   Total: [N]
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

With no findings, say `No documentation drift detected.` and list any skipped steps: a skipped
step is not a clean one. Without `--fix`, stop here.

## Step 3: Fix (`--fix` only)

Only items the report marked auto-fixable are touched. Show every proposed change, then ask
once per group (yes / no / review each):

- **Tier 1 — version strings.** For each flagged line, replace the stale semver with the
  canonical version using the `Edit` tool, one line at a time. Never a blanket `sed`; never a
  line or file carrying a `doc-drift-ignore-*` marker; never CHANGELOG.md.

  ```
  FIX: Version Strings (canonical 0.2.0, from pyproject.toml [project])
    README.md:15        "0.1.0" → "0.2.0"
    docs/GUIDE.md:3     "0.1.0" → "0.2.0"
  Apply? (yes/no/review)
  ```

- **Tier 7 — environment variables.** Apply the `.env.example` change that
  `Skill(env-var-drift)` proposes (add the missing vars, remove or comment the phantoms).

- **Tier 2 — CHANGELOG.** Not fixed. A CHANGELOG entry tells a reader what changed and why; a
  commit subject does not, so no stub is generated from commit messages. List the commits that
  lack an entry, and leave the writing to the author or the project's release tooling.

Everything else (README structure, CLAUDE.md, ADR index, counts, AA-MA sync) stays manual; list
each with a one-line suggestion:

```
MANUAL REVIEW:
1. README.md — new module "new_module" not documented → add a section on its purpose
2. CLAUDE.md — architecture table lacks "new_module/" → add the directory
3. AA-MA tasks.md trails code commits for "feature-x" → sync the plan
```

## Step 4: Hand back

```
DOC SYNC --fix COMPLETE
  Fixed:  [N] items
  Manual: [N] items
  Files modified:
    - README.md
    - .env.example
  Stage these files? (yes/no)
```

On yes, stage exactly the files this run modified, by name: `git add -- README.md .env.example`.
Never stage the whole tree, never commit, never push: the commit belongs to the caller's
`/commit-and-push`.

## When to use

- Before a release, so the release gate finds nothing.
- After a milestone or sprint, to catch drift that piled up.
- After `/commit-and-push --full`'s doc check warns or blocks: `/doc-sync --fix`, then retry the commit.
- `--quick` for a fast version and CHANGELOG look; `--aa-ma` when only plan sync is in question.
