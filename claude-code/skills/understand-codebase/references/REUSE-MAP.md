# REUSE-MAP — compose the known-working tools, don't reinvent them

`understand-codebase` is a **conductor**. The structural analysis it needs is already implemented
by mature tools in this `~/.claude/` install. The rules below are mandatory:

1. **Detect prior output first.** If a tool's output already exists and is fresh, *absorb* it —
   do not re-run the tool.
2. **Only run a heavy tool when its output is absent or stale.** Assess reports — and legacy
   deep-dive output, which is never fresh — are judged by SHA: `aa-ma-analysis fresh --repo <target> <dir>` exits 0
   only when the report's stamp is HEAD's commit and neither it nor the tree is dirty. Unstamped
   artifacts (gsd output, `PROJECT_INDEX.json` — codemem's fallback) are judged by date: stale when they predate the
   repo's last commit (`git log -1 --format=%cd`) or are > ~30 days old. A user asking for a fresh
   run always wins.
3. **Record what was absorbed vs freshly run** in the Provenance block.
4. **Degrade gracefully.** If a tool/agent is unavailable, skip that input and note it — never hard-fail.

---

## Contents

- [A. Detect & absorb prior outputs (Step 0, every tier)](#a-detect--absorb-prior-outputs-step-0-every-tier)
- [B. Tool invocation recipes (when you DO need to run them)](#b-tool-invocation-recipes-when-you-do-need-to-run-them)
- [C. What this skill writes (the only things it writes)](#c-what-this-skill-writes-the-only-things-it-writes)

## A. Detect & absorb prior outputs (Step 0, every tier)

| Artifact (relative to target repo root) | Produced by | If present, absorb as | Freshness check |
|---|---|---|---|
| codemem index (`index.db` in codemem's cache dir, `${XDG_CACHE_HOME:-~/.cache}/codemem/<sha256(realpath root)>/`; not in the repo) | `codemem build` (codemem's MCP tools also build it on first query) | Symbols, call + import graph, `layers`, `diagram` (L0–L3 mermaid). **Query this first** for dimensions 1, 3, 4. | files changed since the build → run `codemem build`. |
| `PROJECT_INDEX.json` | the external `claude-code-project-index` generator (not shipped) — codemem's equivalent fallback when present | Directory purposes (`dir_purposes`), ASCII tree, file summaries, `symbol_importance`, call graph, import deps. | mtime vs last commit; the file has its own metadata. |
| `.planning/codebase/STACK.md` | `gsd-map-codebase` (tech) | Dimension 2 (tech stack) + 12-integrations partial. Authoritative. | date header in the file vs last commit. |
| `.planning/codebase/INTEGRATIONS.md` | `gsd-map-codebase` (tech) | Dimension 12 integrations. | " |
| `.planning/codebase/ARCHITECTURE.md` | `gsd-map-codebase` (arch) | Dimension 3 (architecture, data flow). | " |
| `.planning/codebase/STRUCTURE.md` | `gsd-map-codebase` (arch) | Dimension 4 (directory map, where-to-add). | " |
| `.planning/codebase/CONVENTIONS.md` | `gsd-map-codebase` (quality) | Dimension 9 (conventions) — but still spot-check 3-5 files to confirm. | " |
| `.planning/codebase/TESTING.md` | `gsd-map-codebase` (quality) | Dimension 6 (tests). | " |
| `.planning/codebase/CONCERNS.md` | `gsd-map-codebase` (concerns) | Dimension 13 (tech debt) partial. | " |
| `.planning/intel/stack.json` `files.json` `apis.json` `deps.json` `arch.md` | `gsd-intel` | Fast structured lookups (file exports, API surface, dependency chains, stack summary). Each has `_meta.updated_at`. | `_meta.updated_at`. |
| `.claude/reports/assess-codebase/<sha12>[-dirty]/` `summary.json` + `findings.jsonl` + `report.md` | `/assess-codebase` | Per-dimension ratings (with inputs) and findings — which onboarding dimension each feeds is the `/assess-codebase` row of `DIMENSIONS.md`'s tool table. Read `findings.jsonl` without the findings whose `refutation` is `refuted` (an audit trail, not findings). **Link `report.md`; quote each rating with its inputs.** | `aa-ma-analysis fresh --repo <target> <dir>` (SHA stamp) — exit 0 absorbs; any non-zero exit → do not absorb (SKILL.md Step 0). |
| legacy deep-dive output (unstamped) | a retired local command | Only per the one legacy rule in SKILL.md Step 0: "legacy, unverified", leads to verify. | never fresh. |
| `ONBOARDING.md` (root) | a *prior run of this skill* | Compare; this run updates it in place + refreshes Provenance. Don't duplicate. | Provenance block date. |
| `.claude/onboarding/*` | a *prior run of this skill* | Same — update in place. | " |
| `README.md`, `CONTRIBUTING.md`, `ARCHITECTURE.md`, `docs/`, `docs/adr/` | the project itself | Quote them; cross-check vs code; **note drift as a "con"** (use `Skill(doc-drift-detection)` heuristics). | n/a — always read & verify. |

**Step-0 pseudo-procedure:**
```
1. uv run --project "$AA_MA_ROOT" codemem status; ls PROJECT_INDEX.json .planning/codebase/ .planning/intel/ .claude/reports/ ONBOARDING.md .claude/onboarding/ 2>/dev/null
   (codemem status exits 0 when a codemem index exists and prints its path)
2. For each found: check freshness. Fresh → read & absorb. Stale → note "stale, refreshing" and queue a re-run (only if tier permits) — except assess reports are never re-run from here: stale → note it; Deep asks once (SKILL.md Deep).
3. If no codemem index and tier >= Standard and repo not huge → run `codemem build` (PROJECT_INDEX.json, if present, is codemem's fallback).
4. Record absorbed-vs-stale in a scratchpad for the Provenance block.
```

---

## B. Tool invocation recipes (when you DO need to run them)

### `codemem build` — structural index
- **When:** no codemem index (`codemem status` exits 1), tier ≥ Standard, repo not pathologically huge. Not needed when
  you query through codemem's MCP tools — they build the index on first query.
- **How:** from the target repo's root, `uv run --project "$AA_MA_ROOT" codemem build` (`AA_MA_ROOT`
  = the aa-ma-forge checkout; see SKILL.md "Living architecture doc"). Python natively; TS/TSX/JS, Go,
  Rust, Java, Ruby, Bash via ast-grep. ~0.5 s on 175 files, ~30 s on 2 500.
- **Output:** `index.db` in codemem's cache dir (`codemem status` prints the path). Query it via the MCP tools or `codemem query` / `codemem draw`.
- **Fallback:** if `PROJECT_INDEX.json` exists (from the external `claude-code-project-index` generator), read it instead of codemem — it answers
  the same structural questions. Otherwise agents discover structure with `find`/`sg run -c /dev/null`/`Grep`. Note in Provenance.

### `gsd-codebase-mapper` agent ×4 — structural docs (Deep tier)
- **When:** Deep tier and no fresh `.planning/codebase/`.
- **How:** `Agent(subagent_type="gsd-codebase-mapper", prompt=…)` four times, one per focus
  (`tech`, `arch`, `quality`, `concerns`) — run in parallel (single message, 4 calls), or via
  `Skill(gsd-map-codebase)` which orchestrates them. Each writes its docs directly to
  `.planning/codebase/`; you receive confirmations only (keeps your context lean).
  - In the prompt, include a `<required_reading>` block pointing at the codemem index (or `PROJECT_INDEX.json`, its fallback) if it exists.
- **Output:** `STACK.md INTEGRATIONS.md ARCHITECTURE.md STRUCTURE.md CONVENTIONS.md TESTING.md CONCERNS.md` in `.planning/codebase/`.
- **Standard tier:** do NOT run all 4 — the 4 Explore agents (S1–S4) cover the same ground at lower cost.
- **Lightweight alternative:** `Skill(gsd-scan)` runs 1 mapper agent with `--focus tech+arch` (default).
- **Fallback:** unavailable → Deep degrades to enhanced-Standard. Note.

### `codemem draw --write` — the living architecture doc (Deep tier)
- **When:** Deep tier, always (SKILL.md "Living architecture doc" carries the exact fence).
- **Output:** `docs/architecture/` in the target repo — generated, regenerable, `--check`-able in CI.
  `02-architecture.md` links it; it never copies it.
- **Prior assessment:** a fresh `/assess-codebase` report is absorbed per section A — link its
  `report.md` and fold its per-dimension ratings (with their inputs) into the pros/cons verdict.
  Legacy deep-dive output follows the one legacy rule in SKILL.md Step 0.

### `Skill(system-mapping)` — 5-point pre-flight
- **When:** any tier — borrow its 5-point checklist (architecture / execution flows / logging /
  dependencies / environment) as the *structure* of the S1 Explore agent's analysis. You're not
  doing a pre-edit check; you're reusing the checklist shape.

### `Skill(code-intelligence)` / `Skill(code-intelligence-index)` — structural queries
- **When:** S1 (Standard) and the mapper agents (Deep) — use its
  pattern library (its commands omit the empty config: add `-c /dev/null` right after `run`/`scan` on every pattern you take, and never run its `sg scan --config sgconfig.yml`) for entry points, class/struct/interface defs, route decorators, async functions,
  DB-query and HTTP-client calls; use its output-formatting templates (caller lists, dependency
  maps, class hierarchies) for consistency. Prefer codemem's MCP tools (`who_calls`, `blast_radius`,
  `dependency_chain`, `search_symbols`, `file_summary`, `dead_code`, `diagram`); with codemem absent and
  `PROJECT_INDEX.json` present, `code-intelligence-index` is the equivalent fallback (codemem not configured).

### `Skill(impact-analysis)` — for the "Contribute safely" playbook
- **When:** writing dimension 15 — the playbook's "before you touch shared/core code, run the
  5-point impact check" step references this skill. Don't run it during onboarding; cite it as the ritual.

### `Skill(doc-drift-detection)` — for dimension 13
- **When:** dimension 13 (repo health) — borrow its Tier 1–7 heuristics (stale version strings,
  CHANGELOG completeness, README/CLAUDE.md accuracy, ADR index, hardcoded-count drift, env-var
  drift) to *detect* drift; report findings as "cons" / "watch-outs". Don't run its auto-fix.

### WebSearch + Context7 MCP — version-currency / CVE / best-practice enrichment (Deep tier)
- **When:** Deep tier, dimension 2 currency pass + dimension 12 vuln signal.
- **How:**
  - Context7: `resolve-library-id` for each major framework/library → `query-docs`
    with a focused query: "latest stable version", "is `<pinned-version>` EOL", "breaking changes since `<pinned>`".
  - WebSearch: `"<framework> <version> end of life"`, `"<lib> known CVEs <year>"`, `"<stack> project structure best practices <year>"`.
- **Output:** a "Version currency" subsection in `.claude/onboarding/01-stack.md`: per major dep,
  pinned vs current vs EOL, with the source link & date.
- **Fallback:** unavailable → skip; note "version-currency check skipped — Context7/WebSearch unavailable" in Provenance.

### `Skill(agent-teams)` + `TeamCreate`/`SendMessage`/`TaskCreate` — Deep-tier orchestration
- **When:** Deep tier only. Use the team template `templates/onboarding-team.md`.
- **Fallback:** `TeamCreate` unavailable or team spawn fails → Deep degrades to enhanced-Standard
  (still invoke the heavy tools + workers, just without the formal team/task-list machinery). Note.

### `code-reviewer` agent (or `comprehensive-review:code-reviewer`) — Deep-tier QA
- **When:** Deep tier, final review pass over `ONBOARDING.md` + `.claude/onboarding/`.
- **Brief:** "verify every factual claim against the codebase; flag any boilerplate not grounded
  in THIS repo; run the secret-leak grep gate; check the acceptance criteria in SKILL.md." Apply
  its corrections before declaring done.

---

## C. What this skill writes (the only things it writes)

- `<repo>/ONBOARDING.md` — always.
- `<repo>/.claude/onboarding/**` — Standard & Deep.
- Deep tier, the living architecture doc: `<repo>/docs/architecture/**` and one `.codemem/` line appended to `<repo>/.gitignore` if absent (the index itself goes to codemem's cache dir, outside the repo).
- via reused tools: `<repo>/.planning/codebase/**` (`gsd-map-codebase`, Deep).
- It never edits the target repo's source code.
- Team artifacts (Deep): `~/.claude/teams/understand-codebase-<slug>/` and `~/.claude/tasks/understand-codebase-<slug>/` — cleaned up at team shutdown.
