#!/usr/bin/env bats
# commit-and-push helpers (adopt-local-skills M6): detect-checks.sh lists the repo's own
# checks in a fixed order; branch-info.sh reports the default branch and push hosts and
# never refuses; the SKILL.md footer block fails closed when the helper is missing.

setup() {
  bats_require_minimum_version 1.5.0
  REPO_ROOT="$(cd "${BATS_TEST_DIRNAME}/../.." && pwd)"
  SKILL_DIR="${REPO_ROOT}/claude-code/skills/commit-and-push"
  DETECT="${SKILL_DIR}/scripts/detect-checks.sh"
  INFO="${SKILL_DIR}/scripts/branch-info.sh"
  export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
  # Built at runtime so no literal address sits in the repo (L-085).
  printf -v em '%s@%s' t t.invalid
  export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL="$em" GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL="$em"
  W="${BATS_TEST_TMPDIR}/w"
  mkdir -p "$W"
}

mkrepo() {
  mkdir -p "$W/$1"
  git -C "$W/$1" init -q -b main
  git -C "$W/$1" commit -q --allow-empty -m init
}

TAB=$'\t'

# --- detect-checks.sh -------------------------------------------------------

@test "Makefile: existing targets only, quick then full" {
  mkrepo r; printf 'format:\n\ttrue\nlint:\n\ttrue\ntest:\n\ttrue\n' > "$W/r/Makefile"
  run "$DETECT" --quick "$W/r"
  [ "$status" -eq 0 ]
  [ "$output" = "make${TAB}make format"$'\n'"make${TAB}make lint" ]
  run "$DETECT" --full "$W/r"
  [ "$status" -eq 0 ]
  [[ "$output" == *"make${TAB}make test"* ]]
  [[ "$output" != *typecheck* ]]
}

@test "pre-commit: staged files on quick, all files on full" {
  mkrepo r; echo 'repos: []' > "$W/r/.pre-commit-config.yaml"
  run "$DETECT" "$W/r"
  [ "$status" -eq 0 ]; [ "$output" = "pre-commit${TAB}pre-commit run" ]
  run "$DETECT" --full "$W/r"
  [ "$output" = "pre-commit${TAB}pre-commit run --all-files" ]
}

@test "pyproject with uv.lock: ruff via uv run, pytest only on full" {
  mkrepo r; printf '[project]\nname="x"\n[dependency-groups]\ndev=["ruff","pytest"]\n' > "$W/r/pyproject.toml"
  touch "$W/r/uv.lock"
  run "$DETECT" --quick "$W/r"
  [ "$status" -eq 0 ]
  [ "$output" = "uv${TAB}uv run ruff format ."$'\n'"uv${TAB}uv run ruff check --fix ." ]
  run "$DETECT" --full "$W/r"
  [[ "$output" == *"uv${TAB}uv run pytest -q" ]]
}

@test "pyproject without uv.lock: tools run as python -P -m, never a repo file" {
  mkrepo r; printf '[tool.ruff]\n[tool.pytest.ini_options]\n' > "$W/r/pyproject.toml"
  run "$DETECT" --full "$W/r"
  [ "$status" -eq 0 ]
  [ "$output" = "uv${TAB}python -P -m ruff format ."$'\n'"uv${TAB}python -P -m ruff check --fix ."$'\n'"uv${TAB}python -P -m pytest -q" ]
}

@test "package.json: named scripts with the lockfile's package manager" {
  mkrepo r; printf '{"scripts":{"lint":"eslint .","test":"vitest","build":"tsc"}}\n' > "$W/r/package.json"
  touch "$W/r/pnpm-lock.yaml"
  run "$DETECT" --full "$W/r"
  [ "$status" -eq 0 ]
  [ "$output" = "pnpm${TAB}pnpm run lint"$'\n'"pnpm${TAB}pnpm run test" ]
}

@test "order is Makefile, pre-commit, pyproject, package.json" {
  mkrepo r
  printf 'format:\n\ttrue\n' > "$W/r/Makefile"
  echo 'repos: []' > "$W/r/.pre-commit-config.yaml"
  printf '[tool.ruff]\n' > "$W/r/pyproject.toml"
  printf '{"scripts":{"lint":"x"}}\n' > "$W/r/package.json"
  run "$DETECT" "$W/r"
  [ "$status" -eq 0 ]
  kinds=$(printf '%s\n' "$output" | cut -f1 | uniq | tr '\n' ' ')
  [ "$kinds" = "make pre-commit uv npm " ]
}

@test "no checks: exit 3, nothing printed" {
  mkrepo r
  run "$DETECT" "$W/r"
  [ "$status" -eq 3 ]; [ -z "$output" ]
}

@test "usage errors exit 2" {
  run "$DETECT" --bogus; [ "$status" -eq 2 ]
  run "$DETECT" a b; [ "$status" -eq 2 ]
  run "$DETECT" "$W/missing"; [ "$status" -eq 2 ]
}

# --- branch-info.sh ---------------------------------------------------------

@test "no remote HEAD: yes only on main or master; no origin is host unknown" {
  mkrepo r
  run "$INFO" "$W/r"
  [ "$status" -eq 0 ]; [ "$output" = "default=yes${TAB}host=unknown" ]
  git -C "$W/r" switch -q -c feat/x
  run "$INFO" "$W/r"
  [ "$output" = "default=unknown${TAB}host=unknown" ]
}

@test "no origin/HEAD and no main or master: default=unknown" {
  mkdir -p "$W/r"
  git -C "$W/r" init -q -b develop
  git -C "$W/r" commit -q --allow-empty -m init
  git -C "$W/r" remote add origin git@github.com:o/r.git
  run "$INFO" "$W/r"
  [ "$status" -eq 0 ]; [ "$output" = "default=unknown${TAB}host=github" ]
}

@test "no origin/HEAD: a local main does not make develop non-default" {
  mkrepo r
  git -C "$W/r" switch -q -c develop
  git -C "$W/r" remote add origin git@github.com:o/r.git
  run "$INFO" "$W/r"
  [ "$status" -eq 0 ]; [ "$output" = "default=unknown${TAB}host=github" ]
}

@test "origin/HEAD target is the default branch" {
  mkrepo r
  git -C "$W/r" switch -q -c develop
  git -C "$W/r" remote add origin git@github.com:o/r.git
  git -C "$W/r" update-ref refs/remotes/origin/develop HEAD
  git -C "$W/r" symbolic-ref refs/remotes/origin/HEAD refs/remotes/origin/develop
  run "$INFO" "$W/r"
  [ "$output" = "default=yes${TAB}host=github" ]
  git -C "$W/r" switch -q main
  run "$INFO" "$W/r"
  [ "$output" = "default=no${TAB}host=github" ]
}

@test "GitLab, self-hosted and dual push URLs" {
  mkrepo gl; git -C "$W/gl" remote add origin https://gitlab.com/o/r.git
  run "$INFO" "$W/gl"; [ "$output" = "default=yes${TAB}host=gitlab" ]
  mkrepo sh; git -C "$W/sh" remote add origin https://git.example.org/o/r.git
  run "$INFO" "$W/sh"; [ "$output" = "default=yes${TAB}host=unknown" ]
  mkrepo d; git -C "$W/d" remote add origin git@gitlab.com:o/r.git
  git -C "$W/d" remote set-url --add --push origin git@gitlab.com:o/r.git
  git -C "$W/d" remote set-url --add --push origin git@github.com:o/r.git
  run "$INFO" "$W/d"; [ "$status" -eq 0 ]; [ "$output" = "default=yes${TAB}host=gitlab,github" ]
}

@test "a commit on the default branch is never refused" {
  mkrepo r; git -C "$W/r" remote add origin git@github.com:o/r.git
  run "$INFO" "$W/r"
  [ "$status" -eq 0 ]; [[ "$output" == default=yes* ]]
  echo x > "$W/r/f"; git -C "$W/r" add -- f
  run git -C "$W/r" commit -q -m "on main"
  [ "$status" -eq 0 ]
}

@test "branch-info usage errors exit 2" {
  run "$INFO" a b; [ "$status" -eq 2 ]
  run "$INFO" -x; [ "$status" -eq 2 ]
  run "$INFO" "$W/missing"; [ "$status" -eq 2 ]
}

# --- SKILL.md footer block ----------------------------------------------------

# The fenced bash block in SKILL.md that holds the `# resolve-footer-helper` marker.
footer_block() {
  awk '/^```bash$/{f=1;b="";next} /^```$/{if(f&&b~/# resolve-footer-helper/)print b;f=0;next} f{b=b $0 "\n"}' \
    "${SKILL_DIR}/SKILL.md"
}

@test "footer helper absent: fails closed with one stderr line" {
  block=$(footer_block)
  [ -n "$block" ]
  fake="${BATS_TEST_TMPDIR}/fake-skill"; mkdir -p "$fake"
  run --separate-stderr env -i PATH="$PATH" HOME="${BATS_TEST_TMPDIR}/home" SKILL_DIR="$fake" bash -c "$block"
  [ "$status" -ne 0 ]
  [ -z "$output" ]
  [ "$(printf '%s\n' "$stderr" | grep -c .)" -eq 1 ]
}

@test "footer helper present: emits the footer" {
  block=$(footer_block)
  mkrepo r
  cd "$W/r"
  run env -i PATH="$PATH" HOME="${BATS_TEST_TMPDIR}/home" SKILL_DIR="$SKILL_DIR" bash -c "$block"
  [ "$status" -eq 0 ]
  [[ "$output" == *"[ad-hoc]"* ]]
}
