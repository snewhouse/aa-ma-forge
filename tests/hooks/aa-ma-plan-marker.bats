#!/usr/bin/env bats
# aa-ma-plan-marker.bats — tests for claude-code/hooks/aa-ma-plan-marker.sh

bats_require_minimum_version 1.5.0

setup() {
    REPO_ROOT="$(cd "${BATS_TEST_DIRNAME}/../.." && pwd)"
    HELPER="${REPO_ROOT}/claude-code/hooks/aa-ma-plan-marker.sh"
    BATS_TMP_HOME="$(mktemp -d)"
    export BATS_TMP_HOME
}

teardown() {
    [ -n "${BATS_TMP_HOME:-}" ] && rm -rf "$BATS_TMP_HOME"
}

@test "writes INIT marker with slug to runtime log" {
    HOME="$BATS_TMP_HOME" run bash "$HELPER" myslug-20260511 0 INIT slug=myslug-20260511
    [ "$status" -eq 0 ]
    logfile="${BATS_TMP_HOME}/.claude/runtime/aa-ma-plan-myslug-20260511.log"
    [ -f "$logfile" ]
    grep -qE '^\[[^]]+\] PHASE_0 INIT — slug=myslug-20260511$' "$logfile"
}

@test "writes DONE marker with multiple key=value payloads" {
    HOME="$BATS_TMP_HOME" run bash "$HELPER" t 1.3 DONE grill_mode=with-docs branches_resolved=7 questions_asked=12
    [ "$status" -eq 0 ]
    grep -qE 'PHASE_1.3 DONE — grill_mode=with-docs branches_resolved=7 questions_asked=12' \
        "${BATS_TMP_HOME}/.claude/runtime/aa-ma-plan-t.log"
}

@test "writes SKIPPED with reason → silent (no warning)" {
    HOME="$BATS_TMP_HOME" run bash "$HELPER" t 4.5 SKIPPED reason=user_choice
    [ "$status" -eq 0 ]
    [ -z "${output:-}" ] || ! [[ "$output" == *"WARNING"* ]]
    grep -qE 'PHASE_4.5 SKIPPED — reason=user_choice' \
        "${BATS_TMP_HOME}/.claude/runtime/aa-ma-plan-t.log"
}

@test "SKIPPED without reason → warns to stderr but still appends" {
    HOME="$BATS_TMP_HOME" run bash "$HELPER" t 4.5 SKIPPED note=oops
    [ "$status" -eq 0 ]
    [[ "$output" == *"WARNING"* ]]
    [[ "$output" == *"reason"* ]]
    grep -qE 'PHASE_4.5 SKIPPED — note=oops' \
        "${BATS_TMP_HOME}/.claude/runtime/aa-ma-plan-t.log"
}

@test "INIT on non-PHASE_0 → warns but still appends" {
    HOME="$BATS_TMP_HOME" run bash "$HELPER" t 1 INIT slug=t
    [ "$status" -eq 0 ]
    [[ "$output" == *"WARNING"* ]]
}

@test "invalid status → exit 2" {
    HOME="$BATS_TMP_HOME" run bash "$HELPER" t 1 MAYBE
    [ "$status" -eq 2 ]
    [[ "$output" == *"invalid status"* ]]
}

@test "invalid slug (uppercase) → exit 2" {
    HOME="$BATS_TMP_HOME" run bash "$HELPER" BadSlug 1 DONE
    [ "$status" -eq 2 ]
    [[ "$output" == *"invalid slug"* ]]
}

@test "missing args → exit 2 with usage" {
    HOME="$BATS_TMP_HOME" run bash "$HELPER" only-slug
    [ "$status" -eq 2 ]
    [[ "$output" == *"usage"* ]]
}

@test "key=value with space in value → exit 2" {
    HOME="$BATS_TMP_HOME" run bash "$HELPER" t 1 DONE 'bad_key=value with space'
    [ "$status" -eq 2 ]
    [[ "$output" == *"invalid key=value"* ]]
}

@test "multiple marker writes accumulate in same log" {
    HOME="$BATS_TMP_HOME" bash "$HELPER" t 0 INIT slug=t
    HOME="$BATS_TMP_HOME" bash "$HELPER" t 1 DONE context_gathering=complete
    HOME="$BATS_TMP_HOME" bash "$HELPER" t 5 DONE artifacts=5
    logfile="${BATS_TMP_HOME}/.claude/runtime/aa-ma-plan-t.log"
    [ "$(wc -l < "$logfile")" -eq 3 ]
}

# p1 M2.2: the append goes through aa_ma_safe_append (ROOT ${HOME:-/tmp}/.claude).
@test "symlinked runtime log → target unchanged, exit 0 with one stderr line" {
    mkdir -p "$BATS_TMP_HOME/.claude/runtime"
    printf 'orig\n' > "$BATS_TMP_HOME/outside"
    before=$(sha256sum < "$BATS_TMP_HOME/outside")
    ln -s "$BATS_TMP_HOME/outside" "$BATS_TMP_HOME/.claude/runtime/aa-ma-plan-t.log"
    HOME="$BATS_TMP_HOME" run --separate-stderr bash "$HELPER" t 1 DONE
    [ "$status" -eq 0 ]
    [ -z "$output" ]
    [[ "$stderr" == *"refused append"* ]]
    [ "$(sha256sum < "$BATS_TMP_HOME/outside")" = "$before" ]
}

@test "run through a symlinked install path (~/.claude/hooks/lib) → still appends" {
    mkdir -p "$BATS_TMP_HOME/.claude/hooks/lib"
    ln -s "$HELPER" "$BATS_TMP_HOME/.claude/hooks/lib/aa-ma-plan-marker.sh"
    cd "$BATS_TMP_HOME"
    HOME="$BATS_TMP_HOME" run bash "$BATS_TMP_HOME/.claude/hooks/lib/aa-ma-plan-marker.sh" t 2 DONE k=v
    [ "$status" -eq 0 ]
    grep -q 'PHASE_2 DONE — k=v' "$BATS_TMP_HOME/.claude/runtime/aa-ma-plan-t.log"
}

@test "header: a refused append exits 0 with a stderr line" {
    grep -q '0 with a stderr line on a refused append' "$HELPER"
}

@test "no readlink -f (old macOS): still sources its lib and appends (§6.8 M2 W3)" {
    mkdir -p "$BATS_TMP_HOME/bin"
    real_readlink=$(command -v readlink)
    printf '#!/usr/bin/env bash\n[ "$1" = -f ] && exit 1\nexec %s "$@"\n' "$real_readlink" > "$BATS_TMP_HOME/bin/readlink"
    chmod +x "$BATS_TMP_HOME/bin/readlink"
    HOME="$BATS_TMP_HOME" PATH="$BATS_TMP_HOME/bin:$PATH" run bash "$HELPER" t 3 DONE k=v
    [ "$status" -eq 0 ]
    grep -q 'PHASE_3 DONE — k=v' "$BATS_TMP_HOME/.claude/runtime/aa-ma-plan-t.log"
}

@test "no readlink -f, run through an install-shaped link with a RELATIVE target → the forge's lib, appends (§6.8 M2 r2)" {
    mkdir -p "$BATS_TMP_HOME/bin" "$BATS_TMP_HOME/forge/claude-code/hooks/lib" "$BATS_TMP_HOME/.claude/hooks/lib"
    real_readlink=$(command -v readlink)
    printf '#!/usr/bin/env bash\n[ "$1" = -f ] && exit 1\nexec %s "$@"\n' "$real_readlink" > "$BATS_TMP_HOME/bin/readlink"
    chmod +x "$BATS_TMP_HOME/bin/readlink"
    cp "$HELPER" "$BATS_TMP_HOME/forge/claude-code/hooks/aa-ma-plan-marker.sh"
    cp "${REPO_ROOT}/claude-code/hooks/lib/aa-ma-log.sh" "$BATS_TMP_HOME/forge/claude-code/hooks/lib/"
    ln -s ../../../forge/claude-code/hooks/aa-ma-plan-marker.sh "$BATS_TMP_HOME/.claude/hooks/lib/aa-ma-plan-marker.sh"
    # a decoy lib beside the link must never be sourced
    printf 'echo DECOY-SOURCED; exit 9\n' > "$BATS_TMP_HOME/.claude/hooks/lib/lib-decoy.sh"
    cd "$BATS_TMP_HOME"
    HOME="$BATS_TMP_HOME" PATH="$BATS_TMP_HOME/bin:$PATH" run bash .claude/hooks/lib/aa-ma-plan-marker.sh t 4 DONE k=w
    [ "$status" -eq 0 ]
    [[ "$output" != *DECOY* ]]
    grep -q 'PHASE_4 DONE — k=w' "$BATS_TMP_HOME/.claude/runtime/aa-ma-plan-t.log"
}
