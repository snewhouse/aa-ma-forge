---
name: git-status-smart
description: Summarises the working tree by file type and risk, and recommends the commit workflow to run next (/commit-and-push --quick or --full, or /doc-sync first). Read-only. Use when deciding how to commit, before starting a commit workflow, or when asked what changed.
---

# /git-status-smart — what changed and what to run next

Read-only: it never stages, commits or pushes.

## 1. Gather

Run in parallel:

```bash
git status --porcelain
git diff --stat
git diff --cached --stat
git log --oneline -5
git branch --show-current
```

A clean tree: say so, show the last commits and stop.

## 2. Classify

Count changed files (staged and unstaged, plus untracked) per type:

| Type | Matches |
|---|---|
| Code | source files that are not tests |
| Tests | `test_*`, `*_test.*`, `tests/**`, `*.bats` |
| Config | `*.yaml`, `*.yml`, `*.toml`, `.env*`, CI workflows |
| Docs | `*.md`, `*.rst`, `docs/**` |
| Scripts | `*.sh`, `Makefile`, `scripts/**` |
| Dependencies | lockfiles (`uv.lock`, `package-lock.json`, `pnpm-lock.yaml`, …), `requirements*.txt` |
| Other | everything else |

Risk: **low** when only docs or config changed; **medium** for code without tests;
**high** when tests, shared modules (files imported from many places), CI, hooks or
dependencies changed. Name the files that set the level.

## 3. Documentation signals

Point to `/doc-sync` (report only) when any of these hold:
- a version file changed (`pyproject.toml`, `package.json`, `VERSION`) or a `CHANGELOG.md` did not
  while `feat`/`fix` commits exist since the last tag:

  ```bash
  LAST_TAG=$(git describe --tags --abbrev=0 2>/dev/null || true)  # why: no tag means no gap to count
  [[ -n "$LAST_TAG" ]] && git log "$LAST_TAG"..HEAD --format=%s | grep -cE '^(feat|fix)(\(.*\))?!?:' || true  # why: zero matches is a valid count
  ```
- a skill, command, agent or hook was added or removed (hardcoded counts may drift);
- an AA-MA plan is active (`.claude/dev/active/*/`) and its files did not change with the code.

## 4. Recommend

| Situation | Run |
|---|---|
| docs or config only | `/commit-and-push --quick` |
| code, no tests | `/commit-and-push --quick` |
| tests, shared modules, CI, hooks or dependencies | `/commit-and-push --full` |
| documentation signals from step 3 | `/doc-sync` first, then the row above |

## 5. Show

```
Branch: <name>   <N> files, +<ins> -<del>
By type: Code <a> · Tests <b> · Config <c> · Docs <d> · Scripts <e> · Deps <f> · Other <g>
Risk: <low|medium|high> — <the files that set it>
Docs: <OK | the signals from step 3>
Next: <command> — <one-line reason>
Recent: <last 3 commits, one line each>
```

The recommendation is a starting point; the user may pick another workflow.
