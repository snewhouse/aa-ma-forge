#!/usr/bin/env bash
#
# Smoke test for doc-drift-detection Tier 1 (context-aware) + Tier 3b +
# multi-source version resolver (P1).
#
# Validates that the skill:
#   1. Flags stale versions ONLY in versioning contexts (install snippets,
#      headings, badges)
#   2. Does NOT flag non-versioning contexts (language reqs, dep claims,
#      historical prose)
#   3. Honours <!-- doc-drift-ignore-version --> (line-level suppression)
#   4. Honours <!-- doc-drift-ignore-file --> (file-level suppression)
#   5. Fires the README positive-assertion WARNING when canonical version
#      is absent from README.md
#   6. Fires Tier 3b structural warnings when install section/snippet
#      are missing from README.md
#   7. Resolves canonical version from each of the 6 supported sources
#      (PEP 621, Poetry, package.json, Cargo.toml, VERSION file, __version__)
#      with correct priority order
#
# Run from anywhere:
#     bash claude-code/skills/doc-drift-detection/tests/test_tier1.sh
#
# Exit codes:
#     0 — all assertions pass
#     1 — at least one assertion failed

set -e
shopt -s inherit_errexit

FIXTURES_DIR="$(cd "$(dirname "$0")/fixtures" && pwd)"
FAIL=0

# Multi-source version resolver — a copy of references/detection-procedure.md Step 1 (the
# procedure's own blocks are run by tests/skills/test_doc_drift_tier1.py; this driver keeps
# its fixtures fast and self-contained)
resolve_version() {
    local root="$1"
    local cv="" vs=""
    if [ -f "$root/pyproject.toml" ]; then
        # why: a missing or unreadable source file means 'no version here'; the resolver tries the next source
        cv=$(awk '/^\[project\]/{flag=1;next}/^\[/{flag=0}flag' "$root/pyproject.toml" 2>/dev/null \
            | grep -m1 '^version[[:space:]]*=' | sed 's/.*"\([^"]*\)".*/\1/')
        [ -n "$cv" ] && vs="pyproject.toml [project]"
        if [ -z "$cv" ]; then
            # why: a missing or unreadable source file means 'no version here'; the resolver tries the next source
            cv=$(awk '/^\[tool\.poetry\]/{flag=1;next}/^\[/{flag=0}flag' "$root/pyproject.toml" 2>/dev/null \
                | grep -m1 '^version[[:space:]]*=' | sed 's/.*"\([^"]*\)".*/\1/')
            [ -n "$cv" ] && vs="pyproject.toml [tool.poetry]"
        fi
    fi
    if [ -z "$cv" ] && [ -f "$root/package.json" ]; then
        # why: a missing or unreadable source file means 'no version here'; the resolver tries the next source
        cv=$(grep -m1 '"version"[[:space:]]*:' "$root/package.json" 2>/dev/null \
            | sed 's/.*"version"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/')
        [ -n "$cv" ] && vs="package.json"
    fi
    if [ -z "$cv" ] && [ -f "$root/Cargo.toml" ]; then
        # why: a missing or unreadable source file means 'no version here'; the resolver tries the next source
        cv=$(awk '/^\[package\]/{flag=1;next}/^\[/{flag=0}flag' "$root/Cargo.toml" 2>/dev/null \
            | grep -m1 '^version[[:space:]]*=' | sed 's/.*"\([^"]*\)".*/\1/')
        [ -n "$cv" ] && vs="Cargo.toml [package]"
    fi
    if [ -z "$cv" ] && [ -f "$root/VERSION" ]; then
        cv=$(head -1 "$root/VERSION" | tr -d '[:space:]')
        [ -n "$cv" ] && vs="VERSION file"
    fi
    if [ -z "$cv" ]; then
        local init
        init=$(find "$root/src" -maxdepth 3 -name "__init__.py" \
            -exec grep -l '__version__' {} + 2>/dev/null | head -1)  # why: src/ may be absent; no __init__.py, no legacy version
        if [ -n "$init" ]; then
            # why: a missing or unreadable source file means 'no version here'; the resolver tries the next source
            cv=$(grep -m1 '^__version__' "$init" 2>/dev/null \
                | sed 's/.*[="'\'']\{1,\}\([0-9][^"'\'']*\)["'\'']\{1,\}.*/\1/')
            [ -n "$cv" ] && vs="__version__"
        fi
    fi
    echo "$cv|$vs"
}

assert_resolver() {
    local label="$1" expected="$2" dir="$3"
    local got
    got=$(resolve_version "$dir" | cut -d'|' -f1)
    if [ "$got" = "$expected" ]; then
        echo "  PASS: $label (resolved $got)"
    else
        echo "  FAIL: $label — expected $expected, got $got"
        FAIL=1
    fi
}

assert_contains() {
    local needle="$1" haystack="$2" label="$3"
    if echo "$haystack" | grep -q "$needle"; then
        echo "  PASS: $label"
    else
        echo "  FAIL: $label — expected '$needle' in output"
        FAIL=1
    fi
}

assert_not_contains() {
    local needle="$1" haystack="$2" label="$3"
    if ! echo "$haystack" | grep -q "$needle"; then
        echo "  PASS: $label"
    else
        echo "  FAIL: $label — did not expect '$needle' in output"
        FAIL=1
    fi
}

# Run Tier 1 detection on fixtures
CANONICAL_VERSION=$(grep -m1 '^version[[:space:]]*=' "$FIXTURES_DIR/pyproject.toml" | sed 's/.*"\(.*\)".*/\1/')

VERSION_CONTEXT_PATTERN='(pip install [^[:space:]]+==[0-9]+\.[0-9]+\.[0-9]+|npm install [^[:space:]]+@[0-9]+\.[0-9]+\.[0-9]+|uv (pip install|add) [^[:space:]]+==[0-9]+\.[0-9]+\.[0-9]+|cargo install [^[:space:]]+ --version [0-9]+\.[0-9]+\.[0-9]+|pipx install [^[:space:]]+==[0-9]+\.[0-9]+\.[0-9]+|shields\.io/[^[:space:]]*version-[0-9]+\.[0-9]+\.[0-9]+|^[Vv]ersion[[:space:]]*[=:][[:space:]]*[0-9]+\.[0-9]+\.[0-9]+|^#+[[:space:]].*[[:space:]]v?[0-9]+\.[0-9]+\.[0-9]+[[:space:]]*$)'

scan_tier1() {
    local out=""
    for f in "$FIXTURES_DIR"/*.md; do
        # why: an unreadable fixture just is not suppressed; the scan below reports it
        if grep -q 'doc-drift-ignore-file' "$f" 2>/dev/null; then
            out+="SKIPPED_FILE: $(basename "$f")"$'\n'
            continue
        fi
        while IFS=: read -r line_num line_content; do
            if echo "$line_content" | grep -q 'doc-drift-ignore-version'; then
                out+="SKIPPED_LINE: $(basename "$f"):$line_num"$'\n'
                continue
            fi
            local found_ver
            found_ver=$(echo "$line_content" | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)
            if [ -n "$found_ver" ] && [ "$found_ver" != "$CANONICAL_VERSION" ]; then
                out+="FLAGGED: $(basename "$f"):$line_num: $found_ver"$'\n'
            fi
        # why: no match is the normal case; grep's exit 1 is not an error here
        done < <(grep -n -E "$VERSION_CONTEXT_PATTERN" "$f" 2>/dev/null || true)
    done
    printf "%s" "$out"
}

echo "=== Tier 1: Context-aware drift detection ==="
RESULT=$(scan_tier1)

# True positives — these MUST be flagged
assert_contains "FLAGGED: README.md:1: 0.1.0"  "$RESULT" "version heading flagged"
assert_contains "FLAGGED: README.md:8: 0.1.0"  "$RESULT" "pip install snippet flagged"
assert_contains "FLAGGED: README.md:17: 0.1.0" "$RESULT" "shields.io badge flagged"

# True negatives — these MUST NOT be flagged
assert_not_contains "3.11.0"            "$RESULT" "Python version requirement not flagged"
assert_not_contains "FLAGGED: README.md:11" "$RESULT" "OpenAI/Anthropic SDK versions not flagged"
assert_not_contains "FLAGGED: README.md:14" "$RESULT" "historical prose (0.0.1) not flagged"
assert_not_contains "FLAGGED: README.md:15" "$RESULT" "migration history (0.0.5) not flagged"

# Suppression
assert_contains "SKIPPED_FILE: DEPENDENCIES.md"  "$RESULT" "file-level suppression honoured"
assert_contains "SKIPPED_LINE: MIGRATION.md:4"   "$RESULT" "line-level suppression honoured (line 4)"
assert_contains "SKIPPED_LINE: MIGRATION.md:7"   "$RESULT" "line-level suppression honoured (line 7)"

# Migration line 10 has canonical version — must NOT be flagged
assert_not_contains "FLAGGED: MIGRATION.md:10" "$RESULT" "canonical version line not flagged"

echo ""
echo "=== Tier 1 positive assertion (README must mention canonical) ==="
if grep -qE "\b${CANONICAL_VERSION}\b" "$FIXTURES_DIR/README.md"; then
    echo "  FAIL: fixture README should NOT mention $CANONICAL_VERSION (intentionally absent for the test)"
    FAIL=1
else
    echo "  PASS: positive-assertion WARNING would fire (canonical version absent from README)"
fi

echo ""
echo "=== Tier 3b: README structural completeness ==="
# why: grep -c exits 1 on no match; under set -e that would end the script before the FAIL line
HAS_INSTALL_SECTION=$(grep -cE '^#+[[:space:]]+(Installation|Install|Getting Started|Quick Start)' "$FIXTURES_DIR/README.md" || true)
HAS_INSTALL_SNIPPET=$(grep -cE '(pip install|uv add|uv pip install|npm install|cargo install|pipx install)' "$FIXTURES_DIR/README.md" || true)  # why: as above, no match is a count of 0
if [ "$HAS_INSTALL_SECTION" -gt 0 ]; then
    echo "  PASS: install section present"
else
    echo "  FAIL: missing install section"
    FAIL=1
fi
if [ "$HAS_INSTALL_SNIPPET" -gt 0 ]; then
    echo "  PASS: install snippet present"
else
    echo "  FAIL: missing install snippet"
    FAIL=1
fi

echo ""
echo "=== Multi-source version resolver (P1) ==="
RESOLVER_TMP=$(mktemp -d)
trap 'rm -rf "$RESOLVER_TMP"' EXIT

# Plant one fixture per source type, assert resolver picks the right value
mkdir -p "$RESOLVER_TMP/pep621" && cat > "$RESOLVER_TMP/pep621/pyproject.toml" <<'EOF'
[project]
version = "1.0.0"
EOF
assert_resolver "PEP 621 [project]" "1.0.0" "$RESOLVER_TMP/pep621"

mkdir -p "$RESOLVER_TMP/poetry" && cat > "$RESOLVER_TMP/poetry/pyproject.toml" <<'EOF'
[tool.poetry]
version = "2.1.0"
EOF
assert_resolver "Poetry [tool.poetry]" "2.1.0" "$RESOLVER_TMP/poetry"

mkdir -p "$RESOLVER_TMP/node" && cat > "$RESOLVER_TMP/node/package.json" <<'EOF'
{"name":"x","version":"3.4.5"}
EOF
assert_resolver "package.json" "3.4.5" "$RESOLVER_TMP/node"

mkdir -p "$RESOLVER_TMP/rust" && cat > "$RESOLVER_TMP/rust/Cargo.toml" <<'EOF'
[package]
version = "0.5.0"

[dependencies]
serde = "1.0.0"
EOF
assert_resolver "Cargo.toml (ignores [dependencies])" "0.5.0" "$RESOLVER_TMP/rust"

mkdir -p "$RESOLVER_TMP/vfile" && echo "7.8.9" > "$RESOLVER_TMP/vfile/VERSION"
assert_resolver "VERSION file" "7.8.9" "$RESOLVER_TMP/vfile"

mkdir -p "$RESOLVER_TMP/legacy/src/mypkg" && cat > "$RESOLVER_TMP/legacy/src/mypkg/__init__.py" <<'EOF'
__version__ = "9.9.0"
EOF
assert_resolver "Legacy __version__" "9.9.0" "$RESOLVER_TMP/legacy"

# Priority: pyproject [project] beats coexisting package.json
mkdir -p "$RESOLVER_TMP/mixed"
echo -e '[project]\nversion = "5.5.5"' > "$RESOLVER_TMP/mixed/pyproject.toml"
echo '{"version":"9.9.9"}' > "$RESOLVER_TMP/mixed/package.json"
assert_resolver "Priority (pyproject > package.json)" "5.5.5" "$RESOLVER_TMP/mixed"

# Graceful degrade: empty project → no source → empty result
mkdir -p "$RESOLVER_TMP/empty"
assert_resolver "No source (graceful degrade)" "" "$RESOLVER_TMP/empty"

echo ""
if [ "$FAIL" -eq 0 ]; then
    echo "ALL ASSERTIONS PASSED"
    exit 0
else
    echo "ONE OR MORE ASSERTIONS FAILED"
    exit 1
fi
