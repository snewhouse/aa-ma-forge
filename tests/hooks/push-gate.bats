#!/usr/bin/env bats
# push-gate.bats — the Step 2.1 matrix for claude-code/hooks/push-gate.sh (push-gate M2).
#
# One @test per row. `expect <none|ask> <command> [cwd]` builds a PreToolUse(Bash) payload from
# the captured fixture, runs the hook, and fails unless it exits 0 and prints nothing or exactly
# one JSON object. The Autopilot rows went with Autopilot (M3 3.7, 2026-12-23).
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

# decide_stdin <stdin> — run the hook; set DECISION (none, or the decision printed) and REASON.
decide_stdin() {
    run --separate-stderr "$BASH" "$HOOK" <<< "$1"
    [ "$status" -eq 0 ] || { echo "hook exit ${status}; stderr: ${stderr}"; return 1; }
    DECISION=none REASON=''
    [ -n "$output" ] || return 0
    [ "$(printf '%s' "$output" | "$JQ" -s 'length' 2>/dev/null)" = 1 ] \
        || { echo "stdout is not exactly one JSON object: ${output}"; return 1; }
    DECISION="$("$JQ" -r '.hookSpecificOutput.permissionDecision // "invalid"' <<< "$output")"
    REASON="$("$JQ" -r '.hookSpecificOutput.permissionDecisionReason // ""' <<< "$output")"
}

# decide <command> [cwd] — the fixture payload with this command and cwd (default: the work repo).
decide() {
    local p
    p="$(payload PreToolUse-Bash --arg c "$1" --arg d "${2:-$REPO}" '.tool_input.command = $c | .cwd = $d')"
    decide_stdin "$p"
}

# expect <none|ask> <command> [cwd]
expect() {
    local want="$1"
    shift
    decide "$@"
    [ "$DECISION" = "$want" ] || {
        printf 'want %s, got %s for: %q\nstdout: %s\nstderr: %s\n' "$want" "$DECISION" "$1" "$output" "$stderr"
        return 1
    }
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
# One jq call returns the cwd by byte length: a miscount moves bytes between cwd and command, and
# the alias is then not found (the rows that covered this went with Autopilot; 3.8 review).
@test "repo alias in a non-ASCII cwd → ask (cwd split by bytes)" {
    git_in_repo config alias.pu push
    ln -s "$REPO" "${BATS_TEST_TMPDIR}/wörk-é"
    expect ask 'git pu' "${BATS_TEST_TMPDIR}/wörk-é"
}
@test "repo alias in a cwd holding a newline → ask (split by length, not by line)" {
    git_in_repo config alias.pu push
    ln -s "$REPO" "${BATS_TEST_TMPDIR}/a"$'\n'"b"
    expect ask 'git pu' "${BATS_TEST_TMPDIR}/a"$'\n'"b"
}
@test "repo alias reached through git -C <dir> → ask" {
    git_in_repo config alias.pu push
    expect ask "git -C ${REPO} pu" "$BATS_TEST_TMPDIR"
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

# stub_installed_sdm — a stub sdm.sh linked where install.sh puts the live one, in the fixture HOME.
stub_installed_sdm() {
    local live="${BATS_TEST_TMPDIR}/live/sdm.sh"
    mkdir -p "${live%/*}" "$HOME/.claude/skills/sole-dev-merge/scripts"
    printf '#!/bin/sh\nexit 0\n' > "$live"
    chmod +x "$live"
    ln -s "$live" "$HOME/.claude/skills/sole-dev-merge/scripts/sdm.sh"
}

@test "git push -u origin HEAD → ask" { expect ask 'git push -u origin HEAD'; }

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
