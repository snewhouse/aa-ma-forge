#!/usr/bin/env bash
# Event: none — helper run by the /aa-ma-plan skill, linked into hooks/lib, not a registered hook
# Mode: Advisory — never blocks a tool call
# Exit: 0 marker appended, or 0 with a stderr line on a refused append (symlink, write failure; p1 M2) · 2 usage error (bad arguments)
# Fail-open: a refused append is one stderr line and exit 0 (the marker is advisory); argument errors fail loudly with exit 2
#
# aa-ma-plan-marker.sh — append a well-formed phase marker to the active
# /aa-ma-plan runtime log.
#
# Usage:
#   aa-ma-plan-marker.sh <slug> <phase_id> <status> [key=value ...]
#
# Where:
#   <slug>     plan-run slug (e.g., harden-aa-ma-plan-20260511130000)
#   <phase_id> one of: 0, 1, 1.3, 1.5, 2, 3, 4, 4.2, 4.5, 5
#   <status>   INIT | DONE | SKIPPED   (case-sensitive; INIT only on PHASE_0)
#   key=value  zero or more payload tokens. Values may NOT contain spaces.
#
# Behaviour:
#   - Creates ~/.claude/runtime/ if it does not exist.
#   - Appends a single line in the canonical grammar:
#       [<ISO8601-ts>] PHASE_<id> <STATUS> — <key>=<value> [<key>=<value> ...]
#   - Validates SKIPPED has reason=; warns to stderr otherwise (still appends).
#   - Idempotent on directory creation; concurrent writes use append-only I/O.
#   - Exits 0 on append or refused append; non-zero only on argument errors.
#   - Appends via aa_ma_safe_append with ROOT ${HOME:-/tmp}/.claude: a symlink below it is refused.
#
# Reference grammar: docs/spec/plan-marker-grammar.md

set -Eeuo pipefail

# Installed as ~/.claude/hooks/lib/aa-ma-plan-marker.sh -> <forge>/claude-code/hooks/: resolve the
# real path so lib/ is the forge's own (as the charting guard does).
# why: 2>/dev/null — readlink -f is absent on old macOS; then a one-level readlink (install.sh
# links straight to the forge file, possibly by a relative target), else the path as invoked
if ! SELF="$(readlink -f "${BASH_SOURCE[0]}" 2>/dev/null)" || [ -z "${SELF}" ]; then
    SELF="${BASH_SOURCE[0]}"
    if _link="$(readlink "${SELF}" 2>/dev/null)"; then   # why: not a link → keep the invoked path
        case "${_link}" in /*) SELF="${_link}" ;; *) SELF="$(dirname "${SELF}")/${_link}" ;; esac
    fi
fi
# shellcheck source=/dev/null
. "$(dirname "${SELF}")/lib/aa-ma-log.sh"

if [ "$#" -lt 3 ]; then
    printf 'aa-ma-plan-marker: usage: %s <slug> <phase_id> <status> [key=value ...]\n' "$(basename "$0")" >&2
    exit 2
fi

SLUG="$1"
PHASE_ID="$2"
STATUS="$3"
shift 3

# Validate status.
case "$STATUS" in
    INIT|DONE|SKIPPED) ;;
    *)
        printf 'aa-ma-plan-marker: invalid status %q (must be INIT, DONE, or SKIPPED)\n' "$STATUS" >&2
        exit 2
        ;;
esac

# Validate slug (alphanumeric + hyphens).
if ! printf '%s' "$SLUG" | grep -qE '^[a-z0-9]([a-z0-9-]*[a-z0-9])?$'; then
    printf 'aa-ma-plan-marker: invalid slug %q (must be lowercase [a-z0-9-])\n' "$SLUG" >&2
    exit 2
fi

# Validate phase ID shape.
if ! printf '%s' "$PHASE_ID" | grep -qE '^[0-9]+(\.[0-9]+)?$'; then
    printf 'aa-ma-plan-marker: invalid phase_id %q (must be digits, optionally one dot)\n' "$PHASE_ID" >&2
    exit 2
fi

# Validate INIT-only-on-PHASE_0 invariant (warn but proceed).
if [ "$STATUS" = "INIT" ] && [ "$PHASE_ID" != "0" ]; then
    printf 'aa-ma-plan-marker: WARNING: INIT status is only valid on PHASE_0; got PHASE_%s\n' "$PHASE_ID" >&2
fi

# Build payload from remaining key=value args. Reject values containing spaces.
PAYLOAD=""
for kv in "$@"; do
    if ! printf '%s' "$kv" | grep -qE '^[a-z][a-z0-9_]*=[^[:space:]]+$'; then
        printf 'aa-ma-plan-marker: invalid key=value %q (key must be lowercase, value must be space-free)\n' "$kv" >&2
        exit 2
    fi
    if [ -z "$PAYLOAD" ]; then
        PAYLOAD="$kv"
    else
        PAYLOAD="$PAYLOAD $kv"
    fi
done

# Warn (but accept) SKIPPED without reason=.
if [ "$STATUS" = "SKIPPED" ] && ! printf '%s' "$PAYLOAD" | grep -qE '(^| )reason='; then
    printf 'aa-ma-plan-marker: WARNING: SKIPPED markers should include reason=<token>\n' >&2
fi

# Resolve runtime log path.
RUNTIME_DIR="${HOME:-/tmp}/.claude/runtime"
mkdir -p "$RUNTIME_DIR"
LOGFILE="${RUNTIME_DIR}/aa-ma-plan-${SLUG}.log"

# Compose marker. Em-dash (U+2014).
TS="$(date -u +"%Y-%m-%dT%H:%M:%S%z" | sed 's/\(..\)$/:\1/')"  # RFC3339 with colon in offset
if [ -n "$PAYLOAD" ]; then
    LINE="[${TS}] PHASE_${PHASE_ID} ${STATUS} — ${PAYLOAD}"
else
    LINE="[${TS}] PHASE_${PHASE_ID} ${STATUS} —"
fi

aa_ma_safe_append "${HOME:-/tmp}/.claude" "$LOGFILE" "$LINE" || true   # why: a refusal already printed its one stderr line; the marker is advisory
