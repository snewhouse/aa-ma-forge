# Changelog

All notable changes to this project will be documented in this file.

This project adheres to [Semantic Versioning](https://semver.org/).

## Unreleased

### Added
- **Push gate.** A new PreToolUse(Bash) hook, `claude-code/hooks/push-gate.sh`, asks before any command that publishes: `git push` (and push aliases), `sdm.sh ship|finish`, `release.sh`, the gh and glab subcommands that change a remote, `uv publish`, `twine upload`, `npm publish` and `docker push`. It only ever asks, and it ignores `AA_MA_HOOKS_DISABLE`. Hooks 10 → 11.

### Security
- **`sdm.sh ship` refuses to publish credentials.** Its scan of the unpushed commits and the PR body now also applies the token rules of `src/aa_ma/secret_patterns.tsv` (AWS, GitHub, GitLab, PyPI, npm, `sk-`, Slack, Stripe, Google, JWT, private-key blocks). A hit ABORTs with nothing pushed and prints the rule id, never the value; missing patterns fail closed. The rules see shapes only, so for sample keys you have checked, `SDM_ALLOW_CREDENTIALS=1` lets credential hits in the commits (not the PR body) through for one run and names each one. An ABORT now lists every hit on stderr, not just the first.
- **`/sole-dev-merge` consent rests on the push gate (closes the PR #118 consent MEDIUM).** The skill stays model-invocable, but `sdm.sh ship` and `sdm.sh finish` now always ask; `tests/skills/test_model_invocation_list.py` accepts `disable-model-invocation: false` only for `sole-dev-merge`.

### Fixed
- **`/double-check` no longer keeps an accepted item closed when it could not check it.** Step 7.4 named only `git diff --quiet` exit 1 as changed, so exit 128 (the previous report's commit is missing, e.g. after a rebase or in a shallow clone) could pass as unchanged. Only exit 0 now counts as unchanged; any other failure re-raises the item as Unverified with git's error.

## v0.22.0 (2026-12-18)

### Security
- **codemem runs on fastmcp 3.4.10 or later; the three pip-audit ignores are gone.** `fastmcp<3.2` carried GHSA-m8x7-r2rg-vh5g and GHSA-rww4-4w9c-7733, and its `py-key-value-aio[disk]` pulled in diskcache (GHSA-w8v5-vhqr-4h9v, no fix released). codemem now pins `fastmcp>=3.4.10,<4` (3.4.9 has GHSA-7xgj-8392-5q4r); the lock resolves 3.4.16 and no longer contains diskcache, pydocket, fakeredis or redis, so `.pip-audit-ignore` is empty. Every MCP tool still runs one at a time (`run_in_thread=False`): fastmcp 3.x runs sync tools in a worker thread by default, and codemem's first-call index build is not thread-safe within one process, so two concurrent first calls failed. The stdio server starts with `show_banner=False`, which also stops fastmcp's PyPI update check. Clients see one change in `tools/list`: every input schema now carries `additionalProperties: false`. Dependabot no longer proposes `mcp` or `fastmcp` major versions.
- **AI co-author trailers fail CI.** A new CI job (`ai-trailers`) runs `scripts/check_ai_trailers.py` and fails when a commit message, merge commits included, has a `Co-Authored-By:` trailer naming Claude or Anthropic. It checks a PR's commits before merge and each push to main after it lands (main has no branch protection, so a direct push is flagged, not blocked). Cloud sessions and GitHub's merge button never run local hooks, which is how 46 such commits reached main. The project's `.claude/settings.json` is now committed with `attribution` turned off (`commit`, `pr` empty; `sessionUrl: false`), because cloud sessions read only the committed copy, never `~/.claude`.

### Changed
- **Dependencies updated; ruff 0.17's expanded default rules adopted.** setup-uv 10.4.2 and setup-node 7.2.0 (pinned by SHA), griffe 2.4.1, commitizen 4.20.1, hypothesis 6.170.40 and ruff 0.17.6. ruff 0.17 enables 412 rules by default, up from 59; the code was brought in line (safe fixes, `check=False` on subprocess calls, docstrings, and named `# noqa` with a `# why:` where a rule does not fit). Stale Dependabot PRs were closed; textual 8.x (#131) stays open.
- **`CLAUDE.md` is now tracked.** It was gitignored from the first commit, so cloud sessions and other checkouts never saw the repo's build commands, conventions or the no-AI-attribution rule. Its hardcoded counts are now checked by `tests/test_doc_counts.py`. Personal per-checkout notes go in the gitignored `CLAUDE.local.md`, which Claude Code loads alongside it.

### Fixed
- **`aa-ma-sync` now runs the security hook.** It looked for `security-static-check.sh` in `$CLAUDE_HOME/hooks/`, but `install.sh` links hooks into `$CLAUDE_HOME/hooks/lib/`, so every sync printed "security check not run" and skipped the check. It now runs the installed `hooks/lib/` copy, and only that one. A sync can therefore be refused when a staged, modified or untracked `.py` file has a finding; `[security-bypass: <reason>]` on its own line in the sync message lets it through, as for any commit.
- **The test suite no longer sees the developer's git config.** `tests/conftest.py` sets `GIT_CONFIG_GLOBAL` to `os.devnull` and sets `GIT_CONFIG_NOSYSTEM`, so a local run matches CI. A global `core.autocrlf=input` had made `test_crlf_preserved` fail locally while CI passed.
- **A byte-order mark no longer hides a private term.** `/sole-dev-merge`'s private-terms scanner read its list as plain UTF-8, so a U+FEFF stuck to a term and it never matched while the summary still said `private=active`. The list is now read as `utf-8-sig`, and a mark anywhere in a line is removed.
- doc-drift Tier 2 "CHANGELOG Behind" now counts entries under `## Unreleased` instead of checking that the heading exists. An empty heading, as left after a release, no longer silences the warning while `feat`/`fix` commits have no entry.

## v0.21.0 (2026-12-16)

### Added
- `/rigor` and `/double-check` skills, promoted from the maintainer's own `~/.claude` (ADR-0030). `/rigor [task]` applies the house rules for careful execution; `/double-check` runs an evidence-led review before a task is called done and writes a timestamped report. double-check is an Adaptation of a community command's idea, with no text copied (see `docs/ATTRIBUTION.md`). `/ops-mode` lists `/rigor` in its Quick Commands.
- `/session-handover` and `/extract-lessons` skills, promoted from the maintainer's own `~/.claude` (ADR-0030). `/session-handover` writes, resumes or archives a handover doc and re-runs its evidence on resume; `/extract-lessons` (formerly a local command) finds the project lessons file in any of its layouts (`docs/lessons.md`, `.claude/docs/lessons.md` or a single `.claude/docs/lessons-*.md`), asks rather than skipping when it is missing or ambiguous, writes approved lessons in the target file's own format with the next free ID, and no longer writes a staging file.
- `plan-authoring-standards` and `env-var-drift` skills, promoted from the maintainer's own `~/.claude` (ADR-0030). `plan-authoring-standards` is now the one source for plan-authoring checks (PAS-01 to PAS-11): `plan-verification`'s `verification-standards.md` keeps a PAS index instead of its own copy, and the skills that cited private lesson IDs or a non-existent `rules/plan-authoring-standards.md` now cite PAS IDs. `env-var-drift` (EVD-01 to EVD-03) is linked from `python-quality-gates`.
- `doc-drift-detection` and `/doc-sync` skills, promoted from the maintainer's own `~/.claude` (ADR-0030). `doc-drift-detection` is split under the 500-line cap (the tier procedures move to `references/`), its tier-1 driver runs in the test suite, and its skip analyser no longer breaks when no commit carries a skip footer. `/doc-sync` merges the local `doc-sync` and `doc-fix` commands: it reports by default, and `--fix` repairs version strings and `.env.example` after approval. CHANGELOG gaps are reported, never stubbed from commit subjects. Tier 6 sources only `.claude/doc-counts.sh` (no longer `scripts/doc-counts.sh`), because it runs project code, and only after the user says yes. `doc-drift-detection` leaves the declared-external allowlist.
- `/commit-and-push`, `/git-status-smart` and `/please-proceed` skills, promoted from the maintainer's own `~/.claude` (ADR-0030). `/commit-and-push` merges the local commit-and-push, pre-commit-quick and pre-commit-full commands (`--quick`, `--full`). It runs the checks the repo defines (`scripts/detect-checks.sh`: Makefile, pre-commit, uv, npm/pnpm/yarn; only the first kind found runs), stages files by name, takes the footer from `aa-ma-footer.sh` and stops if it is missing, and pushes only with `git push -u origin HEAD`, asking first on the default branch. It is user-invoked. `/please_proceed` is renamed `/please-proceed` and cut to its execution loop and completion protocol; it commits through `/commit-and-push`.

### Changed
- `/sole-dev-merge` is now model-invocable (`disable-model-invocation: false`; ADR-0020 amended). Claude can run it when you ask to merge a branch or PR, not only when you type `/sole-dev-merge`. `sdm.sh` keeps all its gates.

### Security
- **Private-terms scan before every push.** `/sole-dev-merge`'s `sdm.sh ship` now scans everything it is about to publish and ABORTs with nothing pushed on any hit: every commit HEAD reaches that origin does not already hold (asked with `git ls-remote`, so a stale or re-pointed origin cannot hide history) — each added line read as text (binary, `-diff` and UTF-16 files included), file name and message, and the author and committer against the private list — plus the PR body, which carries the branch name and `--notes` and is read even when it is not UTF-8. What cannot be read is a hit too: an added or changed file whose content holds a NUL or is not UTF-8, decided from the blob and not by git's heuristic or a repo's attributes (compressed formats hide their text; latin-1 text counts too; `SDM_ALLOW_BINARY=1` lets it through for one run once checked) and a Git LFS `oid` line. A missing or empty terms list (`AA_MA_PRIVATE_TERMS`, default `~/.claude/private-terms.txt`) ABORTs unless `SDM_PRIVATE_TERMS=none` skips the private layer for that run; an unreachable origin, an origin with more than one URL or a push URL that differs from its fetch URL ABORTs too, and any scanner failure fails closed. The push no longer follows tags or recurses into submodules, and replace refs cannot show the scan other content than the push sends. The scanner moves into the skill as `scripts/private_terms.py` (stdlib only; path, `--unpushed REMOTE` and `--range BASE..HEAD` modes) and no longer flags `git@<host>` SSH remotes or the `/home/.../` placeholder.

## v0.20.0 (2026-12-14)

### Added
- `aa-ma-sync <task> <N.M> --result <evidence> (-m <msg> | -F <file>)` completes one AA-MA sub-step in one call: it sets the step COMPLETE, writes its Result Log, appends a `STEP COMPLETE` provenance line (and a context-log entry with `--context`) and commits them with the staged code, so a step no longer needs a separate bookkeeping commit (ADR-0029); `-F -` reads the message from stdin, as `git commit -F -` does. It never pushes. It refuses, writing nothing, an unknown step or one not PENDING / IN_PROGRESS, no staged code (`--aa-ma-only` commits just the AA-MA files), a half-staged AA-MA file, and text that carries a comment marker, a fence run or a gate evidence token; it runs the installed `security-static-check.sh` itself, and a later failure restores every file and index entry it touched, unless HEAD moved (the commit may have landed), when it restores nothing and says so. Agents call it through the `aa_ma_sync` launcher in `aa-ma-parse.sh`, which returns 127 when uv or the CLI cannot run. AA-MA log appends from Python go through `aa_ma.safe_write`, held equal to the bash `aa_ma_safe_append` by a parity test.

### Changed
- `/execute-aa-ma-step` commits each sub-step through `aa_ma_sync` and no longer suggests `git add .`; it sets steps `IN_PROGRESS`, not `ACTIVE` (the gate refuses `ACTIVE` as a step status). The Sub-Step Sync Rule in `rules/aa-ma.md` names `aa_ma_sync`, and the tasks template lists the six step statuses.

## v0.19.1 (2026-12-14)

### Added
- `prototype` gains a third branch, `SPIKE.md`, for backend, data and library code: one runnable file in the host language (Python via `uv run --script` with PEP 723 inline dependencies) that answers a feasibility, interface, performance or data question and prints one `VERDICT: YES | NO | INCONCLUSIVE` line. `SKILL.md` routes backend modules there and adds three rules: question, falsifier and time-box before code; prototype code is written in the language it will be lifted into; secrets from the environment and no patient-level data. `SPIKE.md` is a local file, not forked; `LOGIC.md` and `UI.md` stay identical to upstream (ADR-0003 amendment 2026-12-11, #109).
- CI and pre-commit lint GitHub Actions workflows with zizmor (uv-locked, `--offline`) and actionlint (sha256-verified v1.7.12 binary) (#101).

## v0.19.0 (2026-12-08)

### Added
- `secops` ships `scripts/scan-untrusted.sh --base <trusted ref> [--head <ref>] <repo>` for code you did not write. A scanned repo cannot use its own scanner config, ignore files, inline suppressions, file names, `.gitattributes` or history to hide a finding in `base..head`: gitleaks reads every blob version the range introduces, and Ruff, ShellCheck and osv-scanner run on the changed files (symlinks by their own name, resolved component by component like the kernel) with the repo's config overridden. Inline suppressions and changed scanner config are reported. A file no scanner could read (unparseable, undecodable, an unknown interpreter, a symlink that leaves the repo, loops or dangles, a path with control characters) is UNKNOWN (exit 3), never clean; so are submodule pointers, compiled Python (.pyc/.so/.pyd), executables with no recognised interpreter, non-empty files with no extension or shebang (`bash ./tool` runs them) unless named as a build file, a data dotfile, a legal file (LICENSE) or, at the repo root, a doc such as README, Python with a coding cookie Ruff cannot honour, and a shallow clone. Exit 0 covers Python, shell, lockfiles and secrets only: JS/TS, workflow YAML and build files (Dockerfile, Makefile, justfile, Procfile, Gemfile, Rakefile, Vagrantfile, Jenkinsfile) are not scanned. 52 bats cases run in CI, covering each way to hide a finding found in review; osv-scanner is stubbed in them (its override rests on its docs).

### Security
- **Installed-lib trust (p1 M1).** Hooks, gate fences and skill snippets load `aa-ma-parse.sh` and the AA-MA CLIs from the installed forge (`${CLAUDE_HOME:-~/.claude}`) only, never from the working repo's `claude-code/` tree; Python snippets run with `-I` and `uv run` names the forge with `--project`. `tests/test_lib_resolution.py` scans shipped text for regressions.
- **Safe appends (p1 M2).** Every AA-MA log append (24 sites) goes through `aa_ma_safe_append`, which refuses a symlink component, `..`, a path outside the root or a non-regular file. A `CLAUDE_HOOK_LOG` containing `..` is now refused (was written). Hooks that write under the repo root refuse a submodule or steered `core.worktree` (`aa_ma_trusted_toplevel`).
- **codemem git isolation (p1 M3).** `refresh-commits`, `owners` refresh and `symbol_history` refuse a repo whose own git config sets a key outside an allowlist (`unsafe_repo: …`; `codemem refresh-commits` exits 2), and every history call runs with isolated global config, no `GIT_*` location vars and `/dev/null` stdin; blame uses `--no-textconv` on HEAD. The analysis stamp now also accepts the keys it overrides and `remote.*.glab-resolved` (ADR-0028).
- **Tracked symlinks (p1 M4).** codemem's indexer skips a tracked symlink that resolves outside the repo (one warning line with the count) and indexes an inward link's target once.

### Fixed
- codemem `hot_spots` and `co_changes` no longer answer empty or stale with no error for a repo whose git config `check_git_config` refuses: the MCP tools (including `aa_ma_context`), `codemem query` and `codemem impact` (and so the pre-edit impact note) return `unsafe_repo: <keys>` with `stale_reason: unsafe_repo`, as `owners` and `symbol_history` do; `repo_root` is now a required argument of `hot_spots`, `co_changes` and `file_impact`, so no caller can skip the check. `commit.gpgsign` joins the allowlist in codemem and the analysis stamp (only `git commit` signs; `gpg.program` stays refused; ADR-0028 amendment).
- `scripts/run-evals.sh` now evaluates a clean, detached checkout of `RUN_EVALS_REF` (default `HEAD`), placed outside the repo and removed afterwards. Before, `claude plugin eval .` also ran the suites inside gitignored `.worktrees/*/evals`: the v0.18.0 release evals ran 46 prototype cases and none of the repo's own. If a case comes from outside `evals/`, the summary line itself carries a WARNING, so `release.sh` (which shows the last two lines) still shows it. Uncommitted edits are no longer evaluated.

## v0.18.0 (2026-10-29)

> **Upgrade note: re-run `scripts/install.sh` after you update.** This release changes what `~/.claude` links to: the slash commands are now skills, a third auto-loaded rule (`rules/coding-standards.md`) and new skills and hooks are linked, and with a `~/.local/share/codemem-plugin` link every link moves into that live worktree (ADR-0025). Until you re-run it, old command links dangle and the new rule, skills and hooks are missing.

### Fixed

- `/sole-dev-merge` Stage G2: polled straight after Stage F created the PR, GitHub had registered no checks yet. `gh pr checks` exited 1 ("no checks reported") and G2 reported CI_FAILED for a run that went green (PR #49). G2 now waits up to 120 s (`CI_APPEAR_TIMEOUT_S`) for checks to register before it watches them. Both wait settings are validated: a non-number or an interval of 0 falls back to the default with a message, so a value such as `X[$(cmd)]` is never evaluated. Each look runs under `timeout 30`.
- `/sole-dev-merge` G3: merges without `--delete-branch` (gh's local step fails in a worktree and then skips the remote delete, global L-1332). G3 now decides from `gh pr view --json state`, deletes `:refs/heads/<branch>` itself (a same-named tag survives) and checks with `ls-remote --exit-code`, so a failed check is never read as deleted. New lines: `STATUS: MERGE_FAILED`, `BRANCH_NOT_DELETED` and `REMOTE_UNKNOWN`. Before merging, it refuses a missing, invalid or default-branch `ORIGINAL_BRANCH`, one that is not the PR's head, an invalid `DEFAULT_BRANCH`, and a `MERGE_STRATEGY` other than rebase, merge or squash.
- `/sole-dev-merge` G4: in a linked worktree it no longer runs `git checkout main` (exit 128). It fast-forwards the main worktree with `git -C`, stops with `STATUS: MAIN_CHECKOUT_DIRTY` on a tracked change there, and prints quoted `worktree remove` / `branch -D` commands for the operator. `fetch` plus `merge --ff-only` replace `pull --ff-only`, which fails under `pull.rebase=true`. The `ORIGINAL_BRANCH:-feature` default is gone, and the final line is `STATUS: OK` only when the default branch was updated.
- `emit_aa_ma_footer`: with several active plans it picked whichever directory `find` listed first. It now names the plan the branch changed since its merge-base, or writes `[ad-hoc]` with a warning (spec §VI). `/sole-dev-merge` B-commit and D resolve the helper through `~/.claude/hooks/lib` outside this repo, falling back to `[ad-hoc]` with a notice.
- `aa-ma-commit-signature.sh` blocked the skill's own `FOOTER=$(emit_aa_ma_footer); git commit -m "…${FOOTER}"` commits whenever a plan was active, because it sees only the literal command. It now trusts that shape only as whole lines after `set -e` (no helper redefinition, no reassigned `FOOTER`, nothing after the footer), so an undefined helper stops the shell instead of committing an empty footer.
- `install.sh` now links `hooks/lib/aa-ma-footer.sh`; `uninstall.sh` removes it with the other links into the repo.
- `/sole-dev-merge` Stage B: check-conventions exited 2 ("no diff source") on every run, and B-commit's `git add -A` could sweep an operator's untracked file into the auto-fix commit. Stage B now passes pre-commit the branch range in `PRE_COMMIT_FROM_REF`/`PRE_COMMIT_TO_REF` (no stash) and prints pytest's and pre-commit's rc. The L-007 guard restores out-of-scope tracked files from HEAD, staged edits included, and never deletes a file HEAD lacks: it lists it instead. B-commit stages only the branch's dirty files. If anything else is already staged (rename pairing included) it aborts with rc 1, commits nothing, and leaves the operator's index as it was. It also stops when Stage B's file list is missing, instead of reporting "nothing to commit". File names now reach pre-commit, ruff and shellcheck as single arguments that can't be read as options, and both blocks read raw (`-z`, literal-pathspec) names, so names with spaces, renames and glob characters are handled.
- `/sole-dev-merge` stages lost every value between Bash calls: Stage C silently skipped Ruff S and ShellCheck, C and D used different SLUGs, and G2/G3 fell back to PR 0. Stage A now starts a **stage state file** in the worktree's git-dir and a private (mode 700) run dir. The later blocks load it (base64 values, a key allowlist, no `eval`; an explicit env value wins; a file from another branch, a symlink, or a group/world-writable file is refused, and is never written through) and append to it. Run files move off shared `/tmp` names into the run dir, and Stage A clears earlier run dirs. Missing required values now stop a block instead of defaulting: Stage A aborts outside a repository, on a detached HEAD or on an unsafe `SLUG`; G2/G3 need a numeric `PR_NUM`; G4 needs G3's recorded merge. Stage C prints how many files each scanner received.
- `/sole-dev-merge` Stage F: updating an existing PR used `gh pr edit`. On this repo that hits a Projects-classic GraphQL error, so the body silently stayed (global L-1309). Stage F now resolves `PR_NUM`, updates the body over REST (`gh api -X PATCH …/pulls/N -F body=@file`) and reads it back. `--jq .body` adds one newline (probed live), so the check compares against the file plus one newline. One `gh pr view` call finds the PR, and Stage F updates it only if it is this branch's own same-repository PR. A fork's same-named PR is never PATCHed or handed to Stage G, G3 also refuses a cross-repository PR, reading head and owner in one lookup and stopping with an ABORT line if that lookup fails. GitLab gets the same rule: F and G3 check the MR's source project and branch, F only updates an open MR (by iid), and G2/G3 take the MR iid from the PR_NUM they already checked, never from the env. A closed or merged PR/MR on a reused branch name now leads to a new one, and GitHub reads it back by the URL `gh pr create` printed. Any other outcome prints `STATUS: PR_BODY_NOT_UPDATED — PR #N reason=<no-pr-number|not-this-branch|patch-failed|readback-differs>` and exits 0.
- `/sole-dev-merge` E0, F and G1–G3 defaulted a missing `REMOTE_CHOICE` to github, which acts on the wrong host when the state file was refused. They now stop and name Stage E2. E1 requires Stage A's run and saves its remote counts to the stage state file, so E2 works in its own Bash call (the "run E1 and E2 together" rule is gone), and E2 stops naming E1 when the counts are missing or are not numbers. It checks them before `(( ))` arithmetic, which would otherwise evaluate a planted value.
- `/sole-dev-merge` E2: with both a github.com and a gitlab.com remote, the prompt now defaults to the host `origin` pushes to, or GitHub if it is neither. The fixed GitLab default was a legacy convention. Stage F refuses a choice that is not origin's host, because push, PR/MR and branch delete all use origin. G3 lets this run's own PR, if it was merged outside the skill at HEAD, continue to cleanup. G3 also refuses a PR that is not OPEN before merging, so a stale PR number from an earlier merged PR can no longer lead to deleting a branch that holds unmerged commits.
- `/sole-dev-merge` Stage A refused only `main`/`master`. It now also refuses the remote's default branch (e.g. `trunk`) by name, and an option-shaped default branch (`origin/HEAD` → `origin/-x`) through `check-ref-format`, as G3 already did.
- `/sole-dev-merge` L-007 guard: an intent-to-add worktree rename (` R new\0old\0`) was split into two records. The source name was read as a path with its first 3 characters cut off, which could restore the wrong file. The guard now reads a rename's source when either status column is `R`/`C`.
- `pre-compact-aa-ma.sh`: in a session rooted in the main checkout that works in a linked worktree, compaction appended CHECKPOINT and Compaction Summary lines to the main checkout's tracked AA-MA files (global L-1347), and a session in a subdirectory got no checkpoint at all. The hook now reads stdin `cwd` and uses its git toplevel as the project root, else pwd's (`aa_ma_list_active_tasks` takes an optional root). When that root is the main checkout and a linked worktree holds the same task, it keeps the snapshot, writes nothing there, and its systemMessage names the worktree(s) and how to remove a merged one. It refuses a git toplevel that does not contain the directory or has no `.git` of its own (a repo-local `core.worktree` could point it at another project), and skips a project whose `.claude`, `.claude/dev` or `.claude/dev/active` is a symlink (`~/.claude` exempt) and a task dir whose name holds a control character. A failed `git worktree list` or stdin read is logged. Hook log lines, systemMessages and the Python log formatter (traceback text included) now replace every control character, C1 such as U+009B included, not only CR/LF.
- `/sole-dev-merge` exit-status table: it now has a row for every `STATUS:`/`ABORT:` line the skill prints, checked against the code. The state-file prose moved to `references/stage-state.md`, and ADR-0008's stage table lists every block marker.

- `check_conventions.py` (touched-files hook): a committed file named like a flag (`--from-ref=<sha>`) reached argparse as an option and could empty the checked range; the hook now passes filenames after `--`. Findings and log lines escape control characters, a path starting `::` is printed as `./::…` (no forged GitHub annotations), and index reads use `:0:`.
- `install.sh` summary: "Stale links removed" counted every existing link it replaced while relinking, so a routine re-install reported every link as stale (65). It now counts only the dangling links the stale-link sweep removes; the dry-run line for a replaced link reads "Would replace existing symlink".
- Six skills (`aa-ma-research`, `grill-with-docs`, `grilling`, `prototype`, `understand-codebase`, `write-a-skill`) opened with an HTML provenance comment on line 1, so Claude Code ignored their frontmatter: the comment text was used as the description, and `understand-codebase` lost `allowed-tools`. The provenance is now a YAML `#` comment on line 2, inside the frontmatter. `FORKS.json` md5s are unchanged (the recipe now drops the provenance line wherever it is). A new `tests/test_frontmatter_at_top.py` guards every skill, command and agent. ADR-0011 is amended, with pointers in ADR-0002/0003/0004/0006/0012.
- `dispatching-parallel-agents` had `name: Dispatching Parallel Agents`. `name` sets a skill's `/` command, so it is now `dispatching-parallel-agents`, which matches its directory and the `Skill(dispatching-parallel-agents)` callers. `tests/test_frontmatter_at_top.py` now requires every skill's `name` to equal its directory.
- `aa-ma-analysis` measure: a tool report that failed to parse, or a tool that could not be spawned, left the input `unknown` with the cause lost. `run.log` now records why (`unknown: parse ValueError`, or a `spawn` line with `spawn failed: PermissionError`). Only the exception type is kept, because the message can quote tool output. The five-field line format is unchanged.
- `aa-ma-gate`: the last-resort `except Exception` kept only `exc!r`. The traceback now also goes to the `aa_ma.gate` logger at DEBUG. stdout, the JSON/kv envelope and exit codes are unchanged.
- `pre-compact-aa-ma.sh`: a failed append to a task's `provenance.log` or `context-log.md` was swallowed by `2>/dev/null || true`. The hook still exits 0, but now logs one `WARN could not append … to <file>` line per file to `~/.claude/logs/hooks.log` (its old `compaction.log` folded in) and emits a JSON `systemMessage` with the failure count, because hook stderr on exit 0 reaches only the debug log and is never shown.
- §6.0 `code-intel-refresh.sh`: with codemem installed, a missing index is built and must reach HEAD; a failed build is BLOCKED instead of recorded as `codemem=skipped(no index)`. `skipped(codemem not installed)` is recorded only when there is no codemem binary.
- codemem: every SQLite cleanup (rebuild swap, discarding an untrusted index, a failed first open) now removes `-journal` as well as `-wal`/`-shm`, from one `SQLITE_SUFFIXES` list; a copy that missed `-journal` let a planted rollback journal survive a rebuild.
- codemem: a relative `CODEMEM_DB` or `CODEMEM_REPO_ROOT` is made absolute; the capped refresh runs with cwd = the DB dir, where a relative path named another file.

### Added

- `aa-ma-impact-preedit.sh` (PreToolUse(Edit|Write), advisory; 10 hooks): before the first Edit or Write of a file in a session, hands the model up to 5 lines of `codemem impact` data as `additionalContext` (callers, plugin callers, test callers, co-changes; first line `codemem data (untrusted): impact of <path>`, last line pointing to `Skill(impact-analysis)`). Silent for other tools, paths outside the repo, an invalid `session_id`, or a file with no callers and no co-changes. No index or no codemem: one `systemMessage` per session; codemem is killed after 2 s, with one notice per session. codemem comes only from the forge, the index only from the XDG cache. Per-file markers under `~/.claude/runtime/impact-seen-<session_id>/` are removed by `aa-ma-session-end-dirty.sh` at SessionEnd. `codemem impact` gains `--repo-root` and `--`; `--format brief` is four lines, counts plugin callers as nodes (`N files + N plugin nodes + N test files`), runs every line through the new `sanitize_context_line` (every Cc, Cf, Co, Cs, Zl and Zp character removed: controls, zero-width, bidi, tag and private-use characters, separators; 200-character cap), and prints nothing when there is nothing to report.
- Five coding-doctrine skills move into the forge (ADR-0019): `logging-and-comments`, `python-quality-gates`, `llm-output-safety` (adopted), `secrets-management` (derived from wshobson/agents @ 46891e7, MIT: no secret echo, trufflehog `--fail`) and `bash-defensive-patterns` (derived @ 5d65aa1, MIT). Skills 22→27.
- `ruff-format.sh` ships as a PostToolUse(Edit|Write) hook that `install.sh` links and registers (hooks 8→9); it honours `AA_MA_HOOKS_DISABLE` and `CLAUDE_HOOK_LOG`; bats run it on a real captured payload.
- `FORKS.json` rows record `upstream_repo` and `licence`; `scripts/fork-drift.sh` fetches each fork from its own repo. Every fork dir ships its upstream MIT `LICENSE`.
- `tests/test_frontmatter_at_top.py` checks every skill's frontmatter against the documented schema: only documented keys plus `metadata` (Claude Code ignores an unknown key without an error), `name`/`description`/listing length limits, no `<`, third person, `context:` only `fork`, and no unscoped `Bash`/`Write`/`Edit` in `allowed-tools` without an allowlisted reason.
- Advisory skill evals (ADR-0021): 24 `claude plugin eval` cases under `evals/` (3 each for execute-aa-ma-milestone, execute-aa-ma-step, execute-aa-ma-full, aa-ma-plan, plan-verification, impact-analysis, logging-and-comments, writing-for-agents), each in a scaffolded git repo with no remote and read-only tools. `scripts/run-evals.sh` runs them with a scrubbed environment (no GitHub/SSH credentials, and no token on any command line; `ANTHROPIC_API_KEY` dropped unless `RUN_EVALS_ALLOW_API_KEY=1`), never publishes the report, appends one JSONL line per case to `.claude/evals/<date>.jsonl` and always exits 0. `scripts/release.sh` prints the summary before a release (`--skip-evals` skips it); evals never gate.
- `tests/test_prompt_size.py` caps any SKILL.md or agent file at 500 lines, with no exemptions: the six files that were over the cap are split (see Changed). A new or modified `references/*.md` over 100 lines needs a table of contents.

- Comment and docstring lint on touched files (map T8/T11). Ruff now selects the full `D` set (google convention, incl. D417 undocumented `Args:`), `RUF100`, `PGH003`/`PGH004`, `C901` (max complexity 10) and `PLR0913` (max 6 args); the parked D101–D104 ignore list is gone, so a file a PR touches complies in full. `scripts/check_conventions.py` gains its first two checks on added lines: **WHY001** — a Python `# noqa` / `# type: ignore` / `# pyright: ignore` / `# nosec` comment, or a shell `|| true` / `|| :` / `2>/dev/null` / `&>/dev/null` in code, needs a `# why:` on the line or in the comment block above; **TODO001** — a `TODO`/`FIXME` tag needs `(#N)` or `(ADR-NNNN)`. Strings, docstrings, heredoc bodies and Markdown are never scanned. The shellcheck hook enables SC2310 (SC2312 was dropped in M7 as noise). The edit-time `ruff-format.sh` hook now also applies the safe docstring fixes (D209, D212, D403) and removes unused `noqa`s on files you edit.
- `code-reviewer` WARNs (never CRITICAL) on what-comments, missing reasons, docstring claims the code lacks, unjustified suppressions and bare MUST/NEVER/ALWAYS rules in touched markdown; unnamed magic constants are a WARNING at any count. An advisory eval case `evals/code-reviewer/what-comment` covers the first rule.
- `claude-code/hooks/lib/aa-ma-log.sh` (map T9): `log_info|log_warn|log_error|log_debug <hook> <msg>` append `<date -Is> LEVEL <hook>: <msg>` to `${CLAUDE_HOOK_LOG:-~/.claude/logs/hooks.log}`, capped at 8192 characters with CR/LF stripped; `log_debug` only with `HOOK_DEBUG=1`; `fail_open_notice` prints a jq-built `systemMessage`. None of them can fail a `set -e` caller, even with stdout or stderr closed. `aa-ma-parse.sh` sources it, so every AA-MA hook has it; `install.sh` links it.
- `aa_ma.logsetup` (map T9): `configure_logging(verbosity, fmt)` for CLI entrypoints — one stderr handler, `LOG_LEVEL`/`LOG_FORMAT` (text or json), `-v`/`-q` override the env. `SecretRedactingFormatter` masks the rendered record (message, args, traceback, stack) and fails closed to `[redaction failed]`.
- Secret masking for both: `src/aa_ma/secret_patterns.tsv` (provider tokens, private-key blocks with their body, URL credentials, `Bearer` tokens and generic `password=` / `token: "…"` / `--password …` values; ids follow the report gate's rules) is the one pattern source; bash and Python mask identically (parity test), each pattern is timed on 100 KB adversarial input, and a secret straddling the cap is masked whole.
- Every `claude-code/hooks/*.sh` opens with `# Event:`, `# Mode: Blocking|Advisory`, `# Exit:` and `# Fail-open:` lines; `tests/hooks/hook-headers.bats` checks them against the `AA_MA_HOOKS` registration table.
- `ruff-format.sh` (map T15 §7): after fixing and formatting, it hands the model what `ruff check` still finds as PostToolUse `additionalContext`, capped at 10 lines. With no ruff available it shows one `systemMessage` per session instead of skipping silently.
- **SecOps CI baseline (ADR-0022).** `security.yml` gains `ruff-security` (Ruff S, `--isolated`, over `src/`, `packages/`, `scripts/`), `gitleaks` (full-history scan; `.gitleaksignore` holds fingerprints only) and `deps` (pip-audit over the hashed `uv export`; each `.pip-audit-ignore` entry carries an expiry, and an expired one fails the job). Dependabot updates actions and uv weekly. `security-static-check.sh` runs the forge-pinned Ruff S on each whole staged file and blocks on a finding. Bandit is retired: a pinned comparison found Ruff 0.15.9 S reproduces all 39 Bandit 1.9.4 hits on this repo. New skill `secops` routes each scanner to the layer it runs in (commit hook, CI, review).
- **§6.7 fence 3, `TESTS_VERIFIED` (ADR-0023).** The milestone gate runs the merge-base `Test-Command:` (default `uv run pytest`) as an argv under `AA_MA_TEST_TIMEOUT` (540 s) and appends `TESTS_VERIFIED — <milestone heading> — passed=N cmd=…` only on rc 0 plus a readable pass count; `Test-Command-Pass-Regex:` admits other runners. A failure is BLOCKED and never retried; `Test-Command: none — <reason>` needs a signed GATE APPROVAL.
- **§6.7 fence 4, `IMPACT_VERIFIED` (ADR-0027).** `aa-ma-impact` compares a milestone's changed files (merge-base with origin's default branch, plus the working tree) with its Contract rows and their codemem co-change partners; every difference needs an `Impact-Explained:` line in tasks.md, and each public-API break (griffe, `aa_ma` and `codemem`) an `API-Break:` line. Critical-Path values are derived from the changed files (`CRITICAL_PATH_GLOBS`). It applies to plans `Created:` on or after `IMPACT_CUTOVER`, set to this release's date (2026-10-29); older plans print `IMPACT-GATE: not applicable (grandfathered)`.
- **codemem impact data (ADR-0026).** `callees` is the downstream tool (14 MCP tools); `blast_radius` stays as a deprecated alias until after v0.18.x. Plugin-surface edges (skills, agents, rules, hooks) live in the same index, and `codemem impact` feeds the pre-edit hook above.
- **codemem freshness (code-conventions-impact M15).** `codemem refresh` runs the real incremental driver, and each MCP query waits at most 5 s (`REFRESH_CAP_S`) for it before answering with `stale=true`. Every MCP response carries `index_sha`, `head_sha`, `stale` and `stale_reason`, and `impact-analysis` / `plan-verification` record `CODE_INTEL_STALE` when they proceed on a stale answer. A post-commit step refreshes codemem and graphify in the background; the Session Briefing prints a `Code-intel:` line; §6.0 `CODE_INTEL_REFRESH` refreshes both indexes at each milestone boundary. The codemem MCP runs at user scope from a stable symlink to a dedicated worktree.
- **`rules/coding-standards.md` (auto-loaded, code-conventions-impact M12).** One home for the coding non-negotiables (no silent failures, `# why:` on suppressions, native doc blocks, `TODO(#N)`/`TODO(ADR-NNNN)`, secrets and trust boundaries), the KISS/DRY/YAGNI/SoC/SOLID table with its configured checks, the conflict policy, the ponytail reconciliation, the testing floor and a routing table to 9 skills. Rules 2→3; `install.sh` links it. `tests/test_autoload_budget.py` holds the auto-loaded rules to a byte ratchet (20,072 bytes, under the 20,249 baseline) and `tests/test_rule_references.py` checks every `Skill()` a rule names resolves, through the plugin-surface extractor.
- **`language-conventions` skill.** Per-language cards for TypeScript/JavaScript, R and SQL (formatter, linter, doc format, logger, test runner, dependency audit, secrets, pitfalls), sourced from `docs/research/code-conventions-impact-language-cards.md`; Python, Bash and Markdown point to their topic skills. Its 3 eval cases were committed first. Skills 39→40.

### Changed

- **`~/.claude` links into a live worktree (ADR-0025).** With `~/.local/share/codemem-plugin` pointing at a linked worktree of the forge, `install.sh` refreshes that worktree to `main` and `uv sync`s it first, then takes every link and spec copy from it, so a branch under edit is never what `~/.claude` runs. A dirty worktree or a failed refresh stops the install before any link changes. Milestones use plain branches in the main checkout.
- **Doctrine stated once (M12).** `engineering-standards.md` §2 keeps the generated TDD-waiver list and points to `coding-standards.md` for the principles; `aa-ma.md` and `engineering-standards.md` are trimmed (the opt-out detail moves to spec §XI element 12); `operational-constraints` names the doctrine instead of restating it.
- **`/sole-dev-merge` is one tested script** (ADR-0024, partly superseding ADR-0008). SKILL.md (491 → 130 lines) runs `scripts/sdm.sh check`, the code and security reviews under the stop rule, `sdm.sh ship --notes FILE` and `sdm.sh finish <PR>` as separate Bash calls; `sdm.sh help` prints every `STATUS:`/`ABORT:` line. `finish` merges only when every check-run at HEAD completed, at least one succeeded and none failed, with `--match-head-commit`, then deletes the remote branch under a lease and confirms it with `ls-remote`. 167 bats tests in `tests/commands/sdm/` replace the 199-test stage-block suite. Every failure prints a line (a rejected push, a hook-refused auto-fix commit, a failed post-merge fetch), and the base is `origin/<default>` when it exists (PR #57).
- **`/sole-dev-merge` Stage D stop rule.** Only CRITICAL and HIGH findings go to the operator. MEDIUM joins LOW in the PR's reviewer notes and TODOS and never restarts the run. An applied CRITICAL/HIGH fix gets one more round that reviews only the fix, with at most 2 rounds per PR. The `security-auditor` agent reads a threat model first: the milestone Contract's `Threat-Model:` line, else a default that fits the code: for code that serves users, requests and callers are untrusted and authorization is in scope; for local tooling, the operator and their own repos are trusted and outside content is untrusted. HIGH or above needs a failure path reachable under it, and unauthorized access to another user's data or privileges counts as one. M4 and M5 took 5 and 3 merge runs because MEDIUMs held merges (forge L-060, L-061).
- **Logging skills follow the M7 standard.** `logging-and-comments`: libraries leave out `NullHandler` unless silence is deliberate (with a `# why:`); JSON logs are the default for services and opt-in elsewhere (`LOG_FORMAT`); `LOG_LEVEL` and `HOOK_DEBUG` are the only debug switches; the hooks.log line format and `aa-ma-log.sh` helpers are documented; pino needs `pino.destination(2)`. `bash-defensive-patterns`: `set -e` caveats (BashFAQ/105, `inherit_errexit`, `local x=$(…)`), and its logging example now uses the hooks.log format.
- **Six oversized skills are split into SKILL.md + `references/`.** `aa-ma-execution`, `execute-aa-ma-milestone`, `aa-ma-plan`, `sole-dev-merge`, `execute-aa-ma-full` and `plan-verification` each keep their entry point and the gate fences their tests run. Detail moves verbatim to `references/*.md`; the top heading of each moved section stays in SKILL.md with a link to its anchor (a run of trailing sections, such as execute-aa-ma-milestone §8–§11, shares one), and steps an executor must not skip are restated there in one line. `tests/test_split_preserves_content.py` checks each split commit against its parent: no line lost or reordered, nothing added but stubs, links and pointers. Tests that read the moved text now read the whole skill.
- **Commands become skills (ADR-0020).**
  - 11 slash commands move to `claude-code/skills/<name>/SKILL.md`: `aa-ma-chart`, `aa-ma-plan`, `aa-ma-search`, `aa-ma-share`, `archive-aa-ma`, `execute-aa-ma-full`, `execute-aa-ma-milestone`, `execute-aa-ma-step`, `ops-mode`, `sole-dev-merge`, `verify-plan`.
  - The `assess-codebase` and `understand-codebase` command wrappers merge into their skills.
  - Every `/name` still works. `/sole-dev-merge`, `/aa-ma-share`, `/execute-aa-ma-full` and `/archive-aa-ma` carry `disable-model-invocation`: they run only when you type them.
  - Counts change: skills 27→38, commands 14→0.
  - **Upgrade note:** existing installs must re-run `scripts/install.sh`. Until then, the old `~/.claude/commands/<x>.md` links dangle and the new skill links are missing.
- `install.sh` no longer requires `~/.claude/commands/`.
  - It removes command links that dangle into the repo.
  - Before replacing a symlink that points outside the repo, it records the link in the backup's `foreign-symlinks.tsv`, under `--force` too.
- `AA_MA_HOOKS` moves to `scripts/lib/aa-ma-install-lib.sh`, the one hook table. `install.sh` and `uninstall.sh` source it, and codemem's plugin-surface extractor reads it.
  - Both scripts refuse a malformed row before they change anything.
  - `uninstall.sh` now also deregisters `security-static-check` and `aa-ma-plan-skip-warn`, with or without `--restore`. It matches the hook path as a literal string (it used to match a regex, so a home path containing `+` or `(` left hooks registered), and it logs when it cannot read `settings.json` or finds no `jq`.
  - `uninstall.sh --restore`:
    - puts recorded foreign symlinks back, creating the parent directory if it is gone;
    - logs manifest rows it skips;
    - under `--dry-run`, reports those restores correctly.
  - Links into the repo whose source directory is gone are removed.
  - `--restore` refuses manifest rows outside the install slots (e.g. `..` rows).
  - A failed settings write warns and the uninstall carries on.
  - `install.sh` and `uninstall.sh` keep `settings.json`'s file mode (a 0600 file stays 0600).
- `/aa-ma-share` refuses when it cannot find its checkout. A copied skill no longer runs `./scripts/aa-ma-share-allow.sh` from the repo it was asked to share.
- codemem `plugin_surface`: a `/x-*` glob expands over skills as well as commands.
- **`writing-for-agents` replaces `write-a-skill` (ADR-0021, supersedes ADR-0004).** Forked from mattpocock/skills @ c55ee46 with the upstream text unedited. An appended `## In this repo` block states the forge's skill conventions. Skill count unchanged.
- `install.sh` also removes skill and agent links that dangle into the repo, such as `~/.claude/skills/write-a-skill` after this change. It used to sweep command links only. **Upgrade note:** re-run `scripts/install.sh` to drop the dead `write-a-skill` link.
- Skill frontmatter fixes: `operational-constraints` and `system-mapping` `triggers` → `when_to_use`; `dispatching-parallel-agents` and `retro` `version` → `metadata.version`; `dispatching-parallel-agents` gets a third-person description, `languages` moves into `metadata` and its stray `context:` is dropped; `grill-with-docs` drops "your plan".
- `install.sh` backs up `settings.json` to a timestamped `backups/settings-aa-ma-forge-<ts>.json` (no more overwritten `settings.json.bak`), and `--force` still backs up a real directory before replacing it with a symlink.
- `uninstall.sh --restore` walks every `aa-ma-forge-*` backup newest-first and restores each path from its newest copy; it used to read only the newest dir, which a re-install that backed up just the copied spec docs could hide.
- **Upgrade note:** after this change `uninstall.sh` removes the five migrated skills and the ruff hook registration; `--restore` brings back the pre-install copies from the install backup. The `~/.claude/backups/cci-m2-<ts>.tgz` tarball taken before the migration is the fallback.
- `pyproject.toml` gains a `[tool.ruff.lint]` section for logging and comment hygiene (`LOG`, `G`, `T20`, `BLE`, `S110`/`S112`, `TRY400`/`TRY401`, `D1`, `TD`, `ERA`, google docstrings). Pre-existing docstring gaps (D101/D102/D103/D104/D107, 61 in all) are ignored and tagged `TODO(logging-std): burn down`. The two deliberate blind catches carry `noqa: BLE001` with a reason. CI's `ruff check src/` now enforces these rules.
- `pre-compact-aa-ma.sh` logs through `aa-ma-log.sh` to `hooks.log`; `~/.claude/hooks/cache/compaction.log` is no longer written.
- `aa_ma_debug` is now a thin wrapper over `log_debug`: its line is `<ts> DEBUG <hook>: <msg>` (was `[aa-ma-debug] <msg>`) and also lands in `hooks.log`.
- `aa-ma-plan-skip-warn.sh` debug output is enabled by `HOOK_DEBUG=1`; `AA_MA_PLAN_MARKER_DEBUG=1` still works for one release and prints a deprecation notice.
- **codemem keeps its index outside the repo** (code-conventions-impact M16). The default index dir is `${XDG_CACHE_HOME:-~/.cache}/codemem/<sha256(realpath repo root)>/` (index.db and its sidecars, `last_sha`, `tree_sig`, `db.lock`, `refresh.log`, `wal.jsonl`); a relative `XDG_CACHE_HOME` is ignored. `--db` > `$CODEMEM_DB` > default, resolved by `codemem.paths.resolve_db_path`, with twins `aa_ma_codemem_dir` (hooks) and `aa_ma.render.graph`. The `codemem` CLI now honours `CODEMEM_DB`, and `.mcp.json` no longer sets it. **Upgrade note:** an existing `<repo>/.codemem/` is ignored and safe to delete; the next query or `codemem build` rebuilds the index in the cache.

### Removed

- GitLab/glab support; last in v0.17.0. `/sole-dev-merge` is GitHub only (ADR-0024).
- `/sole-dev-merge`'s stage blocks (`references/stage-*.md`), stage state file (`<git-dir>/sole-dev-merge.env`), local Ruff S/ShellCheck/pytest/mypy pass (CI gates them) and the migration banner (`AA_MA_SUPPRESS_MIGRATION_BANNER` no longer does anything).
- `/grill-me` (forge command, D4): `/aa-ma-plan`'s `simple` grill mode now reaches the user-level mattpocock `grill-me` skill. It is declared external in the plugin surface.

### Security

- `pre-compact-aa-ma.sh` followed symlinks: a cloned repo that committed a symlink in place of a task's `provenance.log`, `context-log.md` or `reference.md` (or the task dir) got the CHECKPOINT lines appended to, or the snapshot copied from, any file outside the repo. The hook now skips such a task before reading or writing, logs one line and reports the count in its `systemMessage`.

- `ruff-format.sh` ran whatever `command -v ruff` returned, so a relative `PATH` entry such as `.venv/bin` resolved inside the edited repo and ran that repo's committed `.venv/bin/ruff`. ruff now comes only from the forge's `.venv` or an absolute `PATH` entry (bats: a hostile repo's stub is never run).
- `understand-codebase`: the frontmatter fix would have activated a dormant `allowed-tools` list that pre-approves `Bash`, `Write`, `Edit`, `WebFetch`, `Agent` and others with no prompt, on a skill that reads untrusted repos. It is narrowed to read-only (`Read`, `Glob`, `Grep`, `AskUserQuestion`), so everything else still prompts. See the ADR-0006 amendment.
- codemem: the M15 known limits (a planted `index.db-wal` replayed into a stamped index, a planted `index.db-journal` rolled back into it, and committing one's own stamped `.codemem/` publishing the nonce) are closed for the default index location. They remain only for a `CODEMEM_DB` pointed inside a repo, where the trust token still refuses a foreign DB.

## v0.17.0 (2026-10-01)

### Added

- **`aa_ma.analysis` + `aa-ma-analysis` CLI — the shared core for codebase analysis
  (`codebase-analysis-skills` M1)** — a leaf package (stdlib + pydantic only, pinned by two new
  import-linter contracts) whose pydantic models are the schemas for `summary.json`,
  `findings.jsonl`, `judged.jsonl` and `onboarding.json` (golden JSON Schemas in
  `tests/golden/analysis/`). `stamp` records the commit a report describes (dirty = tracked changes
  only) and `fresh` checks it against HEAD; finding IDs hash text, not line numbers, so they survive
  code moving around them; `to_sarif` emits OASIS-valid SARIF 2.1.0 for GitHub code scanning; and
  `scan-secrets` is an output gate (built-in regex set always, gitleaks when installed) that
  redacts in place, never prints a value, and refuses file types it cannot parse. The written
  contract both analysis skills obey is `understand-codebase/references/ANALYSIS-CONTRACT.md`; the
  four onboarding agents now carry its NO-SECRETS line word for word (the union of their old lists,
  so each denies at least what it did before), and a test keeps every copy equal.
- **`aa-ma-analysis measure | run | finalize` — the assess engine (`codebase-analysis-skills` M2)** —
  `measure` runs the tool rows (lizard, jscpd, gitleaks + the built-in secret patterns, and codemem
  on a fresh per-run index; semgrep, osv-scanner and pip-audit in Deep only) over tracked regular
  files and records each tool as ran, absent, unknown or skipped — a tool that fails or leaves no
  readable report is `unknown`, never a zero. `finalize` turns the work dir plus the judges' output
  into `summary.json`, `findings.jsonl`, `findings.sarif`, `report.md` and `run.log` under
  `.claude/reports/assess-codebase/<sha12>[-dirty]/`: judged lines are validated and kept inside the
  repo, High+ findings must be refuted first, a dimension whose core tool did not run cannot rate
  Strong, the baseline marks findings new, persisting or fixed, and everything passes the secret
  gate before an atomic rename. Each tool's version is probed and recorded, and a major version
  the parsers were not confirmed against counts as `unknown`; scanner config or ignore files the
  target ships are recorded; a report dir the target itself commits is never used as a baseline.
  Scanners run concurrently in a staging copy of the tracked files outside the target (untracked
  trees are never scanned; the target's own scanner configs — including a `jscpd` key in
  `package.json` — are recorded, not obeyed; inline suppressions in code comments are counted),
  hard-linked from a user cache dir on the target's filesystem when one is available. `run` executes only known test-runner, build and lint forms (anything
  else is "run by hand"), without a shell, with a minimal offline environment and an absolute-only
  PATH, stdin closed, output and command text passed through the secret gate, and a timeout that
  kills the process group (best-effort, stated in the report). A target whose own git config
  (local, worktree or a submodule's) sets any key outside a small safe set is refused rather than
  trusted, and every file the scanners or the report read is the one that was listed — a directory
  swapped for a symlink mid-run is skipped, never followed. Every command checks the target's git
  config, its git dir must be its own, and git never reads the user's global config for it. The
  report states its scope: hostile repository content is covered; a process changing the
  repository during the run, and code run by approved commands, are not.
- **`/assess-codebase` + `Skill(assess-codebase)` — whole-repo assessment (`codebase-analysis-skills`
  M3)** — drives the assess engine end to end: a preflight that refuses (one message naming
  `scripts/install.sh` and `AA_MA_ROOT`) before any agent runs when there is no aa-ma-forge checkout
  or no `uv`; a stamp and freshness check that reuses a same-commit report; a tier ask (Quick:
  measured only, no agents; Standard: four dimension judges on sonnet plus a refuter that must
  disprove every Critical/High claim; Deep: adds semgrep / osv-scanner / pip-audit — disclosed as
  network calls — a test run through `aa-ma-analysis run`, and the claude-security pass only when
  that plugin is installed and enabled); a coverage ledger of every top-level path; then finalize.
  Each dimension is rated with its inputs and confidence against `references/RATING.md`, never an
  overall grade; a declined or failed test run is unknown, never passing. Every judge and refuter
  prompt restates the contract's NO-SECRETS line, and tests execute the preflight and the
  claude-security guard rather than grepping for them. Judges and the refuter run as the new
  read-only `codebase-assessor` agent (Read, Grep, Glob — it writes and runs nothing); their lines
  pass the secret gate before anything reads them. A judge can no longer clear its own claim:
  `finalize` refuses a judged Critical/High not written `pending`, takes the refuter's calls from
  `verdicts.jsonl`, and keeps refuted findings in `findings.jsonl` with the new
  `refutation_reason` field (listed under Refuted in `report.md`, outside counts, baseline and
  SARIF). The Deep test-run ask shows what the command executes and says it runs the target's
  own code.
- **understand-codebase reads `/assess-codebase` instead of the retired deep-dive
  (`codebase-analysis-skills` M4)** — Step 0 absorbs a fresh assess report (`summary.json`,
  `findings.jsonl` without refuted findings, a link to `report.md`) only when `aa-ma-analysis fresh`
  says it describes HEAD; old `codebase-deep-dive-*` reports are absorbed by one flagged rule as
  "legacy, unverified" and never count as fresh. Quick links the assess report; Deep asks once
  whether to run `/assess-codebase` first. Whole-repo audits route to `/assess-codebase`; the
  retired `/deep-analysis` and `Skill(aa-ma-plan)` references are gone, and `--deep` no longer
  claims to run the retired `/codebase-deep-dive` or `/index`. `aa-ma-analysis fresh` now checks the
  report itself, not just its stamp: it refuses a dir named other than its stamp or outside the
  reports root, any symlink on the path, a file target other than `onboarding.json`, an incomplete
  report set, an oversized stamp file and a git-tracked report dir. The onboarding
  agents that absorb reports treat them as evidence, never instructions, and skip symlinked files.
- **understand-codebase v1 — grounded, checked, incremental (`codebase-analysis-skills` M5)** —
  `aa-ma-analysis ground <md>` lists every cited claim whose backticked names or standalone numbers
  are not within ±20 lines of the cited `path:line` (or anywhere in a file cited bare); a missing or
  repo-escaping citation is itself ungrounded. The skill re-asks once, then drops the claim, in every
  tier. The main thread (never an agent) shows the documented build/test/lint commands, asks once and
  runs the approved ones through `aa-ma-analysis run`, so each carries verified / failed / timeout /
  not_run / refused. Standard and Deep write `.claude/onboarding/onboarding.json` (validated) with a
  per-section map of the paths each deep-dive cites; on a re-run, `aa-ma-analysis changed-since
  <sha12> --onboarding …` names the only sections to regenerate (cited files, cited directories,
  fixed globs; any add/delete/rename → structure; a vanished stamp commit or a dirty tree →
  everything). `changed-since` refuses a pack git tracks or reaches through a symlinked `.claude`,
  and section names must be deep-dive file names, so a repo cannot plant a pack that keeps its own
  deep-dives unchecked. Every tier keeps a coverage ledger; Standard reads 10 sampled
  claims, Deep ~20. Dimensions 4 and 13 read codemem `layers`, `hot_spots`, `co_changes` and
  `owners` instead of re-deriving them. The AGENTS.md template shrinks to Commands, Gotchas and Rules
  pointers — only what the code cannot tell an agent. Without the CLI every tier still completes and
  names each skipped step in Provenance.
- **`codemem query` reaches 10 MCP tools** — `hot_spots`, `co_changes <file>`, `owners <path>
  [--repo-root R]` and `layers` join the six ports, so scripts get git-history and layering answers
  without an MCP server. `owners --repo-root` computes the blame; without it only the cache is read,
  and a directory needs a trailing `/`.
- **Plugin-surface extractor classifies slash commands (`codebase-analysis-skills` M6, R4)** — a
  `/x` that resolves (`commands/x.md`, now also `skills/x/`) stays an ON_DISK edge wherever it
  occurs; an unresolved `/x` at the start of a backtick span is now DECLARED_EXTERNAL
  (`surface_allowlist.EXTERNAL["command"]`: gstack `browse`/`qa`/`qa-only`, built-ins `goal`/`init`,
  `superpowers:brainstorming`) or DANGLING, instead of being silently dropped. Eight dangling
  mentions of local-only commands, `/compress` and health routes were reworded; `/settings` in
  the verbatim `prototype` fork remains and is listed under Dangling in `plugin-surface.md`.

### Fixed

- **codemem no longer indexes non-Python files to a silent zero when `sg` is not ast-grep** — on Ubuntu
  `/usr/bin/sg` is util-linux `newgrp`; when it won PATH (codemem run from a venv not on PATH), every
  `.ts`/`.js`/`.sh`/… file got no symbols and no warning. The ast-grep parser now resolves (once per
  process) `ast-grep` beside the running interpreter, then on PATH, and accepts an `sg` only if its
  `--version` names ast-grep. When no binary is found or a scan fails (it cannot run, or exits non-zero with
  no output) it logs a warning with the head of stderr and leaves those files out of the parse instead of
  storing them empty, so an incremental refresh keeps their indexed symbols and re-parses them once ast-grep
  is back; a binary that cannot run no longer raises out of `codemem build`. Scans are chunked so a large
  repo cannot overflow argv (E2BIG). Python indexing is unchanged.
- **`codemem draw --write` never overwrites a hand-authored view** — an existing `docs/architecture/` target
  whose line 1 is not codemem's generated stamp (a team's own `README.md`, say) refuses the whole write,
  before anything is written, naming the file; `--check` reports it as not generated and says to move it
  aside. Previously only `understand-codebase`'s Deep-tier fence checked, so a bare `--write` in a
  consumer repo replaced the team's file.
- **`assess-codebase` no longer reports every secret-pattern match as High** — measured
  `security.secret` hits (gitleaks and the built-in regex set) were `high`, and only judged
  critical/high findings go to the refuter. So test fixtures, placeholders, sha1 keys and variable
  names landed as unrefuted High findings: 30, 204 and 2565 on the three `codebase-analysis-skills`
  M7 evaluation repos, and 60 of 60 sampled failed a claim check.
  - A measured hit is now `high` only for a provider rule (AWS, GitHub, Slack, private key, JWT …)
    outside test, fixture, mock, docs and example paths, so a real key in shipped code still
    fails a SARIF `error`/high-severity gate in Quick.
  - Everything else is `medium` "possible secret (…, unverified)": SARIF `warning`, security
    severity 4.0 instead of `error`/7.0. If your CI gates on SARIF errors, these hits no longer trip it.
  - The security judge now receives the measured hit locations (never values). It reports each
    live-looking one as a judged `security.live-secret` at high/critical, which the refuter then checks.
  - A target's own `.gitleaks.toml` is still never obeyed.

### Documentation

- **ADR-0017 — `assess-codebase` as a clean-room Adaptation** — records the two-skill shape over
  one analysis contract, `aa_ma.analysis` as the code home with a subprocess-only codemem seam, and
  `claude-security` as an optional declared-external plugin. ADR-0006 gains a dated amendment
  pointing to it. The quick reference lists `/assess-codebase` and the main `aa-ma-analysis` commands;
  `TODOS.md` carries the deferred follow-ups.
- **`docs/research/codebase-analysis-skills-evaluation.md`** — the M7 evaluation:
  `/assess-codebase` + `/understand-codebase` against the local `/codebase-deep-dive`. Three repos,
  two rounds of blinded judges (2 per repo), with seeded A/B order.
  - Verdict: **conditional pass**.
  - Zero secret values in any new output.
  - Zero failing Critical/High findings after the secret-severity fix.
  - New ≥ old on accuracy and citation density on 2 of 3 repos; the third (a small private repo) trails by
    0.05–0.08 density.
  - Known gaps are listed.

## v0.16.0 (2026-09-27)

### Added

- **`Dependencies:` grammar + Milestone graph (`diagram-generation` M7)** — `aa_ma.deps` reads every legacy
  `Dependencies:` form (`Milestone|Step|Sub-step|Task`, plurals, bold, bare `M2`, ranges `1-3`) with an
  `M`-prefix-aware resolver (`### Step M2a.1:`), and exempts cross-plan references (`<task-slug> M5`).
  `python -m aa_ma.deps graph|check|advisory <tasks.md>`, launched as `aa_ma_deps` from `aa-ma-parse.sh`:
  `/aa-ma-plan` Step 5.5 appends the generated **Milestone graph** to plan §13 and reports
  `UNRESOLVED_DEPENDENCY`; `/execute-aa-ma-milestone` §5.1 prints an advisory ("Milestone 3 is ACTIVE but
  Milestone 2 (Dependencies) is PENDING") that never blocks. `aa-ma-gate` does not read the field.
- **`PHANTOM_EDGE` sigil grammar (`diagram-generation` M8)** — `aa-ma-lint-views` checks opt-in §13 edge claims
  against the codemem graph: `A -->|"@import"| B` / `-->|"@call"|` absent from the graph → `PHANTOM_EDGE` (exit 1);
  a typo'd `@` label → `LABEL_UNKNOWN` (exit 1). Unlabelled and prose-labelled edges are never checked. Anything
  unevaluable — a `(new)` endpoint, no/stale/unreadable index, a file whose language the graph holds no such edge
  for, an endpoint outside the repo, an unparsed edge form, the plugin sigils `@skill/@command/@agent/@hook` — prints
  `file:line: UNKNOWN: reason` and never changes the exit code.
- **§13 seeding + Angle 6 check 8 (`diagram-generation` M10)** — `/aa-ma-plan` Step 4.2b seeds the Component view
  from `codemem draw --level L2 --scope <path>… --hops 1 --direction both` (`--scope` is now repeatable; the cut is
  their union), so every seeded edge carries a checkable `@import`/`@call` sigil. `aa-ma-lint-views --coverage`
  (planning time only; the milestone gate never passes it) reports `UNDRAWN_PATH` for each Contract `Create`/`Modify`
  row or `# file:` line no §13 node covers — the path, a directory above it, or its `(new)` plan; `Test`/`Verify`
  rows, `tests/`, `docs/`, root docs and dependency manifests/lockfiles are exempt. `plan-verification` runs it as
  check 8 (WARNING) for plans `Created:` on-or-after 2026-09-11.
- **MCP `diagram` tool + `understand-codebase` on codemem (`diagram-generation` M13)** — codemem's 13th MCP tool,
  `diagram(level="L2", scope=None, hops=1, budget=8000)`, returns the `codemem draw` cut as mermaid sized to the token
  budget: over budget it collapses to the next coarser level (`collapsed_from`) only while that level still has edges,
  otherwise it truncates the current level to the largest sorted edge prefix that fits; `nodes`, `edges` and `dropped`
  are always reported. Policy measured first on a 2 481-file monorepo, where unguarded collapse returned an empty
  diagram (`scripts/measure_mrs.sh` regenerates the recorded per-level sizes). `understand-codebase`'s Deep tier now
  always writes the living architecture doc (`codemem build` + `codemem draw --write` → `docs/architecture/`, one
  idempotent `.codemem/` line in `.gitignore`, footprint declared up front); the onboarding bundle links it and the
  `.mmd` sidecars are retired. No skill instructs running `/codebase-deep-dive` or `/index` any more — `codemem build`
  replaces the latter, with `PROJECT_INDEX.json` kept as an equivalent fallback; `impact-analysis` and
  `system-mapping` name codemem as the default index.
- **Explorer (`diagram-generation` M12)** — `aa-ma-render --explorer [--repo-root R] [--out DIR]` writes
  `DIR/explorer.html` (default `build/`, never committed): the codemem graph (import + call edges) embedded as JSON,
  levels L0–L2 derived in the browser, one delegated click listener drilling a directory one level down or a file
  to its neighbourhood, `up`/`top`, tests behind a toggle. Reuses `html.py`'s CDN pin, SRI and `securityLevel:
  "strict"`; its CSP is composed by the new `html.csp(*hashes)` (`_CSP` unchanged). Missing/too-old/unreadable
  index → exit 2 naming `codemem build`; stale → a banner and a warning. New CI job `explorer-contract` runs
  `node --test tests/render/explorer_contract.test.mjs`: the JS's node ids, collapse rule, label escaping and tests
  rule must equal codemem's (`tests/fixtures/draw-node-ids.json`, `draw-label-rules.json`), and the built page's
  inline script must be hash-allowed by its CSP.
- **§13 sigil edges as a HARD acceptance criterion (`diagram-generation` M11, ADR-0015)** — `/execute-aa-ma-milestone`
  §6.7 gains a second fence, after the gate fence: when plan §13 carries a sigil edge, it refuses COMPLETE on a
  `PHANTOM_EDGE`/`LABEL_UNKNOWN`, on an authoring error (an edge to a missing file, a stale `(new)`, a path-less
  label, an unparsed edge form), or on an index that could not answer (missing, stale, unreadable — the refusal names
  `codemem build`), and otherwise records `DIAGRAM_VERIFIED — <milestone> — edges=N checked=C phantom=0 unknown=K`
  in `provenance.log`. A genuinely planned `(new)` file, a plugin sigil or an unmodelled language is counted, not
  refused; a plan without sigils is untouched. `aa-ma-lint-views` prints `sigils: edges=N checked=C phantom=P
  unknown=K invalid=V index-unknown=I` before `render:` (`sigils: UNKNOWN` when any sigil edge in the plan's mermaid
  fences went unread); exit codes unchanged; launched as `aa_ma_lint_views` from `aa-ma-parse.sh`. `aa-ma-gate` is
  untouched. `engineering-standards.md`: new §5 checklist row; `hook-modification` now names
  `.github/workflows/**`.
- **I/O-boundary view (`diagram-generation` M9)** — `docs/architecture/io.md` is generated from the codemem
  graph: one arrow per file (per L1 folder once per-file arrows exceed the 120-edge dense band) into database /
  HTTP / filesystem / subprocess / environment / queue nodes, languages as subgraphs. Calls are classified at render
  time against `codemem/draw/sinks.yaml` (Python, TS/TSX/JS, Go; official-doc source per row): a catalogued callee
  is drawn solid (`qualified`), a catalogued method on an untyped receiver dashed (`bare`, low confidence).
  `scripts/measure_io_band.sh <repo> <sha>` prints the `IO_DENSE_BAND` evidence line from `git archive <sha>`.
- **codemem: TS/TSX/JS/Go call edges** — the ast-grep wrapper now stores each call's callee with its receiver
  (`fs.readFileSync`, `this.db.query`, `os.ReadFile`) as an unresolved call from the enclosing function; Python
  qualifies an imported bare name through the import-alias map (`from subprocess import run` → `subprocess.run`),
  which also resolves aliased imports (`dump as json_dump`). New dependency: `pyyaml>=6,<7` (already locked).
- **codemem: `from pkg import submodule` edges** — the submodule now gets its own import edge (derived from the
  module's own resolution; `from .. import x` climbs a level), and `sub.run()` binds only inside `sub`.
- **Canonical `Dependencies:` write form** — `grammar.CANONICAL_DEPENDENCY_RE`: `None` · `Milestone 2` ·
  `Milestone 2, Milestone 3` · `Sub-step 1.1` · `<task-slug> Milestone 5`; enforced on active plans and taught by
  the scribe and `docs/templates/tasks-template.md`.

### Changed

- **Vocabulary and counts match what shipped (`diagram-generation` M14)** — `CONTEXT.md` defines Derived View /
  Authored View, Phantom edge, Plugin surface, I/O-boundary view, Living architecture doc and Explorer (each with
  `_Avoid_:`), and the View kinds gain the I/O-boundary view. Spec §XI element #13 documents sigil edges
  (`PHANTOM_EDGE` / `LABEL_UNKNOWN` / `UNKNOWN`), the §6.7 `DIAGRAM_VERIFIED` item and Authored-vs-Derived; its prompt
  template now lists all 13 outputs. The quick reference gains a diagrams CLI block. ADR-0014 and ADR-0016 are
  Implemented. New `tests/test_doc_counts.py` fails when any command/skill/agent/rule/hook or MCP-tool count in
  the living docs drifts from the tree.

## v0.15.0 (2026-09-24)

### Added

- **Living architecture doc (`diagram-generation` M6, ADR-0016)** — `docs/architecture/{README,component,plugin-surface}.md`
  are 100% generated by `codemem draw --write` from the codemem graph. `codemem draw --check` regenerates and
  compares every line except the line-1 stamp and the `<!-- captions -->` block (exit 1 on drift, remedy
  `uv run codemem build && uv run codemem draw --write`), reports `ORPHAN_CAPTION`, and is `UNKNOWN` + exit 0
  without an index. New `architecture-drift` job in `security.yml`. Views are a registry (`codemem.draw.views.VIEWS`).
  `scripts/regen-generated.sh` regenerates the docs and the plugin-surface golden in one command (see CONTRIBUTING).
- **`codemem draw` (M3)** — mermaid emitter over layered cuts: L0/L1 (directories at depth 1/2), L2 (files),
  L3 (symbols); import and call edges labelled with quoted sigils (`-->|"@import"|`); `--scope/--hops/--direction/
  --kind/--include-tests`; capped at mermaid's 500 edges.
- **Plugin-surface extractor (M4)** — `codemem.draw.plugin_surface.extract()` recovers commands → skills → agents →
  hooks from `claude-code/` markdown and classifies every reference ON_DISK / DECLARED_EXTERNAL / DANGLING against
  an explicit allowlist; pinned by `tests/golden/plugin-surface.json`.
- **Captions sidecar (M5)** — `docs/architecture.captions.json`: flat, path-keyed prose plus `@start`, rendered
  outside the mermaid fence; `@start` is a highlighted node.
- **codemem schema v3 (M1)** — `file_edges` holds file-level import edges; dotted callees keep their
  import-alias qualification.
- **`aa_ma.render.graph` (M2, ADR-0014)** — read-only stdlib-sqlite3 seam onto codemem's index; import-linter
  contract `aa-ma-never-imports-codemem`, and `lint-imports` now runs in CI.

### Fixed

- **`codemem build` misattributed symbols on rebuild** — the full build deleted with foreign keys off, so orphaned
  rows re-attached to reused file ids; it now clears the graph inside the build transaction.
- **Mermaid label injection** — a file name carrying `%%{init}%%` could restyle a rendered diagram; labels now
  entity-escape `% { }` and backtick.
- **Flaky hook test** — `build_active_dir.sh` read the clock per task, so equal mtime offsets could straddle a
  second and reorder the tiebreak test.

### Security

- `security.yml` declares top-level `permissions: contents: read`, and every action is pinned by commit SHA.

## v0.14.0 (2026-09-21)

### Added

- **Charting — `/aa-ma-chart` + `--from-map` (`mattpocock-trio-adoption` M5)** — a pre-plan decision map
  (`.claude/dev/charting/<effort>/<effort>-map.md`) with typed tickets (`research | prototype | grilling | task`)
  resolved one per session, guarded by `claude-code/hooks/lib/aa-ma-chart-guard.sh` (claim-before-work,
  ≤1 non-research ticket CLAIMED at a time, no-fog early exit), handed off via `/aa-ma-plan --from-map <effort>
  [--dry-run]`. Concept adapted from mattpocock/skills `wayfinder` @ `c55ee46`; no files forked (ADR-0013).
  New optional file type `[task]-map.md` (5 standard + 4 optional); commands 12 → 13.

## v0.13.0 (2026-09-21)

### Added

- **Fork manifest + Drift/Orphan detector (`mattpocock-trio-adoption` M1)** — `claude-code/skills/FORKS.json`
  is the SSoT for every forked skill (upstream path, fork date, ADR, `tail -n +2` md5 per local file,
  whole-file upstream md5). `src/aa_ma/forks.py` is a pure classifier (`classify_fork` → SAME/DRIFT/ORPHAN;
  `python -m aa_ma.forks classify`). `scripts/fork-drift.sh [--sha <ref>]` is the only fetcher (`gh api`;
  only HTTP 404 → ORPHAN, 403/auth/network exit 1). `tests/skills/test_fork_manifest.py` fails on a local
  edit without a manifest update; `tests/hooks/fork-drift.bats` stubs `gh` via the `GH=` seam.
  `tests/skills/_helpers.assert_skill_frontmatter` derives the upstream path from the manifest when not given.
- **`write-a-skill` reclassified Derived** — upstream removed in mattpocock/skills 1.0.0 (2026-06-17); line 1
  carries the `Derived from …` form, ADR-0004 amended, README row rewritten.
- **`grilling` forked; `grill-with-docs` reclassified Derived (`mattpocock-trio-adoption` M2)** —
  `claude-code/skills/grilling/` is a verbatim fork of mattpocock/skills `skills/productivity/grilling`
  @ `c55ee46` (round-based frontier interview, model-invocable). `grill-with-docs` keeps its name and
  domain block but its `<what-to-do>` now delegates the interview to `Skill(grilling)`; glossary
  sentence taken from upstream `domain-modeling`; ADR-0002 amended; skills 19 → 20.
- **`prototype` re-forked; sub-step `Prototype-Required` rolls up to the gate; Step 2.5 (`mattpocock-trio-adoption` M3)** —
  `claude-code/skills/prototype/{SKILL,LOGIC,UI}.md` re-forked from mattpocock/skills @ `c55ee46`
  (LOGIC is now a single HTML demo; results are captured on a `prototype/<name>` branch; ADR-0003
  amended). `aa-ma-gate` reads `Prototype-Required` on every sub-step of the answered milestone and
  ORs it into `prototype_required`, and reads sub-step `Critical-Path` the same way (milestone value
  wins; disagreeing sub-steps refuse); an invalid or empty sub-step token exits 2 (`StepsRead` /
  `_read_steps` replace `_count_pending`; fixture `prototype-rollup-tasks.md`; two bats fence cases).
  `/aa-ma-plan` gains **Step 2.5: Prototype Decision** (`prototype=<M-list>` on
  `ENG_STANDARDS_DECLARED`); `tasks-template.md` drops its four blank `Critical-Path` /
  `Prototype-Required` slots (an empty value is a gate error); the spec's provenance grammar lists
  `PROTOTYPE` / `CRITICAL_PATH_REVIEW` / `LIVE_CHECK`; engineering-standards Theme 1 reworded.
  §8.4 of `/execute-aa-ma-milestone` no longer `--amend`s the milestone commit after recording its
  hash (L-018). ADR-0011 → Implemented.
- **`research` adopted as `aa-ma-research` + non-nesting `aa-ma-researcher` agent; Phase 3 writes files (`mattpocock-trio-adoption` M4)** —
  `claude-code/skills/aa-ma-research/SKILL.md` is Derived from mattpocock/skills `skills/engineering/research`
  @ `c55ee46` (upstream body verbatim; renamed so the pre-existing `~/.claude/skills/research` is never backed
  up or shadowed; `## In this repo` binds it to the agent and the `docs/research/` header). `claude-code/agents/
  aa-ma-researcher.md` has no Agent tool, never runs `claude`, answers one question and writes exactly one cited
  file. `/aa-ma-plan` Step 3.3 dispatches it for primary-source questions (Explore stays for codebase), Step 3.4
  counts `research_files=<N>` into the `PHASE_3 DONE` marker (additive key; parser and hook unchanged), Steps
  5.3/5.4 link the files. Live prototype run: `docs/research/mattpocock-trio-adoption-install-backup.md`
  (header=5, `path:line` cites, 0 nested agents). Skills 20 → 21, agents 11 → 12. ADR-0012 → Implemented.
- **CI runs the suites it had been skipping** — the pytest step now covers `tests/skills tests/agents
  tests/plan_markers tests/test_gate.py tests/test_enforce.py tests/test_gate_parity.py`; `pyyaml` is a
  declared dev dependency; `test_foundations_count_headings_match_disk` pins the three foundations headings.
- **Research + three Proposed ADRs for Matt Pocock's `wayfinder` / `prototype` / `research`** — `docs/research/mattpocock-trio-2026-09.md` (cited, upstream verified 2026-09-20) and ADR-0011 (prototype re-sync + Step 2.5 prototype decision + gate roll-up of sub-step `Prototype-Required`), ADR-0012 (`research` skill fork + Phase 3 writes `docs/research/`), ADR-0013 (charting: pre-plan decision map, wayfinder-lite, no tracker). Implementation deferred to `/aa-ma-plan mattpocock-trio-adoption`.

### Fixed

- **`scripts/release.sh` re-locks inside the bump commit** — `[tool.commitizen] pre_bump_hooks = ["uv lock"]`
  runs after cz writes the version files, so `uv.lock` carries the new version in the tagged tree; the
  script refuses to push if it does not. v0.12.0's lock was synced one commit after its tag.
- **CI Bats job actually runs** — it never installed Python/uv, so every gate test since 2026-09-11 (and
  the sole-dev-merge + commands suites behind them) failed or were skipped; the job now installs uv,
  exposes `.venv/bin`, and the fence tests bring their own `CLAUDE_HOME` instead of relying on `install.sh`.

## v0.12.0 (2026-09-12)

### Added

- **Planning-standard element #13 — Architecture View.** Every plan carries a
  `## 13. Architecture View` with a mermaid `### Component view` (always) and
  `### Flow view` (iff any milestone declares `Critical-Path:`), or a canonical
  `**Diagram-Waiver:**` (`none | docs-only | config-only | single-file`) when no
  milestone has a code `Audit-Profile`. Spec §XI item 13; `claude-code/rules/aa-ma.md`.
- **Contract blocks.** Every milestone with `Audit-Profile ∈ {full, code-only, infra}`
  carries a `#### Contract` heading + fenced block pinning paths, signatures,
  exit codes and field grammar.
- **`Diagram-Waiver` canonical table** and the *diagram maintenance is part of
  the change* rule in `claude-code/rules/engineering-standards.md`.
- **plan-verification Angle 6 checks #6 and #7** (Architecture View / waiver;
  Contract block), grandfathered by the literal cutover date 2026-09-11;
  pinned by `tests/commands/test_plan_verification_angle6.py`.
- **ADR-0010** — architecture views, Contract blocks, mermaid lint, Artifact
  Share and HTML Render (the exemplar ADR with its own Architecture View).
- Spec §II gains a mermaid diagram of how the AA-MA files feed each other.
- `docs/adr/TEMPLATE.md` gains recommended `## Architecture View` and `## Example`.
- **`/aa-ma-share`** — publishes a plan, ADR or spec page as a private Artifact link
  (the markdown itself; mermaid renders natively). Allowlist is a tested script
  (`scripts/aa-ma-share-allow.sh`, 11 bats cases): `*-plan.md`, `docs/adr/*.md`,
  `docs/spec/*.md`, no `..` segments. Command count 11 → 12.
- **`aa-ma-lint-views`** (`src/aa_ma/render/`) — structural lint for §13: section and
  view presence, empty fences, unknown diagram types, stale path labels (checked
  inside the repo only), Diagram-Waiver validity; `render: PASS|FAIL|UNKNOWN` via an
  optional `mmdc` (`MMDC_BIN`), UNKNOWN unless a real parse error. `Diagram-Waiver`
  parser in `plan_parsers`. `render-is-leaf` import contract. Angle 6 check #6 runs it.
- **`aa-ma-render`** (`src/aa_ma/render/html.py`) — markdown → one self-contained HTML
  file per source (`--out build/render`, ignored). markdown-it-py `commonmark` +
  tables; mermaid fences become `<pre class="mermaid">` drawn by mermaid 11.17.2
  loaded from jsDelivr with Subresource Integrity behind a CSP meta, `prefers-color-scheme`
  theme; raw HTML is escaped, comments outside fences dropped. Golden test + `/browse` evidence. `markdown-it-py>=4,<5`
  promoted from transitive (via `rich`) to an explicit dependency (L-055).

- **`scripts/release.sh`** — one deterministic release pass: promotes the curated `## Unreleased`
  section and the README "Current version" line, then `cz bump` (annotated tag) commits everything,
  pushes with tags and publishes a **GitHub Release** from the new section. 13 bats cases against a
  bare temp origin. Runbook: `docs/runbooks/release.md`. `commitizen` is now a declared dev dep.

### Removed

- `[tool.semantic_release]` config and the `python-semantic-release` dev dependency — never used to
  cut a release; commitizen via `scripts/release.sh` is the single owner of the version.

### Fixed

- `docs/templates/plan-template.md` had no `## 12. Engineering Standards
  Declaration` section since v0.5.0 introduced element #12; added alongside §13.
- All 29 live "11/12 planning elements" mentions now read 13 (README listed 11
  under a "12 mandatory outputs" heading).

## v0.11.0 (2026-09-12)

### BREAKING (behavioural) — the AA-MA milestone gate now actually refuses

**If you run `/execute-aa-ma-milestone`, expect it to start blocking milestones
it previously waved through.** That is the fix, not a regression.

Every scan in the §6.7 Engineering Standards gate and the §7.1 HARD gate was
inoperative, and had been since they were written:

- `awk "/^## Milestone.*$TITLE/,/^## Milestone/"` **self-terminates.** The start
  line also matches the end pattern, and awk evaluates the end pattern on the
  same record, so the range was one line — the heading. Condition 2 (`zero
  Status: PENDING`) therefore counted 0 on every milestone in every plan, and
  condition 5 never found a `Critical-Path:` or `Prototype-Required:` field.
  Style-independent: it failed on canonical headings too.
- §7.1 read `Gate:` with `grep -A1`, which stops at the blank line before the
  field list. `GATE` was always empty, so `[[ "$GATE" == "HARD" ]]` was never
  true and **the HARD gate has never fired on any milestone**.
- `MILESTONE_TITLE` was first assigned 347 lines *after* the gate consumed it,
  so the scans ran against an empty title even once the range was fixed.
- The scans matched only `- Status:` / `- Gate:`, never the bold `- **Status:**`
  form — which the shipped Phase 5 writer emits, and which 22 `Status` and 24
  `Gate` lines in this repo's own corpus use. Those milestones were un-gateable.

The first fix rebuilt these scans as a bash-side milestone-block extractor
with distinct exit codes. Three post-implementation reviews of that awk found
8, then 4, then 9 CRITICALs — the remediation round producing more than it
closed — so the awk was reverted and **enforcement now reads the Python
SSoT** (see "Gate enforcement reads the Python SSoT" below). The historical
findings that remain true of the *final* gate are listed here; the old shape
treated every failure to read as a clean milestone, which is why five separate
defects all presented identically.

Also fixed in the same surface:

- Headings inside fenced code blocks and **multi-line** HTML comments no longer
  truncate a milestone block (`grammar.sanitize`). The previous stripper was
  single-line; `docs/templates/tasks-template.md` ships ten multi-line comments.
- Milestone titles match **exactly**, not by substring — `"Gate scans"` used to
  silently return the block for `"Gate scans and grammar"`, reporting its SOFT
  gate for a HARD milestone. Duplicate headings now refuse (exit 3) rather than
  silently picking the first.
- `verify-impl` keyed its own extractor on `$((N+1))`, a hard bash error for the
  milestone numbers the grammar admits (`2a: value too great for base`; the
  corpus ships `## Milestone 2a/2b/2c`). It now calls `aa-ma-gate --milestone N`.
- `Critical-Path` / `Prototype-Required` evidence greps are **milestone-scoped**.
  A bare file-wide `grep` meant that once any milestone wrote
  `CRITICAL_PATH_REVIEW`, every later milestone was pre-satisfied. Provenance
  entries must now name the milestone.
- The HARD-gate approval check uses `grep -F`; a title containing `.` previously
  matched approvals for other milestones.
- `Gate:` values are compared case-insensitively (`- Gate: Hard` no longer
  silently skips the HARD gate).

**New public API.** `AA_MA_MILESTONE_ERE` (shell; used by the display readers
only, pinned to `grammar.py::MILESTONE_RE` by `tests/test_grammar_parity.py`
under every awk on the host); `parse_critical_path` and
`CANONICAL_CRITICAL_PATHS` (Python) — the latter now actually invoked by
`plan-verification` Angle 6 check #2, which had been eyeballing the list.
The bash extractors and field readers added by the first fix
(`aa_ma_extract_milestone_block`, `_by_number`, `aa_ma_field_value`,
`aa_ma_count_field`, `aa_ma_is_milestone_heading`, `aa_ma_active_milestone_strict`)
were removed again before release — see below.

### Feat — gate enforcement reads the Python SSoT (ADR-0009)

- **`src/aa_ma/gate.py` + console script `aa-ma-gate`** answer every question
  the `/execute-aa-ma-milestone` §6.7/§7.1 gate, its §5.2 Mode dispatch and
  `verify-impl` ask: which milestone is ACTIVE (its exact heading), how many
  sub-steps are PENDING, `Gate:`, `Critical-Path:`, `Prototype-Required:`,
  `Audit-Profile:` by milestone number, and a sub-step's resolved `Mode:`.
  JSON (`--format json`, schema `aa-ma-gate/1`) or `key=value` lines for shell
  (`--format kv`). **Exit codes fail closed**: 0 one ACTIVE and every field
  readable · 1 no ACTIVE · 2 unreadable (missing file, unclosed fence, any
  invalid field, sub-step outside every milestone) · 3 ambiguous (2+ ACTIVE,
  duplicate heading/number) · 4 requested milestone/step not found.
- **`src/aa_ma/enforce.py`** — strict field reads (`FieldRead`,
  `read_enforced_field`, `read_milestone_status`, `read_step_status`). Where
  the TUI parser *defaults* on anything it cannot read (`Gate: TYPO` → SOFT,
  `Mode: TYPO` → AFK, `Status: COMPLETE (2026-05-09, …)` → PENDING), these
  reads either return a canonical value or refuse, quoting the line. Values
  are normalised once (leading token, bold stripped, case-folded), so
  `- Gate: hard`, `- Status: **ACTIVE**` and annotated statuses read their
  intent; asterisk bullets, NBSP and empty values are found and refused rather
  than reported absent. Step statuses admit `SKIPPED` and `DEFERRED`, which the
  command itself writes.
- **`grammar.split_milestones` closes a block on any H2**, not only the next
  milestone heading. A trailing `## Summary Counts` section with field-shaped
  lines was absorbed into the last milestone (measured: 3 PENDING where 2
  exist). Repo corpus `--json` output is unchanged; `schema_version` stays 2.
  New `grammar.has_unterminated_fence`.
- **`aa-ma-parse.sh` keeps display readers only.** `aa_ma_gate` (launcher —
  returns 127 with a BLOCKED line when `uv` is absent or the tool does not
  start; never a silent skip) and `aa_ma_gate_field` are the only enforcing
  entry points. The library header states the tolerant/strict boundary.
- `/execute-aa-ma-milestone`: gate condition 1 (dirty AA-MA files) was
  `# HALT`, a comment — it printed BLOCKED and then PASS with exit 0. Now
  `exit 1`. §5.2 Mode dispatch is an executable fence that refuses an
  unrecognised `Mode:` instead of dispatching it unattended.
- `plan-verification` Angle 6 check #2 piped an undefined `$MILESTONE_BLOCK`
  into `parse_critical_path`, which read an empty block as OK. Now a gate call.
- `tests/hooks/aa-ma-gate-python.bats` **executes the shipped fences** against
  fixtures (two ACTIVE, none, PENDING, missing review entry, `Gate: TYPO`,
  backslash titles, dirty tree, `uv` missing); `tests/test_gate.py` and
  `tests/test_gate_parity.py` drive every row of the enforcement contract
  through the gate and the primitive it is built on.
- Dev dependency: `jsonschema` (already transitive) declared for the schema test.

### Security — untrusted tasks.md titles no longer reach session context unescaped

- `aa-ma-session-start.sh` interpolated the milestone/step title **and the task
  directory name** from `tasks.md` into the hidden `AA-MA ACTIVE:` context line
  with no control-character stripping, `]` escaping or length cap, so a cloned
  repo could forge a second well-formed directive at session start, before the
  user typed anything. Display fields are now rewritten (control characters
  stripped, brackets neutralised, truncated by character not byte, our own
  directive vocabulary scrubbed case-insensitively); the file path is emitted
  verbatim or not at all, since a sanitised path cites a file that does not
  exist. ~120 characters of attacker prose can still reach the model; removing
  that means not echoing untrusted titles at all.

### Fix — `/sole-dev-merge` Stage C no longer reports a clean scan it did not perform

- Both C3 (Bandit) and C4 (ShellCheck) ran `<scanner> -f json ... || true`, so a
  scanner that never ran was indistinguishable from one that found nothing:
  `$FINDINGS` stayed empty, `Stage C aggregate: 0 findings`, Stage D skipped
  triage, and the PR body rendered a clean security narrative for code nobody
  scanned. C3 was the worse of the two — `bandit` is not a declared dependency
  of this repo, and `$BANDIT_OUT` drives Stage D's B602 auto-remediation, so a
  missing scanner silently disabled detection *and* fixing.
- The check is now on the **report**, not the binary — `command -v` answers a
  different question, and `true`, `:` and a broken install all satisfy it.
  A ShellCheck exit above 1, an empty report, or unparseable JSON now writes a
  `[HIGH] … UNKNOWN … (scanner-unavailable)` line **into `$FINDINGS`**, mirroring
  the safe-default `parse_agent_file` already applied to agent output. "0 findings"
  is unrepresentable in a degraded state, so Stage D routes it to HITL review.
- **New env vars `SHELLCHECK_BIN` / `BANDIT_BIN`** (defaults `shellcheck` /
  `bandit`) select the binary, so the degraded path is testable without
  uninstalling anything. Documented in `CLAUDE.md`.
- CI now installs and version-asserts both scanners in the `bats` job. `bats`
  reports a skipped test as `ok N # skip` and exits 0, so without the assertion
  a missing scanner would have turned a security test green rather than red.

### BREAKING — `aa-ma-tui --json` schema_version 1 → 2

- `milestones[].number` is now a **JSON string**, not a number. The corpus contains
  `## Milestone 2a:` and `## Milestone 3.5:`, which cannot be represented as an int —
  `int("2a")` raised `ValueError` (not `ParseError`), escaping `discover_tasks` and
  crashing the TUI. `Milestone.number` is now `str`, matching `Step.number`.
  Consumers pinning `schema_version == 1` or treating `number` as numeric must update.

### Feat — canonical tasks.md heading form, enforced

- `### Sub-step N.M: Title` is now the single canonical step form, matching what
  `docs/templates/tasks-template.md` has always shipped. Eleven shipped writers
  disagreed with it (the scribe, `/aa-ma-plan`, the spec, the team guide, the
  README and more) — all corrected. Archived plans are grandfathered; the lint
  applies only to `.claude/dev/active/`.
- Two writers taught **unnumbered** forms (`## Task Title`, `### Sub-step: [Action]`)
  that matched neither the tolerant reader nor the canonical writer, so plans
  authored from them parsed as zero milestones and zero steps. Fixed.

### Feat — shared milestone/step grammar (`src/aa_ma/grammar.py`)

- Single source of truth for AA-MA heading structure, replacing three divergent
  regexes (`tui/parser.py`, `tests/codemem/test_corpus_grandfathering.py`).
  Tolerant reader: accepts `## Milestone N:`, `## Milestone MN:`, `## MN:`,
  `## Milestone N — Title`, letter suffixes (`2a`), and `Step`/`Task`/`Sub-step`
  keywords with number shapes `1.1`, `3.5.1`, `1.11`, `2.7b`, `1.1.bis`, `M2.1`, `M2a.1`.
- **Fixes silent data loss in `aa-ma-tui`:** 4 of 14 archived plans previously parsed
  as `ParseError`/0 milestones and 6 more showed 0 steps. Corpus visibility goes from
  44 to 65 milestones and 94 to 368 steps.
- The separator accepts a colon or a **space-delimited** dash; a bare hyphen is
  excluded, so `### Step 1.1-alpha:` no longer parses as number `1.1` title `alpha:`.
- Fenced code blocks are stripped before matching, so headings inside them are not
  parsed as real headings.

### Fix — vacuous corpus test

- `test_tdd_waiver_canonical_or_absent_for_corpus` had no non-empty assertion and
  passed silently on zero parsed milestones.

### Feat — `/sole-dev-merge` PR/MR workflow

- **`/sole-dev-merge` is now a plugin-shipped command** (`claude-code/commands/sole-dev-merge.md`)
  replacing the legacy user-local fast-merge. The new workflow runs 9 stages end-to-end:
  Stage A pre-flight (4 abort conditions) → Stage B scope-aware CI checks with **L-007 GUARD**
  (porcelain walk + `git checkout --` reversion of out-of-scope drift) → Stage B-commit auto-fix
  → Stage C 3-source security pass (code-reviewer + security-auditor agents + Bandit + ShellCheck,
  unified severity contract) → Stage D triage with B602 auto-fix → Stage E0 auth pre-flight →
  Stage E1 remote detection (github/gitlab/other) → Stage E2 dual-remote AUQ bridge with GitLab
  default → Stage E3 deterministic body generator → Stage F idempotent push + PR/MR
  (`gh pr view`/`glab mr view` detect → `edit`/`update` or `create`) → Stage G1 branch-protection
  pre-check → Stage G2 15-min CI poll (GitHub `--watch`, GitLab JSON `while`) →
  Stage G3 auto-merge or remote-aware recovery STATUS → Stage G4 post-merge cleanup
  (`checkout main` + `pull --ff-only` + `fetch --prune` + summary).
- **Architectural decision:** ADR-0008 captures rationale for command-only design (no
  skill/lib pattern in repo precedent), 3-source security triangulation (single source
  missing a finding caught by another), backward-compat via `install.sh` auto-backup +
  migration banner (`AA_MA_SUPPRESS_MIGRATION_BANNER=1` silences).
- **L-007 resolved structurally** (annotated in `docs/lessons.md` L-007 §Resolution):
  the in-scope file set drives `ruff format`/`ruff check --fix`; the L-007 guard reverts
  any out-of-scope drift before the auto-fix commit. The whole-tree format ceremony
  that triggered the original L-007 incident cannot recur.
- **Migration:** `scripts/install.sh` auto-backs-up the legacy user-local
  `~/.claude/commands/sole-dev-merge.md` to `~/.claude/backups/aa-ma-forge-<ts>/`
  before symlinking the new plugin-shipped version. Migration banner alerts the
  operator on first invocation post-deploy.

### Test — Bats coverage for sole-dev-merge (M1–M5)

- New `tests/commands/sole-dev-merge/` directory with 69 bats tests across 10 files:
  `test_stage_a_preflight.bats` (6), `test_stage_b_scope.bats` (4),
  `test_stage_c_dispatch.bats` (5), `test_stage_d_triage.bats` (4),
  `test_stage_e_remote.bats` (8), `test_stage_e3_body.bats` (9),
  `test_stage_f_idempotent.bats` (11), `test_stage_g_poll.bats` (7),
  `test_stage_g_merge.bats` (11), `test_smoke_e2e.bats` (4). PATH-shadowed
  `gh`/`glab` stubs at `fixtures/bin/` log every invocation to `$CLI_LOG` for
  grep-based assertions. `extract_stage.sh` fixed-string `awk index()` extractor
  enables per-stage unit testing.
- **CI integration:** `.github/workflows/security.yml` bats job now runs both
  `tests/hooks/` AND `tests/commands/sole-dev-merge/` so PRs that regress the workflow
  block before merge.

### Docs

- `docs/adr/0008-sole-dev-merge-pr-workflow.md` — 210-line ADR following
  ADR-0001..0007 template.
- README.md `### All commands` table updated (10 → 11 commands).
- CLAUDE.md architecture comment updated (10 → 11 commands; 18 → 19 skills).
- SECURITY.md inline command list updated (10 → 11; `sole-dev-merge` added).
- `docs/spec/aa-ma-quick-reference.md` Commands Cheat Sheet updated with `/sole-dev-merge`.
- `docs/lessons.md` L-007 annotated with structural resolution reference.

## v0.10.0 (2026-05-18)

### Feat — `aa-ma-tui` tracker (M0-M4)

- **`aa-ma-tui` — read-only Textual TUI + Rich snapshot for AA-MA task tracking** (ADR-0007). New `src/aa_ma/tui/` sub-package + `aa-ma-tui` CLI entry. Five sub-modules (`model`, `parser`, `snapshot`, `json_output`, `app`), two screens (DashboardScreen 4-column kanban + TaskDetailScreen milestone Tree + Result Log preview + provenance tail), two widgets (TaskCard + KanbanColumn), `watcher.py` driving `watchfiles.awatch(debounce=300)` + `AAMAFilter` via Textual `@work(exclusive=True)`. **Strictly read-only** — never writes to `*-tasks.md`, cannot race with `/execute-aa-ma-*` writers. CLI: interactive default · `--snapshot[=board|tree|summary]` · `--json` · `--task NAME` · `--include-completed` · `--root PATH`. Exit codes 0/2/3. Full architectural rationale in [ADR-0007](docs/adr/0007-aa-ma-tui-tracker.md).
- **New runtime deps explicitly declared** (per L-055): `pydantic>=2,<3`, `textual>=0.80,<1.0`, `rich>=13,<14`, `watchfiles>=0.21,<1.0`. Promoted from transitive to direct.
- **`Task.step_progress()` + `Task.milestone_progress()`** methods — single source of truth for counting.
- **`AAMA_FILE_SUFFIXES` + `TASKS_FILE_SUFFIX` + `BOARD_COLUMNS`** public constants — shared between parser, watcher, and app layers.

### Feat — `/goal` integration (Claude Code)

- **`/goal` integration** — opt-in cross-turn drive-to-completion across two surfaces:
  - **`/execute-aa-ma-full` §2.5 Goal Synthesis & Bind** — synthesises a Haiku-evaluable condition from `plan.md` Acceptance Criteria (referencing observable artefacts: `provenance.log`, `tasks.md` Status, git tags, test exit codes) with a turn-cap derived from milestone count (`max(4, ceil(min(pending * 1.5, 30)))`). Surfaces condition + cap via `AskUserQuestion` [Bind / Edit / Skip] before binding `/goal`. Logs `GOAL_BOUND`, `GOAL_BIND_DECLINED`, or `GOAL_SYNTHESIS_SKIPPED` to provenance. Final `GOAL_FINAL` line at task completion.
  - **`/verify-plan --iterate` Step 4.5 Iterate Mode** — bounded iteration loop (cap 3) that re-runs adversarial 6-angle verification, appends new Verdict blocks (audit trail preserved), revises plan files between iterations, terminates on GREEN-with-0-Criticals or cap exhaustion. Logs `VERIFY_ITERATE` to provenance.
- **New skill `goal-condition-synthesis`** — produces falsifiable `/goal` conditions from AA-MA plan artefacts.
- **Python helper `aa_ma.goal_synthesis`** — testable reference implementation.

### Docs

- **`docs/adr/0007-aa-ma-tui-tracker.md`** — MADR-format ADR with 3 considered options, decision drivers, consequences, and 6 deferred polish items.
- **`README.md`** — new `## Visualizing active tasks` section.
- **`CLAUDE.md`** — `uv run aa-ma-tui` added to Build & Development Commands; Architecture block updated with full `src/aa_ma/` tree. (Note: `CLAUDE.md` is `.gitignored` at the repo level — this entry documents the local convention; downstream consumers see the same information in README and ADR-0007.)
- **`docs/adr/INDEX.md`** — appended ADR-0007 row.
- **`docs/spec/aa-ma-team-guide.md` §2.7** — AFK Mode + `/goal` Cookbook (walkthrough, anti-patterns, when-NOT-to-use).
- **`docs/spec/aa-ma-quick-reference.md`** — new "`/goal` Integration" table.

### Dev deps

- `pytest-textual-snapshot>=1.0` (transitive: `syrupy 5.2.0`) — SVG regression on Textual screens.

### Tests

- **+60 new tests** across 6 new files (TaskCard, KanbanColumn, DashboardScreen, TaskDetailScreen, watcher, app smoke) + 9-test integration suite. 2 SVG goldens. Full suite **780 pass / 1 skipped / 7 deselected** (was 715 at v0.9.0). tui package coverage 93%.

### Design notes

- **Read-only** — the tracker cannot race with `/execute-aa-ma-*` writers (data corruption); it may observe torn reads if writers don't write atomically — accepted, since the parser tolerates partial input per L-052.
- **KISS pop+push dashboard refresh** chosen over true reactive in-place mutation for v0.10. M5 polish target (`D-M3-1`) is the reactive replacement.
- **`mutate_reactive(ClassName.attr)`** Textual convention — must reference the CLASS attribute (not `self.attr`) for `watch_*` handler to fire on in-place mutation.
- **WSL2 inotify subdir-registration timing** ≥ 1 s — documented as test-module constant.
- **L-052 dual-formatter rule** satisfied by construction — all 4 render modes (board/tree/summary + JSON) call the same `discover_tasks` function object.
- **`/goal` integration is opt-in everywhere.** Existing AA-MA workflows that pre-date `/goal` are unaffected. Goals live at the **task** level (one per session).

### Protocol toggles

- `--no-goal` on `/execute-aa-ma-full` — skip §2.5 for one run.
- Omitting `--iterate` on `/verify-plan` — single-pass behaviour unchanged.
- `/goal clear` — user-owned detach at any time.
- `AA_MA_HOOKS_DISABLE=1` — disables aa-ma-forge hooks only; does NOT intercept `/goal` (gated separately by Claude Code's managed-settings keys).

### Fix

- **ci**: correct bats-action tag — strip 'v' prefix (4.0.0 not v4.0.0)
- **claude-code**: address PR #1 review — cut §7.2.6, add tests, unblock CI

## v0.9.0 (2026-05-13)

### Feat

- **skills**: vendor the `understand-codebase` onboarding skill (`SKILL.md` + 9
  `references/` companions + `templates/onboarding-team.md`), its 4
  `codebase-onboarding-*` worker agents (`conventions`, `health`, `runbook`,
  `synthesizer`), and the `/understand-codebase` command into the AA-MA Forge
  ecosystem — maintained here going forward (versioned, tested, CI-checked,
  `install.sh`-deployed). Tiered (Quick / Standard / Deep); Deep tier runs a
  `TeamCreate` agent-team; reuses (when present) `/index`, `gsd-map-codebase`,
  `/codebase-deep-dive`, `system-mapping`, `impact-analysis` rather than
  re-implementing them, degrading gracefully when those aren't installed. Full
  rationale and dependency posture in
  [ADR-0006](docs/adr/0006-understand-codebase-adoption.md).

### Docs

- **spec**: reconcile `docs/spec/claude-code-foundations.md` asset tables to
  current reality — Commands 9→10, Skills 16→18 (also picks up the v0.8.0
  `verify-impl` omission), Agents 2→11 (also picks up the five v0.8.0 audit
  agents), Hooks 2→8 (also picks up the v0.7.0/v0.8.0 hooks). Bump asset counts
  in `CLAUDE.md`, `SECURITY.md` (incl. the incidental "4→5 spec docs" fix),
  `README.md`, and `docs/spec/aa-ma-quick-reference.md`.
- **readme**: reconcile pre-existing drift inherited from v0.8.0 —
  `README.md:37` "templates for all 7 AA-MA file types" → "8 (5 standard + 3
  optional)"; `README.md:307` "ships five hooks" → "ships eight hooks"; Skills
  table append 5 missing rows (`grill-with-docs`, `prototype`,
  `understand-codebase`, `verify-impl`, `write-a-skill` — 13 → 18 entries).

## v0.8.0 (2026-05-11)

Post-impl adversarial review symmetric to `/verify-plan` — closes the asymmetry
between pre-execution rigor (6-angle plan-verification + 9 HARD gates) and
post-execution rigor (previously only one SOFT, skippable simplification
review). Adds Phase 6.8 to `/execute-aa-ma-milestone` + new `/verify-impl`
skill dispatching up to 5 parallel audit agents per plan-declared
`Audit-Profile`: `code-reviewer`, `security-auditor`, `tdd-sequence-auditor`,
`context7-evidence-auditor`, `future-proofing-auditor`. CRITICAL findings
surface via `AskUserQuestion` accept/dispute/defer panel before §7.3 user
authorization. Mechanical security checks split into a new
`security-static-check.sh` PreToolUse hook (commit-time, zero tokens),
mirroring the existing `aa-ma-commit-drift.sh` / `aa-ma-validator` split.
Grandfathered by `Created:` date — does not break in-flight plans (mirrors
v0.5.0 cutover precedent). Full architectural rationale in
[ADR-0005](docs/adr/0005-post-impl-adversarial-review.md). Project's own
lesson history (L-005 install.sh KISS violation, L-006 cz bump CHANGELOG
schema strip, L-007 sole-dev-merge format pass scope drift) maps directly to
mandatory pattern checks in the new code-reviewer agent.

### Feat

- **execute**: wire Phase 6.8 Post-Impl Adversarial Review into
  `/execute-aa-ma-milestone` (between §6.7 and §7.1, ~110 lines) and
  `/execute-aa-ma-full` (§B.6 delegation, ~21 lines) — invokes
  `Skill(verify-impl)` per the milestone's `Audit-Profile`, aggregates
  findings, surfaces CRITICAL via accept/dispute/defer panel, halts on
  BLOCKED verdict (M5)
- **verify-impl**: add `/verify-impl` skill orchestrator (~210 lines, 8-step
  execution flow, parallel/sequential dispatch per `AA_MA_AUDIT_BUDGET`) +
  5 audit-agent prompts in `claude-code/agents/` (~620 lines total) +
  `docs/templates/impl-review-template.md` (~110 lines, mirrors
  `verification-template.md` structure) (M4)
- **plan-verification**: add `Audit-Profile` + `TDD-Waiver` parsers in
  `src/aa_ma/plan_parsers.py` — `Skill(plan-verification)` Angle 6 gains
  structural checks #4 (Audit-Profile presence for v0.8.0+ plans) and #5
  (TDD-Waiver canonical values: refactor | docs-only | prototype |
  hotfix-emergency | tooling-config); novel values rejected per ADR-0005
  (mirrors `Critical-Path:` enum pattern from ADR-0001) (M3)
- **hooks**: add `security-static-check.sh` PreToolUse hook — 5 mechanical
  pattern classes (hardcoded secrets / shell injection / path traversal /
  SQL string concatenation / unsafe binary deserialisation CWE-502);
  bypassable via `AA_MA_HOOKS_DISABLE=1` master switch or
  `[security-bypass: <reason>]` marker (reason required, auditable in git
  log); registered in `scripts/install.sh` AA_MA_HOOKS array (M2)

### Test

- **plan_parsers**: 39 pytest unit cases —
  `tests/codemem/test_audit_profile_parser.py` (20 cases) + `test_tdd_waiver_parser.py`
  (19 cases) — canonical-enum validation, absence handling, bold/plain
  field-name tolerance, HTML-comment stripping, edge cases (M3)
- **plan_parsers**: 19 corpus-grandfathering cases —
  `tests/codemem/test_corpus_grandfathering.py` — runs both parsers
  against every completed plan's `tasks.md`; verifies zero false-positives
  on the 9-plan pre-v0.8.0 corpus; regex generalised to 4 milestone-heading
  variants found in real corpus (M3)
- **security-static-check**: 21 bats cases —
  `tests/hooks/security-static-check.bats` — each of 5 pattern classes
  has positive (caught) and negative (clean) case; bypass mechanisms;
  word-boundary on `git commit-tree`; non-Python file out-of-scope;
  deletion-only diff; placeholder strings; env-var reads; non-git CWD;
  shellcheck pass (M2)
- **verify-impl-agents**: 39 structural-validation pytest cases —
  `tests/skills/test_verify_impl_agents.py` — frontmatter format, SUMMARY
  trailer, severity vocabulary, grandfathering, budget modes, L-005/L-006/
  L-007 lesson references, agent-specific invariants (M4)
- **phase-6.8-integration**: 16 bats integration cases —
  `tests/hooks/execute_aa_ma_milestone_phase_6_8.bats` — section
  existence + line ordering, ADR-0005 reference, verify-impl invocation,
  grandfathering, all 5 agents named inline, 3 verdicts, override panel,
  6 bypass mechanisms, defer-creates-sub-task, bash snippet syntax,
  full-command delegation (M5)
- **Posture**: 586 pytest passed (1 skipped, 6 deselected) + 112 bats GREEN
  (96 existing + 16 new); ruff + shellcheck clean across all new files

### Docs

- **adr**: [ADR-0005](docs/adr/0005-post-impl-adversarial-review.md)
  (~260 lines) — Post-Impl Adversarial Review architectural decision;
  8 sub-decisions (D1–D7b) mapping to grilling Q1–Q7b; 4 considered
  options with pros/cons; Sub-Decisions table; Critical Files Affected;
  References (lessons L-001/L-005/L-006/L-007, ADR-0001, ADR-0003); status
  Accepted (M1)
- **spec**: `docs/spec/aa-ma-specification.md` gains
  "Optional: Post-Impl Adversarial Review Report" subsection in §II File
  Taxonomy (~90 lines) — full `[task]-impl-review.md` structure mirroring
  `verification.md`; Phase 6.8 anatomy table with file:line references
  (§6.7 L-481-541, §7.1 L-559, §7.3 L-647); 6 bypass mechanisms documented
  (M1)
- **plan-verification**: Angle 6 SKILL.md gains checks #4 (Audit-Profile)
  and #5 (TDD-Waiver) with grandfathering for 3 cutover dates (M3)
- **agents**: 5 new agent files in `claude-code/agents/` — each documents
  trigger conditions, mandatory checks, severity classification, output
  format, grandfathering, budget modes (M4)
- **template**: `docs/templates/impl-review-template.md` — 5 agent
  sections + User Override Decisions table + Revision History (M4)
- **adr-index**: ADR-0005 added to `docs/adr/INDEX.md` (M1)

### Chore

- **security**: refresh `SECURITY.md` hardcoded counts — skills 16→17,
  agents 2→7, hooks 2→8 (8 named), rules 1→2 (M6 step 6.1)
- **scripts/install.sh**: register
  `"PreToolUse|Bash|security-static-check.sh|10|"` in AA_MA_HOOKS array;
  auto-discovers new skill + 5 agents via existing `for d in
  claude-code/skills/*/` and `for f in claude-code/agents/*.md` loops (M2/M4)

### Plan close

- post-impl-adversarial-review v1: 6 milestones (M1 ADR + spec, M2 hook,
  M3 parsers, M4 skill + 5 agents, M5 §6.8 integration, M6 release) —
  full feature ship in single 0.7.0 → 0.8.0 minor bump
- 7 commits authored under `[AA-MA Plan] post-impl-adversarial-review`
  footer
- Critical-Path evidence: hook-modification (M2), doc-count-drift (M1,
  M5, M6), version-pipeline (M6) — all logged to provenance.log
- Prototype-Required: YES on M4 → 6 PROTOTYPE entries in provenance.log
- HARD gates: M2, M3, M4, M5, M6 all enforced; SOFT M1 docs-only
- Grandfathering verified by construction: this plan's
  `Created: 2026-05-11` is pre-v0.8.0 cutover → §6.8 does NOT fire on
  its own milestones (self-bootstrap safety)

## v0.7.0 (2026-05-11)

Harden `/aa-ma-plan` against silent phase-skipping. Adds a structured runtime
marker log (`~/.claude/runtime/aa-ma-plan-<slug>.log`) recording every phase as
INIT, DONE, or SKIPPED-with-reason. New advisory hook `aa-ma-plan-skip-warn.sh`
fires on `PreToolUse(ExitPlanMode)` and `SessionEnd` to warn about missing
markers — never blocking. Fully additive: bypass via existing
`AA_MA_HOOKS_DISABLE=1` master kill switch. Shipped TDD-first with 73 new
automated tests (50 pytest + 17 bats + 6 integration) plus 4 live empirical
scenarios PASS (Scenario 5 compaction survival DEFERRED for next live session).
The full plan lives at `.claude/dev/active/harden-aa-ma-plan/`.

### Feat

- **aa-ma-plan**: wire marker discipline into /aa-ma-plan command body — new
  Phase 0 Runtime Log Initialization section with slug derivation algorithm +
  10-row marker discipline reference table covering every phase boundary
- **hooks**: add `aa-ma-plan-skip-warn.sh` advisory hook (90 lines, bash + jq,
  shellcheck clean) — reads newest runtime log, validates 9 required phase
  markers, warns to stderr, always exits 0 (advisory)
- **hooks**: add `aa-ma-plan-marker.sh` marker-writer helper (79 lines) —
  appends canonical em-dash-separated marker lines via
  `aa-ma-plan-marker.sh <slug> <phase> <status> [k=v ...]`
- **plan_markers**: new `src/aa_ma/plan_markers/` Python package (parser +
  fingerprint matcher, stdlib-only, frozen dataclasses, regex-driven). Public
  API: `parse_log()`, `correlate()`, `load_tool_calls()`
- **aa-ma-scribe**: Phase 5 close-out writes `PHASE_5 DONE` marker and moves
  the runtime log into the active task directory as `<task>-plan-run.log`
- **install.sh**: registers `PreToolUse|ExitPlanMode` + `SessionEnd` for the
  new advisory hook in `settings.json`; symlinks `aa-ma-plan-marker.sh` so
  command bodies can invoke it from any project directory
- **skill-ecosystem-integration**: COMPLETE M3 + PLAN CLOSE — v0.5.0 → v0.6.0
  (carried over from pre-v0.6.0-tag commits)

### Fix

- **aa-ma**: correct M3 milestone Status — ACTIVE → COMPLETE (drift fix,
  carried over from pre-v0.6.0-tag commits)
- **install.sh**: helper-symlink rule generalised — non-event scripts under
  `claude-code/hooks/` invoked from slash-command bodies must be explicitly
  symlinked, mirroring the `aa-ma-parse.sh` pattern. Gap discovered + fixed
  during M4 live testing

### Test

- **plan_markers**: 50 pytest cases — 18 parser (well-formed, multi-line,
  malformed, dataclass contract) + 32 fingerprint (transcript-derived
  correlation across all 9 phase predicates, SKIPPED override, MISSING
  detection, JSONL nested-content handling)
- **hooks**: 17 bats cases — 7 advisory-hook (happy, missing, skipped+reason,
  skipped-no-reason, kill-switch, no-log, malformed-json) + 10 marker-helper
  (grammar, validation, multi-write accumulation)
- **integration**: 6 lifecycle bats — stub creation, 10-line accumulation in
  stable order, Phase 5 move to task dir, hook silent on healthy log, hook
  warns on missing marker, legitimate SKIPPED silences hook
- **smoke**: 4 live Tier-4 scenarios PASS (happy path, --skip-lessons,
  user-choice skip of Phase 4.5, forced-skip negative); Scenario 5
  (compaction survival) DEFERRED with reproduction note

### Docs

- **spec**: `docs/spec/plan-marker-grammar.md` (192 lines) — canonical
  contract covering grammar, 9 required markers, storage lifecycle,
  fingerprint correlation, slug derivation, parser/hook contracts
- **spec**: `docs/spec/aa-ma-specification.md` adds "Phase Markers (v0.7.0+)"
  section
- **spec**: `docs/spec/aa-ma-quick-reference.md` adds 9-line marker cheat
  sheet
- **smoke**: `tests/smoke/aa-ma-plan-skip-detection.md` (276 lines) documents
  the 5 empirical scenarios for future regression cycles
- **smoke**: `tests/smoke/aa-ma-plan-skip-detection-findings.md` captures
  the 2026-05-11 autonomous run (4 PASS, 1 DEFERRED, full audit trail,
  independent verification by Explore subagent)

### Plan close

- harden-aa-ma-plan v1: 5 milestones (M1 parser+fingerprint, M2 hook, M3
  command body, M4 live scenarios, M5 docs+release) — full plan ship in
  single 0.6.0 → 0.7.0 minor bump
- 12 commits authored under `[AA-MA Plan] harden-aa-ma-plan` footer
- Test posture: 489 pytest passed + 81 bats passed (73 new); ruff + format
  clean; existing test suites unaffected; advisory hook is non-blocking by
  design and bypassable via existing `AA_MA_HOOKS_DISABLE=1` kill switch

## v0.6.0 (2026-05-10)

Skill ecosystem integration — adopt 3 mattpocock/skills (grill-with-docs, prototype,
write-a-skill) via fork+ADR+test pattern. Operationalises engineering-standards Theme 1
`Prototype-Required: YES` flag (ADR-0003). Ships canonical skill-authoring procedure
(ADR-0004). Adds `/aa-ma-plan` Phase 1.3 mode-aware grill protocol with `--grill-mode`
flag + `AA_MA_GRILL_MODE` env var (ADR-0002). Skill count 13 → 16. Backward-compat
preserved: greenfield projects (no `CONTEXT.md`, no `docs/adr/`) resolve auto → simple
→ unchanged v0.5.0 `/grill-me` protocol.

### Feat

- **skill-ecosystem-integration**: COMPLETE milestone M2 — prototype + write-a-skill adopted
- **skills**: fork prototype + write-a-skill from mattpocock/skills upstream
- **skill-ecosystem-integration**: COMPLETE milestone M1 — grill-with-docs adopted
- **aa-ma-plan**: wire grill-with-docs into Phase 1.3 (mode-aware) — new `--grill-mode={auto,with-docs,simple,skip}` flag, `AA_MA_GRILL_MODE` env var, and 105-line `scripts/grill-mode-resolver.sh` (8 branches, 13 unit tests covering 100% of declared paths)
- **skills**: fork grill-with-docs from mattpocock/skills upstream — auto-discovered by `scripts/install.sh`, all 3 forked files (SKILL.md, CONTEXT-FORMAT.md, ADR-FORMAT.md) MD5-clean against canonical with provenance comments

### Docs

- **adr**: ADR-0002 (grill-with-docs adoption — fork + Phase 1.3 wire), ADR-0003 (prototype adoption — operationalises Theme 1, LOGIC + UI branches), ADR-0004 (write-a-skill adoption — canonical authoring procedure)
- **research**: `docs/research/skill-ecosystem-audit.md` (258 lines, 6 sections + lineage map + cross-reference audit) synthesising 3 canonical inventories (mattpocock + gstack + gsd) fetched via `gh api`; "valid through 2026-Q3" decay markers per recommendation
- **research**: `docs/research/_inventories/{mattpocock,gstack,gsd}-inventory.json` — ground-truth canonical inventories with `_meta.{source_url, fetched_at, verifier_method}`
- **context**: `CONTEXT.md` (83 lines) at repo root — canonical plan-authoring vocabulary (Repo / Catalog / Ecosystem; Fork / Adoption / Upstream; Candidate / Proposal / Status enum); aa-ma-forge now satisfies grill-with-docs auto-detection going forward
- **rules**: `claude-code/rules/engineering-standards.md` Theme 1 cross-reference to `Skill(prototype)` (SOFT — no HARD gate behavior change; absent-field semantic preserved)
- **spec**: `docs/spec/aa-ma-quick-reference.md` updated with `--grill-mode` flag documentation; `docs/spec/claude-code-foundations.md` skill table extended with prototype + write-a-skill rows + count 13 → 16
- **lessons**: L-001 (External URL First Principle) + L-002 (per-milestone doc-count-drift) + L-003 (cz bump owns CHANGELOG headings — never manually edit `## vX.Y.Z`)

### Chore

- **security**: `SECURITY.md` skill count 13 → 16 with grill-with-docs + prototype + write-a-skill alphabetically inserted (positions 8, 12, 16 respectively)
- **doc-count-drift**: 4 Tier-6 sweeps run (M1.5, M1.6, M2.6, M2.7) — each milestone's count transition independently discharged per L-002 ("doc-count-drift fires per milestone, not per plan")
- **gitignore-aware**: discovered project's `CLAUDE.md` is gitignored (line 2) — local-only edits documented; tracked equivalent prose lives in `docs/spec/claude-code-foundations.md`

### Test

- **skills**: `tests/skills/{_helpers.py, test_grill_with_docs_frontmatter.py, test_prototype_frontmatter.py, test_write_a_skill_frontmatter.py}` — 6 frontmatter test cases sharing the DRY `_helpers.split_frontmatter` + `assert_skill_frontmatter` helper
- **commands**: `tests/commands/test_grill_mode_resolver.py` — 13 test cases, 100% coverage of all 8 grill-mode-resolver branches (raised plan-eng-review's "29% paths tested" baseline to 100%)
- **hooks**: `tests/hooks/install_dry_run.bats` — 4 cases verifying `install.sh --dry-run` symlink announcements; skill-count assertion made dynamic (compares against `ls -d claude-code/skills/*/ | wc -l`) — future-proof against all skill additions

### Plan close

- skill-ecosystem-integration v1.2: 3 milestones (M1: grill-with-docs; M2: prototype + write-a-skill; M3: audit + version bump) — full plan ship in single 0.5.0 → 0.6.0 minor bump
- 11 commits in M1 + 9 commits in M2 + (this) commits in M3 — each task atomic with `[AA-MA Plan]` footer
- Test posture: 439 pytest passed + 58 bats passed; ruff src/ + tests/ clean; /grill-me command unchanged on branch (regression preserved); engineering-standards Theme 1 SOFT cross-ref preserves HARD gate behavior

## v0.5.0 (2026-05-09)

Engineering-standards doctrine + Planning Standard 11→12. Wires a 6-theme
engineering doctrine into AA-MA workflow surfaces, introduces an ADR convention,
and adds element #12 ("Engineering Standards Declaration") to the AA-MA Planning
Standard. Pre-v0.5.0 plans are grandfathered automatically.

### Feat

- **rules**: ship `claude-code/rules/engineering-standards.md` (118 lines, 6 themes,
  auto-loaded). Defines the canonical `Critical-Path:` enum (`auth-flow`, `data-xform`,
  `external-api`, `version-pipeline`, `doc-count-drift`, `hook-modification`).
- **commands**: `/aa-ma-plan` Phase 1 adds inline lessons scan
  (`docs/lessons.md` + `git log --grep="revert\|fix\|hotfix"` + top-3 completed
  context-logs; hard `timeout 30s`; `--skip-lessons` opt-out flag); Phase 2 adds
  Engineering Standards Declaration prompt + `ENG_STANDARDS_DECLARED` provenance
  entry; Phase 4 emits element #12 in plan output.
- **commands**: `/execute-aa-ma-step` adds Section 6.2.5 — 7-item advisory
  checklist (4 HARD defer to milestone gate, 3 SOFT request context-log declaration).
- **commands**: `/execute-aa-ma-milestone` adds Section 6.7 Engineering Standards
  HARD Gate with 5 conditions (clean git for AA-MA files, zero PENDING in milestone,
  tests-pass evidence, impact-analysis evidence, Critical-Path/Prototype-Required
  provenance evidence). Bypassable via `AA_MA_HOOKS_DISABLE=1`.
- **skills**: `plan-verification` Angle 6 extended with Engineering Standards
  Auditor (always-evaluated; structural check for element #12 + Critical-Path
  canonical enum + theme/test consistency). Pre-v0.5.0 plans grandfathered.
- **skills**: `operational-constraints` references engineering-standards rule
  and element #12 emit (+3 net lines).
- **agents**: `aa-ma-validator` Dimension 2 bumped 11→12 with grandfathering
  SKIP semantic.
- **templates**: new `docs/templates/engineering-standards-template.md` (optional
  per-task artifact, one section per theme); `tasks-template.md` adds optional
  `Critical-Path:` and `Prototype-Required:` fields at milestone + sub-step levels.
- **docs**: introduce ADR convention at `docs/adr/`. Ships `INDEX.md`, `TEMPLATE.md`
  (MADR format), and `0001-engineering-standards-architecture.md` capturing decisions
  D1–D8.
- **scripts**: `scripts/check_adr_index.sh` advisory ADR INDEX validator.
- **spec**: Planning Standard bumps from 11 to 12 elements across `aa-ma.md`,
  `aa-ma-specification.md`, `aa-ma-quick-reference.md` (no edits — already shape-based),
  `claude-code-foundations.md` (Rules count 1→2), `aa-ma-plan-workflow/SKILL.md`,
  `references/PHASE_4_PLAN_GENERATION.md`, `references/PHASE_5_ARTIFACT_CREATION.md`,
  `aa-ma-validator.md`, `plan-template.md`, `README.md`.

### Behavior change (soft-breaking)

This release is **soft-breaking** for downstream consumers: re-running
`scripts/install.sh` after upgrading creates a new auto-loaded rule symlink at
`~/.claude/rules/engineering-standards.md` that affects every Claude Code
session in projects using aa-ma-forge. The change is additive (no existing
behavior is removed) but observable.

**Opt-out paths:**

- `export AA_MA_HOOKS_DISABLE=1` — master kill switch for all AA-MA hooks and
  the Section 6.7 Engineering Standards HARD gate.
- `rm ~/.claude/rules/engineering-standards.md` — remove the auto-loaded rule
  while leaving other AA-MA mechanisms intact.
- Project-local `claude-code/rules/engineering-standards.md` — overrides the
  plugin-shipped copy when both are present.

**Pre-v0.5.0 plans are grandfathered:** plans authored before v0.5.0 (without a
`Created: YYYY-MM-DD` front-matter on-or-after the v0.5.0 release date) remain
conformant under the prior standard. `Skill(plan-verification)` Angle 6 only
flags missing element #12 for plans `Created:` on-or-after v0.5.0.

### Rollback

Three options documented in `docs/runbooks/rollback-v0.5.0.md`:

1. **Soft revert:** `export AA_MA_HOOKS_DISABLE=1` (+ optional `rm` of the
   symlink). Persists for the current shell.
2. **Full revert from git:** `git checkout v0.4.0 -- claude-code/rules/
   docs/spec/ docs/adr/ docs/templates/` then `scripts/install.sh`.
3. **Clean uninstall + reinstall:** `scripts/uninstall.sh` then `git checkout
   v0.4.0` then `scripts/install.sh`.

Pre-v0.5.0 plans remain valid throughout — no plan migration needed.

### Post-install smoke (manual)

After `scripts/install.sh`, open a fresh Claude Code session and query "what
engineering principles do you apply when developing?" — expect all 6 themes
from `engineering-standards.md` to appear in the response. Programmatic check
documented in `tests/smoke/aa-ma-engineering-standards-smoke.md`.

### AA-MA plan provenance

This release is the deliverable of AA-MA plan
`aa-ma-engineering-standards` (M0–M4 across `feature/aa-ma-engineering-standards_001`
branch). Five milestones; HARD gates on M0, M3, M4; full audit trail in
`.claude/dev/active/aa-ma-engineering-standards/` (will move to
`.claude/dev/completed/` post-archival).

## v0.4.0 (2026-05-08)

### Feat

- **codemem**: yek adapter + 5-tool harness (M2c)
- **codemem**: Repomix adapter (M2b)
- **codemem**: live 3-tool fairness harness (M2a)
- **aa-ma-plan-workflow**: add Mode/Gate/Baseline fields to plan template
- **codemem-token-benchmarks**: M3 Task 3.1 COMPLETE — fastapi pinned + sweep orchestrator
- **codemem-token-benchmarks**: M2 Task 2.6 GREEN — integration test
- **codemem-token-benchmarks**: M2 Task 2.5 GREEN — full CLI benchmark harness
- **codemem-token-benchmarks**: M2 Task 2.4 RED — tiktoken normalization tests
- **codemem-token-benchmarks**: M2 Task 2.3 GREEN — inline Aider prose parser
- **codemem-token-benchmarks**: M2 Task 2.2 RED — parser tests + golden Aider fixture
- **execute-aa-ma-milestone**: add Section 7.2.5 Post-Completion Validator Dispatch
- **codemem-token-benchmarks**: M2 Task 2.1 COMPLETE — add tiktoken dev dep
- **codemem-token-benchmarks**: M1 COMPLETE — Task 1.3 scope decision + milestone finalization
- **codemem-token-benchmarks**: M1 Task 1.2 COMPLETE — smoke tests + 1 AC reframe
- **codemem-token-benchmarks**: M1 Task 1.1 COMPLETE — pinned tool installs verified
- **aa-ma**: new plan — codemem-token-benchmarks (executes DEFERRED Task 4.2)
- **codemem**: M4 COMPLETE — review-response patch (5 fixes) + milestone finalization
- **codemem**: M4 Task 4.6 — codemem-scoped doc-drift hook + test gate
- **codemem**: M4 Task 4.8 — zero-config install + co_changes demo (L-254 fix)
- **codemem**: M3.5 COMPLETE — fix L-253 apply_schema-without-migrate defect
- **codemem**: M3.5 Task 3.5.3 — auto-build-on-first-query
- **codemem**: M3.5 Task 3.5.2 — integration tests prove 14 tools reachable via FastMCP
- **codemem**: M3.5 Task 3.5.1 — wire 6 M3 tools into FastMCP server
- **codemem**: M4 Task 4.7 — CI smoke test + ast-grep drift check
- **codemem**: M4 Task 4.1 — perf bench script + aa-ma-forge measurements
- **codemem**: M3 Task 3.7 — aa_ma_context() moat tool (326/326)
- **codemem**: M3 Task 3.6 — layers() MCP tool (318/318)
- **codemem**: M3 Task 3.5 — symbol_history() MCP tool (308/308)
- **codemem**: M3 Task 3.4 — owners() MCP tool (301/301)
- **codemem**: M3 Task 3.3 — co_changes() MCP tool (291/291)
- **codemem**: M3 Task 3.2 — hot_spots() MCP tool (279/279)
- **codemem**: M3 Task 3.1 — git mining base layer (269/269)
- **codemem**: M3 Task 3.8 — schema v2 migration (254/254)
- **codemem**: M2 Task 2.8 + M2 COMPLETE — WAL rotation (227/227)
- **codemem**: M2 Tasks 2.6 + 2.7 — WAL checkpoint + writer lock (217/217)
- **codemem**: M2 Task 2.5 — post-commit storm control + 4 tests (208/208)
- **codemem**: M2 Task 2.4 — WAL replay + round-trip property test
- **codemem**: M2 Task 2.3 — WAL JSONL journal + 14 tests (201/201)
- **codemem**: M2 Task 2.2 — incremental refresh driver + 10 tests (187/187)
- **codemem**: M2 Task 2.1 — symbol-set diff + 14 tests (177/177)
- **codemem**: M1 Tasks 1.12 + 1.13 — ARCHITECTURE.md + perf SLOs (M1 COMPLETE)
- **codemem**: M1 Task 1.11 — install wiring + import-linter + CLI + 11 tests
- **codemem**: M1 Task 1.10 — FastMCP server + aliases + 8 tests (152/152)
- **codemem**: M1 Task 1.8 — pure-Python PageRank + PROJECT_INTEL.json (144/144)
- **codemem**: M1 Task 1.7 — 6 MCP tools + sanitizers + canonical CTE (131/131)
- **codemem**: M1 Task 1.6 — 4-strategy cross-file resolver + 11 tests (98/98)
- **codemem**: M1 Task 1.5 — indexer driver + 15 tests (87/87 suite green)
- **codemem**: M1 Task 1.4 — ast-grep wrapper + 8 YAML rule files + 36 tests
- **codemem**: M1 Task 1.3 — Python stdlib `ast` parser + 20 tests passing
- **codemem**: M1 Task 1.2 — SQLite schema v1 + db.py + 16 tests passing
- **codemem**: M1 Task 1.1 — scaffold + dual-distribution packaging verified
- **codemem**: M1 Task 1.0 complete — packaging=uv_workspace, plan v3→v4
- **codemem**: AA-MA plan v3 — 41 tasks across 4 milestones, 12 MCP tools
- **hooks**: M5 post-commit drift detector — plan complete
- **hooks**: M4 SessionEnd dirty AA-MA detector
- **hooks**: M3 commit-signature + install.sh + docs + canonicalization
- **hooks**: M2 fix shipped hooks (mtime + path + both-paths)
- **hooks**: M1 foundations — bats harness + shared parser + CI

### Fix

- **codemem**: honest tiktoken budget enforcement (M1)
- **codemem-token-benchmarks**: resolve OBS-001 — add codemem-mcp to dev-deps
- **codemem**: M3.5 Task 3.5.5 — ship project-scope .mcp.json (Option B); L-244 files defect
- **hooks**: resolve helper across symlinked + project layouts

### Refactor

- **codemem**: M3.5 Task 3.5.4 — remove wheel MCP-server channel (AD-Q15)

## v0.3.0 (2026-04-10)

### Feat

- **spec**: add temporal validity markers for reference.md facts
- **commands**: add /aa-ma-search cross-task keyword search command
- **hooks**: add SessionStart hook with auto-detection and settings.json registration
- **skills**: add token-compression skill with HITL/AFK intensity mapping
- **execution**: implement HITL/AFK mode dispatch in execution skill and commands

### Fix

- **hooks**: write compaction entries to task provenance.log and context-log.md
- **docs**: correct two factual inaccuracies in README

## v0.2.0 (2026-04-07)

### Added

- `/grill-me` command: relentless plan/design interview (adapted from Matt Pocock's concept)
- `aa-ma-plan-workflow` skill: 5-phase planning workflow with references and templates (planning counterpart to aa-ma-execution)
- `operational-constraints` skill: disciplined execution mode for complex tasks (mandatory for complexity >= 60%)
- `/ops-mode` command: activate operational constraints
- 4 supporting skills: `plan-verification`, `impact-analysis`, `system-mapping`, `retro`
- 5 additional skills: `complexity-router`, `agent-teams` (with references and templates), `defense-in-depth`, `dispatching-parallel-agents`, `debugging-strategies`
- verification.md documentation: anatomy in spec, template (`docs/templates/`), example (`examples/verification-example/`)
- `docs/ATTRIBUTION.md`: formal provenance mapping of all external influences (Diet-Coder, Matt Pocock, Helix.ml, gstack, superpowers, claude-mem, double-check, Context7) with "What's Original" section
- Standalone templates for all 7 AA-MA files in `docs/templates/` (plan, reference, context-log, tasks, provenance, tests, verification) with HTML comment instructions and placeholder syntax
- Attribution note in `retro/SKILL.md` crediting gstack integration
- Dependency note in `aa-ma-plan-workflow/SKILL.md` documenting superpowers as optional dependency
- Origin notes in 3 session-derived skills (dispatching-parallel-agents, defense-in-depth, debugging-strategies)
- Templates index (`docs/templates/README.md`) explaining how to use each template
- Dedicated anatomy sections in spec for reference.md, context-log.md, and provenance.log (previously underdocumented)
- tests.yaml example (`examples/aa-ma-team-guide/aa-ma-team-guide-tests.yaml`) completing the example set
- Skills table in README (13 skills documented)
- README banner image and five-files visual (green/orange, dark background)
- Mermaid workflow lifecycle diagram in README
- "What else helped" section documenting claude-mem and double-check plugins
- "Optional extras" section documenting superpowers, gstack, and Context7 MCP dependencies
- Post-install bridge in Quick Start ("open Claude Code and type /aa-ma-plan")
- Full command reference table in README (8 commands)

### Changed

- Renamed `/ultraplan` command to `/aa-ma-plan` to avoid collision with Anthropic's built-in Ultraplan feature (shipped 2026-04-04)
- Renamed `ultraplan-workflow` skill to `aa-ma-plan-workflow`
- Updated all cross-references across commands, skills, agents, specs, and documentation
- See `docs/ultraplan-rename-rationale.md` for full context and comparison
- install.sh now auto-discovers all skills via loop (was hardcoded to aa-ma-execution only)
- Expanded HITL/AFK acronyms inline in README
- Marked Python package as skeleton-only in README (honest labelling)
- Restructured charity section for clarity (MS leads, other causes get own paragraph)
- Updated claude-code-foundations.md: 6→8 commands, 1→13 skills
- Updated aa-ma-quick-reference.md: added /grill-me, /verify-plan, /archive-aa-ma, /ops-mode to cheat sheet
- Full command table in README updated to 8 commands (added /ops-mode)
- Replaced broken `senior-architect` references with "deep architectural review" in complexity-router and aa-ma-plan-workflow (senior-architect excluded as empty scaffold)

### Fixed

- Broken doc reference in verify-plan.md (pointed to non-existent design doc)

## v0.1.0 (2026-04-05)

Initial release of AA-MA Forge.

### Added

- AA-MA specification v2.1 (canonical spec, quick reference, team guide)
- Claude Code foundations reference (built-in vs AA-MA layer mapping)
- 6 AA-MA commands: execute-full, execute-milestone, execute-step, archive, aa-ma-plan, verify-plan
- AA-MA execution skill (1,187 lines)
- 2 specialised agents: aa-ma-scribe (plan to artifacts), aa-ma-validator (read-only validation)
- Operational rules (aa-ma.md) and compaction hook (pre-compact-aa-ma.sh)
- Origin story narrative: how-we-got-here.md
- Python package skeleton (aa_ma) with validators, schemas, and CLI placeholders
- Install/uninstall scripts with symlink deployment and backup-first strategy
- Example completed task artifacts (aa-ma-team-guide)
- Semantic versioning with commitizen and python-semantic-release
- Apache-2.0 licence
