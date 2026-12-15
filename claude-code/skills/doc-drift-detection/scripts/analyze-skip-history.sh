#!/usr/bin/env bash
#
# P10 — Skip-override telemetry analyzer.
#
# The doc-drift-detection skip-override protocol writes `Doc-Check-Skip: <reason>`
# footers into commit messages whenever a user bypasses a blocking check via
# `skip-doc-check: <reason>`. This script parses git log for those footers and
# surfaces patterns:
#
#   1. Total skip count over the analyzed window
#   2. Breakdown by reason (deduplicated, with counts)
#   3. Systemic-issue flag: any reason skipped 3+ times → highlighted as a
#      structural problem rather than a one-off
#
# Default window: last 90 days. Override with --since.
#
# Usage:
#     analyze-skip-history.sh                       # last 90 days
#     analyze-skip-history.sh --since '6 months ago'
#     analyze-skip-history.sh --since 'v1.0.0..HEAD'   # range syntax also works
#     analyze-skip-history.sh --json                # machine-readable output
#
# Exit codes:
#     0  always (advisory tool, never fails the workflow)

set -e
shopt -s inherit_errexit

SINCE="90 days ago"

# JSON string body: backslash first, then the double quote.
json_escape() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'; }
JSON=0

while [ $# -gt 0 ]; do
    case "$1" in
        --since)  SINCE="$2"; shift 2 ;;
        --json)   JSON=1; shift ;;
        --help|-h)
            sed -n '3,/^$/p' "$0" | sed 's/^# \?//'
            exit 0 ;;
        *) echo "Unknown arg: $1" >&2; exit 1 ;;
    esac
done

# why: only the exit status is wanted; the message below explains a non-repo
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "Not in a git repository." >&2
    exit 0
fi

# Extract all Doc-Check-Skip: footers from commits in the window
# why: a repo with no commits has no log; that is zero skips, not an error
SKIPS=$(git log --since="$SINCE" --format='%H%n%B%n---END---' 2>/dev/null \
    | awk '
        /^---END---$/ { sha=""; next }
        sha == "" { sha=$0; next }
        /^Doc-Check-Skip:/ { sub(/^Doc-Check-Skip:[[:space:]]*/, ""); print sha " " $0 }
    ')

# why: grep -c prints 0 and exits 1 on no match; "|| echo 0" would print a second 0.
TOTAL=$(printf '%s\n' "$SKIPS" | grep -c . || true)

if [ "$TOTAL" -eq 0 ]; then
    if [ "$JSON" -eq 1 ]; then
        printf '{"window":"%s","total":0,"by_reason":[],"systemic_issues":[]}\n' "$(json_escape "$SINCE")"
    else
        echo "No doc-check skips found in window: $SINCE"
    fi
    exit 0
fi

# Group by reason, count, sort descending
BY_REASON=$(echo "$SKIPS" | awk '{ $1=""; sub(/^ /, ""); print }' | sort | uniq -c | sort -rn)

SYSTEMIC=$(echo "$BY_REASON" | awk '$1 >= 3 { count=$1; $1=""; sub(/^ /, ""); print count "\t" $0 }')

if [ "$JSON" -eq 1 ]; then
    # Build JSON output
    printf '{"window":"%s","total":%d,"by_reason":[' "$(json_escape "$SINCE")" "$TOTAL"
    FIRST=1
    echo "$BY_REASON" | while read -r line; do
        count=$(echo "$line" | awk '{print $1}')
        reason=$(json_escape "$(echo "$line" | awk '{$1=""; sub(/^ /, ""); print}')")
        [ "$FIRST" -eq 0 ] && printf ','
        printf '{"count":%d,"reason":"%s"}' "$count" "$reason"
        FIRST=0
    done
    printf '],"systemic_issues":['
    FIRST=1
    echo "$SYSTEMIC" | while read -r line; do
        [ -z "$line" ] && continue
        count=$(echo "$line" | awk '{print $1}')
        reason=$(json_escape "$(echo "$line" | cut -f2-)")
        [ "$FIRST" -eq 0 ] && printf ','
        printf '{"count":%d,"reason":"%s"}' "$count" "$reason"
        FIRST=0
    done
    printf ']}\n'
else
    echo "═══════════════════════════════════════════════════════"
    echo "Doc-check skip telemetry — window: $SINCE"
    echo "═══════════════════════════════════════════════════════"
    echo ""
    echo "Total skips: $TOTAL"
    echo ""
    echo "By reason (descending):"
    echo "$BY_REASON" | while read -r line; do
        count=$(echo "$line" | awk '{print $1}')
        reason=$(echo "$line" | awk '{$1=""; sub(/^ /, ""); print}')
        echo "  $count × $reason"
    done

    if [ -n "$SYSTEMIC" ]; then
        echo ""
        echo "⚠ Systemic issues (skipped 3+ times — fix the underlying check, don't keep skipping):"
        echo "$SYSTEMIC" | while read -r line; do
            count=$(echo "$line" | awk '{print $1}')
            reason=$(echo "$line" | cut -f2-)
            echo "  [$count×] $reason"
        done
    fi
fi
