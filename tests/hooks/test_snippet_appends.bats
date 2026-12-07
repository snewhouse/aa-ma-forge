#!/usr/bin/env bats
# test_snippet_appends.bats — the agent snippets append through aa_ma_safe_append (p1 M2.4).
#
# The markdown snippet appends load the installed lib (CLAUDE_HOME only) and call
# `aa_ma_safe_append "$(git rev-parse --show-toplevel)" <file> <line> || { echo "BLOCKED: …"; exit 1; }`.
# This executes one as shipped — the §6.7 diagram fence's DIAGRAM_VERIFIED append in
# execute-aa-ma-milestone/SKILL.md — against a symlinked provenance.log, with a sigil edge
# that holds so the fence reaches the append. tests/test_append_sites.py checks the others
# use no raw `>>` and that every snippet block is valid bash (`bash -n`); it does not run them.

bats_require_minimum_version 1.5.0

setup() {
    REPO_ROOT="$(cd "${BATS_TEST_DIRNAME}/../.." && pwd)"
    HELPER="${REPO_ROOT}/claude-code/hooks/lib/aa-ma-parse.sh"
    MILESTONE_CMD="${REPO_ROOT}/claude-code/skills/execute-aa-ma-milestone/SKILL.md"
    WORK="$(mktemp -d "${BATS_TMPDIR}/snippet-appends.XXXXXX")"
    # codemem keeps trust records and its index under XDG dirs: never the user's.
    export XDG_STATE_HOME="${WORK}/state" XDG_CACHE_HOME="${WORK}/cache"
    unset CODEMEM_DB
    CLAUDE_HOME="$WORK/claude-home"
    mkdir -p "$CLAUDE_HOME/hooks/lib" && ln -s "$HELPER" "$CLAUDE_HOME/hooks/lib/aa-ma-parse.sh"
    R="$WORK/r"
    T="$R/.claude/dev/active/t"
    export REPO_ROOT MILESTONE_CMD WORK CLAUDE_HOME R T
    mkdir -p "$R/src/app" "$T"
    printf '.codemem/\n' > "$R/.gitignore"
    : > "$R/src/app/__init__.py"
    printf 'from app.b import helper\n\ndef run():\n    return helper()\n' > "$R/src/app/a.py"
    printf 'def helper():\n    return 1\n' > "$R/src/app/b.py"
    cp "${BATS_TEST_DIRNAME}/fixtures/gate-scans/one-active-tasks.md" "$T/t-tasks.md"
    : > "$T/t-provenance.log"
    printf '# t Plan\n\n## 13. Architecture View\n\n### Component view\n\n```mermaid\ngraph TD\n    A["src/app/a.py"]\n    B["src/app/b.py"]\n    A -->|"@import"| B\n```\n' > "$T/t-plan.md"
    git init -q -b main "$R"
    git -C "$R" -c user.name=t -c user.email=t@t add -A
    git -C "$R" -c user.name=t -c user.email=t@t -c commit.gpgsign=false commit -qm init
    uv run --quiet --project "$REPO_ROOT" codemem build --repo-root "$R" > /dev/null
}

teardown() {
    rm -rf "$WORK"
}

# The SECOND ```bash fence after the 6.7 heading (the diagram fence).
_run_fence() {
    awk '/^### 6\.7 /{f=1} /^### 6\.8 /{f=0}
         f && /^```bash$/{n++; if (n == 2) {g=1; next}}
         g && /^```$/{exit} g' "$MILESTONE_CMD" > "$WORK/fence.sh"
    run bash -c 'cd "$R" && TASK_NAME=t bash "$WORK/fence.sh"'
}

@test "control: a regular provenance.log gets the DIAGRAM_VERIFIED line" {
    _run_fence
    [ "$status" -eq 0 ] || { echo "$output"; false; }
    grep -q 'DIAGRAM_VERIFIED — ' "$T/t-provenance.log"
}

@test "a symlinked provenance.log → status 1, BLOCKED:, the link target untouched" {
    printf 'orig\n' > "$WORK/outside"
    before=$(sha256sum < "$WORK/outside")
    rm "$T/t-provenance.log" && ln -s "$WORK/outside" "$T/t-provenance.log"
    _run_fence
    [ "$status" -eq 1 ]
    [[ "$output" == *"BLOCKED:"* ]]
    [ "$(sha256sum < "$WORK/outside")" = "$before" ]
}
