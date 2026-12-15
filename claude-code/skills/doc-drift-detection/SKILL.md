---
name: doc-drift-detection
description: Detects documentation drift across version strings, CHANGELOG, README, CLAUDE.md, ADR indexes, hardcoded counts and AA-MA artifacts, and reports it without editing anything. Use when checking docs before a commit or release, when /doc-sync runs, or when a version, count or CHANGELOG may be stale.
---

# Documentation Drift Detection

The one source of the documentation drift checks. `/doc-sync` runs it (and applies fixes with
`/doc-sync --fix`); `/commit-and-push --full` and the project's release script can run it as a gate.

**Check definitions and enforcement rules:** `CHECK-DEFINITIONS.md` in this skill holds the
per-tier detection logic, the enforcement matrix, severities, the skip-override protocol and
the output format. Read it for a tier's exact rules or a caller's enforcement level.

**Procedure:** `references/detection-procedure.md` holds Steps 1-8, one per tier, with the
bash to run. `scripts/analyze-skip-history.sh [--since <date>] [--json]` reports which checks
were skipped with `skip-doc-check:` and flags a reason skipped 3+ times as systemic.

**Regression test:** `claude-code/skills/doc-drift-detection/tests/test_tier1.sh`
runs 22 assertions against `tests/fixtures/` (a planted-drift sample repo) and a scratch
resolver tree. `tests/skills/test_doc_drift_tier1.py` runs it in the suite. Run it after any change to
Tier 1 detection, suppression markers or the version resolver.

## Suppression Markers

False-positive suppression for legitimate non-canonical version references (migration guides, history sections, dependency examples):

- `<!-- doc-drift-ignore-version -->` — line-level; skip the single line where it appears
- `<!-- doc-drift-ignore-file -->` — file-level; skip the entire file (place near the top)

Document the reason inline alongside the marker — these are opt-outs, not opt-out-and-forget.

## Modes

### Quick Mode (Tier 1-2 only, ~50 tokens overhead)

Use for: the `/commit-and-push --full` gate and `/doc-sync --quick`.

Checks ONLY:
1. **Version strings** — canonical version from `pyproject.toml` vs markdown files
2. **CHANGELOG gaps** — conventional commits since last tag vs CHANGELOG.md entries

### Standard Mode (Tier 1-2 + Tier 6, ~100 tokens overhead)

Use for: a manual check before committing feat/fix changes.

Adds:
3. **Hardcoded count drift** — stale numeric counts in docstrings, docs, prompts

### Full Mode (All tiers, ~250 tokens overhead)

Use for: `/doc-sync` and the project's release script. `/git-status-smart` only points to `/doc-sync`.

Checks ALL:
1. Version strings (Tier 1)
2. CHANGELOG completeness (Tier 2)
3. README structure (Tier 3)
4. CLAUDE.md accuracy (Tier 4)
5. ADR/PDR index (Tier 5)
6. Hardcoded count drift (Tier 6)
7. AA-MA sync status

### Modifier flags (orthogonal to mode)

- **`--incremental`** (P6): scope file scans to `git diff --name-only HEAD` + `--cached`. Useful when invoked from commit workflows on large repos — skips files the current commit doesn't touch. Tier 1 positive-assertion still runs because README.md is global.
- **`--json`** (P4): emit findings as a single JSON array on stdout, suppress human-readable output. Schema below. Useful for CI consumption.

### JSON output schema (`--json`)

```json
[
  {
    "severity": "CRITICAL",
    "tier": 1,
    "name": "Stale Version String",
    "file": "README.md",
    "line": 15,
    "found": "0.1.0",
    "canonical": "0.2.0",
    "context": "pip install mypkg==0.1.0",
    "auto_fixable": true,
    "fix_command": "/doc-sync --fix"
  }
]
```

Required fields: `severity` (CRITICAL/WARNING/INFO), `tier` (1-7 or "aa-ma"), `name`, `auto_fixable` (bool). Optional fields: `file`, `line`, `found`, `canonical`, `context`, `fix_command`. CI consumers should treat exit code 0 + empty array as "clean".

---

## Detection Procedure

The caller names the mode. Run the steps in `references/detection-procedure.md` in order and
stop where the mode stops:

| Step | Check | Quick | Standard | Full |
|------|-------|:-----:|:--------:|:----:|
| 1 | Baseline: canonical version (six sources, first match wins), last tag, changed files | ✓ | ✓ | ✓ |
| 2 | Tier 1 — version strings in versioning contexts; README must name the canonical version | ✓ | ✓ | ✓ |
| 3 | Tier 2 — CHANGELOG completeness since the last tag | ✓ | ✓ | ✓ |
| 4 | Tier 3 — README structure (modules, dependencies, install section) | | | ✓ |
| 5 | Tier 4 — CLAUDE.md accuracy | | | ✓ |
| 6 | Tier 5 — ADR/PDR index | | | ✓ |
| 7 | Tier 6 — hardcoded count drift (opt-in `.claude/doc-counts.sh`; runs project code, ask first) | | ✓ | ✓ |
| 8 | AA-MA sync (commit times, not mtimes) | | | ✓ |

Tier 7 (environment-variable drift) belongs to `Skill(env-var-drift)`, and this skill does not run
it: `/doc-sync` does, in full mode, when the project reads environment variables.

Tier 6 sources the project's `.claude/doc-counts.sh`, which runs the project's code with the
user's rights. Show the file and ask before the first run in a repository; in one the user did
not write (a clone, an inherited or client repo, a PR checkout), skip Tier 6 without that yes.

Report `VERSION_SOURCE` with every Tier 1 finding, so a monorepo reader knows which file is
authoritative. A step whose input is missing (no version source, no tag, no CHANGELOG.md)
is skipped and named as skipped in the report, never reported as clean.

---

## Output Structure

Return findings as a structured report:

```
DOC DRIFT ANALYSIS (mode: quick|standard|full)
======================================

CRITICAL findings: [N]
WARNING findings:  [N]
INFO findings:     [N]
SKIPPED steps:     [list, with the missing input]

[List each finding in the format from CHECK-DEFINITIONS.md]

AUTO-FIXABLE: [N] items can be fixed with /doc-sync --fix
MANUAL REVIEW: [N] items require human judgment
```

If no findings: `No documentation drift detected.`

---

## Integration Notes

- This skill performs **detection only** — it never modifies files.
- Fixes are applied by `/doc-sync --fix`, after the user approves each one.
- Callers pick the enforcement level (block/advisory/report) from the matrix in `CHECK-DEFINITIONS.md`.
- The bash degrades on missing files or tools (`|| true`, `2>/dev/null`): no pyproject.toml means no version check, no tags means no CHANGELOG check. The report names each skipped step.
