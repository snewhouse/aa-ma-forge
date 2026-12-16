#!/usr/bin/env bash
#
# detect-checks.sh — which pre-commit checks does this repo offer?
#
# Prints one "<kind>\t<command>" line per check, in a fixed order:
#   make (Makefile targets) → pre-commit (.pre-commit-config.yaml) →
#   uv (pyproject.toml with ruff/pytest) → npm|pnpm|yarn (package.json scripts).
# Only checks the repo actually defines are printed: a Makefile target must exist,
# a package.json script must be named, ruff/pytest must appear in pyproject.toml.
#
#   --quick  format and lint only (default)
#   --full   also typecheck, security and tests
#
# Usage: detect-checks.sh [--quick|--full] [repo-dir]
# Exit:  0 at least one check printed · 2 usage · 3 none found
set -euo pipefail
shopt -s inherit_errexit

usage() { echo "usage: detect-checks.sh [--quick|--full] [repo-dir]" >&2; exit 2; }

mode=quick dir=.
while (($#)); do
  case "$1" in
    --quick) mode=quick ;;
    --full) mode=full ;;
    -h|--help) usage ;;
    -*) usage ;;
    *) [[ "$dir" == . ]] || usage; dir=$1 ;;
  esac
  shift
done
[[ -d "$dir" ]] || { echo "detect-checks: not a directory: $dir" >&2; exit 2; }
cd -- "$dir"

found=0
emit() { printf '%s\t%s\n' "$1" "$2"; found=1; }

# Targets wanted per mode; the first existing name in each group wins.
# Extend these lists (and js_groups below) for repos that name their targets differently.
quick_groups=("format" "lint-fix lint")
full_groups=("typecheck" "security" "test-unit test")
groups=("${quick_groups[@]}")
[[ "$mode" == full ]] && groups+=("${full_groups[@]}")

# 1. Makefile
if [[ -f Makefile ]]; then
  for g in "${groups[@]}"; do
    for t in $g; do
      if grep -qE "^${t}:" Makefile; then emit make "make $t"; break; fi
    done
  done
fi

# 2. pre-commit (runs on staged files; --full widens to the whole tree)
if [[ -f .pre-commit-config.yaml ]]; then
  if [[ "$mode" == full ]]; then emit pre-commit "pre-commit run --all-files"
  else emit pre-commit "pre-commit run"; fi
fi

# 3. pyproject.toml: ruff and pytest only when the project names them
if [[ -f pyproject.toml ]]; then
  # -P (Python 3.11+): no script dir or cwd on sys.path, so a ./ruff.py cannot shadow the tool
  run="python -P -m"; [[ -f uv.lock ]] && run="uv run"
  if grep -qE '(\[tool\.ruff|"ruff)' pyproject.toml; then
    emit uv "$run ruff format ."
    emit uv "$run ruff check --fix ."
  fi
  if [[ "$mode" == full ]] && grep -qE '(\[tool\.pytest|"pytest)' pyproject.toml; then
    emit uv "$run pytest -q"
  fi
fi

# 4. package.json scripts, with the lockfile's package manager
if [[ -f package.json ]]; then
  pm=npm; [[ -f pnpm-lock.yaml ]] && pm=pnpm; [[ -f yarn.lock ]] && pm=yarn
  js_groups=("format" "lint")
  [[ "$mode" == full ]] && js_groups+=("typecheck" "test")
  for s in "${js_groups[@]}"; do
    if grep -qE "\"${s}\"[[:space:]]*:" package.json; then emit "$pm" "$pm run $s"; fi
  done
fi

((found)) || exit 3
