<p align="center">
  <img src="docs/images/aa-ma-forge-banner.png" alt="AA-MA Forge" width="900">
</p>

<p align="center">
  Structured external memory for Claude Code, so your AI agent stops forgetting what it's done.
</p>

[![License](https://img.shields.io/github/license/snewhouse/aa-ma-forge)](LICENSE)
[![GitHub tag](https://img.shields.io/github/v/tag/snewhouse/aa-ma-forge?sort=semver)](https://github.com/snewhouse/aa-ma-forge/tags)
[![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Fsnewhouse%2Faa-ma-forge%2Fmain%2Fpyproject.toml)](https://github.com/snewhouse/aa-ma-forge)
[![GitHub last commit](https://img.shields.io/github/last-commit/snewhouse/aa-ma-forge)](https://github.com/snewhouse/aa-ma-forge/commits/main)
[![Security](https://github.com/snewhouse/aa-ma-forge/actions/workflows/security.yml/badge.svg)](https://github.com/snewhouse/aa-ma-forge/actions/workflows/security.yml)
[![Conventional Commits](https://img.shields.io/badge/Conventional%20Commits-1.0.0-yellow.svg)](https://conventionalcommits.org)
[![Semantic Versioning](https://img.shields.io/badge/semver-2.0.0-blue)](https://semver.org/)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

**Current version:** v0.22.0 — fastmcp 3.x security fix, dependency updates, TODOS triage

## The problem

LLM agents lose context across sessions. They drift from plans, forget decisions, repeat work you've already covered. Every new conversation starts from scratch, and you're back to re-explaining the same architecture, the same constraints, the same goals. It's maddening.

<p align="center">
  <img src="docs/images/aa-ma-forge-triptych.jpg" alt="Context Lost → The AA-MA Forge → Context Retained: a triptych showing the journey from session amnesia through structured memory forging to multi-session persistence" width="900">
</p>

## What AA-MA is

AA-MA (Advanced Agentic Memory Architecture) gives Claude Code a structured external memory built from five specialised files. Each file segments a different kind of knowledge: strategy, facts, decisions, execution state, and audit history. Built for long-horizon, multi-session tasks where context loss kills productivity.

## What's in this repo

```
docs/spec/          The specification (v2.1), quick reference, team guide,
                    and Claude Code foundations reference
docs/narrative/     The origin story (how and why AA-MA exists)
docs/templates/     Ready-to-use templates for all 9 AA-MA file types (5 standard + 4 optional)
claude-code/        Skills (incl. the slash commands), agents, rules, hooks
                    (the operational layer that plugs into Claude Code)
src/aa_ma/          Python tooling: the gate CLI (aa-ma-gate), the step-sync
                    CLI (aa-ma-sync), plan parsers, the TUI, view lint/render,
                    analysis, logging setup
examples/           Real completed task artefacts (five files plus optional tests)
scripts/            install.sh / uninstall.sh
```

## Quick start

Requires [Claude Code](https://docs.anthropic.com/en/docs/claude-code) installed and configured, and [`uv`](https://docs.astral.sh/uv/) on `PATH` — the `/execute-aa-ma-milestone` gate, `verify-impl` and `plan-verification` run `aa-ma-gate` from this checkout (ADR-0009) and refuse, rather than skip, when it cannot run.

```bash
git clone https://github.com/snewhouse/aa-ma-forge.git
cd aa-ma-forge
scripts/install.sh --dry-run  # preview what will be deployed
scripts/install.sh            # deploy to ~/.claude/
```

The installer creates symlinks from this repo into your `~/.claude/` directory. It backs up any existing files before touching them. Run `scripts/uninstall.sh` to reverse everything.

**Upgrading:** re-run `scripts/install.sh` after every update. New skills, rules and hooks are only linked when it runs, and links to removed ones are swept (see the upgrade note in [CHANGELOG.md](CHANGELOG.md)).

Once installed, open Claude Code in any project directory and type:

```
/aa-ma-plan "describe your task"
```

## The five files

<p align="center">
  <img src="docs/images/five-files.png" alt="The five AA-MA files" width="800">
</p>

Every AA-MA task lives in `.claude/dev/active/[task-name]/` and consists of:

| File | What it holds |
|------|---------------|
| `plan.md` | Strategy, rationale, high-level constraints |
| `reference.md` | Immutable facts: APIs, paths, constants, schemas |
| `context-log.md` | Decision history, trade-offs, gate approvals |
| `tasks.md` | Execution roadmap with status tracking and dependencies |
| `provenance.log` | Commit history, session checkpoints, audit trail |

The separation matters. Reference holds things that don't change. Context-log holds why you chose what you chose. Tasks holds where you are right now. When an agent picks up a new session, it loads reference and tasks first, and only pulls in the rest when it needs to make a decision.

## What makes this different

Most approaches to LLM memory boil down to "put more stuff in CLAUDE.md." AA-MA goes further. The five files are the foundation, but the real substance is in the planning, execution, and safety layers built on top.

At a glance:

- **12 mandatory planning outputs** per task, from executive summary through rollback strategy to engineering-standards declaration
- **6-angle adversarial verification** that attacks the plan before a single line of code is written
- **HITL/AFK task dispatch** so the agent knows which tasks need you and which it can run alone
- **Compaction-safe memory** that survives Claude Code's context window resets
- **Goal-driven autonomous execution** that binds a Haiku-evaluated Claude Code `/goal` condition synthesised from the plan's acceptance criteria, with a turn-cap cost ceiling — opt-in at `/execute-aa-ma-full` §2.5 and `/verify-plan --iterate` (see `Skill(goal-condition-synthesis)` for the canonical algorithm)

### Planning that doesn't hand-wave

"We'll figure it out as we go" is how projects die. Every AA-MA plan ships with a rollback strategy, risk register, and acceptance criteria you could turn into test assertions.

The `/aa-ma-plan` command produces structured plans with **13 mandatory outputs**:

1. Executive summary
2. Stepwise implementation plan
3. Milestones with measurable goals
4. Acceptance criteria per step
5. Required artefacts
6. Tests to validate
7. Rollback strategy
8. Dependencies and assumptions
9. Effort estimates with complexity scores
10. Top 3 risks per milestone
11. The concrete next action
12. Engineering Standards Declaration
13. Architecture View — mermaid Component view (Flow view when a `Critical-Path:` is declared) plus a pinned Contract block per code milestone

If you can't write a pytest assertion from the acceptance criteria, they're not specific enough.

Before execution begins, `/verify-plan` attacks the plan from **6 independent angles** using parallel agents:

- **Ground-truth audit**: do the files and APIs referenced in the plan actually exist?
- **Assumption extraction and challenge**: what are we taking for granted, and what breaks if we're wrong?
- **Impact analysis**: what ripples through the system when we change these files?
- **Acceptance criteria falsifiability**: can each criterion be tested with a single assertion?
- **Fresh-agent simulation**: could an agent with no prior context execute this plan?
- **Specialist domain audit**: are there domain-specific risks the generalist missed?

CRITICALs block execution in automated mode. The verification report persists as an audit trail.

Tasks with a **complexity score at or above 80%** (calculated from a weighted 5-factor algorithm covering scope, architectural impact, technical risk, dependencies, and requirements ambiguity) automatically route to deeper review: human sign-off, chain-of-thought reasoning, or both.

See a complete set of real plan artefacts in [examples/](examples/aa-ma-team-guide/).

### Execution that knows when to stop

The agent knows which tasks need you and which it can handle alone.

Every task carries a **mode**: HITL (human in the loop) or AFK (away from keyboard). The agent auto-dispatches AFK tasks without interruption. HITL tasks pause and wait for your input. Architectural decisions, scope changes, and irreversible actions are HITL. Implementation from clear specs, test writing, and mechanical refactoring are AFK. You decide which is which at planning time.

Milestones carry a **gate classification**: SOFT (convention-based, the agent seeks approval) or HARD (artefact-enforced, the execution command refuses to advance without a signed approval entry in the context log). Production deployments and architectural decisions get HARD gates. Routine milestones get SOFT.

Here's what a real execution roadmap looks like:

```markdown
## Milestone 2: Authentication API
- Status: ACTIVE
- Gate: HARD
- Dependencies: Milestone 1
- Complexity: 65%
- Acceptance Criteria: JWT tokens issued on login, refresh flow works, tests pass

### Sub-step 2.1: Implement token endpoints
- Status: COMPLETE
- Mode: AFK
- Result Log: Created /auth/login and /auth/refresh, 12 tests passing

### Sub-step 2.2: Review security model with user
- Status: PENDING
- Mode: HITL
- Acceptance Criteria: User confirms token expiry policy and scope design
```

### Memory that survives compaction

Claude Code compacts its context window when it fills up. Without intervention, your agent's working memory vanishes mid-task.

Three mechanisms prevent that:

- **Compaction hook**: `pre-compact-aa-ma.sh` intercepts the compaction event, snapshots the current task state to a cache file, and writes checkpoint entries to the task's `provenance.log` and `context-log.md`. The next session reads those entries and knows exactly where to resume.
- **Priority-based loading**: reference and tasks load first because they carry the highest-value context (immutable facts and current execution state). The context log and plan load only when the agent needs to make a decision or review strategy. The agent gets the most important context even when tokens are tight.
- **Sync discipline**: after every completed task, the agent syncs four of the five files (tasks, reference, context log, and provenance) and commits. The plan file stays untouched as a historical record. No proceeding until the current state is recorded. It sounds bureaucratic. It's what keeps multi-week projects coherent.

## Typical workflow

Here's what using AA-MA looks like day to day.

```mermaid
flowchart LR
    A["/aa-ma-plan"] -->|Creates 5 files| B[Plan + Reference\n+ Context-Log\n+ Tasks + Provenance]
    B --> C["/execute-aa-ma-milestone"]
    C -->|Work · Sync · Commit| D{More\nmilestones?}
    D -->|Yes| C
    D -->|No| E["/archive-aa-ma"]
```

**Planning:**
```
/aa-ma-plan "build a REST API for user authentication"
```

Claude brainstorms with you, then creates the five AA-MA artefact files in `.claude/dev/active/auth-api/`.

> **Note:** Anthropic now ships a built-in "Ultraplan" in Claude Code. We had ours first (November 2025), but naming collisions being what they are, we renamed to `/aa-ma-plan`. The two are unrelated. [Details here](docs/ultraplan-rename-rationale.md).

**Execution:**
```
/execute-aa-ma-milestone
```

The agent reads your plan, picks up the current milestone, works through each task, syncs the files after every step, and commits. HITL (human-in-the-loop) tasks pause for your input. AFK (away-from-keyboard) tasks run on their own.

**Repeat** for each milestone until the work is done.

**Archive:**
```
/archive-aa-ma auth-api
```

Moves completed artefacts to `.claude/dev/completed/` for future reference.

### All slash commands

Each is a skill in `claude-code/skills/<name>/` (ADR-0020); type `/name` to run it. `/aa-ma-share`, `/commit-and-push`, `/execute-aa-ma-full` and `/archive-aa-ma` run only when you type them; the rest the model may also start when your request matches (`/sole-dev-merge` only when you ask to merge).

- `/aa-ma-plan` — Brainstorm and create a structured plan with all five artefact files
- `/execute-aa-ma-milestone` — Execute the current milestone with strict validation and auto-commit *(recommended)*
- `/execute-aa-ma-step` — Execute a single task with lightweight validation
- `/execute-aa-ma-full` — Execute the entire plan from current position to completion
- `/verify-plan` — Run adversarial verification against the plan before execution
- `/ops-mode` — Activate disciplined execution mode (token efficiency, parallel eval, tool protocols)
- `/archive-aa-ma` — Move completed artefacts to `.claude/dev/completed/`
- `/aa-ma-search` — Keyword search across active and completed AA-MA task files
- `/aa-ma-chart` — Chart a pre-plan decision map (`chart <effort> "<idea>"`), resolve its typed tickets one per session (`work <effort> [ticket-N]`), then hand off with `/aa-ma-plan --from-map <effort>` — concept adapted from mattpocock/skills `wayfinder`, see [ADR-0013](docs/adr/0013-charting-wayfinder-lite.md)
- `/understand-codebase` — Onboard to a new/inherited/shared codebase — produces `ONBOARDING.md` + `.claude/onboarding/` deep-dives (tiered: `--quick` / `--standard` / `--deep`); optionally authors or reviews `AGENTS.md`
- `/assess-codebase` — Whole-repo quality and risk assessment (tiered: `--quick` / `--standard` / `--deep`) — tools measure, model judges cite `file:line`, a refuter checks every Critical/High claim; per-dimension ratings, no overall grade; SARIF + `report.md` under `.claude/reports/assess-codebase/`
- `/sole-dev-merge` — GitHub PR merge through one tested script (`sdm.sh check` / `ship` / `finish`): local fixes and pre-commit on the branch's files, code + security review under the stop rule, PR create/update, CI watch, gated merge and worktree-safe cleanup — see [ADR-0024](docs/adr/0024-sole-dev-merge-one-script.md)
- `/aa-ma-share` — Publish a plan, ADR or spec page as a private Artifact link — mermaid Architecture Views render natively; allowlisted paths only (never context-log/provenance/reference/tasks) — see [ADR-0010](docs/adr/0010-architecture-views-and-render.md)
- `/rigor` — House rules for careful execution: no assumptions, a baseline first, empirical checks, TDD, lessons applied, AA-MA kept in sync
- `/double-check` — Evidence-led Socratic review before claiming done; writes a timestamped report
- `/session-handover` — Write, resume or archive a handover doc so work continues in a fresh session
- `/extract-lessons` — Turn the session's corrections and discoveries into approved lessons
- `/doc-sync` — Report documentation drift (versions, CHANGELOG, README, CLAUDE.md, ADR index, counts, AA-MA sync); `--fix` repairs the mechanical items after approval
- `/commit-and-push` — Run the repo's own checks (`--quick` format and lint, `--full` adds typecheck, tests and the doc gate), commit the named files with the AA-MA footer and push the branch
- `/git-status-smart` — Read-only summary of what changed, by type and risk, with the commit workflow to run next
- `/please-proceed` — Continue ad-hoc work outside a plan; hands tracked work to the AA-MA execution skills

### Skills

Skills are reusable procedures that plug into the planning and execution workflow. They live in `claude-code/skills/` and the installer symlinks them into `~/.claude/`.

| Skill | What it does |
|-------|-------------|
| `aa-ma-plan-workflow` | The 5-phase planning engine behind `/aa-ma-plan` |
| `aa-ma-execution` | Task execution contract used by the `/execute-aa-ma-*` commands |
| `aa-ma-research` | One question → one cited file in `docs/research/`, written by the non-nesting `aa-ma-researcher` agent; `/aa-ma-plan` Phase 3 dispatches it (Derived from mattpocock/skills `research` @ c55ee46) |
| `plan-verification` | Adversarial 6-angle verification for plans |
| `impact-analysis` | Pre-change dependency and blast-radius analysis |
| `system-mapping` | 5-point pre-flight checklist before code changes |
| `operational-constraints` | Disciplined execution mode (token efficiency, tool protocols) |
| `retro` | Weekly engineering retrospective generator |
| `complexity-router` | Weighted complexity scoring that routes high-risk tasks to deeper review |
| `agent-teams` | Multi-agent team orchestration with roles, debate, and shutdown protocols |
| `defense-in-depth` | Four-layer validation pattern for making bugs structurally impossible |
| `dispatching-parallel-agents` | Pattern for concurrent independent agent investigations |
| `debugging-strategies` | Systematic debugging process with multi-language tooling |
| `token-compression` | Output token reduction with HITL/AFK intensity mapping (lite/full/ultra) |
| `grilling` | Round-based frontier interview — whole frontier per round, numbered questions with recommended answers, sub-agents for facts (forked from mattpocock/skills @ c55ee46) |
| `grill-with-docs` | Plan-stress-test that delegates the interview to `grilling` and updates `CONTEXT.md` and ADRs inline as decisions crystallise (Phase 1.3 `with-docs` mode; Derived) |
| `prototype` | Throwaway-code prototyping that routes between a self-contained HTML LOGIC demo and `?variant=`-switchable UI variations, captured on a `prototype/<name>` branch |
| `understand-codebase` | Tiered codebase onboarding — produces `ONBOARDING.md` + `.claude/onboarding/` deep-dives; the engine behind `/understand-codebase` |
| `assess-codebase` | Measure → judge → refute → finalize over the `aa-ma-analysis` CLI; the engine behind `/assess-codebase` |
| `verify-impl` | Post-impl adversarial review symmetric to `plan-verification`; dispatches up to 5 parallel audit agents at Phase 6.8 |
| `writing-for-agents` | Reference for writing any document an agent consumes (skills, `CLAUDE.md`, `AGENTS.md`): context pointers, information hierarchy, completion criteria, invocation choice; plus the forge's `## In this repo` conventions (Derived from mattpocock/skills @ c55ee46 — ADR-0021) |
| `goal-condition-synthesis` | Synthesize a Claude Code `/goal` condition from plan artifacts with a turn-cap cost ceiling; consumed by `/execute-aa-ma-full` §2.5 and `/verify-plan --iterate` |
| `logging-and-comments` | Logging and comment standard for Python and Bash, with the Ruff baseline that enforces it |
| `python-quality-gates` | Zero-tolerance test gate and pre-commit documentation checklist |
| `llm-output-safety` | Safety rules for LLM text in client-facing outputs (sanitisation, citation integrity) |
| `secops` | Security router: which scanner runs at which layer (Ruff S, gitleaks, pip-audit, osv-scanner, ShellCheck) |
| `language-conventions` | Per-language convention cards: TS/JS, R and SQL in full; Python, Bash and Markdown point to their topic skills |
| `secrets-management` | Secrets handling in CI/CD (derived from wshobson/agents @ 46891e7, MIT) |
| `bash-defensive-patterns` | Defensive Bash patterns (derived from wshobson/agents @ 5d65aa1, MIT) |
| `rigor` | House rules for careful execution, typed as `/rigor [task]` (promoted — ADR-0030) |
| `double-check` | Evidence-led review before claiming done, with a timestamped report (concept adapted — ADR-0030) |
| `session-handover` | Handover docs for picking work up in a fresh session (promoted — ADR-0030) |
| `extract-lessons` | Approved lessons written to the project and global lessons files (promoted — ADR-0030) |
| `plan-authoring-standards` | Checks for authoring and reviewing plans, cited by PAS ID (promoted — ADR-0030) |
| `env-var-drift` | Env vars in Python code and `.env.example` kept in step (promoted — ADR-0030) |
| `doc-drift-detection` | Detects documentation drift across versions, CHANGELOG, README, CLAUDE.md, ADR indexes, counts and AA-MA sync; detection only (promoted — ADR-0030) |
| `doc-sync` | Runs the drift checks as one report; `--fix` repairs version strings and `.env.example` after approval (promoted — ADR-0030) |
| `commit-and-push` | Detects the repo's checks, commits named files with the AA-MA footer, pushes the branch; replaces pre-commit-quick and pre-commit-full (promoted — ADR-0030) |
| `git-status-smart` | Read-only change summary and next-workflow recommendation (promoted — ADR-0030) |
| `please-proceed` | Ad-hoc continuation under the house rules, ending each phase with tests and a commit (promoted — ADR-0030) |

Start with the [quick reference](docs/spec/aa-ma-quick-reference.md) for a five-minute overview. The [team guide](docs/spec/aa-ma-team-guide.md) covers the full workflow in detail (originally written for internal use, so some model references may be dated). To see what the five files look like in practice, check [examples/aa-ma-team-guide/](examples/aa-ma-team-guide/).

## Visualizing active tasks

Once you have one or more active AA-MA plans, run `aa-ma-tui` for a live kanban view of the portfolio. The interactive TUI groups tasks by aggregate status (`PENDING` / `IN_PROGRESS` / `BLOCKED` / `COMPLETE`), highlights the next step inside each task, and refreshes automatically when the executor writes a Result Log.

```bash
aa-ma-tui                                    # interactive kanban (q to quit, r to reload, Enter to drill in)
aa-ma-tui --snapshot                         # one-shot kanban to stdout (good for commits + CI)
aa-ma-tui --snapshot=summary                 # one line per task
aa-ma-tui --snapshot=tree --task NAME        # full milestone+step tree for one task
aa-ma-tui --json                             # JSON envelope; pipe to jq / scripts
aa-ma-tui --include-completed                # extend discovery to .claude/dev/completed/
aa-ma-tui --root /path/to/.claude            # explicit root (default scans ./ and ~/)
```

The tracker is **strictly read-only** — it never writes to `*-tasks.md` or any other AA-MA file, so the data-corruption race against `/execute-aa-ma-*` writers is impossible. (Readers may briefly observe partial writes if the executor writes non-atomically; the parser tolerates partial input per L-052, so a partial-read just re-parses on the next debounced refresh.) Architectural rationale and trade-offs documented in [ADR-0007](docs/adr/0007-aa-ma-tui-tracker.md).

## Sharing and rendering plans

Plans, ADRs and spec pages carry a mermaid Architecture View ([ADR-0010](docs/adr/0010-architecture-views-and-render.md)). Two ways to hand one over without a clone:

- `/aa-ma-share <path>` publishes the markdown itself as a private Artifact link — mermaid renders natively in the viewer. Allowlisted paths only (`*-plan.md`, `docs/adr/*.md`, `docs/spec/*.md`).
- `uv run aa-ma-render <md>... [--out build/render]` writes one self-contained HTML file per source for the "attach a file" case — mermaid loaded with Subresource Integrity behind a CSP, light/dark via `prefers-color-scheme`, raw HTML escaped. `build/` is ignored; the markdown stays the only source.

### The living architecture doc

[`docs/architecture/`](docs/architecture/README.md) is generated from the code, never hand-edited ([ADR-0016](docs/adr/0016-living-architecture-doc.md)); its README lists the current views. The `architecture-drift` CI job runs `codemem draw --check` and fails when the committed doc no longer matches the code — regenerate with `scripts/regen-generated.sh` (see [CONTRIBUTING](CONTRIBUTING.md#generated-files)). Authored prose lives in `docs/architecture.captions.json`.

To explore the whole graph instead, `uv run codemem build && uv run aa-ma-render --explorer` writes `build/explorer.html`: one page that embeds the graph and drills on click — a directory opens one level down inside it, a file shows its neighbourhood (import and call edges; tests behind a toggle). Same CDN pin, SRI and CSP as the markdown render; mermaid stays at `securityLevel: "strict"`. A missing or too-old index is refused with the remedy; a stale one is shown with a banner. The `explorer-contract` CI job keeps its JavaScript in step with `codemem draw` through a shared fixture.

## What else helped

AA-MA is the structure, but a couple of Claude Code plugins earned their place alongside it through trial and error.

[claude-mem](https://github.com/thedotmack/claude-mem) gives Claude persistent memory across sessions. AA-MA files hold the plan and the state, but they live inside one conversation. claude-mem indexes everything (decisions, tool results, observations) into a searchable vector store that survives session boundaries. When you pick up a multi-week project on a Monday morning, it's the difference between starting cold and starting informed.

The [double-check](https://claudecodecommands.directory/commands/double-check) command proved the idea that an agent should stop and ask "am I actually done?" before moving on. The forge now ships its own `/double-check` skill built on that idea (no text copied; see [ATTRIBUTION](docs/ATTRIBUTION.md)): define the angles, define what complete means, check each with evidence, and write a report.

claude-mem is not required for AA-MA to work. It made it work better.

## Optional extras

Some AA-MA commands can use these third-party Claude Code plugins when available. Everything works without them. They just make it better.

| Plugin | What it enhances | Install |
|--------|-----------------|--------|
| [superpowers](https://github.com/superpowers-marketplace/superpowers) | Brainstorming, structured planning, TDD workflows in `/aa-ma-plan` and execute commands | Claude Code plugin marketplace |
| [gstack](https://github.com/anthropics/claude-code-marketplace) | Plan reviews (CEO, eng, design perspectives), QA testing, browser screenshots | Claude Code plugin marketplace |
| [Context7](https://github.com/upstash/context7) | Library documentation lookup during planning and execution | MCP server setup |

If a plugin isn't installed, the commands fall back to native tools or skip the optional step.

## Companion tools and the token stack

AA-MA handles structured task memory. Three community tools handle the layers around it: CLI noise, output verbosity, and cross-session recall.

```
Layer 4: TASK MEMORY      AA-MA (structured files, priority loading, gates)
Layer 3: SESSION MEMORY   MemPalace (ChromaDB, cross-session recall)
Layer 2: OUTPUT TOKENS    Caveman (prompt compression, ~65% reduction)
Layer 1: CLI TOKENS       RTK (CLI proxy, ~89% noise reduction)
```

| Tool | What it does |
|------|-------------|
| [RTK](https://github.com/rtk-ai/rtk) | Rust CLI proxy that sits between your shell and the context window. Intercepts git, cargo, pytest and strips the noise. 60-90% fewer tokens wasted on test pass lines and ANSI junk. |
| [Caveman](https://github.com/JuliusBrussee/caveman) | Makes Claude talk like a smart caveman. Drops articles, filler, pleasantries. Technical accuracy stays. Token bill drops ~65%. |
| [MemPalace](https://github.com/milla-jovovich/mempalace) | Local-first memory system with ChromaDB for semantic search across past sessions. 19 MCP tools, roughly 170 tokens to recall everything. |

None are required. AA-MA works without any of them.

### What we adopted

Digging through these codebases led to real improvements in AA-MA Forge (April 2026):

- **From Caveman**: output compression patterns, forked into the `token-compression` skill with intensity mapped to HITL/AFK execution modes
- **From MemPalace**: temporal validity for facts, adapted as lightweight `[valid: date]` markers in reference.md
- **From RTK and Caveman**: hook architecture patterns, used for the SessionStart hook that auto-detects active tasks

Attribution lives in the relevant skill and spec files.

## Credits and inspirations

Original work by Stephen J. Newhouse, November 2025 onwards. Built out of genuine frustration with context loss in agentic coding workflows.

The spark came from [Diet-Coder's](https://dev.to/diet-code103/claude-code-is-a-beast-tips-from-6-months-of-hardcore-use-572n) brilliant "Dev Docs System" (also on [r/ClaudeCode](https://www.reddit.com/r/ClaudeCode/comments/1oivs81/claude_code_is_a_beast_tips_from_6_months_of/)): three files per task that give Claude structured memory. I took those three files and turned them into five. Massive thanks to Diet-Coder for planting the seed.

Matt Pocock's [skills repo](https://github.com/mattpocock/skills) inspired several refinements to the command and skill structure. AA-MA predates it, but the cross-pollination was valuable.

[Helix.ml](https://helix.ml) spec-driven workflow concepts informed the v2.1 specification, particularly around gate classification and session checkpoints.

The full story is in [how we got here](docs/narrative/how-we-got-here.md), and the shorter version is on [dev.to](https://dev.to/snewhouse/my-ai-agent-keeps-forgetting-everything-3p2k).

## AA-MA hook troubleshooting

AA-MA Forge ships 11 hooks. All except push-gate honour a single master kill switch (push-gate ignores it, so commands that publish still ask while the other hooks are off) and carry explicit bypass mechanisms for the edge cases where they get in the way.

**Master kill switch.** Something misbehaving? This disables every AA-MA hook except push-gate (push-gate ignores it, so commands that publish still ask while the other hooks are off) immediately:

```bash
export AA_MA_HOOKS_DISABLE=1
```

Set it in your shell and everything goes quiet. Unset when you're done diagnosing.

**Commit-signature hook.** When an AA-MA plan is active (`.claude/dev/active/` has content), the PreToolUse hook requires every `git commit` to reference the active plan. Two ways to pass:

```
git commit -m "feat: x

[AA-MA Plan] my-task .claude/dev/active/my-task"
```

Or for genuinely unrelated commits (typo fixes, README tweaks), put the bypass marker on its own line:

```
git commit -m "fix: typo

[ad-hoc]"
```

The marker is auditable — it stays in git log forever, unlike an environment-variable bypass.

**Post-commit drift detector.** Warns if a commit lands without touching any `tasks.md`/`provenance.log` in an active task dir. Override on a single commit with `[no-sync-check]` on its own line.

**Known scope limits** (by design, not bugs):

- Bare `git commit` or `git commit --amend` (editor opens) — the hook can't see a message that doesn't exist yet, so it passes through. Forgetting the signature in the editor is on you.
- `git commit -F /path/to/msg.txt` — marker in the file isn't visible in the command string. Accept false negatives.
- `git commit -m "$MSG"` — the hook sees the literal `$MSG`, not its expansion. Pass through.

**Installing bats locally.** The test harness is bats-core. CI uses `bats-core/bats-action@v4` so you don't need bats for PRs — only for local dev:

```bash
# Ubuntu / WSL
sudo apt-get install -y bats

# macOS
brew install bats-core
```

**Emergency escape (hook itself is broken).** If a blocking hook is misfiring and you need to land a commit NOW:

```bash
AA_MA_HOOKS_DISABLE=1 git commit -m "fix: hook is broken"
```

Then diagnose. `bash -x ~/.claude/hooks/lib/aa-ma-commit-signature.sh` will trace.

## Fair warning

This is a one-person project built around my own workflows. It's provided as-is. Take what's useful, fork it, adapt it, make it your own. Maintenance and improvements will be sporadic. If I've gone quiet, I'm either deep in client work, arguing with an API, or the MS is having a louder day than usual. Pull requests welcome, but don't hold your breath on response times. You've been warned.

## Licence

[Apache-2.0](LICENSE)

### A little request...

I have multiple sclerosis. Some days are better than others, but the work continues regardless. If AA-MA saves you time or sanity, consider donating to an MS charity like the [MS Society](https://www.mssociety.org.uk/) or [MS Trust](https://mstrust.org.uk/).

Other causes close to my heart: [NSPCC](https://www.nspcc.org.uk/) and [NAPAC](https://napac.org.uk/) for child protection, [Refuge](https://refuge.org.uk/) and [ManKind Initiative](https://mankind.org.uk/) for domestic abuse survivors. Or just hug someone who needs it. Small acts, big ripples.
