# Detection Procedure

The tier-by-tier procedure behind `SKILL.md`. The caller names the mode; Steps 1-3 run in
every mode, Step 7 (Tier 6) in standard and full mode, and the rest in full mode only.
Exact detection rules, severities and the enforcement matrix are in `../CHECK-DEFINITIONS.md`.

## Contents

- [Step 1: Establish Baseline (Multi-Source Version Resolver — P1)](#step-1-establish-baseline-multi-source-version-resolver--p1)
- [Step 2: Tier 1 — Version String Check (Context-Aware)](#step-2-tier-1--version-string-check-context-aware)
- [Step 3: Tier 2 — CHANGELOG Completeness Check](#step-3-tier-2--changelog-completeness-check)
- [Step 4: Tier 3 — README Structure Check (Full Mode Only)](#step-4-tier-3--readme-structure-check-full-mode-only)
- [Step 5: Tier 4 — CLAUDE.md Accuracy Check (Full Mode Only)](#step-5-tier-4--claudemd-accuracy-check-full-mode-only)
- [Step 6: Tier 5 — ADR/PDR Index Check (Full Mode Only)](#step-6-tier-5--adrpdr-index-check-full-mode-only)
- [Step 7: Tier 6 — Hardcoded Count Drift Check (Standard + Full Mode)](#step-7-tier-6--hardcoded-count-drift-check-standard--full-mode)
- [Step 8: AA-MA Sync Check (P7 — git-log content-based)](#step-8-aa-ma-sync-check-p7--git-log-content-based)

## Step 1: Establish Baseline (Multi-Source Version Resolver — P1)

The canonical version is resolved from the first matching source in this priority order. This makes the skill usable across Python, Node.js, Rust, and legacy projects without configuration.

| Priority | Source | Notes |
|----------|--------|-------|
| 1 | `pyproject.toml` `[project] version` | PEP 621 — modern Python |
| 2 | `pyproject.toml` `[tool.poetry] version` | Poetry projects |
| 3 | `package.json` `"version"` field | Node.js / npm / pnpm |
| 4 | `Cargo.toml` `[package] version` | Rust |
| 5 | `VERSION` file at repo root | Single-line plain text |
| 6 | `__version__` in `src/<pkg>/__init__.py` | Legacy Python |

When no source matches, Tier 1 is skipped (graceful degradation) — other tiers still run.

```bash
# Get project root (git root)
PROJECT_ROOT=$(git rev-parse --show-toplevel 2>/dev/null || pwd)

# Multi-source version resolver — first match wins
CANONICAL_VERSION=""
VERSION_SOURCE=""

# 1. pyproject.toml [project] version (PEP 621)
if [ -f "$PROJECT_ROOT/pyproject.toml" ]; then
    CANONICAL_VERSION=$(awk '/^\[project\]/{flag=1;next}/^\[/{flag=0}flag' "$PROJECT_ROOT/pyproject.toml" 2>/dev/null \
        | grep -m1 '^version[[:space:]]*=' | sed 's/.*"\([^"]*\)".*/\1/')
    [ -n "$CANONICAL_VERSION" ] && VERSION_SOURCE="pyproject.toml [project]"

    # 2. pyproject.toml [tool.poetry] version
    if [ -z "$CANONICAL_VERSION" ]; then
        CANONICAL_VERSION=$(awk '/^\[tool\.poetry\]/{flag=1;next}/^\[/{flag=0}flag' "$PROJECT_ROOT/pyproject.toml" 2>/dev/null \
            | grep -m1 '^version[[:space:]]*=' | sed 's/.*"\([^"]*\)".*/\1/')
        [ -n "$CANONICAL_VERSION" ] && VERSION_SOURCE="pyproject.toml [tool.poetry]"
    fi
fi

# 3. package.json (Node.js)
if [ -z "$CANONICAL_VERSION" ] && [ -f "$PROJECT_ROOT/package.json" ]; then
    CANONICAL_VERSION=$(grep -m1 '"version"[[:space:]]*:' "$PROJECT_ROOT/package.json" 2>/dev/null \
        | sed 's/.*"version"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/')
    [ -n "$CANONICAL_VERSION" ] && VERSION_SOURCE="package.json"
fi

# 4. Cargo.toml [package] version (Rust)
if [ -z "$CANONICAL_VERSION" ] && [ -f "$PROJECT_ROOT/Cargo.toml" ]; then
    CANONICAL_VERSION=$(awk '/^\[package\]/{flag=1;next}/^\[/{flag=0}flag' "$PROJECT_ROOT/Cargo.toml" 2>/dev/null \
        | grep -m1 '^version[[:space:]]*=' | sed 's/.*"\([^"]*\)".*/\1/')
    [ -n "$CANONICAL_VERSION" ] && VERSION_SOURCE="Cargo.toml [package]"
fi

# 5. VERSION file at repo root
if [ -z "$CANONICAL_VERSION" ] && [ -f "$PROJECT_ROOT/VERSION" ]; then
    CANONICAL_VERSION=$(head -1 "$PROJECT_ROOT/VERSION" | tr -d '[:space:]')
    [ -n "$CANONICAL_VERSION" ] && VERSION_SOURCE="VERSION file"
fi

# 6. __version__ in src/<pkg>/__init__.py (legacy Python)
if [ -z "$CANONICAL_VERSION" ]; then
    INIT_FILE=$(find "$PROJECT_ROOT/src" -maxdepth 3 -name "__init__.py" \
        -exec grep -l '__version__' {} + 2>/dev/null | head -1)
    if [ -n "$INIT_FILE" ]; then
        CANONICAL_VERSION=$(grep -m1 '^__version__' "$INIT_FILE" 2>/dev/null \
            | sed 's/.*[="'\'']\{1,\}\([0-9][^"'\'']*\)["'\'']\{1,\}.*/\1/')
        [ -n "$CANONICAL_VERSION" ] && VERSION_SOURCE="$INIT_FILE __version__"
    fi
fi

# Get last tag
LAST_TAG=$(git describe --tags --abbrev=0 2>/dev/null || echo "")
# A tag name comes from the repo: one starting with `-` would reach git as an option in
# `git log "$LAST_TAG"..HEAD` (e.g. `--output=<path>` writes a file). Refuse it.
case "$LAST_TAG" in
    -*) echo "[WARNING] Step 1: last tag starts with '-'; tag-based checks skipped"
        LAST_TAG="" ;;
esac

# Get changed files (uncommitted)
CHANGED_FILES=$(git diff --name-only 2>/dev/null; git diff --cached --name-only 2>/dev/null)
```

When reporting findings, include `VERSION_SOURCE` so callers know which file is authoritative — useful in monorepos where multiple version sources may coexist.

## Step 2: Tier 1 — Version String Check (Context-Aware)

**Skip if:** Step 1 found no version source.

**Design:** The previous naive `grep -v "$CANONICAL_VERSION"` approach flagged any semver string ≠ canonical, producing false positives on Python version pins, dependency claims, badge URLs, roadmap notes, and historical references. This version only scans **versioning contexts** — locations where a semver string is asserting the canonical project version — and supports inline opt-out markers for legitimate exceptions.

**Versioning contexts:** install snippets (`pip install pkg==X.Y.Z`, `npm install pkg@X.Y.Z`, `uv add pkg==X.Y.Z`, `cargo install pkg --version X.Y.Z`), shields.io badge URLs containing `version-X.Y.Z`, explicit `Version: X.Y.Z` / `version = X.Y.Z` lines, and version-bearing markdown headings (`# Project vX.Y.Z`).

**Suppression markers:**
- `<!-- doc-drift-ignore-version -->` — line-level; skip the line where it appears
- `<!-- doc-drift-ignore-file -->` — file-level; skip the file entirely

```bash
if [ -n "$CANONICAL_VERSION" ]; then
    # Versioning-context regex — POSIX extended
    VERSION_CONTEXT_PATTERN='(pip install [^[:space:]]+==[0-9]+\.[0-9]+\.[0-9]+|npm install [^[:space:]]+@[0-9]+\.[0-9]+\.[0-9]+|uv (pip install|add) [^[:space:]]+==[0-9]+\.[0-9]+\.[0-9]+|cargo install [^[:space:]]+ --version [0-9]+\.[0-9]+\.[0-9]+|pipx install [^[:space:]]+==[0-9]+\.[0-9]+\.[0-9]+|shields\.io/[^[:space:]]*version-[0-9]+\.[0-9]+\.[0-9]+|^[Vv]ersion[[:space:]]*[=:][[:space:]]*[0-9]+\.[0-9]+\.[0-9]+|^#+[[:space:]].*[[:space:]]v?[0-9]+\.[0-9]+\.[0-9]+[[:space:]]*$)'

    TIER1_FINDINGS=""
    # NUL-separated, so a path with a space or a glob character is scanned, not split.
    while IFS= read -r -d '' f; do
        # File-level suppression
        if grep -q 'doc-drift-ignore-file' "$f" 2>/dev/null; then
            continue
        fi

        # Scan versioning-context lines
        while IFS=: read -r line_num line_content; do
            # Line-level suppression
            if echo "$line_content" | grep -q 'doc-drift-ignore-version'; then
                continue
            fi
            FOUND_VER=$(echo "$line_content" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)
            if [ -n "$FOUND_VER" ] && [ "$FOUND_VER" != "$CANONICAL_VERSION" ]; then
                TIER1_FINDINGS="${TIER1_FINDINGS}  ${f}:${line_num}: found ${FOUND_VER} (canonical: ${CANONICAL_VERSION})"$'\n'
                TIER1_FINDINGS="${TIER1_FINDINGS}    ${line_content}"$'\n'
            fi
        done < <(grep -n -E "$VERSION_CONTEXT_PATTERN" "$f" 2>/dev/null || true)
    done < <(find "$PROJECT_ROOT" -type f -name "*.md" ! -name CHANGELOG.md \
        ! -path "*/.git/*" ! -path "*/node_modules/*" ! -path "*/.claude/dev/*" -print0)

    if [ -n "$TIER1_FINDINGS" ]; then
        echo "[CRITICAL] Tier 1: Stale Version String (in versioning contexts)"
        echo "  Canonical: $CANONICAL_VERSION (from $VERSION_SOURCE)"
        echo "  Fix: auto-fixable (use Edit tool per line)"
        echo "  Command: /doc-sync --fix"
        echo "$TIER1_FINDINGS"
    fi

    # Positive assertion: README.md MUST mention canonical version somewhere
    README="$PROJECT_ROOT/README.md"
    if [ -f "$README" ] && ! grep -q 'doc-drift-ignore-file' "$README" 2>/dev/null; then
        if ! grep -qE "\b${CANONICAL_VERSION}\b" "$README"; then
            echo "[WARNING] Tier 1: README.md does not reference canonical version"
            echo "  Canonical: $CANONICAL_VERSION"
            echo "  File: README.md"
            echo "  Fix: manual — add a Version/Installation section that references the current version"
        fi
    fi
fi
```

**Finding format:**
```
[CRITICAL] Tier 1: Stale Version String (in versioning contexts)
  Canonical: 0.2.0 (from pyproject.toml)
  Fix: auto-fixable (use Edit tool per line)
  Command: /doc-sync --fix
  README.md:15: found 0.1.0 (canonical: 0.2.0)
    pip install mypkg==0.1.0
```

```
[WARNING] Tier 1: README.md does not reference canonical version
  Canonical: 0.2.0
  File: README.md
  Fix: manual — add a Version/Installation section that references the current version
```

## Step 3: Tier 2 — CHANGELOG Completeness Check

**Skip if:** No CHANGELOG.md exists, or no tags exist.

```bash
if [ -f "$PROJECT_ROOT/CHANGELOG.md" ] && [ -n "$LAST_TAG" ]; then
    # feat/fix subjects since the last tag (a `!` before the colon marks a breaking one)
    NOTABLE_COMMITS=$(git log "$LAST_TAG"..HEAD --format='%h %s' | grep -E '^[a-f0-9]+ (feat|fix)(\(.*\))?!?:' || true)
    # Breaking changes: a `type!:` subject, or a `BREAKING CHANGE:` / `BREAKING-CHANGE:` line in
    # the body. One commit at a time, by hash: no delimiter a commit body could imitate.
    BREAKING_COMMITS=""
    for sha in $(git rev-list "$LAST_TAG"..HEAD); do
        if git log -1 --format=%s "$sha" | grep -qE '^[a-z]+(\(.*\))?!:' \
            || git log -1 --format=%b "$sha" | grep -qE '^BREAKING[ -]CHANGE:'; then
            BREAKING_COMMITS="$BREAKING_COMMITS ${sha:0:8}"
        fi
    done

    # The Unreleased (or Upcoming) section: from its heading to the next ## heading
    UNRELEASED=$(awk 'tolower($0) ~ /^##[[:space:]]+\[?(unreleased|upcoming)/{on=1;next} /^##[[:space:]]/{on=0} on' \
        "$PROJECT_ROOT/CHANGELOG.md")
    # Entries, not the heading: an empty "## Unreleased" (restored after a release) is still behind.
    # "- " only, the rule release.sh applies, so the two tools agree on what an entry is.
    # why: grep -c prints 0 and exits 1 on no match; `|| echo 0` would print a second 0
    UNRELEASED_ENTRIES=$(printf '%s\n' "$UNRELEASED" | grep -c -E '^- ' || true)

    if [ -n "$NOTABLE_COMMITS" ] && [ "$UNRELEASED_ENTRIES" -eq 0 ]; then
        COMMIT_COUNT=$(echo "$NOTABLE_COMMITS" | wc -l)
        echo "[WARNING] Tier 2: CHANGELOG Behind"
        echo "  Finding: $COMMIT_COUNT feat/fix commits since $LAST_TAG and no entries under Unreleased in CHANGELOG.md"
    fi

    # Documented = a heading or bullet that starts with "breaking" ("non-breaking" is not one)
    if [ -n "$BREAKING_COMMITS" ] \
        && ! printf '%s\n' "$UNRELEASED" | grep -qiE '^[[:space:]]*(#+|[-*])[[:space:]]*(\*\*)?breaking'; then
        echo "[CRITICAL] Tier 2: Breaking Change Not in CHANGELOG"
        echo "  Finding: breaking commits since $LAST_TAG (${BREAKING_COMMITS# }) but the Unreleased section names no breaking change"
    fi
fi
```

**Stop here if mode is `quick`.**

## Step 4: Tier 3 — README Structure Check (Full Mode Only)

**Tier 3a — Module & dependency drift:**

```bash
# New modules added (directories with __init__.py)
NEW_MODULES=$(git diff --name-only --diff-filter=A "${LAST_TAG:-HEAD~10}"..HEAD 2>/dev/null | grep '__init__.py' || true)

# New dependencies in pyproject.toml
NEW_DEPS=$(git diff "${LAST_TAG:-HEAD~10}"..HEAD -- pyproject.toml 2>/dev/null | grep -E '^\+\s+"[a-zA-Z]' | sed 's/^\+\s*//' || true)

# Removed modules
REMOVED_MODULES=$(git diff --name-only --diff-filter=D "${LAST_TAG:-HEAD~10}"..HEAD 2>/dev/null | grep '__init__.py' || true)

if [ -n "$NEW_MODULES" ] || [ -n "$NEW_DEPS" ] || [ -n "$REMOVED_MODULES" ]; then
    echo "[WARNING] Tier 3a: README May Need Update"
    [ -n "$NEW_MODULES" ] && echo "  New modules: $NEW_MODULES"
    [ -n "$NEW_DEPS" ] && echo "  New dependencies: $NEW_DEPS"
    [ -n "$REMOVED_MODULES" ] && echo "  Removed modules: $REMOVED_MODULES"
fi
```

**Tier 3b — README versioning structure (complements Tier 1):**

Tier 1 catches *wrong* versions in install snippets. Tier 3b catches *missing* install structure (no install section, no install snippet, no version reference).

```bash
README="$PROJECT_ROOT/README.md"
if [ -f "$README" ] && ! grep -q 'doc-drift-ignore-file' "$README" 2>/dev/null; then
    # why: grep -c prints 0 and exits 1 on no match; `|| echo 0` would print a second 0
    HAS_INSTALL_SECTION=$(grep -cE '^#+[[:space:]]+(Installation|Install|Getting Started|Quick Start)' "$README" || true)
    HAS_INSTALL_SNIPPET=$(grep -cE '(pip install|uv add|uv pip install|npm install|cargo install|pipx install)' "$README" || true)

    if [ "$HAS_INSTALL_SECTION" -eq 0 ]; then
        echo "[WARNING] Tier 3b: README.md missing recognisable installation section"
        echo "  Expected heading: # Installation, # Install, # Getting Started, or # Quick Start"
        echo "  Fix: manual — add an installation section"
    fi
    if [ "$HAS_INSTALL_SNIPPET" -eq 0 ]; then
        echo "[WARNING] Tier 3b: README.md missing install command snippet"
        echo "  Expected: at least one of pip install, uv add, npm install, cargo install, pipx install"
        echo "  Fix: manual — add an install command in a fenced code block"
    fi
fi
```

## Step 5: Tier 4 — CLAUDE.md Accuracy Check (Full Mode Only)

```bash
if [ -f "$PROJECT_ROOT/CLAUDE.md" ]; then
    # Extract directory references from CLAUDE.md
    # Compare against actual project structure
    # This is a heuristic check — flag if src/ directories exist that aren't mentioned
    ACTUAL_DIRS=$(ls -d "$PROJECT_ROOT"/src/*/ 2>/dev/null | xargs -I{} basename {} | sort)
    MENTIONED_DIRS=$(grep -oE '`[a-z_]+/`' "$PROJECT_ROOT/CLAUDE.md" | tr -d '`/' | sort || true)

    # Find dirs present in project but not mentioned in CLAUDE.md
    MISSING=$(comm -23 <(echo "$ACTUAL_DIRS") <(echo "$MENTIONED_DIRS") 2>/dev/null || true)

    if [ -n "$MISSING" ]; then
        echo "[INFO] Tier 4: CLAUDE.md Architecture May Be Stale"
        echo "  Directories not mentioned in CLAUDE.md: $MISSING"
    fi
fi
```

## Step 6: Tier 5 — ADR/PDR Index Check (Full Mode Only)

```bash
for dir in docs/adr docs/decisions docs/pdr; do
    if [ -d "$PROJECT_ROOT/$dir" ]; then
        FILE_COUNT=$(find "$PROJECT_ROOT/$dir" -maxdepth 1 -name "*.md" ! -name "INDEX.md" ! -name "README.md" | wc -l)
        INDEX_FILE="$PROJECT_ROOT/$dir/INDEX.md"
        if [ -f "$INDEX_FILE" ]; then
            # why: grep -c prints 0 and exits 1 on no match; `|| echo 0` would print a second 0
            INDEX_ENTRIES=$(grep -cE '^\s*[-*]\s*\[' "$INDEX_FILE" || true)
            if [ "$FILE_COUNT" -gt "$INDEX_ENTRIES" ]; then
                echo "[INFO] Tier 5: Unindexed Decision Records"
                echo "  $dir has $FILE_COUNT files but INDEX.md lists $INDEX_ENTRIES"
            fi
        elif [ "$FILE_COUNT" -gt 0 ]; then
            echo "[INFO] Tier 5: No INDEX.md for Decision Records"
            echo "  $dir has $FILE_COUNT files but no INDEX.md"
        fi
    fi
done
```

## Step 7: Tier 6 — Hardcoded Count Drift Check (Standard + Full Mode)

**Skip if:** No `.claude/doc-counts.sh` configured for the project, or mode is `quick`.

This check catches the common failure where a feature adds/removes items from a counted collection (e.g., tools, endpoints, models) but prose references to the old count survive in docstrings, docs, prompts, and test descriptions.

**Per-project configuration (P2 — replaces previously hardcoded array):**

Projects opt in by creating `.claude/doc-counts.sh` defining `count_<name>` functions. Each function emits one line in the format `<expression>|<keyword1>|<keyword2>|...` where:
- `<expression>` is a shell command whose stdout is the current count (integer)
- `<keyword1...N>` are the prose keywords whose adjacent numbers should match the count

Example `.claude/doc-counts.sh`:
```bash
#!/usr/bin/env bash
count_tools() {
    echo "$(uv run --project "${PROJECT_ROOT:-.}" python -I -c 'from myapp.agents.tools import AGENT_TOOLS; print(len(AGENT_TOOLS))')|tool|MCP tool|agent tool"
}
count_endpoints() {
    echo "$(grep -c '^@app\\.' src/api/routes.py)|endpoint|API endpoint"
}
```

**This runs the project's code.** Tier 6 sources `.claude/doc-counts.sh` and runs every `count_*` function with the user's rights. Before the first run in a repository, show the user the file and ask; in a repository the user did not write (a clone, an inherited or client repo, a PR checkout), never source it without that yes. When it is absent, or the user says no, Tier 6 is skipped and the report names it as skipped.

```bash
# Discover per-project count checks
# Only after the user approved running it (see above); DOC_COUNTS_APPROVED=1 records that yes.
COUNT_CONFIG=""
[ -f "$PROJECT_ROOT/.claude/doc-counts.sh" ] && COUNT_CONFIG="$PROJECT_ROOT/.claude/doc-counts.sh"
COUNT_CHECKS=()

if [ -z "$COUNT_CONFIG" ]; then
    echo "[INFO] Tier 6: skipped — no .claude/doc-counts.sh"
elif [ "${DOC_COUNTS_APPROVED:-0}" != 1 ]; then
    echo "[INFO] Tier 6: skipped — .claude/doc-counts.sh runs project code; not approved this run"
else
    # Source the config and enumerate count_* functions
    COUNT_FUNCS=$(bash -c 'source "$1" && declare -F | awk "{print \$3}" | grep "^count_"' _ "$COUNT_CONFIG")
    for fn in $COUNT_FUNCS; do
        spec=$(bash -c 'source "$1" && "$2"' _ "$COUNT_CONFIG" "$fn")
        [ -n "$spec" ] && COUNT_CHECKS+=("$spec")
    done
fi

for check in "${COUNT_CHECKS[@]}"; do
    IFS='|' read -r CURRENT_COUNT KEYWORDS <<< "$check"

    if [ -n "$CURRENT_COUNT" ]; then
        # Build keyword pattern for grep (e.g., "tool|MCP tool")
        KEYWORD_PATTERN=$(echo "$KEYWORDS" | tr '|' '\n' | sed 's/^/\\b/' | sed 's/$/\\b/' | tr '\n' '|' | sed 's/|$//')

        # Search for any number near keywords that doesn't match current count
        STALE_REFS=$(grep -r -n --include="*.py" --include="*.md" -E "\b[0-9]{2,}\b.{0,25}($KEYWORD_PATTERN)" "$PROJECT_ROOT" 2>/dev/null \
            | grep -v ".git" | grep -v "node_modules" | grep -v "uv.lock" | grep -v "CHANGELOG" \
            | grep -v -E "\b${CURRENT_COUNT}\b" \
            | grep -E "\b[0-9]{2,}\b" || true)

        STALE_REFS2=$(grep -r -n --include="*.py" --include="*.md" -E "($KEYWORD_PATTERN).{0,25}\b[0-9]{2,}\b" "$PROJECT_ROOT" 2>/dev/null \
            | grep -v ".git" | grep -v "node_modules" | grep -v "uv.lock" | grep -v "CHANGELOG" \
            | grep -v -E "\b${CURRENT_COUNT}\b" \
            | grep -E "\b[0-9]{2,}\b" || true)

        COMBINED=$(echo -e "${STALE_REFS}\n${STALE_REFS2}" | sort -u | grep -v '^$' || true)

        if [ -n "$COMBINED" ]; then
            STALE_COUNT=$(echo "$COMBINED" | wc -l)
            echo "[WARNING] Tier 6: Hardcoded Count Drift"
            echo "  Source of truth: $CURRENT_COUNT (from .claude/doc-counts.sh)"
            echo "  Stale references found: $STALE_COUNT"
            echo "$COMBINED" | head -10 | while read -r line; do
                echo "  → $line"
            done
            [ "$STALE_COUNT" -gt 10 ] && echo "  ... and $((STALE_COUNT - 10)) more"
        fi
    fi
done
```

**Key insight:** When a `feat:` commit changes a counted collection, run this check with the OLD count as the search target. The most common failure mode is changing assertions (caught by tests) while leaving docstrings and docs untouched (invisible to tests).

## Step 8: AA-MA Sync Check (P7 — git-log content-based)

**P7 fix:** Previously used `stat -c %Y` (mtime) which is reset by `git checkout`, `git stash pop`, and rsync — producing false positives when no actual content changed. Now uses `git log --name-only` to compare which commits touched `tasks.md` vs which commits touched code in the same feature area. Content-equivalent under any working-tree manipulation.

```bash
ACTIVE_DIRS=$(ls -d .claude/dev/active/*/ 2>/dev/null || true)
if [ -n "$ACTIVE_DIRS" ]; then
    # Find the last commit that touched ANY file in src/ or scripts/ (signal of code work)
    LAST_CODE_COMMIT=$(git log -1 --format=%H -- 'src/' 'scripts/' 2>/dev/null || echo "")
    LAST_CODE_TIME=$(git log -1 --format=%ct -- 'src/' 'scripts/' 2>/dev/null || true)
    LAST_CODE_TIME=${LAST_CODE_TIME:-0}   # no commit touched them: an empty string, not 0

    for dir in $ACTIVE_DIRS; do
        TASK_NAME=$(basename "$dir")
        TASKS_FILE=$(ls "$dir"*-tasks.md 2>/dev/null | head -1)
        PROV_FILE=$(ls "$dir"*-provenance.log 2>/dev/null | head -1)

        if [ -n "$TASKS_FILE" ] && [ -n "$LAST_CODE_COMMIT" ]; then
            # When was tasks.md last touched by a commit?
            LAST_TASKS_COMMIT_TIME=$(git log -1 --format=%ct -- "$TASKS_FILE" 2>/dev/null || true)
            LAST_TASKS_COMMIT_TIME=${LAST_TASKS_COMMIT_TIME:-0}

            # Drift signal: code committed AFTER tasks.md last commit, by more than 1 hour
            if [ "$LAST_CODE_TIME" -gt 0 ] && [ "$LAST_TASKS_COMMIT_TIME" -gt 0 ]; then
                GAP=$((LAST_CODE_TIME - LAST_TASKS_COMMIT_TIME))
                if [ "$GAP" -gt 3600 ]; then
                    echo "[WARNING] AA-MA: tasks.md trailing code commits for $TASK_NAME"
                    echo "  Last tasks.md commit: $(date -d @$LAST_TASKS_COMMIT_TIME '+%Y-%m-%d %H:%M')"
                    echo "  Last src/scripts commit: $(date -d @$LAST_CODE_TIME '+%Y-%m-%d %H:%M')"
                    echo "  Gap: $((GAP / 3600)) hours — sync tasks.md before next commit"
                fi
            fi
        fi

        if [ -n "$PROV_FILE" ]; then
            # Check for provenance gaps (last entry date vs today)
            LAST_PROV_ENTRY=$(tail -1 "$PROV_FILE" 2>/dev/null | grep -oE '[0-9]{4}-[0-9]{2}-[0-9]{2}' || echo "")
            TODAY=$(date '+%Y-%m-%d')
            if [ -n "$LAST_PROV_ENTRY" ] && [ "$LAST_PROV_ENTRY" != "$TODAY" ]; then
                echo "[INFO] AA-MA: provenance.log gap for $TASK_NAME"
                echo "  Last entry: $LAST_PROV_ENTRY, today: $TODAY"
            fi
        fi
    done
fi
```

**Why this works:** `git log -1 --format=%ct -- <path>` returns the commit time of the last commit that touched `<path>` — invariant under `git checkout`, working-tree rebuilds, and filesystem operations. Compares apples to apples (commit time vs commit time).
