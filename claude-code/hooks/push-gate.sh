#!/usr/bin/env bash
# Event: PreToolUse(Bash)
# Mode: Blocking (asks via JSON; never exits 2)
# Exit: 0 always; the decision is the JSON
# Fail-open: a crash or the 5 s registration timeout leaves no decision (the residue of a killed run is backed by soft_deny Bash(git push:*)); AA_MA_HOOKS_DISABLE is ignored; not caught: see below
#
# push-gate.sh — asks before any command that publishes: a git push (or a push alias), the dashed
# git-push, sdm.sh ship|finish, release.sh, the gh and glab subcommands that change a remote,
# uv publish, twine upload, npm publish and docker push. In an Autopilot session
# (CLAUDE_AUTOPILOT=1 in the hook's environment) it allows only the installed `sdm.sh ship` on a
# feature branch (that route scans what it publishes); a plain git push, merges and releases ask.
# Design: docs/superpowers/specs/2026-12-21-push-gate-design.md; plan: .claude/dev/active/push-gate/.
# `push-gate.sh --autopilot-status` prints on | off | ignored <settings-file> for session start.
#
# Not caught (decision 1: the gate stops accidents, not a determined user):
#   gh/glab aliases and extensions; scripts not named here; command names split by quotes or
#   backslashes (`git "push"`, `g''it push`, `g\it push`); an installed live-worktree sdm.sh
#   edited in place; `env` from --settings or managed settings; gh pr create|review|ready;
#   docker buildx build --push, docker image push, cargo|pnpm|poetry publish (TODOS P3);
#   GIT_CONFIG_*/GIT_DIR injected into the Bash tool but not this hook, and config from
#   include.path/includeIf; CLAUDE_AUTOPILOT set in a settings file and then removed (V2);
#   a branch switch between this check and git's push (V3); a repo-local alias used after
#   `cd X &&` (read in the payload cwd, not X); a viewer-listed program made to run a script in a
#   way the list did not foresee; on an Autopilot allow, the project repo's own push hooks
#   (core.hooksPath, pre-push) still run; hooks.log lines have control characters replaced and
#   secrets masked, but bidi characters are not removed.
#   Quoting crafted to mislead the scanner, e.g. a comment with a lone `"` before a quoted -C
#   value naming a git built-in (stop rule, docs/lessons.md L-060; TODOS lists each case);
#   git subtree push, git lfs push and podman push (rare in ordinary work; M2 §6.8).

# Error model (V1): predicates return 0 (yes), 1 (no) or 2 (could not tell) and every fallible step
# ends `|| return 2` or `|| rc=$?`, so each call below sits in an `||` on purpose and the status is
# read explicitly; the EXIT trap turns any other failure into the internal-error ask. Exception:
# the Autopilot predicates (autopilot_form, git_rules_ok) turn a failed read into 1 with
# PG_AP_RULE naming it, so the result is an ask that says which rule blocked the allow.
# shellcheck disable=SC2310  # why: set -e off inside these calls is the design; the status is the answer
# The cap above which stripping is skipped. The scan is quadratic: ER5's bare loop took 0.28 s at
# 16 KiB, but the hook's worst case at the cap is ~1 s (16 KiB of quoted strings or # lines, M2
# §6.6), and doubling the cap roughly quadruples it; it must stay well under the 5 s timeout.
PUSH_GATE_CAP=16384

# fast_path_skip <command> — rc 0 when the command text holds none of the fast-path words as a
# whole word, so no gated form can be present; rc 1 sends it to the slow path. A superset of the
# gated matcher (same boundaries, looser: `uv.lock` takes the slow path). A command holding a
# backslash-newline always takes the slow path: bash joins those lines except in comments, single
# quotes and quoted heredoc bodies (`g\<newline>it push` is `git push`), and only the scanner tracks those.
fast_path_skip() {
    local re='(^|[^A-Za-z0-9_])(git|gh|glab|uv|twine|npm|docker|sdm\.sh|release\.sh)([^A-Za-z0-9_]|$)'
    local raw="${1-}"
    [[ $raw == *\\$'\n'* ]] && return 1
    if [[ $raw =~ $re ]]; then
        return 1
    fi
    return 0
}

# strip_literals <text> — prints "<ns> <nj> <u>\n<stripped><joined><literals>". <stripped> is the
# text (comments kept: a comment only stops quote and heredoc parsing) with quoted strings holding no unescaped $ or backtick, quoted-delimiter heredoc
# bodies and Claude Code's commit-message form removed (a removed string becomes `_`, so `g''it`
# never joins into `git`); <joined> is the whole text with backslash-newline removed only where
# bash removes it (outside comments, '…' strings and quoted heredoc bodies); both are joined
# that way. <literals> is the removed text, one per line; <ns> and <nj> are byte lengths. An
# unterminated quote or heredoc sets <u> to 1 and prints the text unchanged as <stripped>, the text
# with every backslash-newline removed as <joined>, and no literals.
# ponytail: a left-to-right scan with bash's quoting rules, not a bash parser; anything it does
# not recognise stays in the stripped text, where it can only cause an ask.
strip_literals() {
    local t="${1-}" out='' lit='' jn='' jc c rest body content delim dq_has q k esc_end=-1
    local i=0 n=${#t} dash pend=0 line want j
    local -a hd_delim=() hd_quoted=() hd_dash=()
    if [[ ${PUSH_GATE_FAULT:-} == subst ]]; then
        false || return 2
    fi
    while (( i < n )); do
        c=${t:i:1}
        case $c in
            \\)
                if [[ ${t:i+1:1} != $'\n' ]]; then
                    out+=${t:i:2}
                    jn+=${t:i:2}
                    esc_end=${#jn}
                fi
                i=$((i + 2))
                ;;
            '$')
                if [[ ${t:i+1:1} == '$' ]]; then
                    # $$ is the PID, one token as bash reads it: a quote after it is plain, not $'…'.
                    out+='$$'
                    jn+='$$'
                    i=$((i + 2))
                elif [[ ${t:i+1:1} == \' ]]; then
                    # ANSI-C $'…': a backslash escapes the next character, so \' does not end it.
                    k=$((i + 2))
                    while (( k < n )) && [[ ${t:k:1} != \' ]]; do
                        if [[ ${t:k:1} == \\ ]]; then k=$((k + 2)); else k=$((k + 1)); fi
                    done
                    if (( k >= n )); then
                        pg_unterminated "$t"
                        return 0
                    fi
                    lit+=$'\n'${t:i+2:k-i-2}
                    out+=_
                    jn+=${t:i:k-i+1}
                    i=$((k + 1))
                else
                    out+=$c
                    jn+=$c
                    i=$((i + 1))
                fi
                ;;
            \')
                rest=${t:i+1}
                if [[ $rest != *\'* ]]; then
                    pg_unterminated "$t"
                    return 0
                fi
                body=${rest%%\'*}
                lit+=$'\n'$body
                out+=_
                jn+=${t:i:2+${#body}}
                i=$((i + 2 + ${#body}))
                ;;
            \")
                content='' jc='' dq_has=0
                k=$((i + 1))
                while :; do
                    if (( k >= n )); then
                        pg_unterminated "$t"
                        return 0
                    fi
                    q=${t:k:1}
                    if [[ $q == '"' ]]; then
                        break
                    elif [[ $q == \\ ]]; then
                        if [[ ${t:k+1:1} != $'\n' ]]; then
                            content+=${t:k:2}
                            jc+=${t:k:2}
                        fi
                        k=$((k + 2))
                    elif [[ $q == '$' && ${t:k:300} =~ ^\$\(cat\ \<\<\'([A-Za-z0-9_]+)\'$'\n' ]]; then
                        delim=${BASH_REMATCH[1]}
                        j=$((k + ${#BASH_REMATCH[0]}))
                        rest=${t:j}
                        if [[ $rest == "$delim"$'\n)'* || $rest == "$delim)"* ]]; then
                            body=''
                        elif [[ $rest == *$'\n'"$delim"$'\n)'* || $rest == *$'\n'"$delim)"* ]]; then
                            body=${rest%%$'\n'"$delim"[$'\n)']*}
                            body+=$'\n'
                        else
                            dq_has=1
                            content+=$q
                            jc+=$q
                            k=$((k + 1))
                            continue
                        fi
                        lit+=$'\n'$body
                        rest=${rest:${#body}}
                        rest=${rest#"$delim"}
                        rest=${rest#$'\n'}
                        jc+=${t:k:n-${#rest}+1-k}
                        k=$((n - ${#rest} + 1))
                    else
                        [[ $q == '$' || $q == '`' ]] && dq_has=1
                        content+=$q
                        jc+=$q
                        k=$((k + 1))
                    fi
                done
                jn+="\"$jc\""
                if (( dq_has )); then
                    out+="\"$content\""
                else
                    lit+=$'\n'$content
                    out+=_
                fi
                i=$((k + 1))
                ;;
            '#')
                # A word start is judged on the joined text: after `a\<newline>`, `#` is mid-word, and an
                # escaped blank or operator (`a\ #`, `\;#`) is part of the word, not a boundary.
                if [[ -z $jn ]] || { (( ${#jn} != esc_end )) && [[ ${jn: -1} == [[:space:]\;\&\|\(\)] ]]; }; then
                    # The comment ends no quote, but its text stays in the matched text, so a
                    # misjudged comment start can only add a prompt (maintainer decision 2026-12-22).
                    rest=${t:i}
                    rest=${rest%%$'\n'*}
                    out+=$rest
                    jn+=$rest
                    i=$((i + ${#rest}))
                else
                    out+=$c
                    jn+=$c
                    i=$((i + 1))
                fi
                ;;
            '<')
                if [[ ${t:i:3} == '<<<' ]]; then
                    out+='<<<'
                    jn+='<<<'
                    i=$((i + 3))
                elif [[ ${t:i:2} == '<<' ]]; then
                    k=$((i + 2)) dash=0
                    if [[ ${t:k:1} == - ]]; then
                        dash=1
                        k=$((k + 1))
                    fi
                    while [[ ${t:k:1} == [$' \t'] ]]; do k=$((k + 1)); done
                    q=${t:k:1}
                    if [[ $q == \' || $q == '"' ]]; then
                        rest=${t:k+1}
                        if [[ $rest != *"$q"* ]]; then
                            pg_unterminated "$t"
                            return 0
                        fi
                        delim=${rest%%"$q"*}
                        k=$((k + 2 + ${#delim}))
                        hd_quoted+=(1)
                    else
                        rest=${t:k}
                        delim=${rest%%[$' \t\n;&|<>()']*}
                        k=$((k + ${#delim}))
                        hd_quoted+=(0)
                    fi
                    hd_delim+=("$delim")
                    hd_dash+=("$dash")
                    pend=$((pend + 1))
                    out+="<<${delim}"
                    jn+=${t:i:k-i}
                    i=$k
                else
                    out+=$c
                    jn+=$c
                    i=$((i + 1))
                fi
                ;;
            $'\n')
                out+=$c
                jn+=$c
                i=$((i + 1))
                for (( j = 0; j < pend; j++ )); do
                    body=''
                    while :; do
                        if (( i >= n )); then
                            pg_unterminated "$t"
                            return 0
                        fi
                        rest=${t:i}
                        line=${rest%%$'\n'*}
                        i=$((i + ${#line} + 1))
                        want=$line
                        if (( hd_dash[j] )); then
                            want=${want#"${want%%[!$'\t']*}"}
                        fi
                        if [[ $want == "${hd_delim[j]}" ]]; then
                            break
                        fi
                        body+=$line$'\n'
                    done
                    if (( hd_quoted[j] )); then
                        lit+=$'\n'$body
                    else
                        out+=$body${line}$'\n'
                    fi
                    jn+=$body${line}$'\n'
                done
                hd_delim=() hd_quoted=() hd_dash=() pend=0
                ;;
            *)
                out+=$c
                jn+=$c
                i=$((i + 1))
                ;;
        esac
    done
    if (( pend > 0 )); then
        pg_unterminated "$t"
        return 0
    fi
    printf '%s %s 0\n%s%s%s' "${#out}" "${#jn}" "$out" "$jn" "$lit"
}

# pg_unterminated <text> — strip_literals' output for text it cannot scan (see there).
pg_unterminated() {
    local t="${1-}" j
    j=${t//\\$'\n'/}
    printf '%s %s 1\n%s%s' "${#t}" "${#j}" "$t" "$j"
}

# split_segments <text> — prints the text with every command separator (`;` `&&` `||` `|` `|&`,
# newline, a lone `&`) turned into a newline; an `&` inside a redirection (`>&`, `<&`, `&>`) is
# kept. With `strict` as $2 it also splits at `(` `)`, backticks, and `{` `}` that stand alone as
# words (a brace group), and treats quote characters and CR as spaces (for finding command names).
split_segments() {
    local t="${1-}" a b k
    t=${t//>&/>$'\x01'}
    t=${t//<&/<$'\x01'}
    t=${t//&>/$'\x01'>}
    t=${t//[;&|]/$'\n'}
    if [[ ${2-} == strict ]]; then
        t=${t//[()\`]/$'\n'}
        # A brace opens or closes a group only as a word of its own (`{ git push; }`); gh's
        # `{owner}/{repo}` placeholders and brace expansion stay inside their word, so flags
        # after such a path are still read (§6.8 HIGH). Two passes catch adjacent braces.
        t=$'\n'$t$'\n'
        for k in 1 2; do
            for a in ' ' $'\t' $'\n'; do
                for b in ' ' $'\t' $'\n'; do
                    t=${t//"$a{$b"/"$a"$'\n'"$b"}
                    t=${t//"$a}$b"/"$a"$'\n'"$b"}
                done
            done
        done
        t=${t:1:${#t}-2}
        t=${t//[\'\"$'\r']/ }
    fi
    t=${t//$'\x01'/&}
    printf '%s\n' "$t"
}

# name_of <word> — sets PG_NAME to the command name a word invokes: leading backslashes dropped,
# path stripped. No subshell: it runs once per word.
name_of() {
    local w="${1-}"
    w=${w#"${w%%[!\\]*}"}
    PG_NAME=${w##*/}
}

# git_builtin <sub> — rc 0 when <sub> is a git built-in (read once per run), 1 not, 2 could not tell.
PG_BUILTINS=''
git_builtin() {
    if [[ -z $PG_BUILTINS ]]; then
        PG_BUILTINS="$(git --list-cmds=builtins)" || return 2
        PG_BUILTINS=$'\n'$PG_BUILTINS$'\n'
    fi
    [[ $PG_BUILTINS == *$'\n'"$1"$'\n'* ]] && return 0
    return 1
}

# git_config_get <cwd> <key> [-C dirs...] — the value of <key> in D; rc 0 set, 1 unset, 2 failed.
git_config_get() {
    local cwd="$1" key="$2" v rc=0
    shift 2
    local -a cargs=()
    local d
    for d in "$@"; do cargs+=(-C "$d"); done
    v="$(git -C "$cwd" "${cargs[@]}" config --get "$key")" || rc=$?
    case $rc in
        0) printf '%s' "$v" ;;
        1) return 1 ;;
        *) return 2 ;;
    esac
}

# git_words_gated <hops> <cwd> <words after git...> — rc 0 when this git invocation publishes
# (subcommand push, an `alias.` config value, a shell alias, an alias to a gated form, or an
# unknown subcommand git would autocorrect); 1 when not; 2 when a read failed. Sets PG_FORM.
git_words_gated() {
    local hops="$1" cwd="$2" w v sub rc
    shift 2
    local -a ws=("$@") cdirs=()
    local i=0 n=$#
    while (( i < n )); do
        w=${ws[i]}
        case $w in
            -c|--config-env)
                v=${ws[i + 1]:-}
                if [[ ${v,,} == alias.* ]]; then PG_FORM='git push'; return 0; fi
                i=$((i + 2))
                ;;
            -C)
                cdirs+=("${ws[i + 1]:-}")
                i=$((i + 2))
                ;;
            --git-dir|--work-tree|--namespace|--exec-path|--attr-source|--super-prefix)
                i=$((i + 2))
                ;;
            -c*|--config-env=*)
                v=${w#-c}
                v=${v#--config-env=}
                if [[ ${v,,} == alias.* ]]; then PG_FORM='git push'; return 0; fi
                i=$((i + 1))
                ;;
            -*)
                i=$((i + 1))
                ;;
            *)
                break
                ;;
        esac
    done
    (( i < n )) || return 1
    sub=${ws[i]}
    if [[ $sub == push ]]; then
        PG_FORM='git push'
        return 0
    fi
    if [[ $sub == *[\$\`]* ]]; then
        PG_FORM='git'
        return 0
    fi
    [[ $sub =~ ^[A-Za-z0-9][A-Za-z0-9_.-]*$ ]] || return 1
    rc=0
    git_builtin "$sub" || rc=$?
    case $rc in 0) return 1 ;; 1) ;; *) return 2 ;; esac
    if (( hops >= 3 )); then
        PG_FORM='git push'
        return 0
    fi
    rc=0
    v="$(git_config_get "$cwd" "alias.$sub" "${cdirs[@]}")" || rc=$?
    case $rc in
        0)
            if [[ $v == '!'* ]]; then PG_FORM='git push'; return 0; fi
            local -a av=()
            read -ra av <<< "$v" || return 2
            rc=0
            git_words_gated "$((hops + 1))" "$cwd" "${av[@]}" || rc=$?
            if (( rc == 0 )); then PG_FORM='git push'; fi
            return "$rc"
            ;;
        1) ;;
        *) return 2 ;;
    esac
    rc=0
    v="$(git_config_get "$cwd" help.autocorrect "${cdirs[@]}")" || rc=$?
    case $rc in
        0)
            case ${v,,} in
                0|false|never|show|prompt) return 1 ;;
                *) PG_FORM='git push'; return 0 ;;
            esac
            ;;
        1) return 1 ;;
        *) return 2 ;;
    esac
}

# word_then <first> <second-regex> <words...> — rc 0 when a non-option word equal to <first> is
# followed, later among the non-option words, by one matching <second-regex> (PG_VERB is set to it).
word_then() {
    local first="$1" re="$2" w seen=0
    shift 2
    for w in "$@"; do
        [[ $w == -* ]] && continue
        if (( seen )) && [[ $w =~ $re ]]; then
            PG_VERB=$w
            return 0
        fi
        [[ $w == "$first" ]] && seen=1
    done
    return 1
}

# api_gated <tool> <words after the tool...> — rc 0 when `<tool> api` changes something: a method
# other than GET, a field or input flag (glab also --form), or the path graphql.
api_gated() {
    local tool="$1" w v seen=0 i n
    shift
    local -a ws=("$@")
    n=$#
    for (( i = 0; i < n; i++ )); do
        w=${ws[i]}
        if (( ! seen )); then
            [[ $w == api ]] && seen=1
            continue
        fi
        v=''
        case $w in
            -X|--method) v=${ws[i + 1]:-} ;;
            -X*) v=${w#-X} ;;
            --method=*) v=${w#*=} ;;
            -f*|-F*|--field|--field=*|--raw-field|--raw-field=*|--input|--input=*) return 0 ;;
            --form|--form=*) [[ $tool == glab ]] && return 0 ;;
            graphql) return 0 ;;
            *) continue ;;
        esac
        [[ ${v^^} == GET ]] || return 0
    done
    return 1
}

# families_gated <text> <cwd> — rc 0 when <text> holds a gated git, gh, glab, uv, twine, npm or
# docker form (PG_FORM names it), 1 when not, 2 when a git read failed.
families_gated() {
    local -
    set -f
    local text cwd="$2" line w name i n rc
    local -a ws
    if [[ ${PUSH_GATE_FAULT:-} == cond ]]; then
        false || return 2
    fi
    text="$(split_segments "${1-}" strict)" || return 2
    while IFS= read -r line; do
        IFS=$' \t' read -ra ws <<< "$line"
        n=${#ws[@]}
        for (( i = 0; i < n; i++ )); do
            name_of "${ws[i]}"
            name=$PG_NAME
            case $name in
                git)
                    rc=0
                    git_words_gated 0 "$cwd" "${ws[@]:i+1}" || rc=$?
                    (( rc == 1 )) || return "$rc"
                    ;;
                git-push)
                    PG_FORM='git-push'
                    return 0
                    ;;
                gh)
                    if word_then pr '^(merge|close|update-branch|revert)$' "${ws[@]:i+1}"; then PG_FORM="gh pr $PG_VERB"; return 0; fi
                    if word_then repo '^(sync|create|edit|delete|rename|archive)$' "${ws[@]:i+1}"; then PG_FORM="gh repo $PG_VERB"; return 0; fi
                    if word_then release '^(create|edit|upload|delete|delete-asset)$' "${ws[@]:i+1}"; then PG_FORM="gh release $PG_VERB"; return 0; fi
                    if word_then issue '^develop$' "${ws[@]:i+1}"; then PG_FORM='gh issue develop'; return 0; fi
                    if word_then workflow '^run$' "${ws[@]:i+1}"; then PG_FORM='gh workflow run'; return 0; fi
                    # A rerun of a release or tag workflow publishes, as workflow run does (§6.8).
                    if word_then run '^rerun$' "${ws[@]:i+1}"; then PG_FORM='gh run rerun'; return 0; fi
                    if api_gated gh "${ws[@]:i+1}"; then PG_FORM='gh api'; return 0; fi
                    ;;
                glab)
                    if word_then mr '^(create|close|delete|del|merge|accept)$' "${ws[@]:i+1}"; then PG_FORM="glab mr $PG_VERB"; return 0; fi
                    if word_then release '^(create|delete|upload)$' "${ws[@]:i+1}"; then PG_FORM="glab release $PG_VERB"; return 0; fi
                    if word_then repo '^(create|delete)$' "${ws[@]:i+1}"; then PG_FORM="glab repo $PG_VERB"; return 0; fi
                    if api_gated glab "${ws[@]:i+1}"; then PG_FORM='glab api'; return 0; fi
                    ;;
                uv|npm)
                    if word_then "$name" '^publish$' "$name" "${ws[@]:i+1}"; then PG_FORM="$name publish"; return 0; fi
                    ;;
                twine)
                    if word_then twine '^upload$' twine "${ws[@]:i+1}"; then PG_FORM='twine upload'; return 0; fi
                    ;;
                docker)
                    if word_then docker '^push$' docker "${ws[@]:i+1}"; then PG_FORM='docker push'; return 0; fi
                    ;;
            esac
        done
    done <<< "$text"
    return 1
}

# script_gated <text> — rc 0 when <text> names release.sh, or sdm.sh followed (after option
# words) by ship or finish, as a word anywhere (quotes read as spaces); PG_FORM names it.
script_gated() {
    local -
    set -f
    local text line name i j n w
    local -a ws
    text="$(split_segments "${1-}" strict)" || return 2
    while IFS= read -r line; do
        IFS=$' \t' read -ra ws <<< "$line"
        n=${#ws[@]}
        for (( i = 0; i < n; i++ )); do
            name_of "${ws[i]}"
            name=$PG_NAME
            if [[ $name == release.sh ]]; then
                PG_FORM='release.sh'
                return 0
            fi
            if [[ $name == sdm.sh ]]; then
                for (( j = i + 1; j < n; j++ )); do
                    w=${ws[j]}
                    [[ $w == -* ]] && continue
                    if [[ $w == ship || $w == finish ]]; then
                        PG_FORM="sdm.sh $w"
                        return 0
                    fi
                    break
                done
            fi
        done
    done <<< "$text"
    return 1
}

# git_sub <words after git...> — sets PG_SUB to the git subcommand word (after option words),
# empty when there is none.
git_sub() {
    local w i=0 n=$#
    local -a ws=("$@")
    PG_SUB=''
    while (( i < n )); do
        w=${ws[i]}
        case $w in
            -C|-c|--config-env|--git-dir|--work-tree|--namespace|--exec-path|--attr-source|--super-prefix) i=$((i + 2)) ;;
            -*) i=$((i + 1)) ;;
            *) PG_SUB=$w; return 0 ;;
        esac
    done
}

# head_words <segment> — the segment's words after leading VAR=value words, into PG_HEAD;
# PG_ASSIGNS gets the assignment names. rc 0 always.
head_words() {
    local -
    set -f
    local w
    local -a ws
    IFS=$' \t' read -ra ws <<< "${1-}"
    PG_HEAD=() PG_ASSIGNS=()
    for w in "${ws[@]}"; do
        if (( ${#PG_HEAD[@]} == 0 )) && [[ $w =~ ^([A-Za-z_][A-Za-z0-9_]*)= ]]; then
            PG_ASSIGNS+=("${BASH_REMATCH[1]}")
            continue
        fi
        PG_HEAD+=("$w")
    done
}

# all_viewers <stripped> — rc 0 when every segment's command is a viewer that cannot run a
# script (the release.sh / sdm.sh exemption), 1 when any is not.
all_viewers() {
    local text line name sub
    text="$(split_segments "${1-}" strict)" || return 2
    while IFS= read -r line; do
        head_words "$line"
        (( ${#PG_HEAD[@]} )) || continue
        name_of "${PG_HEAD[0]}"
        name=$PG_NAME
        case $name in
            cat|less|more|head|tail|wc|ls|stat|file|diff|grep|rg|sed|awk|shellcheck|shfmt|readlink|realpath|chmod|cp|mv|rm|ln|touch|echo|printf|aa-ma-sync|aa_ma_sync) ;;
            git)
                git_sub "${PG_HEAD[@]:1}"
                sub=$PG_SUB
                case $sub in
                    add|rm|mv|diff|log|show|status|blame|grep|ls-files|restore|checkout|switch|stash|commit) ;;
                    *) return 1 ;;
                esac
                ;;
            *) return 1 ;;
        esac
    done <<< "$text"
    return 0
}

# safe_data_only <stripped> — rc 0 when gated text found only inside removed literals is data:
# every segment starts with a safe-data command, and the stripped text holds no command or
# process substitution, no assignment-only segment and no assignment to GIT_*, EDITOR, VISUAL
# or PAGER. 1 otherwise.
safe_data_only() {
    local s="${1-}" text line name sub a
    [[ $s == *"\$("* || $s == *"<("* || $s == *">("* || $s == *"\`"* ]] && return 1
    text="$(split_segments "$s")" || return 2
    while IFS= read -r line; do
        head_words "$line"
        for a in "${PG_ASSIGNS[@]}"; do
            [[ $a == GIT_* || $a == EDITOR || $a == VISUAL || $a == PAGER ]] && return 1
        done
        if (( ${#PG_HEAD[@]} == 0 )); then
            (( ${#PG_ASSIGNS[@]} == 0 )) || return 1
            continue
        fi
        name_of "${PG_HEAD[0]}"
        name=$PG_NAME
        case $name in
            echo|printf|grep|rg|cat|jq|aa-ma-sync|aa_ma_sync) ;;
            git)
                git_sub "${PG_HEAD[@]:1}"
                sub=$PG_SUB
                case $sub in commit|tag|log) ;; *) return 1 ;; esac
                ;;
            *) return 1 ;;
        esac
    done <<< "$text"
    return 0
}

# arg_reading <text> — prints the text read for arguments: each ${…}, $(…) and backtick span
# becomes the opaque word `$_` (innermost first, at most 64 rounds), and blanks inside a
# double-quoted string become `_`, so `git -C "${D}" push` and `git -C "a log $x" push` keep their
# option values whole (security review, sixth pass). rc 2 when spans are left after 64 rounds.
arg_reading() {
    local t="${1-}" out='' c i=0 n rounds=0 dq=0
    # shellcheck disable=SC2016  # why: a literal regex for ${…}, $(…) and backticks; nothing is to expand
    local re='\$\{[^{}]*\}|\$\([^()]*\)|`[^`]*`'
    while [[ $t =~ $re ]]; do
        rounds=$((rounds + 1))
        (( rounds <= 64 )) || return 2
        t=${t//"${BASH_REMATCH[0]}"/\$_}
    done
    if [[ $t != *'"'* ]]; then
        printf '%s' "$t"
        return 0
    fi
    n=${#t}
    while (( i < n )); do
        c=${t:i:1}
        if [[ $c == \\ ]]; then
            out+=${t:i:2}
            i=$((i + 2))
            continue
        fi
        if [[ $c == '"' ]]; then
            dq=$((1 - dq))
        elif (( dq )) && [[ $c == [[:space:]] ]]; then
            c=_
        fi
        out+=$c
        i=$((i + 1))
    done
    printf '%s' "$out"
}

# gated <command> <cwd> — rc 0 when the command publishes (PG_FORM names the form), 1 when not,
# 2 when it could not tell. gated_scan reads the command as bash does; a command holding a
# backslash-newline is read a second time with every one removed, and either reading gated asks
# (defence in depth for continuations next to operators the scanner looks ahead at).
gated() {
    local cmd="${1-}" cwd="${2-}" naive rc=0
    gated_scan "$cmd" "$cwd" || rc=$?
    (( rc == 1 )) || return "$rc"
    [[ $cmd == *\\$'\n'* ]] || return 1
    naive=${cmd//\\$'\n'/}
    rc=0
    gated_scan "$naive" "$cwd" || rc=$?
    return "$rc"
}

# gated_scan <command> <cwd> — gated's check on one reading. Under the cap the scanner reads the
# command as bash does, joining backslash-newline only outside comments, '…' strings and quoted
# heredoc bodies (security review 2026-12-22); the families matcher runs on the stripped text and
# on its argument reading (arg_reading), and when that reading differs, on both. Over the cap there
# is no scan: the matcher runs on the raw text, on the text with every backslash-newline removed
# and on its argument reading; a continuation that matches none returns 2 (the internal-error ask).
gated_scan() {
    local cmd="${1-}" cwd="${2-}" s hdr ns nj u stripped joined lit naive args rc
    if (( ${#cmd} > PUSH_GATE_CAP )); then
        naive=${cmd//\\$'\n'/}
        rc=0
        any_gated "$cwd" "$cmd" "$naive" || rc=$?
        (( rc == 1 )) || return "$rc"
        args="$(arg_reading "$naive")" || return 2
        if [[ $args != "$naive" ]]; then
            rc=0
            families_gated "$args" "$cwd" || rc=$?
            (( rc == 1 )) || return "$rc"
        fi
        [[ $naive == "$cmd" ]] || return 2
        return 1
    fi
    s="$(strip_literals "$cmd")" || return 2
    hdr=${s%%$'\n'*}
    s=${s#*$'\n'}
    read -r ns nj u <<< "$hdr"
    stripped=${s:0:ns}
    joined=${s:ns:nj}
    lit=${s:ns+nj}
    rc=0
    families_gated "$stripped" "$cwd" || rc=$?
    (( rc == 1 )) || return "$rc"
    args="$(arg_reading "$stripped")" || return 2
    # An unchanged reading was just matched above; scanning it again costs up to 170 ms at 16 KiB.
    if [[ $args != "$stripped" ]]; then
        rc=0
        families_gated "$args" "$cwd" || rc=$?
        (( rc == 1 )) || return "$rc"
    fi
    if (( u )); then
        rc=0
        families_gated "$joined" "$cwd" || rc=$?
        (( rc == 1 )) || return "$rc"
    fi
    rc=0
    script_gated "$joined" || rc=$?
    if (( rc == 1 && u )); then
        rc=0
        script_gated "$cmd" || rc=$?
    fi
    if (( rc == 0 )); then
        rc=0
        all_viewers "$stripped" || rc=$?
        case $rc in 0) ;; 1) return 0 ;; *) return 2 ;; esac
    elif (( rc != 1 )); then
        return 2
    fi
    # A removed literal can be run by an inner shell (bash -c '…'), which joins its continued lines.
    rc=0
    families_gated "$lit"$'\n'"${lit//\\$'\n'/}" "$cwd" || rc=$?
    case $rc in
        0)
            rc=0
            safe_data_only "$stripped" || rc=$?
            case $rc in 0) return 1 ;; 1) return 0 ;; *) return 2 ;; esac
            ;;
        1) return 1 ;;
        *) return 2 ;;
    esac
}

# any_gated <cwd> <text>... — rc 0 when any text holds a gated family or script name (no viewer
# exemption), 1 when none does, 2 when a read failed.
any_gated() {
    local cwd="$1" t rc
    shift
    for t in "$@"; do
        rc=0
        families_gated "$t" "$cwd" || rc=$?
        (( rc == 1 )) || return "$rc"
        rc=0
        script_gated "$t" || rc=$?
        (( rc == 1 )) || return "$rc"
    done
    return 1
}

# --- output and logging ---------------------------------------------------------------------

PG_DECIDED=0
PG_HAVE_LIB=0
PG_CMD=''
PG_MODE=hook
PG_INTERNAL='{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"push-gate: internal error"}}'
PG_NOJQ='{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"ask","permissionDecisionReason":"push-gate: jq unavailable or bad input; asking"},"systemMessage":"push-gate: jq unavailable or bad input; asking"}'

# load_helpers — source aa-ma-parse.sh (and the logger) from this file's directory or its lib/,
# as the other PreToolUse hooks do; without it the hook still decides and logs to stderr.
load_helpers() {
    local dir
    (( PG_HAVE_LIB )) && return 0
    dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || return 2
    if [[ -f $dir/lib/aa-ma-parse.sh ]]; then
        # shellcheck source=lib/aa-ma-parse.sh
        # shellcheck disable=SC1091  # why: the path is computed at runtime; aa-ma-parse.bats covers the library
        . "$dir/lib/aa-ma-parse.sh" || return 2
        PG_HAVE_LIB=1
    elif [[ -f $dir/aa-ma-parse.sh ]]; then
        # shellcheck disable=SC1091  # why: the installed layout; the repo layout above is the one shellcheck follows
        . "$dir/aa-ma-parse.sh" || return 2
        PG_HAVE_LIB=1
    fi
    return 0
}

# pg_log <info|warn|debug> <message> — one hooks.log line through the shared logger (masked,
# control characters replaced, capped); without the logger, a fixed stderr line.
pg_log() {
    if (( PG_HAVE_LIB )); then
        "log_$1" push-gate "${2-}" || true # why: a failed log write never changes the decision
    else
        printf 'push-gate: %s (logger unavailable; message withheld)\n' "$1" >&2 || true # why: stderr may be closed
    fi
}

# clean_name <name> — a repo-controlled name made safe for the reason or notice; rc 1 when the
# helpers are absent (the caller drops the slot), 2 on failure.
clean_name() {
    local v
    (( PG_HAVE_LIB )) || return 1
    v="$(printf '%s\n' "${1//[[:cntrl:]]/?}" | aa_ma_sanitize_lines)" || return 2
    v="$(_aa_ma_log_oneline "$v")" || return 2
    printf '%s' "$v"
}

# emit_decision <ask|allow> <reason> [notice] — print the one JSON object (built with jq -n so
# untrusted text is escaped), at most once per run.
emit_decision() {
    local json
    (( PG_DECIDED == 0 )) || return 0
    if [[ -n ${3-} ]]; then
        json="$(jq -cn --arg d "$1" --arg r "push-gate: $2" --arg m "push-gate: $3" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:$d,permissionDecisionReason:$r},systemMessage:$m}')" || return 2
    else
        json="$(jq -cn --arg d "$1" --arg r "push-gate: $2" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:$d,permissionDecisionReason:$r}}')" || return 2
    fi
    printf '%s\n' "$json"
    PG_DECIDED=1
}

# emit_ask <reason> [notice] — the ask, then one INFO line with the reason and the whole command
# (the logger masks secrets first, then caps).
emit_ask() {
    emit_decision ask "$1" "${2-}" || return 2
    pg_log info "ask: $1: $PG_CMD"
}

# on_exit — the one EXIT trap: a fault before any decision prints the internal-error ask (status
# mode prints off); every path ends exit 0, so Claude Code reads the JSON already printed.
on_exit() {
    local rc=$?
    trap - EXIT
    set +e
    if (( rc != 0 && PG_DECIDED == 0 )); then
        if [[ $PG_MODE == status ]]; then
            printf 'off\n'
        else
            printf '%s\n' "$PG_INTERNAL"
        fi
    fi
    exit 0
}

# nojq_path <stdin> — no jq, or stdin that is not JSON: take the "command" value with a regex
# that honours escaped quotes (else the raw stdin) and ask if it holds a fast-path word.
nojq_path() {
    local in="${1-}" v re='"command"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)"'
    if [[ $in =~ $re ]]; then
        v=${BASH_REMATCH[1]}
        v=${v//\\n/$'\n'}
        v=${v//\\t/$'\t'}
        v=${v//\\r/$'\r'}
        v=${v//\\\"/\"}
        v=${v//\\\//\/}
    else
        v=$in
    fi
    load_helpers || return 2
    pg_log warn "jq unavailable or bad input; asking when the command names a publisher"
    if fast_path_skip "$v"; then
        return 0
    fi
    printf '%s\n' "$PG_NOJQ"
    PG_DECIDED=1
    pg_log info "ask: jq unavailable or bad input; asking: $v"
}

# --- Autopilot -------------------------------------------------------------------------------

PG_AP_ONLY='autopilot allows only sdm.sh ship on a feature branch'
# Branch prefixes Autopilot pushes (Conventional Commits types, plus this repo's feature/,
# claude/ and expt/); prototype/ branches are never pushed.
PG_AP_BRANCH_RE='^(feat|feature|fix|bugfix|chore|docs|refactor|test|perf|ci|build|style|revert|claude|expt)/[A-Za-z0-9._-][A-Za-z0-9._/-]*$'
PG_NOTES_MAX=65536  # bytes; a /sole-dev-merge notes file is a few KiB of reviewer lines
PG_MIB=1048576

# settings_env_set <D> — rc 0 when a settings file sets env.CLAUDE_AUTOPILOT (PG_SET_WHY=set) or
# cannot be read safely (PG_SET_WHY=unreadable: not a regular file after symlinks, over 1 MiB,
# or not JSON); PG_SET_FILE names the first such file. rc 1 when none does; never 2: a failed read
# counts as unreadable, which asks.
settings_env_set() {
    local d="${1-}" user proj f size rc
    local -a files=()
    user=${CLAUDE_CONFIG_DIR:-${HOME:-}/.claude}
    files+=("$user/settings.json" "$user/settings.local.json")
    if [[ -n ${CLAUDE_PROJECT_DIR:-} ]]; then
        proj=$CLAUDE_PROJECT_DIR
    else
        rc=0
        # why: a cwd outside any repo has no project settings; git's message is not wanted
        proj="$(git -C "$d" rev-parse --show-toplevel 2> /dev/null)" || rc=$?
        (( rc == 0 )) || proj=''
    fi
    [[ -z $proj ]] || files+=("$proj/.claude/settings.json" "$proj/.claude/settings.local.json")
    for f in "${files[@]}"; do
        [[ -e $f || -L $f ]] || continue
        PG_SET_FILE=$f
        PG_SET_WHY=unreadable
        [[ -f $f ]] || return 0
        size="$(wc -c < "$f")" || return 0
        (( size <= PG_MIB )) || return 0
        rc=0
        # why: a parse error is the "unreadable" answer itself
        jq -e 'if (.env? | type) == "object" and (.env | has("CLAUDE_AUTOPILOT")) then true else false end' "$f" > /dev/null 2>&1 || rc=$?
        case $rc in
            0) PG_SET_WHY='set'; return 0 ;;
            1) ;;
            *) return 0 ;;
        esac
    done
    return 1
}

# notes_ok <path> <cwd> — rc 0 when the --notes file is one /sole-dev-merge itself writes: after
# symlinks, a regular file of at most PG_NOTES_MAX bytes directly inside a private mktemp dir
# (`umask 077; mktemp -d` → ${TMPDIR:-/tmp}/tmp.*, owned by this uid, mode 700). Anything else is 1:
# ship pastes the file into a public PR body, so a repo file (.env) or ~/ file must ask (M3 3.5).
notes_ok() {
    local f="${1-}" r dir tmp st
    [[ $f == /* ]] || f=${2-}/$f
    # why: a missing file or path part is the refusal, not an error to show
    r="$(readlink -e -- "$f" 2> /dev/null)" || return 1
    [[ -f $r ]] || return 1
    st="$(stat -c '%s' -- "$r")" || return 1
    (( st <= PG_NOTES_MAX )) || return 1
    dir=${r%/*}
    tmp="$(readlink -e -- "${TMPDIR:-/tmp}")" || return 1
    [[ ${dir%/*} == "$tmp" && ${dir##*/} == tmp.?* ]] || return 1
    st="$(stat -c '%u %a' -- "$dir")" || return 1
    [[ $st == "$EUID 700" ]]
}

# autopilot_form <command> <cwd> — rc 0 when the trimmed command is the one allowed form,
# `<installed sdm.sh> ship [--notes P]` (PG_AP_D the directory it acts in, PG_AP_WORDS its
# words); 1 when it is not (PG_AP_RULE names a broken part, or is empty for "not the form at all",
# which includes every plain `git push`: M3 3.5, only the scanned route is allowed).
autopilot_form() {
    local cmd="${1-}" cwd="${2-}" p='^[A-Za-z0-9_./-]+$' sdm real live n
    local -
    set -f
    PG_AP_RULE='' PG_AP_D=$cwd
    cmd=${cmd#"${cmd%%[!$' \t']*}"}
    cmd=${cmd%"${cmd##*[!$' \t']}"}
    [[ $cmd == *[$'\n\r']* ]] && return 1
    IFS=$' \t' read -ra PG_AP_WORDS <<< "$cmd"
    n=${#PG_AP_WORDS[@]}
    (( n >= 2 )) || return 1
    sdm=${PG_AP_WORDS[0]}
    [[ ${sdm##*/} == sdm.sh && ${PG_AP_WORDS[1]} == ship ]] || return 1
    if (( n == 4 )); then
        [[ ${PG_AP_WORDS[2]} == --notes && ${PG_AP_WORDS[3]} =~ $p ]] || return 1
    elif (( n != 2 )); then
        return 1
    fi
    PG_AP_RULE='sdm.sh path'
    [[ $sdm =~ ^~?[A-Za-z0-9_./-]+$ ]] || return 1
    # shellcheck disable=SC2088  # why: a literal ~/ prefix is being matched, not expanded
    if [[ $sdm == '~/'* ]]; then
        sdm=${HOME:-}/${sdm#'~/'}
    elif [[ $sdm != /* ]]; then
        return 1
    fi
    real="$(readlink -f -- "$sdm")" || return 1
    live="$(readlink -f -- "${HOME:-}/.claude/skills/sole-dev-merge/scripts/sdm.sh")" || return 1
    [[ -n $real && -x $real && $real == "$live" ]] || return 1
    # These switch off ship's own content scans; the session env reaches ship, so they ask.
    if [[ -n ${SDM_PRIVATE_TERMS:-}${SDM_ALLOW_BINARY:-}${AA_MA_PRIVATE_TERMS:-} ]]; then
        PG_AP_RULE='scan setting'
        return 1
    fi
    # ship names the repo as owner/repo; gh adds GH_HOST, so another host would get the PR body.
    if [[ -n ${GH_HOST:-} && $GH_HOST != github.com ]]; then
        PG_AP_RULE='GH_HOST'
        return 1
    fi
    if (( n == 4 )) && ! notes_ok "${PG_AP_WORDS[3]}" "$cwd"; then
        PG_AP_RULE='notes path'
        return 1
    fi
    PG_AP_RULE=''
    return 0
}

# git_bool <D> <key> — prints true|false for a boolean git config key (false when unset); rc 2 on
# a failed read.
git_bool() {
    local v rc=0
    v="$(git -C "$1" config --type=bool --get "$2")" || rc=$?
    case $rc in
        0) printf '%s' "$v" ;;
        1) printf 'false' ;;
        *) return 2 ;;
    esac
}

# git_rules_ok <D> — rc 0 when the push `sdm.sh ship` makes (`--no-follow-tags
# --recurse-submodules=no -u origin HEAD`) is safe to allow in D: the project repo, no
# command-running config, a feature-prefixed branch that is not origin/HEAD's (whose target must
# exist), no mirror or push refspec, push URL == fetch URL == the configured github.com URL, and no
# unpushed change to CI config (PG_AP_BRANCH is the branch); rc 1 with PG_AP_RULE naming the failed
# rule ("origin/HEAD" when it is unset or names a missing ref).
git_rules_ok() {
    local d="$1" b def v urls pushurls cfg rc dc pc
    PG_AP_RULE='git read failed'
    # Only the session's project repo (security review 2026-12-22, maintainer decision): git runs
    # commands from a repo's own config on push, so a repo cloned from elsewhere never auto-pushes.
    if [[ -z ${CLAUDE_PROJECT_DIR:-} ]]; then PG_AP_RULE='project repo'; return 1; fi
    v="$(git -C "$d" rev-parse --is-bare-repository)" || return 1
    if [[ $v == true ]]; then PG_AP_RULE='bare repository'; return 1; fi
    dc="$(git -C "$d" rev-parse --path-format=absolute --git-common-dir)" || return 1
    dc="$(readlink -f -- "$dc")" || return 1
    rc=0
    # why: a project dir that is no repo is the refusal below, not an error to show
    pc="$(git -C "$CLAUDE_PROJECT_DIR" rev-parse --path-format=absolute --git-common-dir 2> /dev/null)" || rc=$?
    if (( rc == 0 )); then
        pc="$(readlink -f -- "$pc")" || return 1
    fi
    if (( rc != 0 )) || [[ $dc != "$pc" ]]; then PG_AP_RULE='project repo'; return 1; fi
    # --worktree refuses to run with linked worktrees unless extensions.worktreeConfig is on.
    local -a scopes=(--local)
    v="$(git_bool "$d" extensions.worktreeConfig)" || return 1
    [[ $v != true ]] || scopes+=(--worktree)
    for v in "${scopes[@]}"; do
        rc=0
        git -C "$d" config "$v" --get-regexp '^(core\.sshcommand|core\.gitproxy|credential\..*helper|remote\.origin\.(receivepack|vcs))$' > /dev/null || rc=$?
        case $rc in 0) PG_AP_RULE='repo config'; return 1 ;; 1) ;; *) return 1 ;; esac
    done
    rc=0
    b="$(git -C "$d" symbolic-ref --short -q HEAD)" || rc=$?
    case $rc in 0) ;; 1) PG_AP_RULE='detached HEAD'; return 1 ;; *) return 1 ;; esac
    PG_AP_BRANCH=$b
    # Feature prefixes only (effects audit 2026-12-23): develop, gh-pages, release/* and a default
    # branch the local origin/HEAD no longer names are never auto-pushed.
    if [[ ! $b =~ $PG_AP_BRANCH_RE ]]; then PG_AP_RULE='branch name'; return 1; fi
    rc=0
    def="$(git -C "$d" symbolic-ref --short -q refs/remotes/origin/HEAD)" || rc=$?
    case $rc in 0) ;; 1) PG_AP_RULE='origin/HEAD'; return 1 ;; *) return 1 ;; esac
    rc=0
    git -C "$d" rev-parse -q --verify "refs/remotes/$def" > /dev/null || rc=$?
    case $rc in 0) ;; 1) PG_AP_RULE='origin/HEAD'; return 1 ;; *) return 1 ;; esac
    if [[ $b == "${def#origin/}" ]]; then PG_AP_RULE='default branch'; return 1; fi
    v="$(git_bool "$d" remote.origin.mirror)" || return 1
    if [[ $v == true ]]; then PG_AP_RULE='remote.origin.mirror'; return 1; fi
    rc=0
    v="$(git -C "$d" config --get-all remote.origin.push)" || rc=$?
    case $rc in 0) PG_AP_RULE='remote.origin.push'; return 1 ;; 1) ;; *) return 1 ;; esac
    rc=0
    pushurls="$(git -C "$d" config --get-all remote.origin.pushurl)" || rc=$?
    case $rc in 0|1) ;; *) return 1 ;; esac
    if [[ $pushurls == *$'\n'* ]]; then PG_AP_RULE='push URL'; return 1; fi
    urls="$(git -C "$d" remote get-url --all origin)" || return 1
    v="$(git -C "$d" remote get-url --push --all origin)" || return 1
    if [[ $urls == *$'\n'* || $v == *$'\n'* || $v != "$urls" ]]; then PG_AP_RULE='push URL'; return 1; fi
    # The URL as configured, not rewritten (insteadOf), and on github.com: ship's PR goes there.
    rc=0
    cfg="$(git -C "$d" config --get-all remote.origin.url)" || rc=$?
    case $rc in 0) ;; 1) PG_AP_RULE='origin URL'; return 1 ;; *) return 1 ;; esac
    if [[ $cfg == *$'\n'* || $cfg != "$urls" ]]; then PG_AP_RULE='origin URL'; return 1; fi
    case $cfg in
        https://github.com/*|ssh://git@github.com/*|git@github.com:*) ;;
        *) PG_AP_RULE='origin URL'; return 1 ;;
    esac
    # A pushed workflow or action runs on GitHub at once (effects audit 2026-12-23).
    local -a ci=(.github/workflows .github/actions)
    v="$(git -C "$d" log --no-show-signature --format= --name-only HEAD --not --remotes=origin -- "${ci[@]}")" || return 1
    if [[ -n $v ]]; then PG_AP_RULE='CI config'; return 1; fi
    PG_AP_RULE=''
    return 0
}

# emit_allow <form> <branch> — the allow, its systemMessage and one INFO line.
emit_allow() {
    local b msg rc=0
    b="$(clean_name "$2")" || rc=$?
    case $rc in 0) msg="autopilot allowed $1 ($b → origin)" ;; 1) msg="autopilot allowed $1" ;; *) return 2 ;; esac
    emit_decision allow "$msg" "$msg" || return 2
    pg_log info "allow: $msg: $PG_CMD"
}

# autopilot_decide <cwd> — the gated command in an Autopilot session: allow the installed
# `sdm.sh ship` when every rule holds; otherwise ask, the reason naming the allowed form.
autopilot_decide() {
    local cwd="${1-}" base="$PG_FORM publishes; confirm" f rc
    rc=0
    settings_env_set "$cwd" || rc=$?
    case $rc in
        0)
            rc=0
            f="$(clean_name "$PG_SET_FILE")" || rc=$?
            (( rc <= 1 )) || return 2
            if (( rc == 1 )); then f='a settings file'; fi
            if [[ $PG_SET_WHY == set ]]; then
                pg_log warn "CLAUDE_AUTOPILOT is set in $f; Autopilot ignored"
                emit_ask "$base" "CLAUDE_AUTOPILOT is set in $f; Autopilot ignored" || return 2
            else
                pg_log warn "$f unreadable; Autopilot ignored"
                emit_ask "$base" "$f unreadable; Autopilot ignored" || return 2
            fi
            return 0
            ;;
        1) ;;
        *) return 2 ;;
    esac
    rc=0
    autopilot_form "$PG_CMD" "$cwd" || rc=$?
    case $rc in
        0) ;;
        1)
            if [[ -n $PG_AP_RULE ]]; then
                emit_ask "$base; autopilot: $PG_AP_RULE blocks the allow; $PG_AP_ONLY" || return 2
            else
                emit_ask "$base; $PG_AP_ONLY" || return 2
            fi
            return 0
            ;;
        *) return 2 ;;
    esac
    if ! git_rules_ok "$PG_AP_D"; then
        if [[ $PG_AP_RULE == origin/HEAD ]]; then
            emit_ask "$base; autopilot: origin/HEAD unset; run git remote set-head origin -a; $PG_AP_ONLY" || return 2
        else
            emit_ask "$base; autopilot: $PG_AP_RULE blocks the allow; $PG_AP_ONLY" || return 2
        fi
        return 0
    fi
    emit_allow 'sdm.sh ship' "$PG_AP_BRANCH" || return 2
}

# status_main — `--autopilot-status`: on | off | ignored <settings-file>, for session start. No
# stdin; D is the working directory. Any fault prints off (the EXIT trap).
status_main() {
    local rc f
    if [[ ${PUSH_GATE_FAULT:-} == 1 ]]; then
        false
    fi
    if [[ ${CLAUDE_AUTOPILOT:-} != 1 ]] || ! command -v jq > /dev/null; then
        printf 'off\n'
        PG_DECIDED=1
        return 0
    fi
    load_helpers || return 2
    rc=0
    settings_env_set "$PWD" || rc=$?
    case $rc in
        0)
            rc=0
            f="$(clean_name "$PG_SET_FILE")" || rc=$?
            (( rc <= 1 )) || return 2
            if (( rc == 1 )); then f='a settings file'; fi
            printf 'ignored %s\n' "$f"
            ;;
        1) printf 'on\n' ;;
        *) return 2 ;;
    esac
    PG_DECIDED=1
}

# hook_main — read the payload and decide. Every fallible step ends `|| return 2`; main calls
# this plainly, so a non-zero return reaches the EXIT trap.
hook_main() {
    local in out cwd flag n rc=0
    # cat, not a built-in redirect from the stdin device: Claude Code may hand hooks a socket, and
    # opening that device on a socket fails with ENXIO (tests/hooks/ruff-format.bats guards it).
    in="$(cat)" || rc=$?
    (( rc == 0 )) || return 2
    if ! command -v jq > /dev/null; then
        nojq_path "$in" || return 2
        return 0
    fi
    # One jq call: NUL flag, the cwd's byte length, the cwd, then the command (a length, not a
    # line, because a cwd may hold a newline; bytes, as the hook runs under LC_ALL=C). The
    # trailing "." stops $(…) from stripping the command's own trailing newlines.
    # why: jq's parse error is replaced by the bad-input path below, which logs a WARN line
    out="$(jq -r '((.cwd // "") | tostring) as $d | (.tool_input.command // "") | if type == "string" then (contains("\u0000") | tostring) + "\n" + ($d | utf8bytelength | tostring) + "\n" + $d + . + "." else "false\n" + ($d | utf8bytelength | tostring) + "\n" + $d + "." end' <<< "$in" 2> /dev/null)" || rc=$?
    if (( rc != 0 )); then
        nojq_path "$in" || return 2
        return 0
    fi
    flag=${out%%$'\n'*}
    out=${out#*$'\n'}
    n=${out%%$'\n'*}
    out=${out#*$'\n'}
    [[ $n =~ ^[0-9]+$ ]] || return 2
    cwd=${out:0:n}
    PG_CMD=${out:n}
    PG_CMD=${PG_CMD%.}
    if [[ $flag == true ]]; then
        load_helpers || return 2
        emit_ask 'jq unavailable or bad input; asking' || return 2
        return 0
    fi
    if fast_path_skip "$PG_CMD"; then
        if [[ ${HOOK_DEBUG:-0} == 1 ]]; then
            load_helpers || return 2
            pg_log debug "fast path"
        fi
        return 0
    fi
    # Test-only seams, after the fast path; each can only force the internal-error ask.
    if [[ ${PUSH_GATE_FAULT:-} == 1 ]]; then
        false
    fi
    if [[ ${PUSH_GATE_FAULT:-} == unbound ]]; then
        # shellcheck disable=SC2154  # why: the unset read is the seam (set -u must reach the trap)
        : "$push_gate_fault_unset_variable"
    fi
    rc=0
    gated "$PG_CMD" "$cwd" || rc=$?
    case $rc in
        0) ;;
        1) return 0 ;;
        *) return 2 ;;
    esac
    # Helpers (logger, sanitiser) load only once a decision is due: gated uses neither, and on_exit
    # prints fixed text, so a not-gated call skips ~8 ms of sourcing.
    load_helpers || return 2
    if [[ ${CLAUDE_AUTOPILOT:-} == 1 ]]; then
        autopilot_decide "$cwd" || return 2
        return 0
    fi
    emit_ask "$PG_FORM publishes; confirm" || return 2
}

main() {
    set -euo pipefail
    shopt -s inherit_errexit
    export LC_ALL=C
    trap on_exit EXIT
    if [[ ${1-} == --autopilot-status ]]; then
        PG_MODE=status
        status_main
        exit 0
    fi
    hook_main
    exit 0
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
    main "$@"
fi
