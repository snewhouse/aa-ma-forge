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
#     analyze-skip-history.sh --since 2026-01-01
#     analyze-skip-history.sh --json                # machine-readable output
#
# --since takes a date git understands, not a revision range.
# Footer text comes from other people's commits: control characters are stripped
# before it is printed or put into JSON.
#
# Exit codes:
#     0  report printed (zero skips included; advisory, never a gate)
#     1  git failed (its message is on stderr), or not in a git repository
#     2  usage: unknown argument, or a missing or unparseable --since

set -eo pipefail
shopt -s inherit_errexit

SINCE="90 days ago"

# JSON string body: backslash first, then the double quote.
json_escape() { printf '%s' "$1" | sed 's/\\/\\\\/g; s/"/\\"/g'; }
JSON=0

while [ $# -gt 0 ]; do
    case "$1" in
        --since)
            [ $# -ge 2 ] || { echo "analyze-skip-history: --since needs a date" >&2; exit 2; }
            SINCE="$2"; shift 2 ;;
        --json)   JSON=1; shift ;;
        --help|-h)
            sed -n '3,/^$/p' "$0" | sed 's/^# \?//'
            exit 0 ;;
        *) echo "analyze-skip-history: unknown argument: $1" >&2; exit 2 ;;
    esac
done

# why: only the exit status is wanted; the message below explains a non-repo
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "analyze-skip-history: not in a git repository" >&2
    exit 1
fi

# git reads any text as a date: garbage becomes "now", so a typo would silently widen or
# empty the window. Refuse a range, a flag, or anything that does not parse into the past.
case "$SINCE" in
    -*|*..*) echo "analyze-skip-history: --since takes a date, not '$SINCE'" >&2; exit 2 ;;
esac
# Read the clock first: garbage parses to a "now" at or after NOW, while a clock read after
# the parse could tick past it and let the garbage through as a past date.
NOW=$(date +%s)
SINCE_TS=$(git rev-parse --since="$SINCE" | sed -n 's/^--max-age=//p')
if [ -z "$SINCE_TS" ] || [ "$SINCE_TS" -ge "$NOW" ]; then
    echo "analyze-skip-history: --since '$SINCE' is not a date in the past" >&2
    exit 2
fi

# Extract all Doc-Check-Skip: footers from commits in the window. An unborn branch has no
# log: zero skips. Any other git failure is reported, never read as zero skips.
SKIPS=""
if git rev-parse -q --verify HEAD >/dev/null; then
    if ! SKIPS=$(git log --since="$SINCE" --format='%H%n%B%n---END---' \
        | awk '
            /^---END---$/ { sha=""; next }
            sha == "" { sha=$0; next }
            /^Doc-Check-Skip:/ { sub(/^Doc-Check-Skip:[[:space:]]*/, ""); print sha " " $0 }
        ' | LC_ALL=C tr -d '\000-\011\013-\037\177'); then
        echo "analyze-skip-history: git log failed; no report" >&2
        exit 1
    fi
fi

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
