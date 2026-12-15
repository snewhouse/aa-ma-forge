# Documentation Drift Checks

Automated detection and enforcement rules for documentation freshness. Read on demand by `Skill(doc-drift-detection)`; it defines the checks that `/doc-sync` (and `/doc-sync --fix`), commit workflows and the project's release script run.

## Check Categories

### Tier 1: Version Strings (Context-Aware, Auto-Fixable)

**What:** Stale version references in **versioning contexts** within markdown files. A versioning context is a location where a semver string is asserting the canonical project version (install command, version badge, version heading, explicit version field) — as opposed to a dependency pin, language requirement (`Python 3.11+`), roadmap note, historical reference in prose, or unrelated semver-shaped data.

This replaces the prior naive "grep all semver, exclude canonical" approach, which produced a high false-positive rate on busy READMEs.

**Versioning contexts (locations where semver MUST match canonical):**

| Context | Example |
|---------|---------|
| Pip install snippet | `pip install pkg==0.2.0` |
| Npm install snippet | `npm install pkg@0.2.0` |
| uv install/add snippet | `uv add pkg==0.2.0`, `uv pip install pkg==0.2.0` |
| Cargo install snippet | `cargo install pkg --version 0.2.0` |
| Shields.io badge URL | `https://img.shields.io/badge/version-0.2.0` |
| Explicit version field | `Version: 0.2.0`, `version = 0.2.0` |
| Version heading | `# Project v0.2.0`, `## Release 0.2.0` |

**Positive assertion (NEW):** `README.md` MUST contain at least one reference to the canonical version. This catches silent omission (the version is correct in code but missing from README entirely).

**Suppression markers (NEW):**
- `<!-- doc-drift-ignore-version -->` — line-level; skip the single line where it appears
- `<!-- doc-drift-ignore-file -->` — file-level; skip the entire file (place near the top)

Use the suppression markers for legitimate non-canonical references (e.g., a deliberate historical reference in a migration guide). Document the reason inline alongside the marker.

**Detection (replaces prior naive grep):**
```bash
# Build a regex matching ONLY versioning contexts (POSIX extended)
VERSION_CONTEXT_PATTERN='(pip install [^[:space:]]+==[0-9]+\.[0-9]+\.[0-9]+|npm install [^[:space:]]+@[0-9]+\.[0-9]+\.[0-9]+|uv (pip install|add) [^[:space:]]+==[0-9]+\.[0-9]+\.[0-9]+|cargo install [^[:space:]]+ --version [0-9]+\.[0-9]+\.[0-9]+|shields\.io/[^[:space:]]*version-[0-9]+\.[0-9]+\.[0-9]+|^[Vv]ersion[[:space:]]*[=:][[:space:]]*[0-9]+\.[0-9]+\.[0-9]+|^#+[[:space:]].*[[:space:]]v?[0-9]+\.[0-9]+\.[0-9]+[[:space:]]*$)'

# For each md file (excluding CHANGELOG, .git, node_modules, AA-MA active dirs):
#   1. Skip file entirely if it contains 'doc-drift-ignore-file'
#   2. For each line matching VERSION_CONTEXT_PATTERN:
#      a. Skip if line contains 'doc-drift-ignore-version'
#      b. Extract semver; flag if it ≠ canonical
```

**Severity:**
- **CRITICAL** — stale version in a versioning context (auto-fixable)
- **WARNING** — README.md does not mention canonical version (manual review)

**Auto-Fix:** `/doc-sync --fix` uses the `Edit` tool per flagged line, after the user approves — replace the stale semver with canonical. Never operates on lines/files with suppression markers. Never operates on CHANGELOG.md.

**Source-of-truth coverage (multi-source, first match wins):**

| Priority | Source | Ecosystem |
|----------|--------|-----------|
| 1 | `pyproject.toml [project] version` | Modern Python (PEP 621) |
| 2 | `pyproject.toml [tool.poetry] version` | Poetry projects |
| 3 | `package.json "version"` | Node.js |
| 4 | `Cargo.toml [package] version` | Rust |
| 5 | `VERSION` file at repo root | Plain-text projects |
| 6 | `__version__` in `src/<pkg>/__init__.py` | Legacy Python |

Auto-detection — no configuration required for these six common patterns. Skip Tier 1 when no source matches (graceful degradation).

---

### Tier 2: CHANGELOG Completeness (Report Only)

**What:** Missing CHANGELOG.md entries for `feat:`, `fix:`, or `BREAKING CHANGE:` commits since the last tag.

**Detection:**
```bash
# Get commits since last tag
LAST_TAG=$(git describe --tags --abbrev=0 2>/dev/null || echo "")
if [ -n "$LAST_TAG" ]; then
    # Count feat/fix/breaking commits not in CHANGELOG
    git log "$LAST_TAG"..HEAD --oneline | grep -cE '^[a-f0-9]+ (feat|fix)(\(.*\))?:|BREAKING CHANGE'
fi
```

**Severity:** CRITICAL for BREAKING CHANGE commits missing from CHANGELOG. WARNING for feat/fix commits.

**Auto-Fix:** Not auto-fixable. A CHANGELOG entry says what changed for a reader, which a commit subject does not; report the missing commits and let the author (or the project's release tooling) write the entry under `## Unreleased`.

---

### Tier 3: README Structure (Report Only)

**What:** Structural drift in README.md — new modules / removed modules / new dependencies not reflected, AND structural completeness of versioning-related sections.

**3a. Module & dependency drift:**
```bash
# New modules (directories with __init__.py added since last commit/tag)
git diff --name-only --diff-filter=A HEAD~1 | grep '__init__.py'

# New dependencies
git diff HEAD~1 -- pyproject.toml | grep -E '^\+.*"[a-zA-Z]'

# Removed modules
git diff --name-only --diff-filter=D HEAD~1 | grep '__init__.py'
```

**3b. README versioning completeness (NEW — complements Tier 1):**

Tier 1 catches *wrong* versions in versioning contexts. Tier 3b catches *missing* versioning structure entirely.

Checks (against `README.md`):
- README contains a recognisable installation section (heading matching `Installation`, `Install`, `Getting Started`, `Quick Start`)
- That section contains at least one fenced code block with an install command (`pip install`, `uv add`, `npm install`, `cargo install`, etc.)
- If the install command pins a version, that pin matches the canonical version (covered by Tier 1)
- If any badge encodes a version (`shields.io/.../version-X.Y.Z`), it matches canonical (covered by Tier 1)

```bash
README="$PROJECT_ROOT/README.md"
if [ -f "$README" ]; then
    HAS_INSTALL_SECTION=$(grep -cE '^#+[[:space:]]+(Installation|Install|Getting Started|Quick Start)' "$README" || echo 0)
    HAS_INSTALL_SNIPPET=$(grep -cE '(pip install|uv add|uv pip install|npm install|cargo install|pipx install)' "$README" || echo 0)
    if [ "$HAS_INSTALL_SECTION" -eq 0 ]; then
        echo "[WARNING] Tier 3b: README.md missing installation section"
    fi
    if [ "$HAS_INSTALL_SNIPPET" -eq 0 ]; then
        echo "[WARNING] Tier 3b: README.md missing install command snippet"
    fi
fi
```

**Severity:** WARNING. Most require human judgment to document properly.

**Auto-Fix:** Not auto-fixable. Report findings and suggest user review.

---

### Tier 4: CLAUDE.md Accuracy (Report Only)

**What:** Architecture tables, project descriptions, or directory references in CLAUDE.md that diverge from actual project structure.

**Detection:**
```bash
# Extract directory names from CLAUDE.md architecture section
# Compare against actual src/*/ directories
# Flag mismatches (dirs mentioned but missing, or dirs present but not mentioned)
ls -d src/*/ 2>/dev/null | xargs -I{} basename {}
```

**Severity:** INFO. Divergence is common during active development and only matters before releases.

**Auto-Fix:** Not auto-fixable. Report finding with suggested updates.

---

### Tier 5: ADR/PDR Index (Report Only)

**What:** Decision records in `docs/adr/`, `docs/decisions/`, or `docs/pdr/` that are not listed in an INDEX.md or README.md in the same directory.

**Detection:**
```bash
# Count .md files vs entries in INDEX.md (if exists)
for dir in docs/adr docs/decisions docs/pdr; do
    if [ -d "$dir" ]; then
        FILE_COUNT=$(find "$dir" -maxdepth 1 -name "*.md" ! -name "INDEX.md" ! -name "README.md" | wc -l)
        INDEX_ENTRIES=$(grep -c '\[' "$dir/INDEX.md" 2>/dev/null || echo 0)
        if [ "$FILE_COUNT" -gt "$INDEX_ENTRIES" ]; then
            echo "DRIFT: $dir has $FILE_COUNT files but INDEX.md lists $INDEX_ENTRIES"
        fi
    fi
done
```

**Severity:** INFO.

**Auto-Fix:** Not auto-fixable. Report unindexed files.

---

### Tier 6: Hardcoded Count Drift (Report + Semi-Auto-Fixable)

**What:** Hardcoded numeric counts (e.g., tool counts, endpoint counts, model counts) in docstrings, documentation, prompts, and test descriptions that become stale when the source-of-truth count changes.

**Why this exists:** When a feature adds/removes items from a counted collection (e.g., adding 2 citation tools changed tool count from 29→31), the executable assertions get updated but prose references across docstrings, README, docs/, prompts/, skills/, and CLAUDE.md are routinely missed. This was discovered when 25 stale "29 tools" references survived across 11 files after a tool addition.

**Detection:**
```bash
# Define count sources and their grep contexts
# Each entry: SOURCE_FILE FIELD_NAME KEYWORD_CONTEXT
# Example: the AGENT_TOOLS list length should match all "N tools" references

# Step 1: Get source-of-truth counts from code
TOOL_COUNT=$(uv run --project . python -I -c "from myapp.agents.tools import AGENT_TOOLS; print(len(AGENT_TOOLS))" 2>/dev/null || echo "")

# Step 2: Find all references to the OLD count near relevant keywords
if [ -n "$TOOL_COUNT" ]; then
    # Search for any number adjacent to "tool" that doesn't match the current count
    grep -r -n --include="*.py" --include="*.md" -E "\b[0-9]+\b.{0,20}(tool|MCP tool)" . 2>/dev/null \
        | grep -v ".git" | grep -v "node_modules" | grep -v "uv.lock" \
        | grep -v -E "\b${TOOL_COUNT}\b" \
        | grep -E "\b[0-9]{2,}\b" || true

    # Also check reverse: "tool" followed by a number
    grep -r -n --include="*.py" --include="*.md" -E "(tool|MCP).{0,20}\b[0-9]+\b" . 2>/dev/null \
        | grep -v ".git" | grep -v "node_modules" | grep -v "uv.lock" \
        | grep -v -E "\b${TOOL_COUNT}\b" \
        | grep -E "\b[0-9]{2,}\b" || true
fi
```

**Severity:** WARNING. Stale counts in prose don't break functionality but create developer confusion and erode trust in documentation.

**Semi-Auto-Fix:** The detection identifies stale files and lines. Fixing requires human judgment to distinguish:
- References to **tools** (should match tool count) vs **API endpoints** (may differ)
- Counts in explanatory context (e.g., "29 SDK wrappers + 2 citation utilities = 31") which are correct
- Counts in other contexts (test parameters, line numbers, etc.) which are coincidental

**Key principle:** When a count changes, grep the ENTIRE codebase for the OLD count near relevant keywords. Targeted file checks miss 80%+ of stale references (proven empirically: 4/25 caught by targeted check vs 25/25 by full grep).

**Finding format:**
```
[WARNING] Tier 6: Hardcoded Count Drift
  Finding: "29 tools" in README.md but AGENT_TOOLS has 31 entries
  File: README.md:81
  Fix: semi-auto-fixable (verify context before replacing)
  Command: grep -rn "\b29\b" --include="*.py" --include="*.md" | grep -i "tool"
```

---

### AA-MA Sync

**What:** Active AA-MA tasks not updated after code changes, stale reference.md, provenance.log gaps.

**Detection:**
```bash
# Check for active AA-MA tasks
ACTIVE_DIRS=$(ls -d .claude/dev/active/*/ 2>/dev/null)
if [ -n "$ACTIVE_DIRS" ]; then
    for dir in $ACTIVE_DIRS; do
        TASK_FILE=$(ls "$dir"*-tasks.md 2>/dev/null | head -1)
        PROV_FILE=$(ls "$dir"*-provenance.log 2>/dev/null | head -1)
        # Check if tasks.md was modified more recently than last git commit
        # Check if provenance.log has entry for recent commits
    done
fi
```

**Severity:** WARNING when advisory, CRITICAL when blocking (in a full pre-commit gate and release workflows).

**Auto-Fix:** Not auto-fixable. Report stale files and suggest sync.

---

### Tier 7: Environment Variable Drift (via `Skill(env-var-drift)`)

**What:** Vars in `.env.example`/`.env.ci` not matching the code's environment reads (`os.getenv()`, `os.environ[...]`). Phantom vars (in .env but not in code) create false confidence for integrators. Missing vars (in code but not in .env) leave real config undocumented.

**Detection:** run `Skill(env-var-drift)`; it owns the rules and the detection snippet (code is the source of truth, Python only).

**Severity:** CRITICAL for phantom vars (false config). WARNING for missing vars (undocumented config).

**Auto-Fix:** `Skill(env-var-drift)` updates `.env.example`; `/doc-sync --fix` asks before applying it.

---

## Enforcement Matrix

| Caller | Tier 1 | Tier 2 | Tier 3 | Tier 4 | Tier 5 | Tier 6 | Tier 7 | AA-MA |
|--------|:------:|:------:|:------:|:------:|:------:|:------:|:------:|:-----:|
| Repository status check | Report | Report | Report | Skip | Skip | Skip | Report | Report |
| Commit workflow (quick) | Advisory | Advisory | Skip | Skip | Skip | Advisory | Advisory | Advisory |
| Commit workflow (full pre-commit) | **Block** | **Block** | Advisory | Advisory | Skip | Advisory | **Block** | **Block** |
| The project's release script | **Block** | **Block** | **Block** | **Block** | **Block** | **Block** | **Block** | **Block** |
| `/doc-sync` | Report | Report | Report | Report | Report | Report | Report | Report |
| `/doc-sync --fix` | Fix | Report | Report | Report | Report | Report | Fix | Report |

**Enforcement Levels:**
- **Block** = Halt workflow. User must fix or explicitly bypass.
- **Advisory** = Show warning, continue workflow.
- **Report** = Display findings only, no enforcement.
- **Skip** = Not checked in this context.

---

## Skip Override Protocol

When a blocking check halts a workflow, the user can bypass it by typing:

```
skip-doc-check: [reason]
```

**Rules for skip overrides:**
1. The reason MUST be non-empty. Blank reasons are rejected.
2. The skip is logged to the commit message body as: `Doc-Check-Skip: [reason]`
3. Skips are allowed in commit workflows.
4. Skips are NOT allowed in the project's release script (a release must have clean docs).
5. If the same check is skipped 3+ times across commits, flag it as a systemic issue.

---

## Severity Definitions

| Severity | Meaning | Example |
|----------|---------|---------|
| **CRITICAL** | Must fix before proceeding in blocking contexts | Version string "0.1.0" when pyproject.toml says "0.2.0" |
| **WARNING** | Should fix, but won't halt advisory workflows | New `feat:` commit with no CHANGELOG entry |
| **INFO** | Informational, no enforcement | CLAUDE.md architecture table missing a new directory |

---

## Output Format

All checks produce findings in this structure:

```
[SEVERITY] Tier N: Check Name
  Finding: description of what's wrong
  File: path/to/affected/file
  Fix: auto-fixable / manual review required
  Command: /doc-sync --fix (if auto-fixable) or suggested manual action
```

---

## Improvement Roadmap

Open improvements to `Skill(doc-drift-detection)`. Tracked here so each commit workflow integration consumer can plan around them.

| ID | Phase | Item | Status |
|----|-------|------|--------|
| P0 | Trust | Context-aware Tier 1 + README positive assertion | **DONE** (this revision) |
| P5 | Trust | `<!-- doc-drift-ignore-version -->` / `-file` suppression markers | **DONE** (this revision) |
| P3 | Depth | Tier 3b — README install-section completeness check | **DONE** (this revision) |
| P1 | Portability | Multi-source version resolver — auto-detects `pyproject.toml` (PEP 621 + poetry), `package.json`, `Cargo.toml`, `VERSION` file, `__version__` | **DONE** (this revision); optional `.claude/doc-drift.toml` override deferred until needed |
| P2 | Portability | Move Tier 6 count checks out of skill code into per-project `.claude/doc-counts.sh` (discovery-based) | **DONE** (this revision) — projects opt in via `count_*` shell functions; Tier 6 silently skips when no config exists |
| P6 | Performance | Incremental mode — `--incremental` flag scopes file scans to `git diff --name-only` for commit-workflow use | **DONE** (this revision) — modifier flag, orthogonal to mode |
| P4 | Engineering | `--json` machine-readable output for CI consumption | **DONE** (this revision) — schema documented in SKILL.md Modes section |
| P7 | Reliability | Replace mtime-based AA-MA staleness with `git log --name-only` content-based check | **DONE** (this revision) — compares commit times of `tasks.md` vs `src/scripts` paths, immune to checkout/stash |
| P8 | Testing | Smoke-test fixture in `claude-code/skills/doc-drift-detection/tests/` — planted drift per tier, driver asserts each fires | **DONE** for Tier 1 + 3b and the resolver (22 assertions, run by `tests/skills/test_doc_drift_tier1.py`); extend per future tier |
| P9 | Architecture | Generation-from-code pattern — closes the prose-drift gap to 100% for derivable facts | Out of scope: render derivable facts from code with a per-project generator (inline markers plus a shell script); this skill only detects the drift |
| P10 | Telemetry | Skip-override analyzer — parses `Doc-Check-Skip:` footers from `git log`, flags reasons skipped 3+ times as systemic | **DONE** (this revision) — `scripts/analyze-skip-history.sh` with `--since` window + `--json` output |

The roadmap is referenced from the Tier 1 source-of-truth section above (P1 expansion) so consumers can see what is current vs planned without reading two files.
