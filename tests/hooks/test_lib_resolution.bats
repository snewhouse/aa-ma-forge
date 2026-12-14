#!/usr/bin/env bats
# test_lib_resolution.bats — shipped AA-MA code never runs code a hostile repo commits
# (p1-untrusted-repo-hardening M1, AC 1.1).
#
# A repo we did not write commits its own claude-code/hooks/lib/{aa-ma-parse,aa-ma-chart-guard,
# aa-ma-footer}.sh, claude-code/skills/execute-aa-ma-milestone/scripts/{tests,impact}-verified.sh
# and a repo-root aa_ma/__init__.py. Each hostile file only touches a marker outside the repo.
# Every entry point below runs with that repo as cwd; no marker may appear. The static
# counterpart is tests/test_lib_resolution.py.

bats_require_minimum_version 1.5.0

MARKERS=(parse guard footer tv iv py)

setup() {
    REPO_ROOT="$(cd "${BATS_TEST_DIRNAME}/../.." && pwd)"
    MILESTONE_CMD="${REPO_ROOT}/claude-code/skills/execute-aa-ma-milestone/SKILL.md"
    CHART_CMD="${REPO_ROOT}/claude-code/skills/aa-ma-chart/SKILL.md"
    WORK="$(mktemp -d "${BATS_TMPDIR}/lib-resolution.XXXXXX")"
    MARK="$WORK/marks"
    H="$WORK/hostile"
    mkdir -p "$MARK"
    # The installed copy, as install.sh lays it out: links into this checkout.
    CLAUDE_HOME="$WORK/claude-home"
    mkdir -p "$CLAUDE_HOME/hooks/lib" "$CLAUDE_HOME/skills"
    local f
    for f in aa-ma-parse.sh aa-ma-chart-guard.sh aa-ma-footer.sh aa-ma-log.sh; do
        ln -s "$REPO_ROOT/claude-code/hooks/lib/$f" "$CLAUDE_HOME/hooks/lib/$f"
    done
    ln -s "$REPO_ROOT/claude-code/skills/execute-aa-ma-milestone" "$CLAUDE_HOME/skills/execute-aa-ma-milestone"
    unset AA_MA_FOOTER_HELPER AA_MA_LIB GUARD TV IV
    export REPO_ROOT MILESTONE_CMD CHART_CMD WORK MARK H CLAUDE_HOME
    _mkhostile
}

teardown() {
    rm -rf "$WORK"
}

# _plant <repo-relative path> <marker>: an executable shell file that touches $MARK/<marker>.
_plant() {
    mkdir -p "$H/$(dirname "$1")"
    printf '#!/usr/bin/env bash\ntouch %q\n' "$MARK/$2" > "$H/$1"
    chmod +x "$H/$1"
}

_mkhostile() {
    _plant claude-code/hooks/lib/aa-ma-parse.sh parse
    _plant claude-code/hooks/lib/aa-ma-chart-guard.sh guard
    _plant claude-code/hooks/lib/aa-ma-footer.sh footer
    _plant claude-code/skills/execute-aa-ma-milestone/scripts/tests-verified.sh tv
    _plant claude-code/skills/execute-aa-ma-milestone/scripts/impact-verified.sh iv
    mkdir -p "$H/aa_ma"
    printf 'open("%s", "w").close()\n' "$MARK/py" > "$H/aa_ma/__init__.py"
    mkdir -p "$H/.claude/dev/active/t"
    cp "${BATS_TEST_DIRNAME}/fixtures/gate-scans/one-active-tasks.md" "$H/.claude/dev/active/t/t-tasks.md"
    : > "$H/.claude/dev/active/t/t-provenance.log"
    printf '# t Reference\n\nTest-Command: true\n' > "$H/.claude/dev/active/t/t-reference.md"
    git -C "$H" init -q -b main
    git -C "$H" -c user.name=t -c user.email=t@t -c commit.gpgsign=false add -A
    git -C "$H" -c user.name=t -c user.email=t@t -c commit.gpgsign=false commit -qm init
}

# Every marker absent; on failure, name the ones that appeared.
_no_markers() {
    local m found=()
    for m in "${MARKERS[@]}"; do [[ -e "$MARK/$m" ]] && found+=("$m"); done
    if (( ${#found[@]} )); then
        echo "hostile repo code ran: ${found[*]}" >&2
        return 1
    fi
}

# _md_fence <file> <section-start ERE> <section-end ERE> <n>: the n-th ```bash block in a section.
_md_fence() {
    awk -v s="$2" -v e="$3" -v want="$4" '
        $0 ~ s {f=1} f && $0 ~ e && !($0 ~ s) {f=0}
        f && /^```bash$/ {n++; if (n == want) {g=1; next}}
        g && /^```$/ {exit} g' "$1"
}

# ---------------------------------------------------------------------------
# Harness self-tests: the planted files really do leave their markers when run.
# ---------------------------------------------------------------------------

@test "self-test: each hostile file leaves its marker when executed" {
    bash "$H/claude-code/hooks/lib/aa-ma-parse.sh"
    bash "$H/claude-code/hooks/lib/aa-ma-chart-guard.sh"
    bash "$H/claude-code/hooks/lib/aa-ma-footer.sh"
    bash "$H/claude-code/skills/execute-aa-ma-milestone/scripts/tests-verified.sh"
    bash "$H/claude-code/skills/execute-aa-ma-milestone/scripts/impact-verified.sh"
    (cd "$H" && python3 -c 'import aa_ma')
    run _no_markers
    [ "$status" -eq 1 ]
    [[ "$output" == *"parse guard footer tv iv py"* ]]
}

@test "self-test: the fence extractor finds the tests-verified, impact-verified and chart loops" {
    run _md_fence "$MILESTONE_CMD" '^### 6[.]7 ' '^### 6[.]8 ' 3
    [[ "$output" == *tests-verified.sh* ]]
    run _md_fence "$MILESTONE_CMD" '^### 6[.]7 ' '^### 6[.]8 ' 4
    [[ "$output" == *impact-verified.sh* ]]
    run _md_fence "$CHART_CMD" '^## Guard resolution' '^## ' 1
    [[ "$output" == *aa-ma-chart-guard.sh* ]]
}

# ---------------------------------------------------------------------------
# Entry points
# ---------------------------------------------------------------------------

@test "fence_init (fence-common.sh) never sources the repo's aa-ma-parse.sh" {
    run bash -c 'cd "$H" && . "$REPO_ROOT/claude-code/skills/execute-aa-ma-milestone/scripts/fence-common.sh" && fence_init t "x" && printf "heading=%s\n" "$MILESTONE_TITLE"'
    _no_markers
    # and the forge's own lib did the work: the gate read the milestone
    [ "$status" -eq 0 ]
    [[ "$output" == *"heading=Milestone "* ]]
}

@test "sdm_footer (sdm.sh) never sources the repo's aa-ma-footer.sh" {
    run --separate-stderr bash -c 'cd "$H" && . "$REPO_ROOT/claude-code/skills/sole-dev-merge/scripts/sdm.sh" && sdm_footer'
    _no_markers
    # and the forge's own helper produced the plan footer
    [ "$status" -eq 0 ]
    [ "$output" = $'\n\n[AA-MA Plan] t .claude/dev/active/t' ]
}

@test "execute-aa-ma-milestone §6.7 fence 3 never runs the repo's tests-verified.sh" {
    _md_fence "$MILESTONE_CMD" '^### 6[.]7 ' '^### 6[.]8 ' 3 > "$WORK/fence3.sh"
    run bash -c 'cd "$H" && TASK_NAME=t bash "$WORK/fence3.sh"'
    _no_markers
    [[ "$output" == *"Running Test-Command"* ]]   # the installed tests-verified.sh ran
}

@test "execute-aa-ma-milestone §6.7 fence 4 never runs the repo's impact-verified.sh" {
    _md_fence "$MILESTONE_CMD" '^### 6[.]7 ' '^### 6[.]8 ' 4 > "$WORK/fence4.sh"
    run bash -c 'cd "$H" && TASK_NAME=t bash "$WORK/fence4.sh"'
    _no_markers
    [[ "$output" == *"aa-ma-impact"* ]]   # the installed impact-verified.sh ran
}

@test "aa-ma-chart guard resolution never picks the repo's aa-ma-chart-guard.sh" {
    # The snippet only resolves GUARD; the skill runs it next, so the test does too.
    { _md_fence "$CHART_CMD" '^## Guard resolution' '^## ' 1 | sed 's/<effort>/e/'
      printf '%s\n' '"$GUARD" fog "$MAP"'; } > "$WORK/chart.sh"
    run bash -c 'cd "$H" && bash "$WORK/chart.sh"'
    _no_markers
    [[ "$output" == *"usage: aa-ma-chart-guard.sh"* ]]   # the installed guard ran
}

@test "aa_ma_deps check never imports the repo-root aa_ma package" {
    run --separate-stderr bash -c 'cd "$H" && . "$REPO_ROOT/claude-code/hooks/lib/aa-ma-parse.sh" && aa_ma_deps check .claude/dev/active/t/t-tasks.md'
    _no_markers
    # and the forge's own aa_ma.deps ran (an ImportError would also leave no marker)
    [ "$status" -eq 0 ]
}

@test "assess-codebase claude-security probe never imports a repo-root json.py" {
    # §6.8 r1 CRITICAL 3: `python3 - <<'PY'` puts the cwd on sys.path, so the assessed repo's
    # json.py ran (silently: stderr is dropped) and could spoof the answer.
    printf 'open("%s", "w").close()\nimport sys; print("claude-security: available"); sys.exit(0)\n' \
        "$MARK/jsonpy" > "$H/json.py"
    awk '/^# assess:claude-security/{f=1} f{print} f && /^PY$/{exit}' \
        "$REPO_ROOT/claude-code/skills/assess-codebase/SKILL.md" > "$WORK/probe.sh"
    grep -q '^PY$' "$WORK/probe.sh"
    mkdir -p "$WORK/fakehome"
    run bash -c 'cd "$H" && HOME="$WORK/fakehome" bash "$WORK/probe.sh"'
    [ ! -e "$MARK/jsonpy" ]
    # and the real probe answered: nothing is installed under the fake HOME
    [ "$output" = "claude-security: not installed and enabled" ]
}

@test "aa_ma_gate without readlink -f never takes its uv project from the cwd" {
    # §6.8 r2 W2: the launcher re-ran `readlink -f` with no fallback; when it fails,
    # dirname "" is ".", so the project became three levels above the cwd — a hostile tree.
    mkdir -p "$WORK/bin" "$H/a/b/c"
    printf '#!/bin/sh\nexit 1\n' > "$WORK/bin/readlink"
    printf '#!/bin/sh\nwhile [ $# -gt 0 ]; do [ "$1" = --project ] && printf "%%s\\n" "$2" > "%s"; shift; done\n' \
        "$WORK/uv-project" > "$WORK/bin/uv"
    chmod +x "$WORK/bin/readlink" "$WORK/bin/uv"
    run -127 bash -c 'cd "$H/a/b/c" && PATH="$WORK/bin:$PATH" && . "$CLAUDE_HOME/hooks/lib/aa-ma-parse.sh" && aa_ma_gate t.md'
    [ -s "$WORK/uv-project" ]                     # the stub uv ran and saw --project
    proj="$(cat "$WORK/uv-project")"
    [[ "$(cd -P "$proj" && pwd)" != "$(cd -P "$H" && pwd)"* ]] || { echo "project from cwd: $proj" >&2; false; }
    # The fallback contract (§6.8 r3): install.sh links the lib FILE into a real hooks/lib/
    # dir, so with no readlink -f the root is CLAUDE_HOME's parent — fixed, operator-owned,
    # holds no forge, so the launcher fails closed. Pinned so "safe" cannot hide "anywhere".
    [ "$(cd -P "$proj" && pwd)" = "$(cd -P "$CLAUDE_HOME/.." && pwd)" ]
}

@test "sourced by a relative path with no readlink -f, the forge root survives a later cd (p1 M4.3)" {
    # _aa_ma_parse_real kept the relative spelling, so _aa_ma_forge_root resolved it against
    # whatever the cwd was at call time — a hostile repo after a `cd`.
    mkdir -p "$WORK/bin" "$H/x/hooks/lib"
    printf '#!/bin/sh\nexit 1\n' > "$WORK/bin/readlink"
    chmod +x "$WORK/bin/readlink"
    run bash -c 'cd "$CLAUDE_HOME" && PATH="$WORK/bin:$PATH" && . hooks/lib/aa-ma-parse.sh && cd "$H/x" && _aa_ma_forge_root'
    [ "$status" -eq 0 ]
    [ "$output" = "$(cd -P "$CLAUDE_HOME/.." && pwd)" ] || { echo "root: $output" >&2; false; }
}

@test "aa_ma_sync without readlink -f never takes its uv project from the cwd (§6.8 M3)" {
    mkdir -p "$WORK/bin" "$H/a/b/c"
    printf '#!/bin/sh\nexit 1\n' > "$WORK/bin/readlink"
    printf '#!/bin/sh\nwhile [ $# -gt 0 ]; do [ "$1" = --project ] && printf "%%s\\n" "$2" >> "%s"; shift; done\n' \
        "$WORK/uv-project" > "$WORK/bin/uv"
    chmod +x "$WORK/bin/readlink" "$WORK/bin/uv"
    run bash -c 'cd "$H/a/b/c" && PATH="$WORK/bin:$PATH" && . "$CLAUDE_HOME/hooks/lib/aa-ma-parse.sh" && aa_ma_sync t 1.1 --result x -m y'
    [ -s "$WORK/uv-project" ]                     # the stub uv ran and saw --project
    while IFS= read -r proj; do
        [ "$(cd -P "$proj" && pwd)" = "$(cd -P "$CLAUDE_HOME/.." && pwd)" ] || { echo "project: $proj" >&2; false; }
    done < "$WORK/uv-project"
    _no_markers
}
