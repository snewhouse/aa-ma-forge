<!-- ARCHIVED: 2026-12-14 13:12 -->
<!-- Plan: aa-ma-sync - COMPLETE -->
<!-- Total Milestones: 3 (M1 safe-write, M2 sync command, M3 launcher/skill/rule/ADR) | Duration: 2026-12-13 to 2026-12-14 -->

# aa-ma-sync Reference

## Immutable facts and constants

- Repo `/home/user/aa-ma-forge`, branch `claude/vigilant-davinci-s3f6ka`. Python floor 3.11.
Test-Command: uv run pytest tests -q --tb=short --ignore=tests/codemem --ignore=tests/perf --ignore=tests/test_goal_synthesis.py
- New modules: `src/aa_ma/safe_write.py` (M1), `src/aa_ma/sync.py` (M2). Script entry `aa-ma-sync = "aa_ma.sync:main"` in `pyproject.toml`. Shell launcher `aa_ma_sync` in `claude-code/hooks/lib/aa-ma-parse.sh` (M3).
- Sync file set S: `<task>-tasks.md`, `<task>-provenance.log`, `<task>-context-log.md`. Nothing else is staged by the tool.
- Exit codes: 0 committed; 1 refused, nothing changed; 2 argparse usage; 3 failed after writing (S restored, or "HEAD moved", not restored).
- Output: success `aa-ma-sync: committed <sha> — step <N.M>` (stdout); refusal one line `aa-ma-sync: refused: <reason>` (stderr).
- STEP must match `^\d+\.\d+$`. Steps complete from PENDING or IN_PROGRESS only (`enforce.STEP_STATUSES`; no ACTIVE for steps).
- Text refusals (`--result`, `--context`, flattened to one line): invisible chars, `<!--`, `-->`, 3+ backticks or tildes, CRITICAL_PATH_REVIEW, TESTS_VERIFIED, IMPACT_VERIFIED, DIAGRAM_VERIFIED, CODE_INTEL_REFRESH, `PROTOTYPE —`, `GATE APPROVAL`, `Decision:`.
- Commit: own subprocess `git -c core.fsmonitor=false commit -F <mkstemp outside repo>`, env minus GIT_DIR/GIT_WORK_TREE/GIT_INDEX_FILE/GIT_OBJECT_DIRECTORY/GIT_COMMON_DIR/GIT_NAMESPACE, timeout `COMMIT_TIMEOUT_S = 300`. Repo hooks run. All other git via `aa_ma.gitutil.git` (hooks off, 10 s timeout).
- Footer `[AA-MA Plan] <task> .claude/dev/active/<task>` appended as the last line if absent; never duplicated.
- Security pre-check: installed `security-static-check.sh` fed a synthetic `git commit -F <msgfile>` payload; exit 2 refuses, exit 1 notice and continue; `[security-bypass: …]` and `AA_MA_HOOKS_DISABLE=1` honoured.
- Bash safe-append authority: `claude-code/hooks/lib/aa-ma-log.sh:173-216`; parity cases from `tests/hooks/aa-ma-log.bats:308-393`.
- Gate API: `aa_ma.gate.answer(path, number=None, step=None)` → `.milestone.pending_steps`, `.step.status`; exit codes 0/1/2/3/4.
- Constraint tests: `tests/test_autoload_budget.py` (RATCHET 20_072, measured 20,055), `tests/test_lib_resolution.py`, `tests/render/test_leaf_contract.py` (.importlinter), CI `architecture-drift` (`scripts/regen-generated.sh`, refuses untracked sources).
- New ADR: ADR-0029 (Claude-side hook coverage; ends ADR-0028 amendment premise).
- Research files: none (no external libraries).
- Architecture View: see plan.md §13

_Last Updated: 2026-12-14_
