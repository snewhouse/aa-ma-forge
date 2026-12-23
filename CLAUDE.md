# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Repo Is

AA-MA Forge is a Claude Code plugin framework that provides structured external memory for long-horizon, multi-session tasks. It ships skills, agents, rules, and hooks that deploy into `~/.claude/` via symlinks.

The markdown in `claude-code/` is the operational layer; `src/aa_ma/` is the Python SSoT the skills and hooks shell out to (grammar, gate, impact, render, analysis) (ADR-0009).

## Build & Development Commands

```bash
uv sync                        # Install dependencies (incl. codemem-mcp workspace member)
uv run pytest                  # Run default suite (skips perf + slow markers)
uv run pytest -m perf          # Run perf budget suite (codemem M1 Task 1.13)
uv run pytest -m slow          # Run long-running property tests (codemem M2 Task 2.4)
uv run pytest tests/test_gate.py::test_name -q   # Single test
bats --recursive tests/hooks/  # Hook tests (CI also runs tests/commands/*); needs .venv/bin on PATH for aa-ma-gate/ruff/cz
uv run ruff check src/         # Lint Python source
uv run ruff format src/        # Format Python source
scripts/install.sh --dry-run   # Preview what install deploys
scripts/install.sh             # Deploy symlinks to ~/.claude/
scripts/uninstall.sh           # Remove symlinks, restore backups
sudo apt-get install -y bats   # Required to run hook tests locally (Ubuntu/WSL)
uv run aa-ma-tui               # Interactive TUI for AA-MA task portfolio (ADR-0007); --snapshot / --json for non-interactive
uv run aa-ma-gate <tasks.md>   # Gate questions from the Python SSoT (ADR-0009); --milestone N, --step N.M, --format kv; exit 0/1/2/3/4
uv run aa-ma-lint-views <plan.md> --repo-root .   # §13 Architecture View lint (ADR-0010); exit 0 clean / 1 findings / 2 usage; render: PASS|FAIL|UNKNOWN
uv run aa-ma-render <md>... [--out build/render]   # Markdown → self-contained HTML (ADR-0010); exit 0 / 2 usage; build/ is ignored
uv run aa-ma-impact <plan.md> <tasks.md> --milestone N   # Gate-computed IMPACT_VERIFIED (§6.7 fence 4, ADR-0027)
uv run aa-ma-analysis {stamp,measure,run,validate,...}   # Code-measurement seam for assess-/understand-codebase skills
```

`tests/` is structured: `codemem/`, `hooks/` (bats), `perf/` (pytest-benchmark), `fixtures/`, `golden/`. Default `pytest` run intentionally skips `perf` and `slow` — they're opt-in via markers declared in `pyproject.toml`.

## Commit Convention

Conventional Commits enforced by commitizen.

```
feat(skills): add complexity-router skill
fix: update stale counts in SECURITY.md
docs: add verification.md anatomy to spec
```

Never include AI attribution in commit messages. When an AA-MA plan is active, append as the last footer line:
```
[AA-MA Plan] {task-name} .claude/dev/active/{task-name}
```

## Architecture

```
claude-code/
├── skills/       51 skills — 21 are /slash entry points (ADR-0020; commands/ is gone), the rest invoked by them or each other
├── agents/       13 agents (scribe, validator, researcher, 5 verify-impl audit agents, 4 codebase-onboarding agents, + codebase-assessor)
├── rules/        3 operational rulesets (aa-ma.md, engineering-standards.md, coding-standards.md — auto-loaded)
└── hooks/        11 hooks: session-start, pre-compact, commit-signature,
                  commit-drift, session-end-dirty, plan-skip-warn,
                  plan-marker (lib helper), impact-preedit, security-static-check,
                  ruff-format, push-gate; shared bash in hooks/lib/ (several are BLOCKING — see below)

docs/
├── spec/         Canonical specification (v2.1), quick reference, team guide, foundations
├── adr/          Architecture decisions — the ADR-NNNN numbers cited throughout
├── runbooks/     Operational procedures (e.g. release.md)
├── templates/    Standalone templates for all 9 AA-MA file types (5 standard + 4 optional)
└── narrative/    Origin story

packages/
└── codemem-mcp/  uv workspace sibling (standalone MCP package; declared in
                  pyproject.toml [tool.uv.workspace]; iterated independently)

examples/         Completed task artifacts demonstrating all file types
scripts/          install.sh / uninstall.sh (symlink deployment)
src/aa_ma/
├── plan_markers/  marker.py + parser.py — provenance.log line grammar
├── plan_parsers.py  Audit-Profile + TDD-Waiver + Critical-Path enum parsing
├── grammar.py       milestone/step heading SSoT (MILESTONE_RE, STEP_RE, splitters)
├── enforce.py       strict, fail-closed field reads for gate enforcement (ADR-0009)
├── gate.py          aa-ma-gate CLI — the seven §6.7/§7.1 gate questions, exit codes fail closed
├── impact.py        aa-ma-impact CLI — milestone diff vs plan Contract (contract_rows.py) + co-change, every delta explained
├── deps.py          `Dependencies:` reader/resolver (planning-time advisory only; gate never reads it)
├── forks.py         claude-code/skills/FORKS.json manifest (forked-skill drift; scripts/fork-drift.sh fetches)
├── analysis/        aa-ma-analysis CLI — measure/stamp/secrets/SARIF for the codebase-analysis skills
├── render/          leaf package (ADR-0010): mermaid_lint.py (§13 structural lint, mmdc seam) + html.py (markdown → self-contained HTML, pinned mermaid ESM) + coverage.py/explorer.py + cli.py (aa-ma-lint-views, aa-ma-render)
└── tui/           aa-ma-tui CLI (ADR-0007) — read-only Textual/Rich tracker
    ├── model.py       Pydantic v2 Task/Milestone/Step + 5 enums
    ├── parser.py      field extraction + discover_tasks() (grammar from aa_ma.grammar)
    ├── snapshot.py    Rich kanban/tree/summary renderers
    ├── json_output.py JSON envelope (schema_version=2)
    ├── app.py         AAMAApp Textual orchestration
    ├── watcher.py     awatch + AAMAFilter
    ├── screens/       DashboardScreen + TaskDetailScreen
    └── widgets/       TaskCard + KanbanColumn
```

**Flow:** Slash skills invoke other skills. Skills orchestrate work and reference other skills. The scribe agent writes the 5 AA-MA artifact files. The validator agent checks them read-only.

## The AA-MA File System

Every task lives in `.claude/dev/active/[task-name]/` with these files:

| File | Role | Priority |
|------|------|----------|
| `[task]-plan.md` | Strategy, milestones, 13 planning elements | Load for strategy review |
| `[task]-reference.md` | Immutable facts: APIs, paths, constants | Load FIRST (highest priority) |
| `[task]-context-log.md` | Decision history, gate approvals | Load for decision-making |
| `[task]-tasks.md` | HTP execution roadmap with status tracking | Load SECOND |
| `[task]-provenance.log` | Commit history, session checkpoints | Load for debugging/audit |
| `[task]-verification.md` | Optional: 6-angle adversarial verification (pre-execution) | Load when reviewing plan |
| `[task]-tests.yaml` | Optional: machine-executable test definitions | Load when running tests |
| `[task]-impl-review.md` | Optional: 5-agent adversarial post-impl review (Phase 6.8, v0.8.0+) | Load when reviewing impl |
| `[task]-map.md` | Optional: charting map imported by `/aa-ma-plan --from-map` (ADR-0013) | Load when the plan was seeded from a map |

Templates for all 9 file types are in `docs/templates/`. The full specification is `docs/spec/aa-ma-specification.md`.

## Key Constraints

- **install.sh uses symlinks.** Changes to `claude-code/` files are immediately live for anyone who ran install.sh. Test changes locally before pushing.
- **Spec docs are copied, not symlinked** (into `~/.claude/docs/`), so spec changes require re-running install.sh to propagate.
- **References are three-valued, not binary** — on disk / declared-external / dangling; only *dangling* is a defect. Canonical text lives in the shipped rule `claude-code/rules/engineering-standards.md` §1; the 2026-09-22 measurement in `docs/research/diagram-generation-plugin-surface-extraction.md` (doctrine lives in the rule, not here).
- **Hardcoded counts go stale.** When adding/removing assets, update counts in: README.md, CLAUDE.md, CHANGELOG.md, SECURITY.md, `docs/spec/claude-code-foundations.md`, `docs/spec/aa-ma-quick-reference.md`.
- **Historical docs are frozen.** Files in `docs/plans/` reflect what was planned at the time — don't retroactively update them.

## Hook Bypasses (daily-work essentials)

Several hooks BLOCK tool calls when an AA-MA plan is active. Know the escape hatches.

| Scenario | Bypass marker / env var |
|----------|-------------------------|
| Plan-unrelated commit during active plan | `[ad-hoc]` on its own line in commit message |
| Skip post-commit drift detector for one commit | `[no-sync-check]` on its own line |
| Commit related to active plan | `[AA-MA Plan] {task-name} .claude/dev/active/{task-name}` as the **last** footer line |
| Silence `/aa-ma-plan` phase-marker warnings (v0.7.0+) | `AA_MA_HOOKS_DISABLE=1` covers it; or just ignore the stderr — the hook is advisory and never blocks |
| Verbose tracing of phase-marker hook decisions (v0.7.0+) | `AA_MA_PLAN_MARKER_DEBUG=1` (optional debug aid; stderr only) |
| Any hook misfiring / emergency | `AA_MA_HOOKS_DISABLE=1` (master kill switch: stops every AA-MA hook except push-gate, because push-gate ignores it, so commands that publish still ask while the other hooks are off — unset after diagnosing) |
| Let Claude push a feature branch unattended (Autopilot session) | Start the session with `CLAUDE_AUTOPILOT=1` in its environment (`CLAUDE_AUTOPILOT=1 claude …`), never in a settings file (the push gate then ignores it and asks). In the session's project repo only, the push gate allows the installed `sdm.sh ship` (its `--notes` file in a private `mktemp -d` folder) on a feature branch whose `origin` is on github.com; a plain `git push`, merges, releases and every other publishing command ask. Not a bypass of the gate itself |
| Point `/sole-dev-merge` Stage C at a different scanner, or exercise its scanner-unavailable path | `SHELLCHECK_BIN=…` / `RUFF_BIN=…` (defaults `shellcheck` / `ruff`). Not a bypass — a degraded scanner writes `[HIGH] … UNKNOWN` into the findings file rather than reporting zero. |

**Known scope limits of the commit-signature hook** (by design, not bugs):
- Bare `git commit` / `git commit --amend` — message doesn't exist when hook fires; passes through.
- `git commit -F msgfile` — marker in the file isn't visible to the hook; passes through.
- `git commit -m "$MSG"` — hook sees literal `$MSG`, not expansion; passes through.

## CI/CD

GitHub Actions (`security.yml`) runs on push to main and PRs:
- ShellCheck on all `.sh` files
- `ruff-security`: Ruff S (`--isolated`) over `src/`, `packages/`, `scripts/` — ruff-only, bandit retired (ADR-0022)
- `gitleaks`: full-history secret scan (fingerprint-only `.gitleaksignore`)
- `deps`: pip-audit over the hashed `uv export`; `.pip-audit-ignore` entries expire and an expired one fails the job
- `workflow-lint`: zizmor (`--offline`, uv-locked) + actionlint (sha256-pinned release binary) over `.github/`
- `bats`, `codemem-smoke`, `architecture-drift`, `explorer-contract`; weekly cron; Dependabot (actions + uv, weekly)
- `ai-trailers` (PRs, and pushes to main after they land): `scripts/check_ai_trailers.py` fails when commits carry a `Co-Authored-By:` trailer naming Claude or Anthropic (L-088)
- `touched` (PRs only): pre-commit hooks (ruff check/format, shellcheck, check_conventions, zizmor) over the files the PR changes (ADR-0018)

Locally, `.git/hooks/pre-commit` (installed once from the main checkout) runs the same hooks on staged files.

## Release Process

```bash
# Version in pyproject.toml is owned by commitizen via scripts/release.sh — never hand-edit.
scripts/release.sh minor --headline "one-line theme" --dry-run   # rehearse: prints the plan
scripts/release.sh minor --headline "one-line theme"             # cut: CHANGELOG heading + README line + cz bump (annotated tag) + push + GitHub Release
# Full procedure and rollback: docs/runbooks/release.md. The global /release-prep (make targets) does not apply here.
```
