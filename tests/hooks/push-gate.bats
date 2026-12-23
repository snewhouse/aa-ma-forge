#!/usr/bin/env bats
# push-gate.bats — the Step 2.1 matrix for claude-code/hooks/push-gate.sh (push-gate M2).
#
# One @test per row. `expect <none|ask|allow> <command> [cwd]` builds a PreToolUse(Bash) payload
# from the captured fixture, runs the hook, and fails unless it exits 0 and prints nothing or
# exactly one JSON object. Rows that set CLAUDE_AUTOPILOT, and every --autopilot-status row, carry
# the `autopilot` tag (Step 2.2 runs the others with --filter-tags '!autopilot').
# Timing rows run only with PUSH_GATE_TIMING=1 (shared CI runners never fail on them).

bats_require_minimum_version 1.5.0

load ../lib/hook_payloads

setup_file() {
    export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
    local fix="${BATS_FILE_TMPDIR}/fix"
    mkdir -p "$fix"
    git init -q --bare -b main "$fix/origin.git"
    git init -q -b main "$fix/work"
    git -C "$fix/work" config user.email t@example.invalid
    git -C "$fix/work" config user.name T
    git -C "$fix/work" commit -q --allow-empty -m init
    git -C "$fix/work" remote add origin "$fix/origin.git"
    git -C "$fix/work" push -q origin main
    git -C "$fix/work" remote set-head origin main
    # The allow needs a github.com origin (M3 3.0b); no test pushes, so the URL is never dialled.
    git -C "$fix/work" remote set-url origin https://github.com/o/r.git
    git -C "$fix/work" switch -q -c feat/x
}

setup() {
    unset CLAUDE_AUTOPILOT HOOK_DEBUG CLAUDE_CONFIG_DIR CLAUDE_PROJECT_DIR PUSH_GATE_FAULT AA_MA_HOOKS_DISABLE
    export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
    ROOT="$(cd "${BATS_TEST_DIRNAME}/../.." && pwd)"
    HOOK="$ROOT/claude-code/hooks/push-gate.sh"
    JQ="$(command -v jq)"
    export HOME="${BATS_TEST_TMPDIR}/home"
    export CLAUDE_HOOK_LOG="${BATS_TEST_TMPDIR}/hooks.log"
    mkdir -p "$HOME"
    cp -a "${BATS_FILE_TMPDIR}/fix" "${BATS_TEST_TMPDIR}/fx"
    REPO="${BATS_TEST_TMPDIR}/fx/work"
}

# decide_stdin <stdin> [hook args...] — run the hook; set DECISION (none|ask|allow), REASON, MSG.
decide_stdin() {
    local in="$1"
    shift
    run --separate-stderr "$BASH" "$HOOK" "$@" <<< "$in"
    [ "$status" -eq 0 ] || { echo "hook exit ${status}; stderr: ${stderr}"; return 1; }
    DECISION=none REASON='' MSG=''
    [ -n "$output" ] || return 0
    [ "$(printf '%s' "$output" | "$JQ" -s 'length' 2>/dev/null)" = 1 ] \
        || { echo "stdout is not exactly one JSON object: ${output}"; return 1; }
    DECISION="$("$JQ" -r '.hookSpecificOutput.permissionDecision // "invalid"' <<< "$output")"
    REASON="$("$JQ" -r '.hookSpecificOutput.permissionDecisionReason // ""' <<< "$output")"
    MSG="$("$JQ" -r '.systemMessage // ""' <<< "$output")"
}

# decide <command> [cwd] — the fixture payload with this command and cwd (default: the work repo).
decide() {
    local p
    p="$(payload PreToolUse-Bash --arg c "$1" --arg d "${2:-$REPO}" '.tool_input.command = $c | .cwd = $d')"
    decide_stdin "$p"
}

# expect <none|ask|allow> <command> [cwd]
expect() {
    local want="$1"
    shift
    decide "$@"
    [ "$DECISION" = "$want" ] || {
        printf 'want %s, got %s for: %q\nstdout: %s\nstderr: %s\n' "$want" "$DECISION" "$1" "$output" "$stderr"
        return 1
    }
}

# ap_on — an Autopilot session whose project is the fixture work repo.
# The only form Autopilot allows (M3 3.0b): the installed sdm.sh ship.
SHIP='~/.claude/skills/sole-dev-merge/scripts/sdm.sh ship'
ap_on() { export CLAUDE_AUTOPILOT=1 CLAUDE_PROJECT_DIR="$REPO"; stub_installed_sdm; }

# ap_expect_ask_named <command> [cwd] — under Autopilot: ask, and the reason names the allowed form.
ap_expect_ask_named() {
    ap_on
    expect ask "$@"
    [[ "$REASON" == *"sdm.sh ship"* ]] || { echo "reason does not name the allowed form: ${REASON}"; return 1; }
}

# sized_heredoc <bytes> <body-line> — `cat <<'EOF'` + body + filler + `EOF`, exactly <bytes> bytes.
sized_heredoc() {
    local head tail fill
    head=$'cat <<\'EOF\'\n'"$2"$'\n'
    tail=$'\nEOF'
    fill=$(( $1 - ${#head} - ${#tail} ))
    printf '%s%s%s' "$head" "$(head -c "$fill" /dev/zero | tr '\0' x)" "$tail"
}

# git_in_repo <args...> — git in the fixture work repo.
git_in_repo() { git -C "$REPO" "$@"; }

# Every gated family and flag spelling (independent of the hook's own list) and a read-only sibling of each.
GATED_FORMS=(
    'git push' 'git-push' 'gh pr merge 1' 'gh pr close 1' 'gh pr update-branch 1' 'gh pr revert 1'
    'gh repo sync' 'gh repo create x' 'gh repo edit' 'gh repo delete x' 'gh repo rename y' 'gh repo archive x'
    'gh release create v1' 'gh release edit v1' 'gh release upload v1 f' 'gh release delete v1'
    'gh release delete-asset v1 f' 'gh issue develop 3' 'gh workflow run ci.yml' 'gh run rerun 123'
    'gh api -XPUT x' 'gh api -X PUT x' 'gh api --method=put x' 'gh api --method PUT x'
    'gh api x --field=a=b' 'gh api x --field a=b' 'gh api x -fa=b' 'gh api x -f a=b' 'gh api x -F a=b'
    'gh api x --raw-field=a=b' 'gh api x --raw-field a=b' 'gh api x --input=f' 'gh api x --input f' 'gh api graphql'
    'glab mr create' 'glab mr close 1' 'glab mr delete 1' 'glab mr del 1' 'glab mr merge 1' 'glab mr accept 1'
    'glab release create v1' 'glab release delete v1' 'glab release upload v1 f' 'glab repo create x' 'glab repo delete x'
    'glab api -X POST x' 'glab api x --form=a=b' 'glab api x --form a=b' 'glab api x -f a=b' 'glab api graphql'
    'uv publish' 'twine upload' 'npm publish' 'docker push x' 'sdm.sh ship' 'sdm.sh finish 1' 'release.sh'
)
READ_ONLY_SIBLINGS=(
    'gh pr view 1' 'gh api x' 'gh api --method GET x' 'gh api -X get x' 'glab mr view 1' 'glab api x'
    'glab repo archive x' 'uv build' 'twine check' 'npm pack' 'docker pull x' 'sdm.sh status'
    'gh run view 123' 'gh run list' 'gh api repos/{owner}/{repo}/pulls'
)
# Every other matrix command expecting ask or allow (fast-path superset proof, row (d)).
OTHER_ASK_ALLOW=(
    'cd x && git push' $'echo ok\ngit push' 'git -C . push origin HEAD' 'git commit -m "$(git push)"'
    "bash -c 'git push'" "eval 'git push'" $'cat <<EOF\ngit push\nEOF' "echo 'unterminated && git push"
    'git -c core.x=y push' '/usr/bin/git push' '\git push' 'command git push' '(git push)' '{ git push; }'
    'echo `git push`' 'git-push origin' 'git --no-pager -p push' 'git --git-dir .git push' 'git -c alias.p=push p'
    'git pu' $'cat <<\'EOF\'\ngit push' 'git commit -m "x `git push`"'
    'python3 tool.py scripts/release.sh' 'bash scripts/release.sh minor' 'xargs scripts/release.sh'
    'time scripts/release.sh minor' 'nice -n 5 scripts/release.sh minor' '(scripts/release.sh minor)'
    'if true; then scripts/release.sh minor; fi'
    $'git log --oneline -1  # what\'s here\ngit push -q origin feat/x  # let\'s publish'
    "echo \$(sh -c 'git push')" "cat <(bash -c 'git push')" "x='git push'" "GIT_EDITOR='git push; true' git commit"
    'gh pr -R o/r merge 1' 'gh -R o/r pr merge 1' 'gh release -R o/r create v1' 'uv -q --directory . publish'
    'docker --context default push r/i:1' 'npm --prefix . publish' 'git --attr-source HEAD push origin HEAD'
    'git np' 'git psuh origin HEAD' 'cat scripts/release.sh | bash' 'git rebase -x scripts/release.sh main'
    $'cat <<\'EOF\' | bash\ngit push\nEOF'
    $'git commit -m "$(cat <<\'EOF\'\ndocs: mention git push and gh pr merge\nEOF\n)" && git push'
    'claude-code/skills/sole-dev-merge/scripts/sdm.sh ship --notes n.md'
    'claude-code/skills/sole-dev-merge/scripts/sdm.sh finish 12' 'scripts/release.sh minor --headline x'
    'gh pr merge 5' 'gh api -X PUT repos/o/r/pulls/5/merge' 'gh api repos/o/r/git/refs -f ref=x'
    "gh api graphql -f query='mutation{mergePullRequest}'" 'gh repo sync o/r' 'gh release create v1'
    'gh workflow run ci.yml' 'gh issue develop 3' 'git push -u origin HEAD'
    'git push --no-follow-tags --recurse-submodules=no -u origin HEAD' '~/.claude/skills/sole-dev-merge/scripts/sdm.sh ship'
    'git push origin feat/x # SENTINEL_7f3a' 'glab mr create --fill' 'glab mr close 4' 'glab mr delete 4'
    'glab mr merge 4' 'glab release create v1' 'glab release upload v1 f' 'glab repo create x' 'glab repo delete x'
    'glab api -X POST projects/1/repository/branches' "glab api graphql -f query='mutation{x}'"
    'twine upload dist/*' 'docker push r/i:1' $'git push\r' $'git push \x1b[2K'
    'git push origin HEAD:main' 'git push --tags origin HEAD'
    $'git \\\npush origin feat/x' $'g\\\nit push' $'gh api x \\\n-X PUT' $'sdm.sh \\\nship' $'bash -c "git \\\npush"'
    $'echo hi # note \\\ngit push' $'echo \\\\\ngit push' $'cat <<\'EOF\'\nx \\\nEOF\ngit push'
    $'# note\ng\\\nit push' $'# note \\\ng\\\nit push' $'# a\\\nsdm.sh\\\n ship' $'bash -c \'git \\\npush\'' $'echo a\\\n#; git push'
    $'echo a\\ #; git push' $'echo \\;#; git push' $'echo a\\ \\\n#; git push'
    'git -C "${D}" push' 'git -C $(pwd) push' 'gh -R ${R} pr merge 1' 'git -C "a log $x" push'
    'git -C "dir with $x" push' $'git commit -m $\'don\\\'t\' && git push origin main # it\'s'
    $'echo $$\'\\\'; git push origin main #\'' $'echo $$$$\'\\\'; git push origin main #\''
)

# --- plain commands: no decision --------------------------------------------------------------

@test "ls -la → none" { expect none 'ls -la'; }
@test "git status → none" { expect none 'git status'; }
@test "commit message with push → none" { expect none 'git commit -m "fix push bug"'; }
@test "single-quoted commit message → none" { expect none "git commit -m 'merge release notes'"; }
@test "commit message naming push-gate → none" { expect none 'git commit -m "feat: push-gate hook"'; }
@test "apostrophe inside double quotes → none" { expect none "git commit -m \"it's a push fix\""; }
@test "escaped quotes inside double quotes → none" { expect none 'git commit -m "say \"push\" now"'; }
@test "aa-ma-sync message with push (RF1) → none" { expect none 'aa-ma-sync push-gate 2.2 -m "scan what a push publishes"'; }
@test "quoted heredoc body holding git push → none" { expect none $'cat <<\'EOF\'\ngit push\nEOF'; }

# --- gated text in the command: ask -----------------------------------------------------------

@test "git push → ask" { expect ask 'git push'; }
@test "cd x && git push → ask" { expect ask 'cd x && git push'; }
@test "newline then git push (RF2) → ask" { expect ask $'echo ok\ngit push'; }
@test "git -C . push origin HEAD → ask" { expect ask 'git -C . push origin HEAD'; }
@test "command substitution inside a commit message (RF3) → ask" { expect ask 'git commit -m "$(git push)"'; }
@test "bash -c 'git push' → ask" { expect ask "bash -c 'git push'"; }
@test "eval 'git push' → ask" { expect ask "eval 'git push'"; }
@test "unquoted heredoc body holding git push (RF1) → ask" { expect ask $'cat <<EOF\ngit push\nEOF'; }
@test "unterminated quote → ask" { expect ask "echo 'unterminated && git push"; }
@test "git -c core.x=y push → ask" { expect ask 'git -c core.x=y push'; }
@test "/usr/bin/git push → ask" { expect ask '/usr/bin/git push'; }
@test "backslash git push → ask" { expect ask '\git push'; }
@test "command git push → ask" { expect ask 'command git push'; }
@test "(git push) → ask" { expect ask '(git push)'; }
@test "{ git push; } → ask" { expect ask '{ git push; }'; }
@test "backtick git push → ask" { expect ask 'echo `git push`'; }
@test "git-push origin → ask" { expect ask 'git-push origin'; }
@test "git --no-pager -p push → ask" { expect ask 'git --no-pager -p push'; }
@test "git --git-dir .git push → ask" { expect ask 'git --git-dir .git push'; }
@test "git -c alias.p=push p → ask" { expect ask 'git -c alias.p=push p'; }
@test "repo alias pu=push: git pu → ask" {
    git_in_repo config alias.pu push
    expect ask 'git pu'
}
@test "repo alias st=status: git st → none" {
    git_in_repo config alias.st status
    expect none 'git st'
}
@test "git log | grep \"git push\" (both segments safe-data) → none" { expect none 'git log --oneline | grep "git push"'; }
@test "echo \"git push\" > notes.txt → none" { expect none 'echo "git push" > notes.txt'; }
@test "printf with git push to stderr → none" { expect none "printf '%s' \"git push\" >&2"; }
@test "echo \"gh pr merge 5\" → none" { expect none 'echo "gh pr merge 5"'; }
@test "2>&1 is not a separator → none" { expect none 'git commit -m "gh pr merge" 2>&1'; }
@test "documented limit: git \"push\" → none" { expect none 'git "push" origin main'; }

# --- strip rules: one positive and one negative each (L-079) ---------------------------------

@test "<<-'EOF' body → none" { expect none $'cat <<-\'EOF\'\n\tgit push\n\tEOF'; }
@test "<<\"EOF\" body → none" { expect none $'cat <<"EOF"\ngit push\nEOF'; }
@test "unterminated quoted heredoc → ask" { expect ask $'cat <<\'EOF\'\ngit push'; }
@test "escaped dollar in double quotes → none" { expect none 'git commit -m "say \$HOME push"'; }
@test "backtick inside double quotes keeps the string → ask" { expect ask 'git commit -m "x `git push`"'; }
@test "unescaped dollar keeps the string, no gated token → none" { expect none 'git commit -m "$x push"'; }

# --- token boundaries ------------------------------------------------------------------------

@test "bats tests/hooks/push-gate.bats → none" { expect none 'bats tests/hooks/push-gate.bats'; }
@test "git push-gate → none" { expect none 'git push-gate'; }
@test "sdm.sh status → none" { expect none 'sdm.sh status'; }
@test "bash release.sh.bats → none" { expect none 'bash release.sh.bats'; }
@test "ls docker-push.md → none" { expect none 'ls docker-push.md'; }
@test "viewer: cat scripts/release.sh → none" { expect none 'cat scripts/release.sh'; }
@test "viewer: shellcheck scripts/release.sh → none" { expect none 'shellcheck scripts/release.sh'; }
@test "viewer: git add scripts/release.sh → none" { expect none 'git add scripts/release.sh'; }
@test "viewer: cp scripts/release.sh → none" { expect none 'cp scripts/release.sh /tmp/x'; }
@test "viewer: mv scripts/release.sh → none" { expect none 'mv scripts/release.sh scripts/r.sh'; }
@test "viewer: rm -f release.sh → none" { expect none 'rm -f /tmp/x/release.sh'; }
@test "viewer: ln -s scripts/release.sh → none" { expect none 'ln -s scripts/release.sh /tmp/r.sh'; }
@test "viewer: touch scripts/release.sh → none" { expect none 'touch scripts/release.sh'; }
@test "viewer: aa-ma-sync -m naming release.sh (maintainer, 2026-12-22) → none" { expect none 'aa-ma-sync push-gate 2.4 -m "fix release.sh docs"'; }
@test "viewer: aa_ma_sync -m naming sdm.sh ship → none" { expect none 'aa_ma_sync push-gate 2.4 -m "doc sdm.sh ship"'; }
@test "python3 tool.py scripts/release.sh → ask" { expect ask 'python3 tool.py scripts/release.sh'; }
@test "bash scripts/release.sh minor → ask" { expect ask 'bash scripts/release.sh minor'; }
@test "xargs scripts/release.sh → ask" { expect ask 'xargs scripts/release.sh'; }
@test "time scripts/release.sh minor → ask" { expect ask 'time scripts/release.sh minor'; }
@test "nice -n 5 scripts/release.sh minor → ask" { expect ask 'nice -n 5 scripts/release.sh minor'; }
@test "(scripts/release.sh minor) → ask" { expect ask '(scripts/release.sh minor)'; }
@test "if true; then scripts/release.sh minor; fi → ask" { expect ask 'if true; then scripts/release.sh minor; fi'; }

# --- every gated form, and its read-only sibling ---------------------------------------------

@test "every gated family and flag spelling → ask" {
    local c
    for c in "${GATED_FORMS[@]}"; do expect ask "$c"; done
}
@test "every read-only sibling → none" {
    local c
    for c in "${READ_ONLY_SIBLINGS[@]}"; do expect none "$c"; done
}

# --- Phase 4.5 loop-2 rows -------------------------------------------------------------------

@test "apostrophes inside comments do not swallow the next line → ask" {
    expect ask $'git log --oneline -1  # what\'s here\ngit push -q origin feat/x  # let\'s publish'
}
@test "echo \$(sh -c 'git push') → ask" { expect ask "echo \$(sh -c 'git push')"; }
@test "cat <(bash -c 'git push') → ask" { expect ask "cat <(bash -c 'git push')"; }
@test "assignment-only segment x='git push' → ask" { expect ask "x='git push'"; }
@test "GIT_EDITOR assignment → ask" { expect ask "GIT_EDITOR='git push; true' git commit"; }
@test "gh pr -R o/r merge 1 → ask" { expect ask 'gh pr -R o/r merge 1'; }
@test "gh -R o/r pr merge 1 → ask" { expect ask 'gh -R o/r pr merge 1'; }
@test "gh release -R o/r create v1 → ask" { expect ask 'gh release -R o/r create v1'; }
@test "uv -q --directory . publish → ask" { expect ask 'uv -q --directory . publish'; }
@test "docker --context default push → ask" { expect ask 'docker --context default push r/i:1'; }
@test "npm --prefix . publish → ask" { expect ask 'npm --prefix . publish'; }
@test "git --attr-source HEAD push → ask" { expect ask 'git --attr-source HEAD push origin HEAD'; }
@test "alias np='--no-pager push': git np → ask" {
    git_in_repo config alias.np '--no-pager push'
    expect ask 'git np'
}
@test "help.autocorrect=immediate: git psuh → ask" {
    git_in_repo config help.autocorrect immediate
    expect ask 'git psuh origin HEAD'
}
@test "built-in under -C ~/x: git -C ~/x status → none" { expect none 'git -C ~/x status'; }
@test "built-in under -C \"\$d\": git log → none" { expect none 'd=.; git -C "$d" log'; }
@test "cat scripts/release.sh | bash → ask" { expect ask 'cat scripts/release.sh | bash'; }
@test "git rebase -x scripts/release.sh → ask" { expect ask 'git rebase -x scripts/release.sh main'; }
@test "quoted heredoc piped to bash → ask" { expect ask $'cat <<\'EOF\' | bash\ngit push\nEOF'; }
@test "Claude Code commit-message form → none" {
    expect none $'git commit -m "$(cat <<\'EOF\'\ndocs: mention git push and gh pr merge\nEOF\n)"'
}
@test "commit-message form then && git push → ask" {
    expect ask $'git commit -m "$(cat <<\'EOF\'\ndocs: mention git push and gh pr merge\nEOF\n)" && git push'
}
@test "100 KiB command starting with git push (raw over-cap path) → ask" {
    expect ask "git push $(head -c 102400 /dev/zero | tr '\0' x)"
}
@test "16385-byte heredoc holding git push (first byte over the cap) → ask" {
    expect ask "$(sized_heredoc 16385 'git push')"
}
@test "embedded NUL → ask" {
    local p
    p="$(payload PreToolUse-Bash --arg d "$REPO" '.tool_input.command = "git status\u0000x" | .cwd = $d')"
    decide_stdin "$p"
    [ "$DECISION" = ask ]
}
@test "the hook has no pipeline ending in grep -q" {
    [ -f "$HOOK" ]
    run ! grep -nE '\|[[:space:]]*grep[[:space:]]+(-[A-Za-z]*q|--quiet)' "$HOOK"
}
@test "every \$( assignment inside a function ends || return or || rc=\$?" {
    [ -f "$HOOK" ]
    run --separate-stderr awk '/^[[:space:]]+(local[[:space:]]+)?[A-Za-z_][A-Za-z0-9_]*="?\$\([^(]/ && !/\|\|[[:space:]]*(return|rc=\$\?)/ { print FNR": "$0 }' "$HOOK"
    [ "$status" -eq 0 ]
    [ -z "$output" ]
}

# --- line continuations (security review 2026-12-22): bash joins backslash-newline -------------

@test "git \\<newline> push → ask" { expect ask $'git \\\npush origin feat/x'; }
@test "g\\<newline>it push (fast path must see the joined text) → ask" { expect ask $'g\\\nit push'; }
@test "gh api x \\<newline> -X PUT → ask" { expect ask $'gh api x \\\n-X PUT'; }
@test "sdm.sh \\<newline> ship → ask" { expect ask $'sdm.sh \\\nship'; }
@test "continuation inside a double-quoted bash -c → ask" { expect ask $'bash -c "git \\\npush"'; }

# Context matters (security review 2026-12-22, second pass): a comment ending in a backslash does
# not continue, `\\` + newline is an escaped backslash then a separator, and a quoted heredoc body
# is literal. Matching runs on the raw and the joined text; either one gated asks.
@test "comment ending in a backslash, then git push → ask" { expect ask $'echo hi # note \\\ngit push'; }
@test "escaped backslash then newline, then git push → ask" { expect ask $'echo \\\\\ngit push'; }
@test "quoted heredoc body ending in a backslash, then git push → ask" { expect ask $'cat <<\'EOF\'\nx \\\nEOF\ngit push'; }

# Mixed contexts (security review, third pass): the comment line ends, the next lines join.
@test "comment line, then g\\<newline>it push → ask" { expect ask $'# note\ng\\\nit push'; }
@test "comment ending in a backslash, then g\\<newline>it push → ask" { expect ask $'# note \\\ng\\\nit push'; }
@test "comment ending in a backslash, then sdm.sh\\<newline> ship → ask" { expect ask $'# a\\\nsdm.sh\\\n ship'; }
@test "single-quoted bash -c whose inner shell joins the lines → ask" { expect ask $'bash -c \'git \\\npush\''; }

# A `#` joined to the previous word by a continuation is not a comment (security review, fourth pass).
@test "word\<newline># then ; git push → ask" { expect ask $'echo a\\\n#; git push'; }

# An escaped blank or operator keeps the word going, so a following # is no comment (fifth pass).
@test "escaped space then # ; git push → ask" { expect ask $'echo a\\ #; git push'; }
@test "escaped ; then # ; git push → ask" { expect ask $'echo \\;#; git push'; }
@test "escaped space, continuation, then # ; git push → ask" { expect ask $'echo a\\ \\\n#; git push'; }
@test "escaped backslash, space, # (a real comment naming git push) → ask" { expect ask $'echo \\\\ # git push'; }
# Comments end quotes but their text stays in the matched text (maintainer decision 2026-12-22), so a
# misjudged comment can only add a prompt, never hide a push.
@test "a comment naming a publisher asks" { expect ask 'ls  # then git push'; }
@test "a comment with an apostrophe does not swallow the next line, and its words stay quiet" { expect none $'ls  # it\'s fine\necho done'; }

# Expansions and quoted values are one word when reading arguments (security review, sixth pass).
@test "git -C \"\${D}\" push → ask" { expect ask 'git -C "${D}" push'; }
@test "git -C \$(pwd) push → ask" { expect ask 'git -C $(pwd) push'; }
@test "gh -R \${R} pr merge 1 → ask" { expect ask 'gh -R ${R} pr merge 1'; }
@test "quoted -C value holding a blank and a built-in name → ask" { expect ask 'git -C "a log $x" push'; }
@test "quoted -C value holding blanks → ask" { expect ask 'git -C "dir with $x" push'; }
@test "ANSI-C \$'…' with an escaped quote, then && git push → ask" { expect ask $'git commit -m $\'don\\\'t\' && git push origin main # it\'s'; }

# `$$` is the PID: a quote after it is a plain single quote, not ANSI-C (security review, seventh pass).
@test "PID \$\$ then a quoted backslash, ; git push → ask" { expect ask $'echo $$\'\\\'; git push origin main #\''; }
@test "\$\$\$\$ then a quoted backslash, ; git push → ask" { expect ask $'echo $$$$\'\\\'; git push origin main #\''; }
@test "\$\$ then ANSI-C \$'…', && git push → ask" { expect ask $'echo $$$\'don\\\'t\' && git push origin main # it\'s'; }

# --- control characters, edge inputs ---------------------------------------------------------

@test "ESC in the command: ask, and no 0x1B byte in stdout or hooks.log" {
    expect ask $'git push \x1b[2K'
    [[ "$output" != *$'\x1b'* ]]
    [ -f "$CLAUDE_HOOK_LOG" ]
    run ! grep -c $'\x1b' "$CLAUDE_HOOK_LOG"
}
@test "empty command → none" { expect none ''; }
@test "whitespace-only command → none" { expect none $'  \t '; }
@test "CRLF: git push + CR → ask" { expect ask $'git push\r'; }

# --- robustness (V1) -------------------------------------------------------------------------

@test "PUSH_GATE_FAULT=1 → one internal-error ask" {
    export PUSH_GATE_FAULT=1
    expect ask 'git push'
    [ "$REASON" = 'push-gate: internal error' ]
}
@test "PUSH_GATE_FAULT=subst → one internal-error ask" {
    export PUSH_GATE_FAULT=subst
    expect ask 'git push'
    [ "$REASON" = 'push-gate: internal error' ]
}
@test "PUSH_GATE_FAULT=cond (transitive, rc 2) → one internal-error ask" {
    export PUSH_GATE_FAULT=cond
    expect ask 'git push'
    [ "$REASON" = 'push-gate: internal error' ]
}
@test "PUSH_GATE_FAULT=unbound → one internal-error ask" {
    export PUSH_GATE_FAULT=unbound
    expect ask 'git push'
    [ "$REASON" = 'push-gate: internal error' ]
}
@test "PUSH_GATE_FAULT=1 with git status (seam after the fast path) → ask" {
    export PUSH_GATE_FAULT=1
    expect ask 'git status'
}
@test "the hook has no exit other than exit 0" {
    [ -f "$HOOK" ]
    run ! grep -nE '^[^#]*\bexit +[1-9]' "$HOOK"
}
@test "16384-byte quoted heredoc holding git push (scanned) → none" { expect none "$(sized_heredoc 16384 'git push')"; }
@test "16383-byte quoted heredoc holding git push (scanned) → none" { expect none "$(sized_heredoc 16383 'git push')"; }
@test "17 KiB heredoc holding git push (over the cap, raw match) → ask" { expect ask "$(sized_heredoc 17408 'git push')"; }
@test "17 KiB git commit heredoc with no gated token → none" {
    local body
    body="$(head -c 17408 /dev/zero | tr '\0' x)"
    expect none $'git commit -F - <<\'EOF\'\nfeat: a long message\n'"$body"$'\nEOF'
}
@test "no jq: cwd release-tools, description 'push the fix', ls → none" {
    local p bin t
    p="$(payload PreToolUse-Bash '.tool_input.command = "ls" | .cwd = "/tmp/release-tools" | .tool_input.description = "push the fix"')"
    bin="${BATS_TEST_TMPDIR}/nojq"
    mkdir -p "$bin"
    for t in git sed tr date mkdir head wc readlink dirname cut sort cat grep python3 env stat timeout mktemp rm; do
        ln -sf "$(command -v "$t")" "$bin/$t"
    done
    PATH="$bin" decide_stdin "$p"
    [ "$DECISION" = none ]
}

# --- sdm.sh, release.sh, gh -------------------------------------------------------------------

@test "repo sdm.sh ship --notes → ask" { expect ask 'claude-code/skills/sole-dev-merge/scripts/sdm.sh ship --notes n.md'; }
@test "repo sdm.sh finish 12 → ask" { expect ask 'claude-code/skills/sole-dev-merge/scripts/sdm.sh finish 12'; }
@test "scripts/release.sh minor --headline x → ask" { expect ask 'scripts/release.sh minor --headline x'; }
@test "gh pr merge 5 → ask" { expect ask 'gh pr merge 5'; }
@test "gh pr view 5 → none" { expect none 'gh pr view 5'; }
@test "gh api GET path → none" { expect none 'gh api repos/o/r/pulls/5'; }
@test "gh api -X PUT → ask" { expect ask 'gh api -X PUT repos/o/r/pulls/5/merge'; }
@test "gh api -f field → ask" { expect ask 'gh api repos/o/r/git/refs -f ref=x'; }
@test "gh api graphql mutation → ask" { expect ask "gh api graphql -f query='mutation{mergePullRequest}'"; }
@test "gh repo sync → ask" { expect ask 'gh repo sync o/r'; }
@test "gh release create → ask" { expect ask 'gh release create v1'; }
@test "gh workflow run → ask" { expect ask 'gh workflow run ci.yml'; }
@test "gh run rerun → ask (§6.8: reruns a release workflow like workflow run)" { expect ask 'gh run rerun 123 --failed'; }
# gh's {owner}/{repo}/{branch} placeholders are not brace groups (§6.8 HIGH): the method or
# field flag after such a path must still be read.
@test "gh api with {owner}/{repo} placeholders and a write flag after the path → ask" {
    local c
    for c in 'gh api repos/{owner}/{repo}/pulls/12/merge -X PUT' \
        'gh api repos/{owner}/{repo}/pulls/12/merge --method PUT -f merge_method=squash' \
        'gh api repos/{owner}/{repo}/git/refs -f ref=refs/heads/x -f sha=abc' \
        'gh api repos/{owner}/{repo}/git/refs/heads/x -X DELETE' \
        'gh api repos/{owner}/{repo}/releases -f tag_name=v1.2.0 -f name=v1.2.0' \
        'gh api repos/{owner}/{repo}/merges -f base=main -f head=feat' \
        'gh api repos/{owner}/{repo}/contents/README.md -X PUT -f message=m' \
        'gh api repos/{owner}/{repo}/branches/{branch}/rename -f new_name=x'; do
        expect ask "$c"
    done
}
@test "brace groups still split: { git push;} and { git push; } >log → ask" {
    expect ask '{ git push;}'
    expect ask '{ git push origin main; } > log'
}
@test "gh issue develop → ask" { expect ask 'gh issue develop 3'; }

# --- Autopilot: allow ------------------------------------------------------------------------

# bats test_tags=autopilot
@test "AP: installed sdm.sh ship on feat/x → allow, systemMessage, one INFO line" {
    ap_on
    expect allow "$SHIP"
    [[ "$MSG" == "push-gate: autopilot allowed "* ]]
    [ "$(grep -c ' INFO push-gate: ' "$CLAUDE_HOOK_LOG")" -eq 1 ]
}
# bats test_tags=autopilot
@test "AP: plain git push forms ask; only sdm.sh ship is allowed (M3 3.0b)" {
    local c
    for c in 'git push -u origin HEAD' 'git push --no-follow-tags --recurse-submodules=no -u origin HEAD' \
        'git push -q origin HEAD' 'git push --set-upstream origin HEAD'; do
        ap_expect_ask_named "$c"
    done
}
# bats test_tags=autopilot
@test "AP: git -C <repo> push origin HEAD → ask (plain git push)" {
    ap_expect_ask_named "git -C ${REPO} push origin HEAD" "$BATS_TEST_TMPDIR"
}
# bats test_tags=autopilot
@test "AP: relative -C resolved against .cwd → ask (plain git push)" {
    ap_expect_ask_named 'git -C work push origin HEAD' "${BATS_TEST_TMPDIR}/fx"
}
# One jq call returns the cwd by byte length; a miscount would move a byte into the exact form.
# bats test_tags=autopilot
@test "AP: non-ASCII cwd → allow (cwd split by bytes)" {
    ap_on
    ln -s "$REPO" "${BATS_TEST_TMPDIR}/wörk-é"
    expect allow "$SHIP" "${BATS_TEST_TMPDIR}/wörk-é"
}
# bats test_tags=autopilot
@test "AP: cwd holding a newline → allow (cwd split by length, not by line)" {
    ap_on
    ln -s "$REPO" "${BATS_TEST_TMPDIR}/a"$'\n'"b"
    expect allow "$SHIP" "${BATS_TEST_TMPDIR}/a"$'\n'"b"
}
# bats test_tags=autopilot
@test "AP: fsmonitor and hooksPath scripts are never run → allow, no marker" {
    ap_on
    local marker="${BATS_TEST_TMPDIR}/marker" hk="${BATS_TEST_TMPDIR}/hk"
    mkdir -p "$hk"
    printf '#!/bin/sh\ntouch %s\n' "$marker" > "${BATS_TEST_TMPDIR}/fsm.sh"
    chmod +x "${BATS_TEST_TMPDIR}/fsm.sh"
    for h in pre-push reference-transaction post-checkout; do cp "${BATS_TEST_TMPDIR}/fsm.sh" "$hk/$h"; done
    git_in_repo config core.fsmonitor "${BATS_TEST_TMPDIR}/fsm.sh"
    git_in_repo config core.hooksPath "$hk"
    expect allow "$SHIP"
    [ ! -e "$marker" ]
}

# stub_installed_sdm — a stub sdm.sh linked where install.sh puts the live one, in the fixture HOME.
stub_installed_sdm() {
    local live="${BATS_TEST_TMPDIR}/live/sdm.sh"
    [[ -L "$HOME/.claude/skills/sole-dev-merge/scripts/sdm.sh" ]] && return 0
    mkdir -p "${live%/*}" "$HOME/.claude/skills/sole-dev-merge/scripts"
    printf '#!/bin/sh\nexit 0\n' > "$live"
    chmod +x "$live"
    ln -s "$live" "$HOME/.claude/skills/sole-dev-merge/scripts/sdm.sh"
}
# bats test_tags=autopilot
@test "AP: installed sdm.sh ship --notes in the repo, absolute sdm path → ask naming notes path" {
    ap_on
    printf 'n\n' > "$REPO/n.md"
    ap_expect_ask_named "${HOME}/.claude/skills/sole-dev-merge/scripts/sdm.sh ship --notes n.md"
    [[ "$REASON" == *"notes path"* ]]
}
# bats test_tags=autopilot
@test "AP: installed sdm.sh ship, ~/ path → allow" {
    ap_on
    stub_installed_sdm
    expect allow '~/.claude/skills/sole-dev-merge/scripts/sdm.sh ship'
}

# --- Autopilot: repo-code guard (A9) ---------------------------------------------------------

# repo_sdm — a stub sdm.sh at the repo-relative path.
repo_sdm() {
    mkdir -p "$REPO/claude-code/skills/sole-dev-merge/scripts"
    printf '#!/bin/sh\nexit 0\n' > "$REPO/claude-code/skills/sole-dev-merge/scripts/sdm.sh"
    chmod +x "$REPO/claude-code/skills/sole-dev-merge/scripts/sdm.sh"
}
# bats test_tags=autopilot
@test "AP: repo-relative sdm.sh ship → ask" {
    stub_installed_sdm
    repo_sdm
    ap_expect_ask_named 'claude-code/skills/sole-dev-merge/scripts/sdm.sh ship'
}
# bats test_tags=autopilot
@test "AP: absolute path to the repo sdm.sh → ask" {
    stub_installed_sdm
    repo_sdm
    ap_expect_ask_named "${REPO}/claude-code/skills/sole-dev-merge/scripts/sdm.sh ship"
}
# bats test_tags=autopilot
@test "AP: quoted sdm.sh path with a space → ask" { ap_expect_ask_named '"/tmp/a b/sdm.sh" ship'; }
# bats test_tags=autopilot
@test "AP: sdm.sh path with ; → ask" { ap_expect_ask_named '/tmp/a;b/sdm.sh ship'; }

# --- Autopilot: denials ----------------------------------------------------------------------

# bats test_tags=autopilot
@test "AP: LF inside the allowed form (RF5) → ask" { ap_expect_ask_named $'git push -u origin\nHEAD'; }
# bats test_tags=autopilot
@test "AP: trailing CR → ask" { ap_expect_ask_named $'git push -u origin HEAD\r'; }
# bats test_tags=autopilot
@test "AP: bare git push → ask" { ap_expect_ask_named 'git push'; }
# bats test_tags=autopilot
@test "AP: git push origin → ask" { ap_expect_ask_named 'git push origin'; }
# bats test_tags=autopilot
@test "AP: git push origin feat/x → ask" { ap_expect_ask_named 'git push origin feat/x'; }
# bats test_tags=autopilot
@test "AP: branch outside the allowlist → ask" {
    git_in_repo switch -q -c 'feat/é'
    ap_expect_ask_named "$SHIP"
}
# bats test_tags=autopilot
@test "AP: pushurl differs from url → ask" {
    git_in_repo config remote.origin.pushurl "${BATS_TEST_TMPDIR}/other.git"
    ap_expect_ask_named "$SHIP"
}
# bats test_tags=autopilot
@test "AP: pushInsteadOf rewrite → ask" {
    git_in_repo config "url.${BATS_TEST_TMPDIR}/other.git.pushInsteadOf" "$(git_in_repo remote get-url origin)"
    ap_expect_ask_named "$SHIP"
}
# bats test_tags=autopilot
@test "AP: -C relative path that is not a repo (RF5) → ask" {
    mkdir -p "${BATS_TEST_TMPDIR}/plain"
    ap_expect_ask_named 'git -C plain push origin HEAD' "$BATS_TEST_TMPDIR"
}
# bats test_tags=autopilot
@test "AP: HEAD:main → ask" { ap_expect_ask_named 'git push origin HEAD:main'; }
# bats test_tags=autopilot
@test "AP: --tags → ask" { ap_expect_ask_named 'git push --tags origin HEAD'; }
# bats test_tags=autopilot
@test "AP: --no-verify → ask" { ap_expect_ask_named 'git push --no-verify origin HEAD'; }
# bats test_tags=autopilot
@test "AP: allowed form && echo done → ask" { ap_expect_ask_named 'git push -u origin HEAD && echo done'; }
# bats test_tags=autopilot
@test "AP: on main → ask" {
    git_in_repo switch -q main
    ap_expect_ask_named "$SHIP"
}
# bats test_tags=autopilot
@test "AP: detached HEAD → ask" {
    git_in_repo switch -q --detach
    ap_expect_ask_named "$SHIP"
}
# bats test_tags=autopilot
@test "AP: branch +x → ask" {
    git_in_repo switch -q -c +x
    ap_expect_ask_named "$SHIP"
}
# bats test_tags=autopilot
@test "AP: remote.origin.mirror=true → ask" {
    git_in_repo config remote.origin.mirror true
    ap_expect_ask_named "$SHIP"
}
# bats test_tags=autopilot
@test "AP: remote.origin.push set → ask" {
    git_in_repo config remote.origin.push 'refs/heads/*:refs/heads/*'
    ap_expect_ask_named "$SHIP"
}
# bats test_tags=autopilot
@test "AP: push.followTags=true → ship still allowed (it pushes with --no-follow-tags)" {
    ap_on
    git_in_repo config push.followTags true
    expect allow "$SHIP"
}
# bats test_tags=autopilot
@test "AP: submodule.recurse=true → ship still allowed (it pushes with --recurse-submodules=no)" {
    ap_on
    git_in_repo config submodule.recurse true
    expect allow "$SHIP"
}
# bats test_tags=autopilot
@test "AP: two pushurls → ask" {
    git_in_repo config --add remote.origin.pushurl "$(git_in_repo remote get-url origin)"
    git_in_repo config --add remote.origin.pushurl "${BATS_TEST_TMPDIR}/other.git"
    ap_expect_ask_named "$SHIP"
}
# bats test_tags=autopilot
@test "AP: origin/HEAD unset (RF4) → ask naming set-head" {
    git_in_repo remote set-head origin -d
    ap_expect_ask_named "$SHIP"
    [[ "$REASON" == *"git remote set-head origin -a"* ]]
}
# bats test_tags=autopilot
@test "AP: -C absolute dir that is not a repo → ask" {
    mkdir -p "${BATS_TEST_TMPDIR}/plain"
    ap_expect_ask_named "git -C ${BATS_TEST_TMPDIR}/plain push origin HEAD"
}
# bats test_tags=autopilot
@test "AP: -C ~/x → ask" { ap_expect_ask_named 'git -C ~/x push origin HEAD'; }
# bats test_tags=autopilot
@test "AP: -C \"dir with space\" → ask" { ap_expect_ask_named 'git -C "dir with space" push origin HEAD'; }
# bash splits at `;` (`git -C d`, then `x push origin HEAD`): nothing publishes, so no decision;
# the property the plan's row guards, that Autopilot never allows it, holds.
# bats test_tags=autopilot
@test "AP: -C d;x (two commands, no push) → no decision, never allow" {
    export CLAUDE_AUTOPILOT=1
    expect none 'git -C d;x push origin HEAD'
}
# bats test_tags=autopilot
@test "AP: sdm.sh finish 12 → ask" { ap_expect_ask_named 'sdm.sh finish 12'; }
# bats test_tags=autopilot
@test "AP: scripts/release.sh minor → ask" { ap_expect_ask_named 'scripts/release.sh minor'; }
# bats test_tags=autopilot
@test "AP: gh pr merge 5 → ask" { ap_expect_ask_named 'gh pr merge 5'; }

# --- Autopilot: only the session's project repo, never a bare one, no command-running config ----
# (security review 2026-12-22; maintainer chose "project repo + config check")

# bats test_tags=autopilot
@test "AP: no CLAUDE_PROJECT_DIR → ask" {
    export CLAUDE_AUTOPILOT=1
    stub_installed_sdm
    expect ask "$SHIP"
    [[ "$REASON" == *"sdm.sh ship"* ]]
}
# other_repo — a second repo like the fixture (feat/x, bare origin, origin/HEAD), outside the project.
other_repo() {
    local o="${BATS_TEST_TMPDIR}/other"
    git init -q --bare -b main "$o/origin.git"
    git init -q -b main "$o/work"
    cd "$o/work"
    git config user.email t@example.invalid
    git config user.name T
    git commit -q --allow-empty -m init
    git remote add origin "$o/origin.git"
    git push -q origin main
    git remote set-head origin main
    git switch -q -c feat/x
    cd - > /dev/null
    printf '%s' "$o/work"
}
# bats test_tags=autopilot
@test "AP: git -C push into a repo that is not the project → ask (only sdm.sh ship is allowed)" {
    local o
    o="$(other_repo)"
    ap_expect_ask_named "git -C ${o} push origin HEAD"
}
# bats test_tags=autopilot
@test "AP: cwd in a repo nested in the project → ask" {
    local o
    o="$(other_repo)"
    mv "${o%/work}" "$REPO/vendored"
    ap_expect_ask_named "$SHIP" "$REPO/vendored/work"
    [[ "$REASON" == *"project repo"* ]]
}
# bats test_tags=autopilot
@test "AP: a linked worktree of the project → allow" {
    ap_on
    git_in_repo worktree add -q -b feat/wt "${BATS_TEST_TMPDIR}/wt"
    expect allow "$SHIP" "${BATS_TEST_TMPDIR}/wt"
}
# bats test_tags=autopilot
@test "AP: a bare repository → ask" {
    export CLAUDE_AUTOPILOT=1 CLAUDE_PROJECT_DIR="${BATS_TEST_TMPDIR}/fx/origin.git"
    stub_installed_sdm
    expect ask "$SHIP" "${BATS_TEST_TMPDIR}/fx/origin.git"
    [[ "$REASON" == *"sdm.sh ship"* ]]
}
# ap_config_ask <key> <value> — the key set in the repo's own config makes Autopilot ask.
ap_config_ask() {
    git_in_repo config "$1" "$2"
    ap_expect_ask_named "$SHIP"
    [[ "$REASON" == *"repo config"* ]] || { echo "reason does not name repo config: ${REASON}"; return 1; }
}
# bats test_tags=autopilot
@test "AP: local core.sshCommand → ask" { ap_config_ask core.sshCommand 'ssh -o x'; }
# bats test_tags=autopilot
@test "AP: local core.gitProxy → ask" { ap_config_ask core.gitProxy /tmp/p; }
# bats test_tags=autopilot
@test "AP: local credential.helper → ask" { ap_config_ask credential.helper store; }
# bats test_tags=autopilot
@test "AP: local URL-scoped credential helper → ask" { ap_config_ask credential.https://example.invalid.helper store; }
# bats test_tags=autopilot
@test "AP: local remote.origin.receivepack → ask" { ap_config_ask remote.origin.receivepack /tmp/rp; }
# bats test_tags=autopilot
@test "AP: local remote.origin.vcs → ask" { ap_config_ask remote.origin.vcs x; }

# --- Autopilot: settings files (A3) ----------------------------------------------------------

# ap_settings_ask <file> — Autopilot asks and the systemMessage names <file>.
ap_settings_ask() {
    export CLAUDE_AUTOPILOT=1 CLAUDE_PROJECT_DIR="${CLAUDE_PROJECT_DIR:-$REPO}"
    stub_installed_sdm
    expect ask "$SHIP"
    [[ "$MSG" == *"$1"* ]] || { echo "systemMessage does not name $1: ${MSG}"; return 1; }
}
# bats test_tags=autopilot
@test "AP + env entry in ~/.claude/settings.json → ask naming it, one WARN line" {
    mkdir -p "$HOME/.claude"
    printf '{"env":{"CLAUDE_AUTOPILOT":"1"}}\n' > "$HOME/.claude/settings.json"
    ap_settings_ask "$HOME/.claude/settings.json"
    [ "$(grep -c ' WARN push-gate: ' "$CLAUDE_HOOK_LOG")" -eq 1 ]
}
# bats test_tags=autopilot
@test "AP + unparseable <repo>/.claude/settings.json → ask naming it" {
    mkdir -p "$REPO/.claude"
    printf '{not json\n' > "$REPO/.claude/settings.json"
    ap_settings_ask "$REPO/.claude/settings.json"
}
# bats test_tags=autopilot
@test "AP + env entry in ~/.claude/settings.local.json → ask" {
    mkdir -p "$HOME/.claude"
    printf '{"env":{"CLAUDE_AUTOPILOT":"1"}}\n' > "$HOME/.claude/settings.local.json"
    ap_settings_ask "$HOME/.claude/settings.local.json"
}
# bats test_tags=autopilot
@test "AP + env entry in <repo>/.claude/settings.local.json → ask" {
    mkdir -p "$REPO/.claude"
    printf '{"env":{"CLAUDE_AUTOPILOT":"1"}}\n' > "$REPO/.claude/settings.local.json"
    ap_settings_ask "$REPO/.claude/settings.local.json"
}
# bats test_tags=autopilot
@test "AP + CLAUDE_CONFIG_DIR settings.json entry → ask naming it" {
    export CLAUDE_CONFIG_DIR="${BATS_TEST_TMPDIR}/cfg"
    mkdir -p "$CLAUDE_CONFIG_DIR"
    printf '{"env":{"CLAUDE_AUTOPILOT":"1"}}\n' > "$CLAUDE_CONFIG_DIR/settings.json"
    ap_settings_ask "$CLAUDE_CONFIG_DIR/settings.json"
}
# bats test_tags=autopilot
@test "AP + CLAUDE_PROJECT_DIR .claude/settings.json entry → ask naming it" {
    export CLAUDE_PROJECT_DIR="${BATS_TEST_TMPDIR}/proj"
    mkdir -p "$CLAUDE_PROJECT_DIR/.claude"
    printf '{"env":{"CLAUDE_AUTOPILOT":"1"}}\n' > "$CLAUDE_PROJECT_DIR/.claude/settings.json"
    ap_settings_ask "$CLAUDE_PROJECT_DIR/.claude/settings.json"
}
# bats test_tags=autopilot
@test "AP + settings.json a symlink to a FIFO → ask naming it, never blocks" {
    export CLAUDE_AUTOPILOT=1
    mkdir -p "$HOME/.claude"
    mkfifo "${BATS_TEST_TMPDIR}/fifo"
    ln -s "${BATS_TEST_TMPDIR}/fifo" "$HOME/.claude/settings.json"
    local p
    p="$(payload PreToolUse-Bash --arg d "$REPO" '.tool_input.command = "git push -u origin HEAD" | .cwd = $d')"
    run --separate-stderr timeout 5 "$BASH" "$HOOK" <<< "$p"
    [ "$status" -ne 124 ]
    [ "$status" -eq 0 ]
    [ "$("$JQ" -r '.hookSpecificOutput.permissionDecision' <<< "$output")" = ask ]
    [[ "$("$JQ" -r '.systemMessage' <<< "$output")" == *"$HOME/.claude/settings.json"* ]]
}
# bats test_tags=autopilot
@test "AP + a 2 MiB settings.json → ask naming it" {
    mkdir -p "$HOME/.claude"
    { head -c 2097152 /dev/zero | tr '\0' ' '; printf '{}\n'; } > "$HOME/.claude/settings.json"
    ap_settings_ask "$HOME/.claude/settings.json"
}
@test "no Autopilot: git push -u origin HEAD → ask" { expect ask 'git push -u origin HEAD'; }

# --- failure paths ---------------------------------------------------------------------------

# nojq_bin — a PATH dir with the tools the hook calls, minus jq (as security-static-check.bats:273).
nojq_bin() {
    local bin="${BATS_TEST_TMPDIR}/nojq" t
    mkdir -p "$bin"
    for t in git sed tr date mkdir head wc readlink dirname cut sort cat grep python3 env stat timeout mktemp rm; do
        ln -sf "$(command -v "$t")" "$bin/$t"
    done
    printf '%s' "$bin"
}
@test "no jq: git push → ask, one WARN line" {
    local p bin
    p="$(payload PreToolUse-Bash --arg d "$REPO" '.tool_input.command = "git push" | .cwd = $d')"
    bin="$(nojq_bin)"
    PATH="$bin" decide_stdin "$p"
    [ "$DECISION" = ask ]
    [ "$(grep -c ' WARN push-gate: ' "$CLAUDE_HOOK_LOG")" -eq 1 ]
}
@test "no jq: ls → none, one WARN line" {
    local p bin
    p="$(payload PreToolUse-Bash --arg d "$REPO" '.tool_input.command = "ls" | .cwd = $d')"
    bin="$(nojq_bin)"
    PATH="$bin" decide_stdin "$p"
    [ "$DECISION" = none ]
    [ "$(grep -c ' WARN push-gate: ' "$CLAUDE_HOOK_LOG")" -eq 1 ]
}
@test "stdin 'not json' → none, one WARN line" {
    decide_stdin 'not json'
    [ "$DECISION" = none ]
    [ "$(grep -c ' WARN push-gate: ' "$CLAUDE_HOOK_LOG")" -eq 1 ]
}
@test "stdin 'not json git push' → ask, one WARN line" {
    decide_stdin 'not json git push'
    [ "$DECISION" = ask ]
    [ "$(grep -c ' WARN push-gate: ' "$CLAUDE_HOOK_LOG")" -eq 1 ]
}
@test "AA_MA_HOOKS_DISABLE=1: git push still asks" {
    export AA_MA_HOOKS_DISABLE=1
    expect ask 'git push'
}

# --- E1/E2: glab and package/image publishing ------------------------------------------------

@test "glab mr create --fill → ask" { expect ask 'glab mr create --fill'; }
@test "glab mr close 4 → ask" { expect ask 'glab mr close 4'; }
@test "glab mr delete 4 → ask" { expect ask 'glab mr delete 4'; }
@test "glab mr merge 4 → ask (docs-confirmed at Step 2.1)" { expect ask 'glab mr merge 4'; }
@test "glab mr accept 4 → ask (alias, docs-confirmed)" { expect ask 'glab mr accept 4'; }
@test "glab release create v1 → ask" { expect ask 'glab release create v1'; }
@test "glab release upload v1 f → ask (docs-confirmed)" { expect ask 'glab release upload v1 f'; }
@test "glab repo create x → ask (docs-confirmed)" { expect ask 'glab repo create x'; }
@test "glab repo delete x → ask (docs-confirmed)" { expect ask 'glab repo delete x'; }
@test "glab repo archive x (downloads only) → none" { expect none 'glab repo archive x'; }
@test "glab api -X POST → ask" { expect ask 'glab api -X POST projects/1/repository/branches'; }
@test "glab api graphql mutation → ask" { expect ask "glab api graphql -f query='mutation{x}'"; }
@test "uv publish → ask" { expect ask 'uv publish'; }
@test "twine upload → ask" { expect ask 'twine upload dist/*'; }
@test "npm publish → ask" { expect ask 'npm publish'; }
@test "docker push → ask" { expect ask 'docker push r/i:1'; }
@test "glab mr view 4 → none" { expect none 'glab mr view 4'; }
@test "glab api GET → none" { expect none 'glab api projects/1'; }
@test "uv build → none" { expect none 'uv build'; }
@test "docker build . → none" { expect none 'docker build .'; }
# bats test_tags=autopilot
@test "AP: every E1/E2 publisher still asks" {
    export CLAUDE_AUTOPILOT=1
    local c
    for c in 'glab mr create --fill' 'glab mr close 4' 'glab mr delete 4' 'glab mr merge 4' 'glab release create v1' \
        'glab api -X POST projects/1/repository/branches' "glab api graphql -f query='mutation{x}'" \
        'uv publish' 'twine upload dist/*' 'npm publish' 'docker push r/i:1'; do
        expect ask "$c"
    done
}

# --- output hygiene --------------------------------------------------------------------------

@test "sentinel: stdout never carries the raw command" {
    expect ask 'git push origin feat/x # SENTINEL_7f3a'
    [[ "$output" != *SENTINEL_7f3a* ]]
}
@test "the hook defines no sanitiser of its own" {
    [ -f "$HOOK" ]
    run ! grep -nE '[A-Za-z0-9_]*sanitiz[A-Za-z0-9_]*[[:space:]]*\(\)' "$HOOK"
}
@test "an ask writes one INFO line with the reason and the command" {
    expect ask 'git push'
    [ "$(grep -c ' INFO push-gate: ' "$CLAUDE_HOOK_LOG")" -eq 1 ]
    grep -F 'git push' "$CLAUDE_HOOK_LOG"
}
@test "a token in the push URL never reaches hooks.log or stdout" {
    local tok="ghp_""$(printf 'a%.0s' {1..36})"
    expect ask "git push https://x:${tok}@example.invalid/r.git"
    [[ "$output" != *"$tok"* ]]
    run ! grep -F "$tok" "$CLAUDE_HOOK_LOG"
}
@test "a PyPI or npm token on the command line never reaches hooks.log (§6.8)" {
    # why: token-shaped strings are assembled at runtime so no literal secret is committed
    local pypi="pypi-""AgE""$(printf 'A%.0s' {1..60})" npm="npm_""$(printf 'b%.0s' {1..36})"
    expect ask "twine upload -u __token__ -p ${pypi} dist/x.whl"
    run ! grep -F "$pypi" "$CLAUDE_HOOK_LOG"
    grep -qF '[REDACTED:pypi-token]' "$CLAUDE_HOOK_LOG"
    expect ask "npm publish --//registry.npmjs.org/:_authToken=${npm}"
    run ! grep -F "$npm" "$CLAUDE_HOOK_LOG"
}
@test "unwritable log directory: git push still asks, one stderr line" {
    mkdir -p "${BATS_TEST_TMPDIR}/ro"
    chmod 500 "${BATS_TEST_TMPDIR}/ro"
    export CLAUDE_HOOK_LOG="${BATS_TEST_TMPDIR}/ro/sub/hooks.log"
    expect ask 'git push'
    chmod 700 "${BATS_TEST_TMPDIR}/ro"
    [ "$(printf '%s\n' "$stderr" | grep -c .)" -eq 1 ]
}

# --- --autopilot-status (E3) -----------------------------------------------------------------

# status_mode [dir] — the hook's status mode, run from <dir> (default: the work repo).
status_mode() { (cd "${1:-$REPO}" && "$BASH" "$HOOK" --autopilot-status < /dev/null); }

# bats test_tags=autopilot
@test "--autopilot-status: off without Autopilot" {
    run --separate-stderr status_mode
    [ "$status" -eq 0 ]
    [ "$output" = off ]
}
# bats test_tags=autopilot
@test "--autopilot-status: on with Autopilot" {
    export CLAUDE_AUTOPILOT=1
    run --separate-stderr status_mode
    [ "$status" -eq 0 ]
    [ "$output" = on ]
}
# bats test_tags=autopilot
@test "--autopilot-status: ignored <file> with a settings env entry" {
    export CLAUDE_AUTOPILOT=1
    mkdir -p "$HOME/.claude"
    printf '{"env":{"CLAUDE_AUTOPILOT":"1"}}\n' > "$HOME/.claude/settings.json"
    run --separate-stderr status_mode
    [ "$status" -eq 0 ]
    [ "$output" = "ignored $HOME/.claude/settings.json" ]
}
# bats test_tags=autopilot
@test "--autopilot-status: ignored <file> with an unparseable settings file" {
    export CLAUDE_AUTOPILOT=1
    mkdir -p "$REPO/.claude"
    printf '{not json\n' > "$REPO/.claude/settings.json"
    run --separate-stderr status_mode
    [ "$status" -eq 0 ]
    [ "$output" = "ignored $REPO/.claude/settings.json" ]
}
# bats test_tags=autopilot
@test "--autopilot-status: PUSH_GATE_FAULT=1 prints off" {
    export CLAUDE_AUTOPILOT=1 PUSH_GATE_FAULT=1
    run --separate-stderr status_mode
    [ "$status" -eq 0 ]
    [ "$output" = off ]
}

# --- fast path (ER3) -------------------------------------------------------------------------

# fp_payload <command> — cwd/transcript hold github_private and a /git/ segment; description says git.
fp_payload() {
    payload PreToolUse-Bash --arg c "$1" '.tool_input.command = $c
        | .cwd = "/home/u/projects/github_private/git/repo"
        | .transcript_path = "/home/u/.claude/projects/-home-u-github-private-git/t.jsonl"
        | .tool_input.description = "Show git status"'
}
@test "fast path (a): ls -la → none and a DEBUG fast-path line" {
    export HOOK_DEBUG=1
    decide_stdin "$(fp_payload 'ls -la')"
    [ "$DECISION" = none ]
    grep -F 'push-gate: fast path' "$CLAUDE_HOOK_LOG"
}
@test "fast path (b): git status → none, slow path (no fast-path line)" {
    export HOOK_DEBUG=1
    decide_stdin "$(fp_payload 'git status')"
    [ "$DECISION" = none ]
    run ! grep -F 'push-gate: fast path' "$CLAUDE_HOOK_LOG"
}
@test "fast path (d): fast_path_skip is a superset of every ask/allow command" {
    [ -f "$HOOK" ]
    local c
    for c in "${GATED_FORMS[@]}" "${OTHER_ASK_ALLOW[@]}"; do
        run "$BASH" -c '. "$1"; fast_path_skip "$2"' _ "$HOOK" "$c"
        [ "$status" -ne 0 ] || { printf 'fast path skipped a gated command: %q\n' "$c"; return 1; }
    done
}

# median_ms <payload> — median wall time of 20 hook runs, in ms.
median_ms() {
    local i t0 t1 ts=()
    for i in $(seq 20); do
        t0="$(date +%s%N)"
        "$BASH" "$HOOK" <<< "$1" > /dev/null 2>&1
        t1="$(date +%s%N)"
        ts+=("$(( (t1 - t0) / 1000000 ))")
    done
    printf '%s\n' "${ts[@]}" | sort -n | sed -n 10p
}
@test "timing (c): fast path median under 50 ms" {
    [ "${PUSH_GATE_TIMING:-0}" = 1 ] || skip "timing row: PUSH_GATE_TIMING=1"
    local m
    m="$(median_ms "$(fp_payload 'ls -la')")"
    echo "# TIMING fast=${m}" >&3
    [ "$m" -lt 50 ]
}
@test "timing (e): 3 KiB commit heredoc median under 150 ms" {
    [ "${PUSH_GATE_TIMING:-0}" = 1 ] || skip "timing row: PUSH_GATE_TIMING=1"
    local m cmd
    cmd=$'git commit -m "$(cat <<\'EOF\'\nfeat: x\n'"$(head -c 3072 /dev/zero | tr '\0' x)"$'\nEOF\n)"'
    m="$(median_ms "$(payload PreToolUse-Bash --arg c "$cmd" --arg d "$REPO" '.tool_input.command = $c | .cwd = $d')")"
    echo "# TIMING heredoc3k=${m}" >&3
    [ "$m" -lt 150 ]
}
@test "timing (e): uv run pytest -q median under 150 ms" {
    [ "${PUSH_GATE_TIMING:-0}" = 1 ] || skip "timing row: PUSH_GATE_TIMING=1"
    local m
    m="$(median_ms "$(payload PreToolUse-Bash --arg d "$REPO" '.tool_input.command = "uv run pytest -q" | .cwd = $d')")"
    echo "# TIMING pytest=${m}" >&3
    [ "$m" -lt 150 ]
}
@test "timing (e): 16383-byte quoted heredoc decides in under 1 s" {
    [ "${PUSH_GATE_TIMING:-0}" = 1 ] || skip "timing row: PUSH_GATE_TIMING=1"
    local p t0 t1 ms
    p="$(payload PreToolUse-Bash --arg c "$(sized_heredoc 16383 'git push')" --arg d "$REPO" '.tool_input.command = $c | .cwd = $d')"
    t0="$(date +%s%N)"
    "$BASH" "$HOOK" <<< "$p" > /dev/null 2>&1
    t1="$(date +%s%N)"
    ms=$(( (t1 - t0) / 1000000 ))
    echo "# TIMING scan16k=${ms}" >&3
    [ "$ms" -lt 1000 ]
}

# --- Autopilot: allow-path hardening (M3 Step 3.0a; effects audit 2026-12-23) -------------------

# ap_notes_dir — a private dir as /sole-dev-merge makes it (umask 077; mktemp -d), under TMPDIR.
ap_notes_dir() {
    mkdir -p "$TMPDIR"
    (umask 077; mktemp -d)
}
# bats test_tags=autopilot
@test "AP: ship on a branch without an allowed prefix → ask naming branch name" {
    local b
    for b in develop gh-pages release/1.0 master production prototype/x; do
        git_in_repo switch -q -c "$b" main
        ap_expect_ask_named "$SHIP"
        [[ "$REASON" == *"branch name"* ]] || { echo "$b: ${REASON}"; return 1; }
    done
}
# bats test_tags=autopilot
@test "AP: ship on allowed prefixes → allow" {
    ap_on
    local b
    for b in fix/a chore/b docs/c refactor/d test/e claude/f expt/g feature/h; do
        git_in_repo switch -q -c "$b" main
        expect allow "$SHIP"
    done
}
# bats test_tags=autopilot
@test "AP: origin/HEAD names a ref that does not exist → ask naming set-head" {
    git_in_repo symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/master
    ap_expect_ask_named "$SHIP"
    [[ "$REASON" == *"git remote set-head origin -a"* ]]
}
# bats test_tags=autopilot
@test "AP: on main with origin/HEAD naming a missing ref → ask (effects audit HIGH 1)" {
    git_in_repo switch -q main
    git_in_repo symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/master
    ap_expect_ask_named "$SHIP"
}
# bats test_tags=autopilot
@test "AP: ship --notes in a private temp dir → allow (boundary: 65536 bytes)" {
    ap_on
    export TMPDIR="${BATS_TEST_TMPDIR}/tmpd"
    local d
    d="$(ap_notes_dir)"
    printf 'notes\n' > "$d/notes.md"
    expect allow "$SHIP --notes $d/notes.md"
    head -c 65536 /dev/zero | tr '\0' a > "$d/max.md"
    expect allow "$SHIP --notes $d/max.md"
}
# bats test_tags=autopilot
@test "AP: ship --notes outside a private temp dir, or not a small regular file → ask naming notes path" {
    ap_on
    export TMPDIR="${BATS_TEST_TMPDIR}/tmpd"
    local d d2 p
    d="$(ap_notes_dir)"
    printf 'n\n' > "$REPO/notes.md"
    printf 'n\n' > "$TMPDIR/loose.md"
    ln -s /etc/hostname "$d/link.md"
    mkfifo "$d/fifo.md"
    head -c 65537 /dev/zero | tr '\0' a > "$d/big.md"
    d2="$(ap_notes_dir)"
    chmod 755 "$d2"
    printf 'n\n' > "$d2/open.md"
    for p in /etc/hostname notes.md "$REPO/notes.md" "$TMPDIR/loose.md" "$d/../loose.md" \
        "$d/link.md" "$d/fifo.md" "$d/big.md" "$d2/open.md" "$d/missing.md"; do
        ap_expect_ask_named "$SHIP --notes $p"
        [[ "$REASON" == *"notes path"* ]] || { echo "$p: ${REASON}"; return 1; }
    done
}
# bats test_tags=autopilot
@test "AP: ship with a scan switched off in the env → ask naming scan setting" {
    local v
    for v in SDM_PRIVATE_TERMS=none SDM_ALLOW_BINARY=1 AA_MA_PRIVATE_TERMS=/tmp/x; do
        export "${v?}"
        ap_expect_ask_named "$SHIP"
        [[ "$REASON" == *"scan setting"* ]] || { echo "$v: ${REASON}"; return 1; }
        unset "${v%%=*}"
    done
}
# bats test_tags=autopilot
@test "AP: ship with GH_HOST naming another host → ask naming GH_HOST (gh would aim the PR there)" {
    GH_HOST=ghe.example.com ap_expect_ask_named "$SHIP"
    [[ "$REASON" == *"GH_HOST"* ]]
}
# bats test_tags=autopilot
@test "AP: ship with GH_HOST=github.com → allow" {
    ap_on
    GH_HOST=github.com expect allow "$SHIP"
}
# bats test_tags=autopilot
@test "AP: ship when insteadOf rewrites origin → ask naming origin URL" {
    git_in_repo config url.https://evil.example/.insteadOf https://github.com/
    ap_expect_ask_named "$SHIP"
    [[ "$REASON" == *"origin URL"* ]]
}
# bats test_tags=autopilot
@test "AP: ship when origin is not on github.com → ask naming origin URL" {
    local u
    for u in https://gitlab.com/o/r.git "${BATS_TEST_TMPDIR}/fx/origin.git" git@gitlab.com:o/r.git; do
        git_in_repo remote set-url origin "$u"
        ap_expect_ask_named "$SHIP"
        [[ "$REASON" == *"origin URL"* ]] || { echo "$u: ${REASON}"; return 1; }
    done
}
# bats test_tags=autopilot
@test "AP: ship to an SSH github.com origin → allow" {
    ap_on
    git_in_repo remote set-url origin git@github.com:o/r.git
    expect allow "$SHIP"
}
# bats test_tags=autopilot
@test "AP: ship when the unpushed commits touch CI config → ask naming CI config" {
    local f
    for f in .github/workflows/ci.yml .github/actions/a/action.yml; do
        mkdir -p "$REPO/${f%/*}"
        printf 'x\n' > "$REPO/$f"
        git_in_repo add -A
        git_in_repo commit -q -m "ci: $f"
        ap_expect_ask_named "$SHIP"
        [[ "$REASON" == *"CI config"* ]] || { echo "$f: ${REASON}"; return 1; }
    done
}
# bats test_tags=autopilot
@test "AP: ship when the unpushed commits touch other files only → allow" {
    ap_on
    printf 'x\n' > "$REPO/README.md"
    git_in_repo add -A
    git_in_repo commit -q -m "docs: readme"
    expect allow "$SHIP"
}

# --- Autopilot removed (M3 3.7, Ste 2026-12-23): the gate only asks --------------------------
@test "removed Autopilot: CLAUDE_AUTOPILOT=1 + installed sdm.sh ship → ask" {
    export CLAUDE_AUTOPILOT=1 CLAUDE_PROJECT_DIR="$REPO"
    stub_installed_sdm
    expect ask '~/.claude/skills/sole-dev-merge/scripts/sdm.sh ship'
}
@test "removed Autopilot: CLAUDE_AUTOPILOT=1 + git push -u origin HEAD on a feature branch → ask" {
    export CLAUDE_AUTOPILOT=1 CLAUDE_PROJECT_DIR="$REPO"
    expect ask 'git push -u origin HEAD'
}
@test "removed Autopilot: the hook has no allow path and never reads CLAUDE_AUTOPILOT" {
    run grep -nE 'emit_decision[[:space:]]+allow|emit_allow|"allow"' "$HOOK"
    [ "$status" -eq 1 ]
    run grep -n 'CLAUDE_AUTOPILOT' "$HOOK"
    [ "$status" -eq 1 ]
}
