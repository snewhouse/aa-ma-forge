# Triage: which user-authored local skills to promote into the forge

**Created:** 2026-12-14
**Author:** Stephen Newhouse + AI
**Reviewed-Through-Date:** 2026-12-14
**Valid-Through:** 2027-06-14
**Sources:** local Claude Code session transcripts; `~/.claude/skills` and `~/.claude/commands` (read-only audits, 2026-12-14); `scripts/install.sh`; `packages/codemem-mcp/src/codemem/draw/surface_allowlist.py`

## Usage counts

**Method:** count the Skill-tool invocations (`"name":"Skill","input":{"skill":"<name>"`) and typed slash commands (`<command-name>/<name></command-name>`) across `~/.claude/projects/**/*.jsonl` files modified since 2026-06-01 (4,257 transcripts). Only items that are neither symlinked from the forge nor third-party are listed. A count includes model-initiated invocations, so it is a proxy for use, not a measure of value.

| Item | Kind | Count |
|---|---|---|
| rigor | skill | 45 |
| double-check | skill | 44 |
| extract-lessons | command | 32 |
| session-handover | skill | 30 |
| please_proceed | command | 16 |
| git-status-smart | command | 13 |
| config-backup skill | skill | 8 |
| doc-drift-detection | skill | 5 |
| plan-authoring-standards | skill | 1 |
| env-var-drift | skill | 0 (added during the grill because doc-sync depends on it) |
| doc-sync, doc-fix, commit-and-push, pre-commit-full, pre-commit-quick | commands | not in the top list; added in grill Q9 as the closure of doc-drift-detection's references |

Third-party items in the same window (excluded): gstack `plan-eng-review` 9, `plan-ceo-review` 5, `browse` 3, `gstack-upgrade` 3; `graphify` 2.

## Candidates

Fourteen sources are promoted as 11 forge skills (ADR-0030 lists the md5 for each):

| Forge skill | Sources | Why |
|---|---|---|
| rigor | skill | most used; the maintainer's house rules |
| double-check | skill | second most used; already named in about 15 forge files (`git grep -lw`, excluding docs/plans and .claude/dev, 2026-12-14) |
| extract-lessons | command | feeds the lessons loop the forge rules read |
| session-handover | skill | continuity across sessions |
| please-proceed | command | `aa-ma-execution` already points users to it |
| git-status-smart | command | workflow entry point |
| plan-authoring-standards | skill | plan-verification already depends on it |
| env-var-drift | skill | doc-drift-detection's env tier |
| doc-drift-detection | skill | named in 18 forge files; on the declared-external allowlist |
| doc-sync (`--fix`) | 2 commands | merged; drift detection's front end |
| commit-and-push (`--quick`/`--full`) | 3 commands | merged; rewritten to forge policy |

## Exclusions

| Item | Reason |
|---|---|
| release-prep, release-prep-fast | Amends the commit after `cz` has tagged it, which leaves the tag on the wrong commit. Regenerates the CHANGELOG from commit subjects (the forge sets `update_changelog_on_bump = false`). No main guard. Duplicates `scripts/release.sh`. |
| commit-local | Not referenced by any promoted item; a local convenience. |
| config-backup skill | Wraps a private backup script and a private repository. |
| doc-auto-render | Hardcodes a local script path; not needed once doc-sync ships. |
| env-drift script | Exists only in a client repository; client code is never copied. |
| gstack and graphify skills | Third-party, with their own release cycles. |
