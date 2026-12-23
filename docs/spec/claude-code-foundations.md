# Claude Code foundations

What ships with Claude Code out of the box vs what AA-MA adds on top.

---

## Claude Code: what ships out of the box

### Built-in tools (26)

| Category | Tools |
|----------|-------|
| File and content | Read, Write, Edit, Glob, Grep |
| Execution | Bash, PowerShell, Agent |
| Code | LSP, ToolSearch |
| Web | WebSearch, WebFetch, ReadMcpResourceTool, ListMcpResourcesTool |
| User interaction | AskUserQuestion, SendMessage, TodoWrite |
| Plan mode | EnterPlanMode, ExitPlanMode |
| Task management | TaskCreate, TaskGet, TaskList, TaskUpdate, TaskStop, TaskOutput |
| Scheduling | CronCreate, CronDelete, CronList |
| Teams and worktree | TeamCreate, TeamDelete, ExitWorktree, EnterWorktree |
| Skills | Skill |

### Extension mechanisms

| Mechanism | Description |
|-----------|-------------|
| CLAUDE.md | Project-scoped instruction files at multiple levels (system, project, user, local) |
| Memory system | Persistent cross-session memory via MEMORY.md files, auto-managed by Claude |
| Rules | `.claude/rules/` directory, auto-loaded contextual instruction files |
| Hooks | Event-driven automation (25+ events including SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, PreCompact, PostCompact, TaskCreated, TaskCompleted, SubagentStart, etc.) |
| Skills | Reusable prompt-based workflows invoked via the Skill() tool |
| Agents | Custom subagent definitions spawned via the Agent tool |
| Commands | Custom slash commands in `~/.claude/commands/` (AA-MA Forge ships none: its `/names` are skills, ADR-0020) |
| MCP servers | External tool and resource integrations via Model Context Protocol |
| Plugins | Packaged extensions providing skills + agents + commands + hooks |

### Built-in features

- Auto-compaction with configurable threshold
- Git integration and worktree support
- Plan mode (design-before-implementation)
- Task tracking (6 tools)
- Permission system (allow/deny lists, tool-level control)
- Session management with hooks
- Web search and URL fetching

---

## AA-MA: what this project adds

### File taxonomy (5 standard + 4 optional)

| File | Purpose |
|------|---------|
| `[task]-plan.md` | Strategy, rationale, constraints |
| `[task]-reference.md` | Immutable facts (APIs, paths, constants) |
| `[task]-context-log.md` | Decision history, gate approvals |
| `[task]-tasks.md` | HTP execution roadmap, dependencies, state tracking |
| `[task]-provenance.log` | Execution telemetry, commit history |
| `[task]-verification.md` | Adversarial verification audit (optional) |
| `[task]-tests.yaml` | Machine-executable test definitions (optional) |
| `[task]-impl-review.md` | Post-impl adversarial review report (optional; Phase 6.8, v0.8.0+) |
| `[task]-map.md` | Pre-plan charting map imported by `/aa-ma-plan --from-map` (optional; ADR-0013) |

**Task directory structure:**

| Path | Contents |
|------|----------|
| `.claude/dev/active/[task-name]/` | Active tasks |
| `.claude/dev/completed/` | Archived completed tasks |

### Slash commands

Each is a skill under `claude-code/skills/<name>/` (ADR-0020), counted in Skills below.

| Command | Purpose |
|---------|---------|
| `/aa-ma-plan` | Create detailed AA-MA plan with 13 mandatory outputs |
| `/execute-aa-ma-milestone` | Execute milestone with HITL/AFK mode dispatch and validation |
| `/execute-aa-ma-full` | Execute complete plan from current position |
| `/execute-aa-ma-step` | Execute single task with lightweight validation |
| `/verify-plan` | Adversarial 6-angle verification |
| `/ops-mode` | Activate full operational constraints for disciplined execution |
| `/archive-aa-ma` | Archive completed tasks to `dev/completed/` |
| `/aa-ma-search` | Keyword search across active and completed AA-MA task files |
| `/aa-ma-chart` | Pre-plan decision map: `chart <effort> "<idea>"` / `work <effort> [ticket-N]`; hands off to `/aa-ma-plan --from-map <effort> [--dry-run]` (ADR-0013) |
| `/aa-ma-share` | Publish a plan, ADR or spec doc as a private Artifact link (allowlisted paths only — context-log, provenance, reference and tasks are never shared) |
| `/understand-codebase` | Onboard to a new/inherited/shared codebase — produces `ONBOARDING.md` + `.claude/onboarding/` deep-dives (tiered Quick/Standard/Deep); optionally authors/reviews `AGENTS.md`. Thin wrapper around `Skill(understand-codebase)`; see ADR-0006 |
| `/assess-codebase` | Whole-repo quality and risk assessment (tiered Quick/Standard/Deep): tools measure, sonnet judges cite `file:line`, a refuter attacks every Critical/High claim; per-dimension ratings with inputs and confidence (no overall grade) → SHA-stamped, secret-gated `summary.json` + `findings.jsonl` + SARIF + `report.md` under `.claude/reports/assess-codebase/`. Thin wrapper around `Skill(assess-codebase)` |
| `/sole-dev-merge` | GitHub PR merge via `sdm.sh check` / `ship` / `finish`: in-scope fixes and pre-commit, code + security review under the stop rule, PR create/update, CI watch, check-run-gated merge, worktree-safe cleanup. See ADR-0024 |
| `/rigor` | House rules for careful execution: no assumptions, a baseline first, empirical checks, TDD, lessons applied, AA-MA kept in sync |
| `/double-check` | Evidence-led Socratic review before claiming done; writes a timestamped report under `.claude/reports/double-check/` |
| `/session-handover` | Write, resume or archive a handover doc so work continues in a fresh session; evidence is re-run on resume |
| `/extract-lessons` | Draft lessons from the session and, once approved, write them in the target file's own format with the next free ID |
| `/doc-sync` | Report documentation drift through `Skill(doc-drift-detection)`; `--fix` repairs version strings and `.env.example` after approval, never stubs the CHANGELOG |
| `/commit-and-push` | `[--quick\|--full]`: stage files by name, then run the repo's detected checks on them (first kind only, shown and confirmed first), commit with the footer from `aa-ma-footer.sh` (fails closed without it), `git push -u origin HEAD`; asks before pushing the default branch or an unknown one. User-invoked |
| `/git-status-smart` | Read-only: changed files by type and risk, documentation signals, and the commit workflow to run next |
| `/please-proceed` | Continue ad-hoc work under the house rules; tracked work goes to the AA-MA execution skills; each phase ends with tests and `/commit-and-push` |

### Skills (51)

| Skill | Purpose |
|-------|---------|
| `aa-ma-plan-workflow` | 5-phase planning workflow: context → brainstorm → research → plan → artifacts |
| `aa-ma-execution` | Orchestrates AA-MA execution, auto-detects active tasks, handles context injection |
| `aa-ma-research` | Investigates one question against primary sources via the `aa-ma-researcher` agent and lands exactly one cited file in `docs/research/<slug>-<topic>.md`; dispatched by `/aa-ma-plan` Phase 3 (Derived from mattpocock/skills `research`) |
| `plan-verification` | 6-angle adversarial plan verification (invoked by `/verify-plan` and `/aa-ma-plan`) |
| `impact-analysis` | Pre-commit dependency and blast-radius analysis at milestone boundaries |
| `system-mapping` | 5-point pre-flight check before modifying unfamiliar code |
| `operational-constraints` | Disciplined execution mode: token compression, parallel eval, tool hierarchy |
| `token-compression` | Output token reduction with HITL/AFK intensity mapping (lite/full/ultra) |
| `retro` | Weekly engineering retrospective (invoked by `/archive-aa-ma`) |
| `complexity-router` | Weighted complexity scoring that routes high-risk tasks to deeper review |
| `agent-teams` | Multi-agent team orchestration with roles, debate, and shutdown protocols |
| `defense-in-depth` | Four-layer validation pattern for making bugs structurally impossible |
| `dispatching-parallel-agents` | Pattern for concurrent independent agent investigations |
| `debugging-strategies` | Systematic debugging process with multi-language tooling |
| `grilling` | Round-based frontier interview: asks every currently-answerable question in one numbered round with a recommended answer, dispatches sub-agents for facts, recomputes the frontier until nothing is silently assumed (forked verbatim from mattpocock/skills `skills/productivity/grilling` @ c55ee46 — see ADR-0002 amendment) |
| `grill-with-docs` | Glossary-aware grilling: delegates the interview to `Skill(grilling)` and layers domain awareness on it — challenges terms against `CONTEXT.md` / ADRs, sharpens terminology, updates docs inline (Derived from mattpocock/skills; invoked by /aa-ma-plan Phase 1.3 when project state warrants) |
| `prototype` | Throwaway-prototype dispatcher: routes between LOGIC (a single self-contained HTML demo — state panel, free-play buttons, tabbed walkthroughs — for state/business-logic questions) and UI (structurally different variants on an existing route, switchable via `?variant=`) branches, and captures the result on a `prototype/<name>` branch (re-forked from mattpocock/skills @ c55ee46; operationalises engineering-standards Theme 1 `Prototype-Required: YES` — see ADR-0003, ADR-0011) |
| `writing-for-agents` | Reference for writing documents agents consume (skills, `CLAUDE.md`, `AGENTS.md`, pointer-reached docs): context pointers, the two loads, information hierarchy, completion criteria, leading words, pruning; `SKILL-MECHANICS.md` covers invocation choice and router skills. An appended `## In this repo` block states the forge's skill conventions (frontmatter schema, size cap, evals) (Derived from mattpocock/skills @ c55ee46 — see ADR-0021, superseding ADR-0004) |
| `verify-impl` | Post-impl adversarial review symmetric to `/verify-plan`: dispatches up to 5 parallel audit agents per the milestone's plan-declared `Audit-Profile`; CRITICAL findings surface via an accept/dispute/defer panel before §7.3 authorization (invoked by Phase 6.8 of `/execute-aa-ma-milestone` — see ADR-0005) |
| `understand-codebase` | Tiered (Quick/Standard/Deep) codebase-onboarding workflow: reads/maps the repo, learns conventions/versioning/tests/stack/rules, produces a pros/cons verdict + "contribute safely" + "add a feature" playbooks → `ONBOARDING.md` + `.claude/onboarding/` deep-dives; Deep tier runs a `TeamCreate` agent-team; optionally authors/reviews `AGENTS.md` (see ADR-0006) |
| `assess-codebase` | Whole-repo assessment over the `aa-ma-analysis` CLI: preflight → stamp/fresh → measure → coverage ledger → 4 dimension judges (read-only `codebase-assessor`, sonnet; replies secret-gated then validated) → refuter on Critical/High, verdicts via `verdicts.jsonl` → finalize (IDs, rating cap, baseline, refuted kept with reason, secret gate). `references/RATING.md` mirrors `CORE_INPUTS`; `references/AGENT-PROMPTS.md` restates the `ANALYSIS-CONTRACT.md` NO-SECRETS line per prompt. Deep adds network tools, a gated test run, and claude-security when installed and enabled |
| `goal-condition-synthesis` | Synthesise a Claude Code `/goal` condition from AA-MA plan artefacts: produces a falsifiable condition referencing observable artefacts (`provenance.log`, `tasks.md` Status, git tags, test exit codes) with a turn-cap cost ceiling derived from plan effort. Owns the canonical verdict-token enum, observable-artefact list, and hashing contract; backed by a unit-tested Python reference module (`aa_ma.goal_synthesis`). Consumed by `/execute-aa-ma-full` §2.5 and `/verify-plan --iterate` |
| `logging-and-comments` | Logging and code-comment standard for Python and Bash: library vs app logging, stderr vs stdout, no silent failures, run-level context, why-comments, docstrings, constant rationale, TODO format; ships `references/ruff-baseline.toml` (adopted from the global skill — see ADR-0019) |
| `python-quality-gates` | Zero tolerance for failing tests and the pre-commit documentation-maintenance checklist (adopted — ADR-0019) |
| `llm-output-safety` | Safety requirements for pipelines that put LLM text into client-facing outputs: non-Latin sanitisation, programmatic citation integrity (adopted — ADR-0019) |
| `secops` | Security router: which scanner (Ruff S, gitleaks, pip-audit, osv-scanner, ShellCheck) runs at which layer (edit, commit, CI); M8 / ADR-0022 |
| `language-conventions` | Per-language convention cards: full TS/JS, R and SQL cards (formatter, linter, doc comments, logging, tests, audit, secrets, pitfalls); Python, Bash and Markdown cards point to their topic skills; M12 |
| `secrets-management` | Secrets handling in CI/CD with Vault, AWS Secrets Manager and native platform stores (derived from wshobson/agents @ 46891e7, MIT — ADR-0019) |
| `bash-defensive-patterns` | Defensive Bash: strict mode, error traps, safe temp files, input validation, idempotency (derived from wshobson/agents @ 5d65aa1, MIT — ADR-0019) |
| `rigor` | House rules for careful execution, typed as `/rigor [task]`: understand before acting, do the work empirically, break nothing (promoted from the maintainer's own skills — ADR-0030) |
| `double-check` | Evidence-led Socratic review before a task is declared complete, at quick/standard/deep depth, with a timestamped markdown report (concept adapted, no text copied — ADR-0030) |
| `session-handover` | Write, resume or archive a handover doc (gitignored `.claude/handovers/` by default); resume re-runs its evidence before trusting it (promoted — ADR-0030) |
| `extract-lessons` | Draft lessons from the conversation and write the approved ones to the project and global lessons files, following each file's format and next free ID (promoted — ADR-0030) |
| `plan-authoring-standards` | Checks for authoring and reviewing AA-MA plans, each cited by PAS ID; the one source `plan-verification` indexes (promoted — ADR-0030) |
| `env-var-drift` | Keeps `.env.example` in step with the env vars Python code reads, each check cited by EVD ID (promoted — ADR-0030) |
| `doc-drift-detection` | Detects documentation drift (version strings, CHANGELOG, README, CLAUDE.md, ADR index, hardcoded counts, AA-MA sync) in quick/standard/full modes; detection only, with a tested tier-1 driver (promoted — ADR-0030) |
| `doc-sync` | `/doc-sync [--quick] [--fix] [--aa-ma]`: one drift report; `--fix` applies the mechanical fixes after approval and stages only what it changed (promoted — ADR-0030) |
| `commit-and-push` | `scripts/detect-checks.sh` (the repo's own checks; order and exit codes in its header) and `scripts/branch-info.sh` (default branch, push hosts); merges the local commit-and-push, pre-commit-quick and pre-commit-full commands (promoted — ADR-0030) |
| `git-status-smart` | Read-only change summary by type and risk, with the next commit workflow (promoted — ADR-0030) |
| `please-proceed` | Execution loop and completion protocol for ad-hoc work; replaces the please_proceed command (promoted — ADR-0030) |

### Agents (13)

| Agent | Purpose |
|-------|---------|
| `aa-ma-researcher` | Writes exactly one cited Markdown file under `docs/research/` for one question; no Agent tool (cannot nest), never runs `claude`. Spawned by `Skill(aa-ma-research)` |
| `aa-ma-scribe` | Generates the 5-file artifact set from an approved plan |
| `aa-ma-validator` | Read-only validation of artifact completeness and cross-file consistency |
| `code-reviewer` | Read-only fresh-eyes review of the milestone-window diff (KISS/SOLID/SOC/DRY, scope discipline, mechanism duplication, schema-breaking output regressions, dead code, magic numbers); CRITICAL → blocks user approval. Spawned by Phase 6.8 via `verify-impl` |
| `codebase-assessor` | Read-only (Read, Grep, Glob) judge and refuter for `assess-codebase`: as a judge returns one dimension's JudgedFinding lines + a draft rating; as the refuter returns one survived/refuted verdict with a reason per Critical/High line. Writes nothing — the skill secret-gates and validates its replies |
| `security-auditor` | Read-only analytical security audit of the milestone diff — the reasoning layer complementing the mechanical `security-static-check.sh` hook. Spawned by Phase 6.8 via `verify-impl` |
| `tdd-sequence-auditor` | Verifies the red→green→refactor sequencing of the milestone's commits; emits PASS/FAIL/WAIVED verdicts (honours plan-declared `TDD-Waiver`). Spawned by Phase 6.8 via `verify-impl` |
| `context7-evidence-auditor` | Checks that external-library usage introduced/changed in the milestone is backed by current docs evidence (scoped to MAJOR version bumps; capped at WARNING severity). Spawned by Phase 6.8 via `verify-impl` |
| `future-proofing-auditor` | Flags forward-looking risks: hardcoded counts (Tier-6 doc-drift surface), TODO/FIXME debt, brittle assumptions, deprecation exposure. Spawned by Phase 6.8 via `verify-impl` |
| `codebase-onboarding-conventions` | Worker agent for `understand-codebase` (Deep tier; reusable standalone): code conventions validated against source, versioning/release/git workflow, all rules/agent-instruction files, domain glossary → writes `.claude/onboarding/06-conventions-versioning-git.md` + `07-rules-and-agent-instructions.md` |
| `codebase-onboarding-health` | Worker agent for `understand-codebase` (Deep tier; reusable standalone): repo-health snapshot + pros/cons evidence — churn hotspots, contributors/bus-factor, ownership, doc drift, TODO/FIXME backlog, dependency health, coverage gaps, "here be dragons", security-posture signal (optional WebSearch CVE/version-currency pass) → writes `.claude/onboarding/09-repo-health-and-verdict.md` |
| `codebase-onboarding-runbook` | Worker agent for `understand-codebase` (Deep tier; reusable standalone): how the repo is built/run/debugged/tested locally, CI gates, env & config (names only — no secrets), external integrations, observability, data model & migrations → writes `.claude/onboarding/04-build-run-debug.md`, `05-tests-ci.md`, `08-integrations-observability-security.md` |
| `codebase-onboarding-synthesizer` | Synthesis agent for `understand-codebase` (Deep tier; reusable standalone): reads every per-dimension deep-dive + absorbed prior artifacts → writes the root `ONBOARDING.md`, `00-index.md`, the structural deep-dives (01-stack/02-architecture/03-structure), the pros/cons verdict, both playbooks, glossary, Provenance; handles the `AGENTS.md` decision (consent-gated; never overwrites an existing `AGENTS.md` or `CLAUDE.md`) |

### Rules (3)

| Rule | Purpose |
|------|---------|
| `aa-ma.md` | Operational rules governing sync discipline, commit signatures, task modes, gate classification |
| `engineering-standards.md` | 6-theme engineering doctrine (Verification & Truth, Development Principles, Reasoning & Planning, Safety & Continuity, Execution Checklist, Sync & Commit Discipline) — auto-loaded; defines `Critical-Path:` canonical enum |
| `coding-standards.md` | Coding doctrine (M12): non-negotiables, the KISS/DRY/YAGNI/SoC/SOLID table with configured checks, the conflict-resolution policy, the testing floor and a skill routing table — auto-loaded; ≤ 6,000 chars |

### Hooks (11)

| Hook | Purpose |
|------|---------|
| `pre-compact-aa-ma.sh` | Snapshots AA-MA state before auto-compaction and writes compaction entries to task provenance.log and context-log.md |
| `aa-ma-session-start.sh` | Auto-detects active AA-MA tasks on session start and emits hidden context (task name, milestone, step) |
| `aa-ma-session-end-dirty.sh` | SessionEnd — warns when the session ends with uncommitted changes while an AA-MA plan is active; also removes the session's `impact-seen-<session_id>` markers (valid ids only) |
| `aa-ma-commit-signature.sh` | PreToolUse(Bash) — when an AA-MA plan is active, requires every `git commit` to carry the `[AA-MA Plan] {task} .claude/dev/active/{task}` footer (or an `[ad-hoc]` bypass marker); **BLOCKING** |
| `push-gate.sh` | PreToolUse(Bash) — asks before commands that publish (`git push` and push aliases, `sdm.sh ship\|finish`, `release.sh`, the gh and glab subcommands that change a remote, `uv publish`, `twine upload`, `npm publish`, `docker push`); in an Autopilot session (`CLAUDE_AUTOPILOT=1`) allows only the installed `sdm.sh ship` on a feature branch (github.com `origin`, `--notes` in a private temp folder); a plain `git push`, merges and releases ask. Ignores `AA_MA_HOOKS_DISABLE`; always exits 0, the decision is the JSON; **BLOCKING** (asks) |
| `aa-ma-commit-drift.sh` | post-commit — advisory; flags commits that land without touching any `tasks.md`/`provenance.log` in an active task dir (`[no-sync-check]` overrides). Always exits 0 |
| `aa-ma-plan-skip-warn.sh` | PreToolUse(ExitPlanMode) + SessionEnd — advisory; checks the `/aa-ma-plan` runtime log for skipped phase markers. Never blocks |
| `ruff-format.sh` | PostToolUse(Edit\|Write) — advisory; runs `ruff check --fix` + `ruff format` on an edited `.py`, then returns what `ruff check` still finds as `additionalContext` (≤10 lines); logs a format failure to `$CLAUDE_HOOK_LOG` (default `~/.claude/logs/hooks.log`). ruff comes only from the forge `.venv` or an absolute `PATH` entry, never the edited repo; if none is found, one `systemMessage` per session. Always exits 0 (adopted — ADR-0019) |
| `aa-ma-impact-preedit.sh` | PreToolUse(Edit\|Write) — advisory; once per file per session, returns up to 5 lines of `codemem impact --format brief` (callers, plugin callers, tests, co-changes) as `additionalContext`, marked untrusted and pointing to `Skill(impact-analysis)`. codemem only from the forge, index only from the XDG cache, 2 s timeout; no index/codemem or a timeout → one `systemMessage` per session. Markers in `~/.claude/runtime/impact-seen-<session_id>/`, removed at SessionEnd. Always exits 0 |
| `aa-ma-plan-marker.sh` | Library helper invoked by the `/aa-ma-plan` workflow to append phase markers to `~/.claude/runtime/aa-ma-plan-<slug>.log` (not a standalone event hook) |

The `hooks/lib/` helpers are symlinked by `install.sh` but are not event hooks and not counted above: `aa-ma-parse.sh` (sourced by every hook; launches `aa-ma-gate`, the advisory `aa_ma_deps`, `aa_ma_lint_views` for the §6.7 diagram item, and `aa_ma_sync`, which records and commits one sub-step) and `aa-ma-chart-guard.sh` (charting checks `fog | claim | reclaim | from-map | import`, invoked from `/aa-ma-chart` and `/aa-ma-plan --from-map`), `aa-ma-log.sh` (the hooks' logging library, sourced by `aa-ma-parse.sh`) and `aa-ma-footer.sh` (the canonical AA-MA commit footer, sourced by `/sole-dev-merge` and `/commit-and-push`).
| `security-static-check.sh` | PreToolUse — mechanical, zero-token commit-time security checks (forge-pinned Ruff S rules listed in the hook's `RUFF_RULES`, whole file, no in-file suppression, plus secret-literal and path-traversal regexes; a best-effort guardrail, not a boundary — ADR-0022; M8), mirroring the `aa-ma-commit-drift.sh` / `aa-ma-validator` mechanical-vs-analytical split; introduced v0.8.0 per ADR-0005; **BLOCKING** on findings |

### Operational protocols

- **Sync discipline** -- mark complete, extract facts, document decisions, commit+push after every task
- **Planning standard** -- 13 mandatory outputs per plan
- **Diagram as acceptance criterion** -- §13 sigil edges (`-->|"@import"|`) checked against the codemem graph at the milestone gate; `DIAGRAM_VERIFIED` in provenance.log (ADR-0015)
- **Living architecture doc** -- `docs/architecture/` generated by `codemem draw --write`, proven current by `--check` in CI (ADR-0016)
- **Commit signatures** -- `[AA-MA Plan] {task-name} .claude/dev/active/{task-name}`
- **HITL/AFK task execution modes** -- human-in-the-loop vs autonomous dispatch per task
- **HARD/SOFT milestone gate classification** -- artifact-enforced vs convention-based approval gates
- **Session checkpoints** -- recovery snapshots written to provenance.log before compaction or session end
- **Sub-step Result Log requirement** -- mandatory evidence logging after each sub-step regardless of executor

---

## How they fit together

Claude Code provides the building blocks: file operations, shell execution, subagent dispatch, hook events, skill invocation, and session management. These are general-purpose tools with no opinion about how work is organized.

AA-MA uses those building blocks to impose a structured memory architecture for long-horizon tasks. It defines what files exist, what goes in them, when they get updated, and how progress is tracked across sessions. The commands, skill, agents, rules, and hooks are all implemented on top of Claude Code's native extension mechanisms.

| Layer | Provides | Example |
|-------|----------|---------|
| Claude Code | Tools, extension points, runtime | Bash, Agent, Skill(), hooks, CLAUDE.md |
| AA-MA | Architecture, discipline, memory | 5-file taxonomy, sync discipline, planning standard, gate enforcement |
