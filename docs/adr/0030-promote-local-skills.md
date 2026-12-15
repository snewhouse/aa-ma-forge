# 0030. Promote user-authored local skills and commands into the forge

**Status:** Proposed
**Date:** 2026-12-14
**Deciders:** Stephen Newhouse (sole maintainer)
**Tags:** `skills`, `promotion`, `install`, `privacy`

## Context and Problem Statement

The maintainer's most-used workflows live only in `~/.claude/` as local skills and slash commands. None of them is versioned, tested or shipped, and forge content already invokes several of them (`double-check`, `doc-drift-detection`, `plan-authoring-standards`, `/please_proceed`). To the plugin-surface extractor those references are declared-external, or would dangle (engineering-standards §1). The forge is a public repository, while the local copies carry personal names, private paths and client references.

**Which local workflows should ship from the forge, in what form, and how is each one's origin recorded without publishing anything private?**

## Decision Drivers

- **Forge is canonical** (ADR-0019 precedent): doctrine and workflows that forge content invokes should ship from this repo.
- **Origin must be evidenced.** There is no upstream for user-authored work, so the local md5 taken before the move is the only record of the earlier state (CONTEXT.md **Promotion**).
- **Public repo.** No employer, client or private-path reference may enter a tracked file. The check for that must not itself publish the list (G1 in the plan).
- **Forge policy.** Commands become skills (ADR-0020). Outward actions keep `disable-model-invocation`. Commits go through the shared footer helper. Main changes only through `/sole-dev-merge`. Releases go through `scripts/release.sh`.
- **Break nothing.** Each skill goes live and passes a load probe before its local copy is retired from a count-verified backup.

## Considered Options

1. Promote the most-used workflows in leaf-first clusters, genericised, with the local copies retired after a live proof.
2. Declare them external and leave them local.
3. Promote everything verbatim, including the release commands.

## Decision Outcome

**Chosen: Option 1.** Fourteen local sources become 11 forge skills. Usage evidence and exclusions are in `docs/research/adopt-local-skills-triage.md`. Kind follows CONTEXT.md: **Promotion** for user-authored work with no upstream, and **Adaptation** where only a concept was borrowed.

| # | Local source (`~/.claude/`) | Forge skill | Kind | Local md5 (main file) |
|---|---|---|---|---|
| 1 | `skills/rigor/SKILL.md` | `rigor` | Promotion | `1e1ac7d08e67a545d60d2c72eaa22cdc` |
| 2 | `skills/double-check/SKILL.md` (+ `references/report-template.md` `39c63fa95e7c22481ff19b6b62cbb2e1`) | `double-check` | Adaptation | `d32f703ed837d82503dc5f24dac2c288` |
| 3 | `skills/session-handover/SKILL.md` (+ `references/template.md` `8d94e6f096babe4c6742f443722da495`) | `session-handover` | Promotion | `fac4af73960dbb2d702cf387eac8b81c` |
| 4 | `commands/extract-lessons.md` | `extract-lessons` | Promotion | `6608a1ddbfb04d9b5e2ab786a78f5fe5` |
| 5 | `skills/plan-authoring-standards/SKILL.md` | `plan-authoring-standards` | Promotion | `702a570970be29cbcbc40df8384b4158` |
| 6 | `skills/env-var-drift/SKILL.md` | `env-var-drift` | Promotion | `1d0110f84b3a334527a3d374fb7b6e09` |
| 7 | `skills/doc-drift-detection/SKILL.md` (+ 7 files; per-file md5 in the plan's reference.md) | `doc-drift-detection` | Promotion | `f904c611446e42ece8c232c10b0199bf` |
| 8 | `commands/doc-sync.md` | `doc-sync` | Promotion | `141206ba6920f84b1af8c2439c83d190` |
| 9 | `commands/doc-fix.md` | `doc-sync` (`--fix`) | Promotion | `d93cd1f7399f87309733c79e053f5055` |
| 10 | `commands/commit-and-push.md` | `commit-and-push` | Promotion | `2394eba734d3cc80bd6c308bcc294e67` |
| 11 | `commands/pre-commit-full.md` | `commit-and-push` (`--full`) | Promotion | `632186d8fae50968282a78feb28489b9` |
| 12 | `commands/pre-commit-quick.md` | `commit-and-push` (`--quick`) | Promotion | `e72e365e57885de9c9825cebb421177f` |
| 13 | `commands/git-status-smart.md` | `git-status-smart` | Promotion | `48a77500c2f3476fe2f1b83f986423dc` |
| 14 | `commands/please_proceed.md` | `please-proceed` | Promotion | `0ca96b56b6e8f11c9a40d94b57c3df78` |

**double-check (Adaptation).** The concept comes from `ananddtyagi/claude-code-marketplace` `plugins/double-check/commands/double-check.md` @ `b643305146890bda9b2e694d2c42206ae4d0a4df`: an 18-line command, author "Robert S", with no licence stated. The 2026-12-14 audit found no shared sentences, and M1 adds an 8-word shingle check. As an Adaptation it carries no provenance comment and no FORKS.json row. Attribution lives in `docs/ATTRIBUTION.md` and in this ADR.

**Not promoted:**
- `release-prep` and `release-prep-fast`: they amend after `cz` tags, regenerate the CHANGELOG from commit subjects, have no main guard, and duplicate `scripts/release.sh`.
- `commit-local`.
- A config-backup skill that wraps a private script.
- `doc-auto-render`.
- An env-drift script that exists only in a client repository.

## Pros and Cons of the Options

### Option 1
- Good: one versioned, tested source; forge references resolve on disk; policy is enforced (scoped staging, no push to main, shared footer helper).
- Bad: rewriting the commit and doc commands changes their behaviour; `/please_proceed` is renamed to `/please-proceed`.

### Option 2
- Good: no work.
- Bad: forge content keeps invoking unversioned, unshipped skills, and public users get references that resolve nowhere.

### Option 3
- Good: fast.
- Bad: it ships a tag-amend defect and policy conflicts, and publishes private references.

## Consequences

**Positive:**
- Forge skills grow from 40 to 51 and slash entry points from 13 to 21.
- `doc-drift-detection` leaves the declared-external allowlist.
- plan-authoring checks get one source (PAS-01..10).

**Negative:**
- After promotion, `scripts/uninstall.sh` removes these skills. Their pre-move state is restored from `~/.claude/backups/adopt-local-skills-<ts>.tgz` or install.sh's backup dir.
- `commit-and-push` adds a fourth `disable-model-invocation` skill (amends ADR-0020; `sole-dev-merge` left the set on 2026-12-15).

**Neutral:**
- The G1 private layer runs only where the untracked terms list exists. In CI it skips and logs one line, while the public regexes still run.

## References

- Plan: `.claude/dev/active/adopt-local-skills/` (grill decisions in the context-log)
- Precedent: ADR-0019 (coding-doctrine skill migration), ADR-0020 (commands become skills), ADR-0025 (live worktree install target)
