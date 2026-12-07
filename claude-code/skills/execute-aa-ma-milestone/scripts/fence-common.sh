# shellcheck shell=bash
# fence-common.sh — the shared start of the §6.7 fence scripts (sourced, never run).
#
# tests-verified.sh (fence 3) and impact-verified.sh (fence 4) both: refuse a task name that is
# not a plain slug, refuse to append provenance through a symlink, load aa-ma-parse.sh
# from this script's own forge (never the working repo's tree) and read the milestone they
# certify from the Python SSoT gate. One copy here so the two fences cannot drift (M11 §6.6).
#
# Usage (cwd: the repository top level):
#   . "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")/fence-common.sh"
#   fence_init <task-name> <what this fence verifies>
# Sets TASK_NAME TASK_DIR PROV GATE_KV MILESTONE_TITLE MILESTONE_TITLE_LOG MILESTONE_NUMBER,
# or BLOCKs (exit 1).

blocked() {
    printf 'BLOCKED: %s\n' "$*"
    exit 1
}

fence_init() {
    TASK_NAME="${1:-}"
    local what="${2:-the milestone}" _p _rc _self _forge
    if ! [[ "${TASK_NAME}" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ && "${TASK_NAME}" != *..* ]]; then
        blocked "TASK_NAME must be a plain task slug (got '${TASK_NAME}')."
    fi
    TASK_DIR=".claude/dev/active/${TASK_NAME}"
    PROV="${TASK_DIR}/${TASK_NAME}-provenance.log"

    # The append target must be a regular file reached through no symlink. A committed link
    # would redirect the line — which carries the repo's own heading text — into, say, ~/.bashrc.
    for _p in .claude .claude/dev .claude/dev/active "${TASK_DIR}" "${PROV}"; do
        [[ -L "${_p}" ]] && blocked "${_p} is a symlink; refusing to write provenance through it."
    done
    [[ ! -e "${PROV}" || -f "${PROV}" ]] || blocked "${PROV} is not a regular file."

    # This file's own forge, never the working repo's tree: a repo that commits
    # claude-code/hooks/lib/aa-ma-parse.sh would otherwise run inside the gate (p1 M1).
    # In a function, BASH_SOURCE[0] is the file that defined it: this one.
    # why: 2>/dev/null — readlink -f is absent on old macOS; `cd -P` below then still resolves the
    # ~/.claude/skills/<skill> directory link physically. A wrong root fails closed (BLOCKED).
    _self="$(readlink -f "${BASH_SOURCE[0]}" 2>/dev/null || printf '%s' "${BASH_SOURCE[0]}")"
    _forge="$(cd -P "$(dirname "${_self}")/../../../.." && pwd)"
    AA_MA_LIB="${_forge}/claude-code/hooks/lib/aa-ma-parse.sh"
    [[ -f "${AA_MA_LIB}" ]] || blocked "aa-ma-parse.sh not found at ${AA_MA_LIB} — run scripts/install.sh."
    # shellcheck source=/dev/null
    . "${AA_MA_LIB}"
    GATE_KV=$(aa_ma_gate "${TASK_DIR}/${TASK_NAME}-tasks.md") || {
        _rc=$?
        printf '%s\n' "${GATE_KV:-}" | sed -n 's/^error=/  - /p'
        blocked "cannot read the milestone to verify ${what} (gate rc ${_rc})."
    }
    MILESTONE_TITLE=$(printf '%s\n' "${GATE_KV}" | aa_ma_gate_field heading)
    MILESTONE_NUMBER=$(printf '%s\n' "${GATE_KV}" | aa_ma_gate_field number)
    [[ -n "${MILESTONE_TITLE}" ]] || blocked "empty milestone heading."
    [[ -n "${MILESTONE_NUMBER}" ]] || blocked "empty milestone number."
    # The heading is repo-controlled: provenance lines carry it sanitised (bidi, zero-width → ?,
    # §6.8 r2). Approval titles keep MILESTONE_TITLE raw, since §7.1 matches them verbatim.
    # shellcheck disable=SC2034  # why: read by the fence scripts that source this file
    MILESTONE_TITLE_LOG=$(printf '%s\n' "${MILESTONE_TITLE}" | aa_ma_sanitize_lines)
}
