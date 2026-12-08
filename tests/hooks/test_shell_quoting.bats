#!/usr/bin/env bats
# test_shell_quoting.bats — the shell commands the codebase-analysis skills tell an agent to run
# stay inert in a hostile repo (p1-untrusted-repo-hardening M4.3).
#
# Each case extracts the command from the shipped markdown (so the doc, not a copy, is tested)
# and runs it in a repo whose file names, tag and text carry `'`, `$(…)` and option-looking
# names. Nothing may touch the marker, and the command must still produce its answer. The
# static counterpart is tests/test_shell_quoting.py.

bats_require_minimum_version 1.5.0

setup() {
    REPO_ROOT="$(cd "${BATS_TEST_DIRNAME}/../.." && pwd)"
    WORK="$(mktemp -d "${BATS_TMPDIR}/shell-quoting.XXXXXX")"
    H="$WORK/hostile"
    M="$WORK/marker"
    export REPO_ROOT WORK H M
    git init -q -b main "$H"
    printf 'x\n' > "$H/a'b.py"
    printf 'x\ny\n' > "$H/--files0-from=list"
    printf 'x\n' > "$H/\$(touch \$M).py"
    printf 'Widget Widget Widget $(touch %s)\n' "$M" > "$H/notes.md"
    git -C "$H" add -A
    git -C "$H" -c user.name=t -c user.email=t@t -c commit.gpgsign=false commit -qm one
    git -C "$H" tag 'v1$(touch${IFS}'"$M"')'
    printf 'z\n' > "$H/later.py"
    git -C "$H" add later.py
    git -C "$H" -c user.name=t -c user.email=t@t -c commit.gpgsign=false commit -qm 'feat: two'
}

teardown() {
    rm -rf "$WORK"
}

# _cmd <file> <ERE>: the first backtick span in <file> matching <ERE>, backticks removed.
_cmd() {
    local c
    c="$(grep -oE "\`$2[^\`]*\`" "$REPO_ROOT/$1" | head -n 1)"
    [ -n "$c" ] || { echo "no command matching $2 in $1" >&2; return 1; }
    printf '%s' "${c//\`/}"
}

@test "self-test: the hostile tag runs its payload when retyped bare into a command" {
    tag="$(git -C "$H" describe --tags --abbrev=0)"
    run bash -c "cd '$H' && git log --oneline $tag..HEAD"
    [ -e "$M" ]
}

@test "line-count command (PROS-CONS-RUBRIC) reads every hostile name, runs nothing" {
    cmd="$(_cmd claude-code/skills/understand-codebase/references/PROS-CONS-RUBRIC.md 'git ls-files[^`|]*\| *xargs')"
    run bash -c "cd '$H' && $cmd"
    [ "$status" -eq 0 ]
    [ ! -e "$M" ]
    [[ "$output" == *"a'b.py"* ]]
    [[ "$output" == *"--files0-from=list"* ]]
}

@test "CHANGELOG-since-tag command (health agent) never retypes the tag" {
    cmd="$(_cmd claude-code/agents/codebase-onboarding-health.md 'git log --oneline --end-of-options "\$\(git describe')"
    run bash -c "cd '$H' && $cmd"
    [ "$status" -eq 0 ]
    [ ! -e "$M" ]
    [[ "$output" == *"feat: two"* ]]
}

@test "CHANGELOG-since-tag command: a tag named like an option is not read as one (§6.8 M4)" {
    git -C "$H" update-ref 'refs/tags/--output=pwn' HEAD   # git accepts it; a clone brings it
    cmd="$(_cmd claude-code/agents/codebase-onboarding-health.md 'git log --oneline --end-of-options')"
    run bash -c "cd '$H' && $cmd"
    [ "$status" -eq 0 ]
    [[ "$output" != *fatal* ]]
    [ ! -e "$H/pwn..HEAD" ]
    run ! bash -c "ls '$H' | grep -q '^pwn'"
}

@test "glossary term count (conventions agent) uses a fixed pattern" {
    cmd="$(_cmd claude-code/agents/codebase-onboarding-conventions.md 'git grep -ohE')"
    run bash -c "cd '$H' && $cmd"
    [ "$status" -eq 0 ]
    [ ! -e "$M" ]
    [[ "$output" == *"Widget"* ]]
}
