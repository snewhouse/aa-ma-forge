#!/usr/bin/env bash
#
# branch-info.sh — is HEAD on the default branch, and where does origin push?
#
# Prints one line: "default=<yes|no|unknown>\thost=<github|gitlab|unknown>[,<host>…]".
# The default branch is origin/HEAD's target, else main, else master; with none of
# those it is unknown, and the caller must treat the push as one to the default branch.
# Hosts come from origin's push URLs in order, deduplicated, so a GitLab origin
# that also pushes to a GitHub mirror reports "gitlab,github". It only reports:
# the caller decides what to do (it never refuses a commit).
#
# Usage: branch-info.sh [repo-dir]
# Exit:  0 · 2 usage or not a git repo
set -euo pipefail
shopt -s inherit_errexit

usage() { echo "usage: branch-info.sh [repo-dir]" >&2; exit 2; }
(($# <= 1)) || usage
dir=${1:-.}
[[ "$dir" != -* ]] || usage
git -C "$dir" rev-parse --git-dir >/dev/null || exit 2

current=$(git -C "$dir" symbolic-ref --quiet --short HEAD || true)  # why: detached HEAD is not the default branch
default=$(git -C "$dir" symbolic-ref --quiet --short refs/remotes/origin/HEAD || true)  # why: no remote HEAD falls back below
default=${default#origin/}
if [[ -z "$default" ]]; then
  for b in main master; do
    if git -C "$dir" show-ref --verify --quiet "refs/heads/$b"; then default=$b; break; fi
  done
fi
on_default=no
if [[ -z "$default" ]]; then on_default=unknown
elif [[ -n "$current" && "$current" == "$default" ]]; then on_default=yes; fi

hosts=()
while IFS= read -r url; do
  case "$url" in
    *github.com[:/]*) h=github ;;
    *gitlab*) h=gitlab ;;
    *) h=unknown ;;
  esac
  [[ " ${hosts[*]-} " == *" $h "* ]] || hosts+=("$h")
done < <(git -C "$dir" remote get-url --push --all origin 2>/dev/null || true)  # why: no origin remote means no push URL, reported as unknown
((${#hosts[@]})) || hosts=(unknown)

printf 'default=%s\thost=%s\n' "$on_default" "$(IFS=,; echo "${hosts[*]}")"
