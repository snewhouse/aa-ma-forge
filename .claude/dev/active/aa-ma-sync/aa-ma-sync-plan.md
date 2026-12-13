# aa-ma-sync Plan

> **For agentic workers:** execute with `/execute-aa-ma-milestone` (AA-MA). Each milestone ends at the §6.7 gate, §6.8 `/verify-impl` and Stephen's approval. This file is the only authoritative copy of the plan.

**Objective:** One command, `aa-ma-sync`, completes an AA-MA sub-step: it writes the Result Log, provenance and optional context-log entry, and commits them in the same commit as the step's staged code.
**Owner:** Stephen Newhouse (with Claude)
**Created:** 2026-12-13
**Last Updated:** 2026-12-13
**Test-Command:** uv run pytest tests -q --tb=short --ignore=tests/codemem --ignore=tests/perf --ignore=tests/test_goal_synthesis.py
**Evidence:** xetabase-toolkit retro 2026-12-13 (`.context/retros/2026-12-13.json` in that repo): 73 of 255 commits were `chore`, provenance.log changed 140 times against 47 source commits, 70% of commits touched `.claude/dev`. Scratch helper `rl.py` (session scratchpad, not in any repo) did the tasks.md half by hand.

**Goal:** Replace hand edits of four files plus a separate bookkeeping commit with one checked call per sub-step.
**Architecture:** New module `src/aa_ma/sync.py` reads the step through the existing grammar and gate (`aa_ma.grammar`, `aa_ma.gate.answer`), writes files only through a new Python safe-write helper `src/aa_ma/safe_write.py` (a port of bash `aa_ma_append_target_ok` / `aa_ma_safe_append`, held equal by a parity test), and runs git through `aa_ma.gitutil.git`. It is exposed as `[project.scripts] aa-ma-sync`, run like `aa-ma-gate` (`uv run --project <forge> aa-ma-sync`).
**Tech stack:** Python 3.12+ standard library only (no new dependency); pytest; git CLI; bash for the parity side.

## Executive summary

`aa-ma-sync <task> <step> --result TEXT [-m SUBJECT | -F FILE]` marks one sub-step COMPLETE, appends its provenance line (and a context-log entry with `--context`), ticks its plan checkbox if one exists, verifies through the gate that exactly one PENDING step was cleared, and commits the AA-MA files together with the already-staged code, rolling back on any failure. The test commit (L-082) stays separate, so a sub-step costs two commits instead of three; honest estimate 35-40% fewer commits, and no hand edits of AA-MA files.

## Decisions (Stephen, 2026-12-13)

1. Fold the AA-MA sync into the code commit (not a separate `chore(aa-ma)` commit). The Result Log names the test commit's hash and "this commit" for the code; git log is the authority for the code commit's hash.
2. Safe writes: Python port of the bash helper plus a parity test (not a shell-out, not a bash command).
3. Nothing staged outside the task directory: refuse, unless `--aa-ma-only` (subject then starts `chore(aa-ma)`).
4. Scope: CLI plus `execute-aa-ma-step` skill text plus `rules/aa-ma.md` Sub-Step Sync Rule. `/execute-aa-ma-milestone` is untouched; milestone boundary entries stay separate.
5. Defaults 1-7 as played back on 2026-12-13 (context-log). Engineering-standards themes: all six.

### Approaches considered

| Approach | Trade-off | Verdict |
|---|---|---|
| Python CLI + Python safe-write port (chosen) | Reuses `grammar`/`gate`; covers the tasks.md rewrite; costs a second safe-write authority, held by a parity test | chosen |
| Python CLI shelling out to `aa_ma_safe_append` | One append authority, but rewrites still need a Python check; adds a bash/PATH dependency per call | rejected |
| Bash command in `claude-code/hooks/lib` | Uses the bash helper directly; loses `split_steps` reuse and edits markdown in bash | rejected |

## Global constraints

- No new runtime or dev dependency.
- Commits are made by plain `git commit`: hooks run, identity and signing come from git config; never `--no-verify`, never `--author`, never `GIT_*` identity variables, never push.
- The last line of every commit message is `[AA-MA Plan] <task> .claude/dev/active/<task>`.
- The rules total (`cat claude-code/rules/*.md | wc -c`) must not rise above `RATCHET = 20_072` (`tests/test_autoload_budget.py`); measured 20,055 on 2026-12-13, so the `aa-ma.md` edit is net ≤ +17 bytes.
- `aa-ma-sync` never runs tests and never writes a number it computed (L-071): every count in a Result Log comes from `--result`.
- Status and Result Log change in one write (L-073).
- RED tests are committed on their own before implementation (L-082).
- No silent failures: every refusal is one line on stderr plus a non-zero exit.

## Review focus

1. `--result` with newlines, tabs or 5,000 characters: tasks.md and provenance each get exactly one line (whitespace runs collapse to one space). → M2 `test_result_is_flattened_to_one_line`.
2. Step `1.1` when `1.10` and `1.11` exist: only `### Sub-step 1.1:` matches. → M2 `test_step_number_is_exact`.
3. A `### Sub-step 2.1:` example inside a fenced block in tasks.md: ignored; the real heading is edited. → M2 `test_fenced_example_heading_is_ignored`.
4. A pre-commit hook that rejects the commit: AA-MA files are restored byte for byte and unstaged; the code stays staged; exit 3. → M2 `test_hook_rejection_rolls_back`.
5. tasks.md with CRLF line endings: endings preserved on every line. → M2 `test_crlf_preserved`.

---

## 1. Executive summary

See above.

## 2. Stepwise implementation plan

### Milestone 1: Python safe-write helper with bash parity
- Gate: SOFT
- Audit-Profile: full
- Complexity: 55%
- Effort: 0.5 day

#### Contract

```text
Create: src/aa_ma/safe_write.py     # class UnsafeTarget(Exception); target_ok(root: Path, file: Path) -> str | None
                                    # safe_append(root: Path, file: Path, line: str) -> None
                                    # safe_replace(root: Path, file: Path, data: bytes) -> None
Test:   tests/test_safe_write.py, tests/test_safe_write_parity.py
```

**Interfaces.** Produces `target_ok` (returns `None` when safe, else the refusal reason string the bash helper prints after `refused append to <file>: `), `safe_append` (raises `UnsafeTarget(reason)`; writes `line + "\n"`), `safe_replace` (raises `UnsafeTarget`; writes a temp file in the same directory and `os.replace`s it, keeping the original file mode).

- [ ] 1.1 RED: write `tests/test_safe_write.py` and `tests/test_safe_write_parity.py`; commit on their own (`test(sync): RED for safe_write`).
  - `test_safe_write.py`: one test per bash case in `tests/hooks/aa-ma-log.bats` lines 308-361 (absent file under real dirs ok; existing regular file ok; symlinked file refused; symlinked directory component refused; dangling symlink refused; directory and fifo refused; `..` component refused; outside ROOT refused, boundary-aware (`/r` vs `/r2`); symlinked ROOT alias re-anchors), plus `safe_replace` keeps mode `0o644` and leaves no temp file on success or on `UnsafeTarget`.
  - `test_safe_write_parity.py`: parametrised over the same cases; runs `bash -c '. <repo>/claude-code/hooks/lib/aa-ma-log.sh; aa_ma_append_target_ok "$1" "$2"'` and `target_ok`; asserts equal verdict (exit 0 ⇔ `None`) and that the bash stderr ends with the Python reason.
  - Run: `uv run pytest tests/test_safe_write.py tests/test_safe_write_parity.py -q` → fails on import.
- [ ] 1.2 GREEN: implement `src/aa_ma/safe_write.py` (per-component `os.lstat` walk from the physical root, same order of checks as `aa_ma_append_target_ok`); tests pass; ruff clean; commit (AA-MA files synced by hand: the command does not exist yet).

### Milestone 2: `aa-ma-sync` command
- Gate: SOFT
- Audit-Profile: full
- Complexity: 65%
- Effort: 1 day
- Dependencies: Milestone 1

#### Contract

```text
Create: src/aa_ma/sync.py           # see Interfaces
Modify: pyproject.toml              # [project.scripts] aa-ma-sync = "aa_ma.sync:main"
Test:   tests/test_sync.py
```

**Interfaces.**
- `class SyncRefused(Exception)` — message is the one stderr line.
- `complete_step(tasks_text: str, step: str, result: str) -> str` — requires exactly one `### Sub-step <step>:` heading outside fences (`grammar.sanitize` view) whose `Status` (`enforce.read_step_status`) is `PENDING` or `ACTIVE`; replaces that block's `Status:` line with `- Status: COMPLETE` and its `Result Log:` line (any form `field_pattern("Result Log")` reads, or the template's empty `- **Result Log:**`) with `- Result Log: <flattened result>`; inserts the Result Log after the Status line when absent. Preserves the file's line ending.
- `tick_checkbox(plan_text: str, step: str) -> tuple[str, bool]` — flips `- [ ] <step> ` to `- [x] <step> ` only when it occurs exactly once.
- `provenance_line(now: datetime, step: str, result: str) -> str` → `[<ISO seconds>] STEP COMPLETE — <step> — <flattened result>`.
- `context_entry(today: date, step: str, text: str) -> str` → `\n## [<YYYY-MM-DD>] Step <step>\n<text>\n`.
- `main(argv: list[str] | None = None) -> int` — `aa-ma-sync TASK STEP --result TEXT [--context TEXT] (-m SUBJECT | -F FILE) [--aa-ma-only]`; exits 0 committed, 1 refused before any write, 2 usage, 3 commit failed and rolled back.

**Order in `main`:** resolve repo root (`git rev-parse --show-toplevel`) and task dir `.claude/dev/active/<task>` (task must match `^[a-z0-9][a-z0-9._-]*$`, no `..`); refuse if any file it will write is staged or modified; refuse if nothing outside the task dir is staged and no `--aa-ma-only`; record `pending_steps` via `gate.answer(tasks, number=<step's milestone>)`; read originals; write all files through `safe_write`; re-ask the gate and require `pending_steps` to drop by exactly 1; `git add --` the written files; `git commit -F <tmp>` whose message is the subject/file, a body line `AA-MA step <step>`, and the footer (added if missing); on any failure after the first write, `safe_replace` the originals and `git reset -q --` the written files.

- [ ] 2.1 RED: `tests/test_sync.py` (tmp git repo fixture with a minimal tasks/plan/provenance/context-log); commit on its own. Tests: happy path (one commit holding code + 3 AA-MA files, footer last line, `pending_steps` 1→0, provenance line shape); Review focus 1-5; refusals each with exit 1 and nothing written: unknown step, step already COMPLETE, unreadable tasks.md (unclosed fence), empty `--result`, unstaged change to tasks.md, nothing staged, `--context` with no context-log, task name `../x`; `--aa-ma-only` commits with subject `chore(aa-ma): …`; plan without a checkbox prints `plan checkbox: none` to stderr and still commits; symlinked provenance.log → exit 1, no commit; never pushes (no remote call: the fixture's `origin` is a path that would fail if contacted, and `git log origin/…` is unchanged).
- [ ] 2.2 GREEN: implement `src/aa_ma/sync.py` and the `pyproject.toml` entry; tests pass; ruff clean; `uv run aa-ma-sync --help` prints usage.
- [ ] 2.3 Live run: in a scratch clone of this repo, complete a throwaway step with `uv run --project /home/user/aa-ma-forge aa-ma-sync`, then a hook-rejected run; record both commands and `git show --stat` output in the Result Log. Then use `aa-ma-sync` for every later sub-step of this plan.

### Milestone 3: Skill, rule and ADR
- Gate: HARD
- Audit-Profile: infra
- Complexity: 40%
- Effort: 0.5 day
- Critical-Path: hook-modification
- Dependencies: Milestone 2

#### Contract

```text
Modify: claude-code/skills/execute-aa-ma-step/SKILL.md   # §6.1 and §6.4 name aa-ma-sync as the way to complete a step; hand edits still valid
Modify: claude-code/rules/aa-ma.md                       # Sub-Step Sync Rule item 1 points at aa-ma-sync; net bytes ≤ +17
Create: docs/adr/0029-aa-ma-sync-folds-into-code-commit.md
Modify: docs/adr/INDEX.md, README.md
Test:   tests/test_sync_docs.py
```

- [ ] 3.1 RED: `tests/test_sync_docs.py` asserts that the step skill and `rules/aa-ma.md` name `aa-ma-sync`, and that every `--flag` they mention is one `aa_ma.sync` argparse accepts (drift guard). Commit on its own.
- [ ] 3.2 GREEN: edit the skill (§6.1, §6.4 "NO AUTO-COMMIT" becomes "no auto-commit, except `aa-ma-sync`, which commits the step's staged code with its sync"), the rule (byte budget held: `uv run pytest tests/test_autoload_budget.py -q` passes), README `src/aa_ma/` line, ADR-0029 and its INDEX row. Run `bash scripts/install.sh --dry-run` and the full Test-Command.
- [ ] 3.3 CRITICAL_PATH_REVIEW: re-read the step skill end to end and `bats --recursive tests/hooks/`; write the provenance line naming both edited files.

## 3. Milestones with measurable goals

| Milestone | Goal | Measured by |
|---|---|---|
| M1 | Python verdicts equal bash on every hostile case | parity test green, ≥ 9 cases |
| M2 | One call completes a step in one commit, or changes nothing | `test_sync.py` green; live run Result Log |
| M3 | Agents are told to use it; budget held | `test_sync_docs.py`, `test_autoload_budget.py` green; HARD gate approval |

## 4. Acceptance criteria per step

Given in each step above as the tests it must pass. Milestone acceptance: Test-Command rc 0; ruff clean; §6.7 fences 2-4 pass; §6.8 verdict not BLOCKED.

## 5. Required artefacts

`src/aa_ma/safe_write.py`, `src/aa_ma/sync.py`, `pyproject.toml` entry, `tests/test_safe_write.py`, `tests/test_safe_write_parity.py`, `tests/test_sync.py`, `tests/test_sync_docs.py`, ADR-0029 and INDEX row, edited step skill, rule and README.

## 6. Tests to validate

Per milestone as listed; whole suite = Test-Command; plus `bats --recursive tests/hooks/` at M3 (Critical-Path).

## 7. Rollback strategy

Each milestone is additive: revert its commits. M3 is the only one that changes agent behaviour; reverting its skill/rule commit restores hand-edit sync, and the command keeps working standalone. `aa-ma-sync` itself rolls back its own writes on failure (Review focus 4).

## 8. Dependencies and assumptions

- Dependencies: `aa_ma.grammar`, `aa_ma.enforce.read_step_status`, `aa_ma.gate.answer`, `aa_ma.gitutil.git` (all existing); bash `aa-ma-log.sh` for the parity test only.
- Assumption A1 (verified 2026-12-13): no Python safe-write helper exists; `tests/test_append_sites.py` scans `claude-code/` only.
- Assumption A2 (verified): `execute-aa-ma-step` §6.4 says NO AUTO-COMMIT; plan checkboxes are not in forge templates (xetabase-toolkit convention), hence optional.
- Assumption A3 (verified): rules ratchet 20,072, current 20,055.
- Assumption A4 (unverified, checked in 2.1): `gate.answer(path, number=N)` returns `pending_steps` for milestone N when it is not ACTIVE.

## 9. Effort and complexity

M1 0.5 day, 55%. M2 1 day, 65%. M3 0.5 day, 40%. No step ≥ 80%.

## 10. Risks and mitigations

- M1: the port drifts from bash later → parity test runs both on every CI run. Port misses a bash check → cases copied from the bats file line by line. Race between check and write → same ponytail ceiling as bash (documented in the module docstring).
- M2: editing the wrong block → locate by exact heading outside fences, then gate-verify `pending_steps` dropped by one. Partial state after a failed commit → restore originals and unstage. Sweeping user edits into the commit → refuse when written files are already dirty.
- M3: agents commit unreviewed code via the tool → the tool commits only what the agent staged, the same as a manual commit; hooks still run. Rule budget overflow → net-byte check in 3.2. Skill text drift → `test_sync_docs.py`.

## 11. Next action

Sub-step 1.1 (RED tests for `safe_write`). AA-MA file to update: `aa-ma-sync-tasks.md` (1.1 Result Log), `aa-ma-sync-provenance.log`.

## 12. Engineering standards declaration

1. Verification & truth: Critical-Path `hook-modification` at M3 (step skill text) gets a CRITICAL_PATH_REVIEW; M2 ends with a live run in a scratch clone.
2. Development principles: test-first with separate RED commits; KISS standard-library code; the parity test is the DRY guard for the duplicated safe-write fact.
3. Reasoning & planning: grilled with docs (4 decisions); first-principles check that no rule requires separate chore commits (`aa-ma-commit-drift.sh` expects sync in the code commit).
4. Safety & continuity: break nothing (additive CLI; milestone skill untouched); lessons L-071, L-073, L-082 and p1 M2 safe appends applied.
5. Execution checklist: every HARD item applies at each boundary; M3 is `Gate: HARD`.
6. Sync & commit discipline: the feature is sync discipline; from 2.3 onwards this plan dogfoods it.

No milestone needs `Prototype-Required`: the design is concrete and every behaviour is pinned by a test.

## 13. Architecture View

### Component view

```mermaid
flowchart LR
  cli["aa-ma-sync (pyproject.toml script) (new)"]
  sync["src/aa_ma/sync.py (new)"]
  sw["src/aa_ma/safe_write.py (new)"]
  grammar["src/aa_ma/grammar.py"]
  enforce["src/aa_ma/enforce.py"]
  gate["src/aa_ma/gate.py"]
  gitutil["src/aa_ma/gitutil.py"]
  bashlog["claude-code/hooks/lib/aa-ma-log.sh"]
  skill["claude-code/skills/execute-aa-ma-step/SKILL.md"]
  rule["claude-code/rules/aa-ma.md"]
  cli -->|will run| sync
  sync -->|will import| grammar
  sync -->|will import| enforce
  sync -->|will import| gate
  sync -->|will import| gitutil
  sync -->|will import| sw
  sw -.->|parity test holds equal| bashlog
  skill -->|will name| cli
  rule -->|will name| cli
```

### Flow view

```mermaid
flowchart TD
  a[parse args] --> b{written files clean? code staged or --aa-ma-only?}
  b -- no --> r1[exit 1, nothing written]
  b -- yes --> c[gate: pending_steps before]
  c --> d[read originals; write tasks, plan, provenance, context-log via safe_write]
  d --> e{gate: pending dropped by 1?}
  e -- no --> rb[restore originals, unstage, exit 3]
  e -- yes --> f[git add written files; git commit -F msg]
  f -- fails --> rb
  f -- ok --> g[exit 0; never push]
```
