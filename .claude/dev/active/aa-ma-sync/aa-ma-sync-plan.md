# aa-ma-sync Plan

> **For agentic workers:** execute with `/execute-aa-ma-milestone` (AA-MA). Each milestone ends at the §6.7 gate, §6.8 `/verify-impl` and Stephen's approval. This file is the only authoritative copy of the plan.

**Objective:** One command, `aa-ma-sync`, completes an AA-MA sub-step: it writes the Result Log, a provenance line and an optional context-log entry, and commits them in the same commit as the step's staged code.
**Owner:** Stephen Newhouse (with Claude)
**Created:** 2026-12-13
**Last Updated:** 2026-12-13 (revision 2, after Phase 4.5 Wave 1: 7 CRITICAL fixed, see verification.md)
**Test-Command:** uv run pytest tests -q --tb=short --ignore=tests/codemem --ignore=tests/perf --ignore=tests/test_goal_synthesis.py
**Evidence:** xetabase-toolkit retro 2026-12-13 (`.context/retros/2026-12-13.json` in that repo): 73 of 255 commits were `chore`, provenance.log changed 140 times against 47 source commits, 70% of commits touched `.claude/dev`. The scratch helper `rl.py` (session scratchpad, in no repo) did the tasks.md half by hand.

**Goal:** Replace hand edits of AA-MA files plus a separate bookkeeping commit with one checked call per sub-step.
**Architecture:** New module `src/aa_ma/sync.py` locates the step on a comment- and fence-masked view of the raw tasks.md, reads statuses through `aa_ma.enforce.read_step_status`, checks the result through `aa_ma.gate.answer`, and writes only through a new `src/aa_ma/safe_write.py` (a Python port of bash `aa_ma_append_target_ok` / `aa_ma_safe_append`, held equal by a parity test). Read-only git calls go through `aa_ma.gitutil.git`; the commit is its own `git commit` subprocess so repository hooks and signing run. Exposed as `[project.scripts] aa-ma-sync` and, for agents in any repo, the bash launcher `aa_ma_sync` in `claude-code/hooks/lib/aa-ma-parse.sh` (same forge-root resolution as `aa_ma_gate`).
**Tech stack:** Python ≥ 3.11 (`requires-python`), standard library only; pytest; git CLI; bash for the parity side and the launcher.

## Executive summary

`aa_ma_sync <task> <step> --result TEXT (-m SUBJECT | -F FILE)` marks one sub-step COMPLETE, appends its provenance line (and a context-log entry with `--context`), checks through the gate that only that step changed, and commits the task's AA-MA files together with the staged code; any failure restores every file and index entry it touched. The RED test commit (L-082) stays separate, so a sub-step costs two commits instead of three: honest estimate 35-40% fewer commits, and no hand edits of AA-MA files.

## Decisions (Stephen, 2026-12-13)

1. Fold the sync into the code commit. The Result Log names the test commit's hash and "this commit" for the code; git log is the authority for the code commit's hash.
2. Safe writes: Python port of the bash helper plus a parity test.
3. Nothing staged outside the task directory: refuse, unless `--aa-ma-only`.
4. Scope: CLI, launcher, `execute-aa-ma-step` skill text, `rules/aa-ma.md` Sub-Step Sync Rule. `/execute-aa-ma-milestone` is not edited; milestone boundary entries stay separate.
5. Pre-existing uncommitted edits to the task's AA-MA files (milestone ACTIVE flip, AFK note, compaction CHECKPOINT) are included in the step commit; rollback restores their exact pre-run bytes and index state. A partially staged AA-MA file (index differs from both HEAD and worktree) is refused.
6. Engineering-standards themes: all six.

### My calls (revision 2, from verification; Stephen to veto at plan approval)

- No plan.md checkbox ticking: `claude-code/rules/aa-ma.md:31` says plan.md is "not part of the sync".
- An existing non-placeholder Result Log value (e.g. `Mode: AFK — auto-dispatched` from milestone §5.2) is kept: new value `<existing>; <result>`. Continuation lines under the field stay as they are. Placeholders replaced: empty, `[pending]`, `[placeholder]`, `[MANDATORY …]`.
- Steps are completed from `PENDING` or `IN_PROGRESS` (the only in-flight step status, `enforce.STEP_STATUSES`); `ACTIVE` is not a step status. M3 fixes the step skill and the tasks template, which still say ACTIVE for steps.
- A step heading that also appears inside a fence or an HTML comment is still found correctly (masked view); a heading that appears twice on live lines is refused as ambiguous.
- No commit body line, no subject rule for `--aa-ma-only`: they add tests and buy nothing.
- Commits made inside `aa-ma-sync` are not seen by Claude-side PreToolUse/PostToolUse hooks that match a `git commit` command string (`security-static-check.sh`, `aa-ma-commit-signature.sh`, `aa-ma-commit-drift.sh`). Repository git hooks still run. ADR-0029 records this.

### Approaches considered

| Approach | Trade-off | Verdict |
|---|---|---|
| Python CLI + Python safe-write port + bash launcher (chosen) | Reuses grammar/enforce/gate; covers the tasks.md rewrite; a second safe-write authority, held by a parity test | chosen |
| Python CLI shelling out to `aa_ma_safe_append` | One append authority; rewrites still need a Python check; bash/PATH dependency per call | rejected |
| Bash command in `claude-code/hooks/lib` | Uses the bash helper directly; loses Python grammar reuse; markdown editing in bash | rejected |

## Global constraints

- No new runtime or dev dependency. Code runs on Python 3.11.
- The commit is `subprocess.run(["git", "commit", "-F", <msgfile>], …)` with the inherited environment and a 300 s timeout (`COMMIT_TIMEOUT_S = 300`, why: hooks run ruff, gitleaks, zizmor and signing may prompt an agent). Never `--no-verify`, `--author`, `GIT_*` identity variables, or push. Read-only git calls use `aa_ma.gitutil.git`.
- The last line of every commit message is `[AA-MA Plan] <task> .claude/dev/active/<task>`; added if absent, never duplicated.
- Every refusal is exactly one stderr line `aa-ma-sync: refused: <reason>` (written with `sys.stderr.write`; ruff T20 applies to `src/aa_ma/sync.py`). Exit codes: 0 committed; 1 refused, nothing changed; 2 usage (argparse); 3 failed after writing, everything restored.
- `--result` / `--context` containing a character `enforce._INVISIBLE_RE` matches is refused (exit 1) before any write. Whitespace runs in `--result` collapse to one space.
- The rules total (`cat claude-code/rules/*.md | wc -c`) must stay ≤ `RATCHET = 20_072` (`tests/test_autoload_budget.py:19`); measured 20,055 on 2026-12-13. The `aa-ma.md` edit replaces text; 3.2 records the before/after byte counts.
- Shipped text calls the launcher `aa_ma_sync`, never bare `uv run aa-ma-sync` (`tests/test_lib_resolution.py`) and never `/aa-ma-sync` (plugin-surface golden).
- `aa-ma-sync` never runs tests and never writes a number it computed (L-071). Status and Result Log change in one write (L-073). RED tests are committed on their own (L-082).
- Every new top-level `aa_ma` module is added to the hand-written lists in `.importlinter` (pinned by `tests/render/test_leaf_contract.py`), and `scripts/regen-generated.sh` output under `docs/architecture/` is committed in the same milestone (CI `architecture-drift`).

## Review focus

1. `--result` with newlines, tabs or 5,000 characters: tasks.md and provenance each get exactly one line. → `test_result_is_flattened_to_one_line`.
2. Step `1.1` when `1.10` and `1.11` exist: only `1.1` changes. → `test_step_number_is_exact`.
3. A `### Sub-step 2.1:` copy inside a fence and inside a multi-line HTML comment placed before the real heading: the real block is edited, the copies are byte-identical. → `test_masked_copies_are_ignored`.
4. A git `pre-commit` hook that exits 1: exit 3; tasks.md, provenance.log, context-log bytes and `git diff --cached --name-only` equal their pre-run values; HEAD unchanged. → `test_hook_rejection_rolls_back`.
5. tasks.md with CRLF endings: every line still ends `\r\n` after the edit. → `test_crlf_preserved` (drives `main`).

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
Create: src/aa_ma/safe_write.py     # class UnsafeTarget(Exception)
                                    # target_ok(root: str | Path, file: str | Path) -> str | None
                                    # safe_append(root: str | Path, file: str | Path, line: str) -> None
                                    # safe_replace(root: str | Path, file: str | Path, data: bytes) -> None
Modify: .importlinter               # add safe_write to the hand-written module lists; new contract safe-write-is-self-contained
Modify: docs/architecture/component.md, docs/architecture/io.md   # regenerated by scripts/regen-generated.sh
Test:   tests/test_safe_write.py, tests/test_safe_write_parity.py
```

**Interfaces.** `target_ok` takes raw strings so the empty ROOT and `x//` cases match bash; returns `None` when safe, else the bash reason text (`empty ROOT`, `'..' in path`, `ROOT not a directory`, `outside <root_p>`, `symlink at <cur>`, `not a regular file`). `safe_append` raises `UnsafeTarget(reason)` and writes `line + "\n"`. `safe_replace` raises `UnsafeTarget`, writes a temp file in the same directory, keeps the existing file's mode, and `os.replace`s it.

- [ ] 1.1 RED: write both test files; commit them alone (`test(sync): RED for safe_write`). Run `uv run pytest tests/test_safe_write.py tests/test_safe_write_parity.py -q` → rc 2 (collection error, `ModuleNotFoundError`).
  - `test_safe_write.py`, one test per case of `tests/hooks/aa-ma-log.bats:308-393`: absent file under real dirs ok; existing regular file ok; symlinked file refused; symlinked directory component refused; dangling symlink refused; directory and fifo refused; absolute `..` and relative `../repo/…` (with `monkeypatch.chdir`) refused; empty ROOT refused; FILE == ROOT refused; outside ROOT refused, boundary-aware (`/r` vs `/r-evil`); symlinked ROOT alias re-anchors; symlinked `~/.claude`-style ROOT; relative FILE through a symlinked cwd; path with spaces. Plus `safe_append(r, f, "x")` → `f.read_bytes() == b"x\n"`; `safe_replace` on a file chmod'ed `0o600` keeps `0o600`; no temp file remains after success or after `UnsafeTarget`.
  - `test_safe_write_parity.py`, parametrised over the same cases (≥ 14): runs `bash -c '. claude-code/hooks/lib/aa-ma-log.sh; aa_ma_append_target_ok "$1" "$2"' _ ROOT FILE` with the same raw strings; asserts `(rc == 0) == (py is None)` and, when refused, `py in stderr` (bash flattens and truncates; paths in the cases stay < 200 chars).
- [ ] 1.2 GREEN: implement `src/aa_ma/safe_write.py` (same order of checks as `aa_ma_append_target_ok`, per-component `os.lstat` from the physical root; module docstring carries the same check-then-write ceiling as the bash `ponytail:` note). Update `.importlinter`; run `bash scripts/regen-generated.sh`. Pass: the two new files green, `uv run pytest tests/render/test_leaf_contract.py -q` green, `uv run ruff check src tests && uv run ruff format --check src tests` rc 0, Test-Command rc 0.

### Milestone 2: `aa-ma-sync` command
- Gate: SOFT
- Audit-Profile: full
- Complexity: 70%
- Effort: 1 day
- Dependencies: Milestone 1

#### Contract

```text
Create: src/aa_ma/sync.py           # see Interfaces
Modify: pyproject.toml              # [project.scripts] aa-ma-sync = "aa_ma.sync:main", with the comment-per-entry convention
Modify: .importlinter               # add sync to the hand-written module lists; impact may not import sync or safe_write
Modify: docs/architecture/component.md, docs/architecture/io.md   # regenerated
Test:   tests/test_sync.py
```

**Interfaces.**
- `class SyncRefused(Exception)` — its message is the reason after `refused: `.
- `live_lines(raw: str) -> list[bool]` — per raw line, False inside a fence (`grammar.scan_fences`) or an HTML comment span, else True.
- `locate_step(raw: str, step: str) -> tuple[str, int, int]` — the enclosing milestone number (from the live `## Milestone N:` heading above it) and the raw line span `[start, end)` of the step block; `start` is the only live line matching `^### Sub-step <step>:`; `end` is the next live heading (`##`, `###`) or EOF. Refuses `unknown step <step>` and `ambiguous step <step>`.
- `complete_step(raw: str, step: str, result: str) -> str` — requires the block's `Status` (`enforce.read_step_status`) ∈ {PENDING, IN_PROGRESS} (else `step <step> is <STATUS>`); in one edit sets `- Status: COMPLETE` and the Result Log header line per "My calls" (inserted after Status when absent); preserves the line ending.
- `provenance_line(now: datetime, step: str, result: str) -> str` → `[<now.isoformat(timespec="seconds")>] STEP COMPLETE — <step> — <flattened result>` (`now` is timezone-aware).
- `context_entry(today: date, step: str, text: str) -> str` → `\n## [<YYYY-MM-DD>] Step <step>\n<text>\n`.
- `main(argv: list[str] | None = None) -> int` — `aa-ma-sync TASK STEP --result TEXT [--context TEXT] (-m SUBJECT | -F FILE) [--aa-ma-only]`.

**Order in `main`.** (a) Validate args (task matches `^[a-z0-9][a-z0-9._-]*$`, no `..`; `--result` non-empty; no invisible characters). (b) Repo root = `git rev-parse --show-toplevel`; task dir `.claude/dev/active/<task>`; tasks.md and provenance.log exist; context-log exists when `--context`. (c) `target_ok` on every file it will write; any refusal → exit 1. (d) Refuse a partially staged file among them. (e) Unless `--aa-ma-only`, refuse when nothing outside the task dir is staged. (f) `gate.answer(tasks, number=<milestone>)` must be exit 0; record `pending_steps` and the target's status. (g) Record each file's bytes (or absence) and whether it was staged. (h) Write tasks.md (`safe_replace`, raw bytes, so CRLF survives), provenance (`safe_append`), context-log (`safe_append`). (i) Re-ask the gate: exit 0, target now COMPLETE, `pending_steps` = before − 1 if it was PENDING, else unchanged; otherwise roll back, exit 3. (j) `git add --` every AA-MA file of the task dir that differs from HEAD; build the message (`-m` or `-F` text, footer appended if absent); commit. (k) On commit failure roll back (restore bytes or delete created files; re-stage files that were staged, unstage the rest), exit 3.

- [ ] 2.1 RED: `tests/test_sync.py` with a tmp git repo fixture (canonical tasks.md with valid `Mode:` fields, provenance.log, context-log.md, a bare-repo `origin`); commit alone. Tests:
  - happy path: rc 0; `git show --name-only HEAD` = {code file, tasks.md, provenance.log}; footer is the last message line exactly once (with and without the footer already in `-F`); `gate.answer(...).pending_steps` 1 → 0; provenance last line matches `^\[\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d\] STEP COMPLETE — 1\.1 — <flat>$`;
  - IN_PROGRESS step completes, `pending_steps` unchanged;
  - pre-existing uncommitted milestone ACTIVE flip is in the same commit;
  - existing `Mode: AFK — auto-dispatched` kept: `- Result Log: Mode: AFK — auto-dispatched; <result>`; continuation bullets unchanged; template `- **Result Log:**` and bare `- Result Log:` replaced; Result Log inserted after Status when absent;
  - `--context` appends exactly `context_entry(...)`;
  - Review focus 1-5;
  - refusals, each rc 1, exactly one stderr line containing the reason, bytes, HEAD and `git status --porcelain` unchanged: `unknown step`, `ambiguous step`, `is COMPLETE`, `is BLOCKED`, empty `--result`, invisible character, nothing staged, partially staged tasks.md, `--context` with no context-log, task `../x`, symlinked provenance.log, unreadable tasks.md (unclosed fence; gate exit 2);
  - gate check fails after write (monkeypatched `gate.answer`) → rc 3, everything restored;
  - usage: `-m` with `-F`, and no `--result` → rc 2;
  - never pushes: `git ls-remote origin` unchanged and no `push` in the argv of any git call (monkeypatched `subprocess.run` and `gitutil.git` spies);
  - L-073: `safe_replace` called once for tasks.md.
- [ ] 2.2 GREEN: implement `sync.py`, the pyproject entry, `.importlinter`, regen. Pass: `tests/test_sync.py` green; `uv run aa-ma-sync --help` rc 0, starts `usage: aa-ma-sync`, mentions `--result` and `--aa-ma-only`; ruff rc 0; Test-Command rc 0.
- [ ] 2.3 Live run in a scratch clone of this repo (`git clone . $SP/sync-live`): one sync of a throwaway step (pass: rc 0, `git show --name-only HEAD` lists the code file and the AA-MA files); one with a pre-commit hook that exits 1 (pass: rc 3, `git status --porcelain` identical before and after). Paste both command outputs into the Result Log. From here, this plan's sub-steps are synced with `aa-ma-sync`.

### Milestone 3: Launcher, skill, rule and ADR
- Gate: HARD
- Audit-Profile: infra
- Complexity: 45%
- Effort: 0.5 day
- Critical-Path: hook-modification
- Dependencies: Milestone 2

#### Contract

```text
Modify: claude-code/hooks/lib/aa-ma-parse.sh             # aa_ma_sync launcher: uv presence check, then uv run --quiet --project "$(_aa_ma_forge_root)" aa-ma-sync "$@"
Modify: claude-code/skills/execute-aa-ma-step/SKILL.md   # :12 header, §5/§6.4 step status IN_PROGRESS not ACTIVE, §6.1/§6.4 use aa_ma_sync, §7 stops suggesting git add .
Modify: claude-code/rules/aa-ma.md                       # Sub-Step Sync Rule item 1 names aa_ma_sync; byte total stays ≤ RATCHET
Modify: docs/templates/tasks-template.md                 # step status comment: PENDING | IN_PROGRESS | COMPLETE
Modify: docs/spec/aa-ma-team-guide.md, docs/spec/claude-code-foundations.md   # step-skill "no auto-commit" line; launcher list
Create: docs/adr/0029-aa-ma-sync-folds-into-code-commit.md
Modify: docs/adr/INDEX.md, README.md, CHANGELOG.md
Test:   tests/hooks/aa-ma-parse.bats, tests/test_sync_docs.py
```

- [ ] 3.1 RED: new bats cases in `tests/hooks/aa-ma-parse.bats` (`aa_ma_sync` with uv missing → rc 127 and a `BLOCKED` stderr line; `aa_ma_sync --help` → rc 0) and `tests/test_sync_docs.py` (the step skill and `rules/aa-ma.md` contain `aa_ma_sync`; every `--flag` near it is accepted by `aa_ma.sync`'s parser; the step skill has no `Status: ACTIVE` for steps; README names `sync.py` and `safe_write.py`; ADR-0029 exists and INDEX has a `[0029]` row). Commit alone.
- [ ] 3.2 GREEN: make the Contract edits. ADR-0029 records decisions 1, 2, 5, the Claude-side hook gap and the plan.md rule. Record `cat claude-code/rules/*.md | wc -c` before and after in the Result Log. Pass: new tests green; `uv run pytest tests/test_autoload_budget.py tests/test_lib_resolution.py tests/test_rule_references.py -q` rc 0; `bats --recursive tests/hooks/` rc 0; `bash scripts/install.sh --dry-run` rc 0; Test-Command rc 0.
- [ ] 3.3 CRITICAL_PATH_REVIEW: provenance line `[ts] CRITICAL_PATH_REVIEW — Milestone 3: Launcher, skill, rule and ADR — hook-modification — claude-code/hooks/lib/aa-ma-parse.sh, claude-code/skills/execute-aa-ma-step/SKILL.md: <evidence>`, where the evidence is the bats and pytest runs of 3.2.

## 3. Milestones with measurable goals

| Milestone | Goal | Measured by |
|---|---|---|
| M1 | Python verdicts equal bash on every hostile case | parity test green, ≥ 14 cases |
| M2 | One call completes a step in one commit, or changes nothing | `test_sync.py` green; 2.3 live-run pass conditions |
| M3 | The step skill and rule name `aa_ma_sync`; budget held | `test_sync_docs.py`, bats, `test_autoload_budget.py` green; HARD gate approval in context-log |

## 4. Acceptance criteria per step

Each step's pass condition is stated in the step. Milestone acceptance: Test-Command rc 0; ruff rc 0; §6.7 fences 2-4 pass; §6.8 verdict not BLOCKED.

## 5. Required artefacts

`src/aa_ma/safe_write.py`, `src/aa_ma/sync.py`, pyproject entry, `.importlinter` edits, regenerated `docs/architecture/`, `aa_ma_sync` launcher, four new test files plus bats cases, ADR-0029 and INDEX row, edited step skill, rule, template, team guide, foundations spec, README, CHANGELOG.

## 6. Tests to validate

As listed per step; whole suite = Test-Command; `bats --recursive tests/hooks/` at M3.

## 7. Rollback strategy

Each milestone is additive: revert its commits. M3 is the only one that changes agent behaviour; reverting its commits restores hand-edit sync and the command still works standalone. The rule edit is live in every session as soon as it is written (`~/.claude/rules` symlinks this checkout), so M3 edits are made and tested in one sitting. `aa-ma-sync` rolls back its own writes on failure (Review focus 4).

## 8. Dependencies and assumptions

- Dependencies (existing): `aa_ma.grammar.scan_fences`, `aa_ma.enforce.read_step_status` / `STEP_STATUSES` / `_INVISIBLE_RE`, `aa_ma.gate.answer`, `aa_ma.gitutil.git`, `_aa_ma_forge_root` in `aa-ma-parse.sh`; bash `aa-ma-log.sh` for the parity test.
- A1 (verified): no Python safe-write helper exists; `tests/test_append_sites.py` scans `claude-code/` only.
- A2 (verified): `gitutil.git` disables hooks and has a 10 s timeout, hence the separate commit call.
- A3 (verified): rules total 20,055 bytes, ratchet 20,072.
- A4 (verified, scratch run): `gate.answer(path, number=N)` answers a non-ACTIVE milestone; any invalid field anywhere in the file makes it exit 2, which sync treats as refusal.
- A5 (verified): no repository pre-commit hook rewrites staged files (`.pre-commit-config.yaml` runs ruff without `--fix`, `ruff format --check`).

## 9. Effort and complexity

M1 0.5 day, 55%. M2 1 day, 70%. M3 0.5 day, 45%. No step ≥ 80%.

## 10. Risks and mitigations

- M1: the port drifts from bash → parity test on every CI run. A bash case missed → cases taken from `aa-ma-log.bats:308-393` line by line. Check-then-write race → same ceiling as bash, documented.
- M2: editing the wrong block → masked raw locator plus gate re-check that only the target changed. Partial state after failure → restore bytes and index state. Long hooks or signing → own commit call, 300 s timeout.
- M3: the rule goes live on write → test in the same sitting, revertable. Budget overflow → measured before/after in 3.2. Agents bypass Claude-side commit hooks → ADR-0029 records it; repo git hooks still run.

## 11. Next action

Sub-step 1.1 (RED tests for `safe_write`). AA-MA files to update: `aa-ma-sync-tasks.md` (1.1 Result Log), `aa-ma-sync-provenance.log`.

## 12. Engineering standards declaration

1. Verification & truth: M3 is Critical-Path `hook-modification` with a CRITICAL_PATH_REVIEW; M2 ends with a live run in a scratch clone; verification findings were checked against code before acting.
2. Development principles: separate RED commits; standard-library code; the parity test is the DRY guard for the duplicated safe-write fact.
3. Reasoning & planning: grilled with docs (5 decisions); first-principles check that no rule requires separate chore commits (`aa-ma-commit-drift.sh` expects sync in the code commit).
4. Safety & continuity: additive CLI; milestone skill not edited; lessons L-071, L-073, L-082 and the p1 M2 safe-append hardening applied.
5. Execution checklist: every HARD item applies at each boundary; M3 is `Gate: HARD`.
6. Sync & commit discipline: the feature is sync discipline; from 2.3 this plan uses it.

No milestone needs `Prototype-Required`: every behaviour is pinned by a test before code.

## 13. Architecture View

### Component view

```mermaid
flowchart LR
  launcher["claude-code/hooks/lib/aa-ma-parse.sh"]
  cli["pyproject.toml aa-ma-sync script (new)"]
  sync["src/aa_ma/sync.py (new)"]
  sw["src/aa_ma/safe_write.py (new)"]
  grammar["src/aa_ma/grammar.py"]
  enforce["src/aa_ma/enforce.py"]
  gate["src/aa_ma/gate.py"]
  gitutil["src/aa_ma/gitutil.py"]
  bashlog["claude-code/hooks/lib/aa-ma-log.sh"]
  skill["claude-code/skills/execute-aa-ma-step/SKILL.md"]
  rule["claude-code/rules/aa-ma.md"]
  il[".importlinter"]
  launcher -->|will run| cli
  cli -->|will run| sync
  sync -->|will import| grammar
  sync -->|will import| enforce
  sync -->|will import| gate
  sync -->|will import| gitutil
  sync -->|will import| sw
  sw -.->|parity test holds equal| bashlog
  il -.->|will list| sync
  il -.->|will list| sw
  skill -->|will name| launcher
  rule -->|will name| launcher
```

### Flow view

```mermaid
flowchart TD
  a[validate args and text] --> b{targets safe? none partially staged? code staged or --aa-ma-only?}
  b -- no --> r1[exit 1, nothing changed]
  b -- yes --> c[gate: pending before, target status]
  c --> d[record bytes and index state; write tasks.md, provenance, context-log]
  d --> e{gate: only the target changed?}
  e -- no --> rb[restore bytes and index state, exit 3]
  e -- yes --> f[git add task AA-MA files; git commit -F msg, hooks run]
  f -- fails --> rb
  f -- ok --> g[exit 0; never push]
```
