<!-- ARCHIVED: 2026-12-16 11:32 -->
<!-- Plan: adopt-local-skills - COMPLETE -->
<!-- Total Milestones: 8 (M0-M7, all COMPLETE) | Duration: 2026-12-14 to 2026-12-16 -->
<!-- Release: v0.21.0 (annotated tag -> commit 9a539f39) on origin -->

# adopt-local-skills Plan

**Objective:** Promote 11 user-authored skills from 14 local sources (6 skills and 8 commands in `~/.claude/`) into aa-ma-forge, genericised for a public repo. Every merge must leave zero dangling plugin-surface references, add no orphan skill, and lose no live behaviour.
**Owner:** Stephen Newhouse + AI
**Created:** 2026-12-14
**Last Updated:** 2026-12-14 (rev 3: plan-verification waves 1+2; 11 + 5 CRITICALs addressed)
**Diagram-Waiver:** none

## Executive Summary

Promote the most-used local skills and commands into the forge in five leaf-first clusters (M1–M3, M5, M6), plus a push-time privacy scan (M4), one milestone branch each. Each cluster ships through `/sole-dev-merge`, and the next milestone's first step makes it live and retires its local copies. M0 takes a whole-directory backup and a baseline first; M7 makes M6 live and cuts a minor release. Done means 40 → 51 forge skills, every promoted name ON_DISK, the orphan and dangling pins unchanged, the suite no worse than the baseline, a live link plus a load probe per skill, and 14 local sources retired against a count-verified tarball.

## Target Audience

- Ste: one versioned, tested source for his most-used workflows (invocations since 2026-06-01: rigor 45, double-check 44, extract-lessons 32, session-handover 30).
- Public forge users: generic, policy-consistent skills with no personal paths, names or client references.

## Scope (settled in the 2026-12-14 grill; decisions in context-log)

| # | Forge skill | Local source(s) | Kind (CONTEXT.md) | Slash entry |
|---|---|---|---|---|
| 1 | `rigor` | skills/rigor | Promotion | yes |
| 2 | `double-check` | skills/double-check | **Adaptation**: concept from ananddtyagi/claude-code-marketplace `double-check` @ `b643305`, no text copied | yes |
| 3 | `session-handover` | skills/session-handover | Promotion | yes |
| 4 | `extract-lessons` | commands/extract-lessons.md | Promotion (adapted) | yes |
| 5 | `plan-authoring-standards` | skills/plan-authoring-standards | Promotion | no |
| 6 | `env-var-drift` | skills/env-var-drift | Promotion | no |
| 7 | `doc-drift-detection` | skills/doc-drift-detection | Promotion | no |
| 8 | `doc-sync` (`--fix`) | commands/doc-sync.md + doc-fix.md | Promotion (merged) | yes |
| 9 | `commit-and-push` (`--quick`/`--full`) | commands/commit-and-push.md + pre-commit-full.md + pre-commit-quick.md | Promotion (merged, rewritten) | yes |
| 10 | `git-status-smart` | commands/git-status-smart.md | Promotion | yes |
| 11 | `please-proceed` | commands/please_proceed.md | Promotion (slimmed, renamed) | yes |

Slash entry points go from 13 to 21 (8 added).

**Out of scope (stay local):**
- `release-prep` and `release-prep-fast`: they amend after the tag, and they conflict with the commitizen and release.sh policy. The local defect is filed as a TODO.
- `commit-local`, the local config-backup skill, `doc-auto-render`.
- The env-drift script that exists only in a client repository. It is never copied.

**Cross-cutting rules applied to every promoted file:**
- **G1 — Genericise.** No maintainer nickname used as an addressee, no employer, client or project names, no home-directory paths, no private repo paths, no vendor or channel names. An addressee nickname becomes "the user". Rule semantics do not change. The check has two layers, and nothing about the private list is published:
  - **Public layer** (runs everywhere, CI included). The regexes `/home/[a-z0-9_-]+/`, an e-mail pattern, and the addressee nickname `\bSte('s)?\b` are applied to promoted skill dirs only. The nickname is already public in ADR-0019, and the maintainer's full name is public through git authorship, so neither is a private term.
  - **Private layer** (local only). The plaintext terms live in `${AA_MA_PRIVATE_TERMS:-~/.claude/private-terms.txt}`, mode 600, never in git. It holds three groups chosen by Ste on 2026-12-14: former employer and its projects, clients and client projects, and username plus private repo. The check is a case-insensitive substring match. When the file is absent the check skips and writes one stderr line (`private-terms: <path> absent — private layer skipped`), which satisfies the no-silent-failure rule.
  - One helper, `tests/skills/_private_terms.py`, implements both layers: `scan(paths, *, nickname: bool = False) -> list[hit]`, plus a `__main__` with a `--nickname` flag. The nickname regex runs only when `nickname=True`, i.e. only on promoted skill dirs (`test_adopted_skills.py`). Planning artifacts and ADRs may name the maintainer. M0 runs it without `--nickname`.
  - **No private term may appear in any tracked file, AA-MA artifacts included.**
- **G2 — Zero dangling, zero new orphans.** Shipped text, including `scripts/`, `tests/` and fixtures, invokes only ON_DISK or DECLARED_EXTERNAL names. A local-only name becomes prose (the ADR-0019 python-quality-gates precedent). Each promoted skill gets a real inbound reference, so `test_orphans_are_the_named_set_and_no_errors` stays pinned to its 4 names.
- **G3 — Lessons convention (Q8).**
  - The project file is `docs/lessons.md` if present, else `.claude/docs/lessons.md`, else a single `.claude/docs/lessons-*.md` (the older layout). This deviates from the global self-improvement-loop rule's `.claude/docs/lessons.md`, by Ste's choice (context-log).
  - No lesson is dropped silently (amended 2026-12-15): with several `lessons-*.md` files the skill asks which; with no project file it asks whether to create `docs/lessons.md`, write to the global file only, or drop the lesson.
  - The global file is `~/.claude/docs/lessons.md`.
  - A new entry uses the heading format the target file already uses: forge `## L-NNN (date) — title` with Pattern/Rule; global `### L-NNNN: title` under the matching `## <Category>` section, with Rule.
  - The next ID is max(existing IDs) + 1 over the whole file, never the top entry's ID + 1, and keeps the file's own prefix (`L-`, or a project prefix such as `GA-`).
- **G4 — Lesson-ID provenance.** Private global lesson IDs become skill-local IDs (PAS-01..11, EVD-01..03; amended 2026-12-15: the source has 11 checks), and every forge citation of those IDs is remapped.
- **G5 — Branch and merge discipline.**
  - One branch per milestone: `feat/adopt-local-skills-m<N>`. `/sole-dev-merge` deletes the branch on merge (sdm.sh:294-296).
  - Ste types `/sole-dev-merge`; it has `disable-model-invocation`, and the global rule requires an explicit ask before changing main.
  - Go-live, the live probe and retirement for cluster N run as the first sub-step of milestone N+1, on its branch. Their evidence lands in that branch's AA-MA commit.
  - sdm side effects on the next branch are expected and get `Impact-Explained:` lines, not Contract rows. That covers MEDIUM/LOW findings filed in `TODOS.md` and any `chore(<scope>): pre-PR auto-fixes` commit.
- **G7 — Source md5.** A source matches when every file in its reference.md row matches its per-file md5, i.e. `find <dir> -type f | sort | xargs md5sum`. There is no aggregate md5. Each milestone re-checks its sources before copying. The M0 tarball is `chmod 600`.
- **G6 — Live proof** (defined once, in reference.md "PROBE"). Each step must show both:
  - (a) `readlink -f ~/.claude/skills/<name>` resolves under `~/.local/share/codemem-plugin-wt/claude-code/skills/`;
  - (b) the L-1315 isolated probe: the skill is copied into `<probe>/.claude/skills/`, and Ste runs `! claude -p --setting-sources project --strict-mcp-config …` because a nested `claude -p` is denied in-session. The name must appear with its own description, and a control whose frontmatter is not on line 1 must show its line-1 marker as its description (L-1315: a malformed value still loads, so it does not discriminate).

  Provenance line: `PROBE <milestone> readlink=<ok|fail> listed=<names> descriptions=<ok|fail> control=<unparsed|parsed>`.

## Implementation Steps

### Milestone 0: Baseline, backup, ADR draft

- **Goal:** Make the work reversible and the baseline known before any change.
- **Effort:** 1 h · **Complexity:** 20% · **Mode:** HITL · **Gate:** SOFT
- **Baseline:** N/A — pure local code, no API exercised
- **TDD-Waiver:** docs-only

**Acceptance Criteria:**
- [ ] `feat/adopt-local-skills-m0` is created from `f2763d12`, with `git rev-list --left-right --count origin/main...main` = `0 0` (main was pushed 2026-12-14).
- [ ] Provenance has `BASELINE f2763d12 pytest=<passed/failed/skipped> bats=<passed/failed>` from `uv run pytest -q` and `bats --recursive tests/hooks/`. Each pre-existing failure is listed by node id (L-084).
- [ ] The backup tarball satisfies all of:
  - `~/.claude/backups/adopt-local-skills-<ts>.tgz` contains the 7 dirs and 11 files in the Contract;
  - `tar tzf … | grep -v '/$' | wc -l` equals `find <those paths> -type f | wc -l` (global lesson L-1300);
  - each source md5 equals the reference.md table, 14/14.
- [ ] `docs/adr/0030-promote-local-skills.md` exists:
  - Status Proposed;
  - exactly 14 source rows, the ones named in reference.md "Sources", each with Kind ∈ {Promotion, Adaptation} and a 32-hex local md5;
  - listed in `docs/adr/INDEX.md`.
- [ ] `docs/research/adopt-local-skills-triage.md` has the headings `## Usage counts`, `## Candidates`, `## Exclusions`, and every exclusion row has a non-empty Reason cell.
- [ ] The CONTEXT.md **Promotion** entry is committed. `grep -c '^\*\*Promotion\*\*' CONTEXT.md` = 1.
- [ ] `~/.claude/private-terms.txt` exists with mode `600` (`stat -c %a` = 600) and is outside the repo. `git ls-files | grep -c private-terms` = 0.
- [ ] `uv run python -I tests/skills/_private_terms.py .claude/dev/active/adopt-local-skills docs/adr/0030-promote-local-skills.md docs/research/adopt-local-skills-triage.md CONTEXT.md` prints `hits=0`, with the private layer active. `tests/skills/test_private_terms_helper.py` covers five cases: a planted public-layer hit, a planted private-layer hit using a temp terms file, absent file → skip plus a stderr line, a clean file → 0, and the nickname found only with `nickname=True`.
- [ ] The triage file's "Usage counts" section states its method: Skill-tool invocations plus typed `<command-name>` lines across `~/.claude/projects/**/*.jsonl` modified since 2026-06-01. It gives one count per candidate.

**Required Artefacts:** the tarball (mode 600); ADR-0030; the triage file; the CONTEXT.md entry; `tests/skills/_private_terms.py` and its test; the local terms file (outside git).

**Tests:** baseline runs only; counts recorded.

**Rollback Strategy:** delete the branch. The tarball is additive. Nothing outside the repo is modified.

**Risks:**
1. The backup misses a file that a later step edits (global lesson L-1300): back up whole dirs, verify the counts, and include every local file patched later.
2. A private term leaks into the public tree through the AA-MA artifacts: run the G1 hash check over them before the first commit.
3. A source changes after M0: every milestone re-checks each source md5 against reference.md before copying.

#### Contract
```text
Audit-Profile: docs-only
Files:
  Create  docs/adr/0030-promote-local-skills.md
  Modify  docs/adr/INDEX.md
  Create  docs/research/adopt-local-skills-triage.md
  Modify  CONTEXT.md                               # Promotion term (written during the grill)
  Create  tests/skills/_private_terms.py           # G1 helper: public regexes + local private list
  Create  tests/skills/test_private_terms_helper.py
  Test    tests/skills/test_private_terms_helper.py
Backup (outside repo, before any outside change):
  tar czf ~/.claude/backups/adopt-local-skills-<ts>.tgz -C ~/.claude \
    skills/{rigor,double-check,session-handover,plan-authoring-standards,env-var-drift,doc-drift-detection,doc-auto-render} \
    commands/{extract-lessons,please_proceed,git-status-smart,doc-sync,doc-fix,commit-and-push,pre-commit-full,pre-commit-quick,commit-local,release-prep,release-prep-fast}.md
```

#### Step 0.1: Branch and baseline
- **Effort:** 0.3 h · **Complexity:** 10% · **Acceptance:** `BASELINE` line present; branch base = `f2763d12`. · **Artefacts:** provenance.log

#### Step 0.2: Whole-directory backup (HITL)
- **Effort:** 0.2 h · **Complexity:** 15% · **Acceptance:** file counts equal; 14/14 md5 match; tarball path in provenance. · **Artefacts:** tarball

#### Step 0.3: G1 helper (TDD), local terms file, ADR-0030, triage file, commit
- **Effort:** 1 h · **Complexity:** 35% · **Acceptance:** the helper test is committed RED first and then passes; the milestone's ADR, triage, CONTEXT and G1 criteria hold. · **Artefacts:** ADR-0030, INDEX.md, triage file, the helper and its test

Note: adding a test helper to a `TDD-Waiver: docs-only` milestone is allowed because it touches no `src/`; the helper is still test-first.

---

### Milestone 1: rigor + double-check

- **Goal:** The two most-used skills ship; rigor → double-check resolves ON_DISK.
- **Effort:** 2.5 h · **Complexity:** 40% · **Mode:** AFK · **Gate:** SOFT
- **Baseline:** N/A — pure local code, no API exercised
- **Critical-Path:** doc-count-drift

**Acceptance Criteria:**
- [ ] Step 1.0: the M0 branch is merged by Ste's `/sole-dev-merge`, and `feat/adopt-local-skills-m1` is created from the updated main.
- [ ] `tests/skills/test_adopted_skills.py` (new) passes with `ADOPTED = ["rigor", "double-check"]`. For each name it asserts:
  - the dir exists and frontmatter `name` equals the dir;
  - `_private_terms.scan(dir)` returns no hits (the private layer skips in CI with its stderr line);
  - every `Skill(x)` and backticked `/x` resolves to ON_DISK or DECLARED_EXTERNAL;
  - the description matches `Use when` (case-insensitive).
- [ ] Neither SKILL.md carries the `disable-model-invocation` key (the local copies have `false`, which `test_the_flag_is_never_spelled_any_other_way` rejects).
- [ ] rigor's description is rewritten with broad triggers (Ste, 2026-12-14). It is in the third person, has no "you" and no nickname, and contains "Use when the user types /rigor, asks for careful or no-assumption execution, or starts a non-trivial change". The 17 numbered rules in the body are unchanged except for G1/G3 edits.
- [ ] Shingle check against the upstream file named in reference.md "double-check upstream":
  - both sides are normalised: frontmatter stripped, text lowercased, punctuation removed, whitespace collapsed;
  - 8-word windows are compared, and 0 shared windows are allowed;
  - the check runs as a scratchpad script (`python -I`), which is not shipped;
  - its command and its `shared=0` result are in provenance.
- [ ] `docs/ATTRIBUTION.md` records double-check as an Adaptation (concept only, upstream repo@SHA, no upstream licence, no text copied). README's two double-check passages, around :297 and :305, no longer describe it as an external companion.
- [ ] Inbound reference: `claude-code/skills/ops-mode/SKILL.md` "Quick Commands" table gains the row ``| `/rigor` | House rules for careful execution |``. The orphan pin is unchanged.
- [ ] The ATTRIBUTION entry at `docs/ATTRIBUTION.md:55-61` is rewritten, not appended to.
- [ ] A `CRITICAL_PATH_REVIEW — Milestone 1 … — doc-count-drift: <each count site and its new value>` line is in provenance.
- [ ] Counts are 42 skills / 15 slash entry points at every site in reference.md "Count sites". `uv run pytest tests/test_doc_counts.py` passes. CLAUDE.md:55 is updated locally: it is gitignored, so this is not a Contract row.
- [ ] CHANGELOG has a `## Unreleased` section with the M1 entry.
- [ ] After the commit, `scripts/regen-generated.sh && git diff --exit-code -- docs/architecture tests/golden` exits 0.
- [ ] `uv run pytest -q` shows no failure that is absent from BASELINE.

**Required Artefacts:** 2 skill dirs; test_adopted_skills.py; ATTRIBUTION/README/foundations/SECURITY edits; regenerated golden and architecture docs.

**Tests:** test_adopted_skills.py, test_frontmatter_at_top.py, test_prompt_size.py, test_model_invocation_list.py, test_doc_counts.py, tests/codemem/test_plugin_surface.py, the full suite against the baseline.

**Rollback Strategy:**
- Before merge: drop the branch.
- After merge: `git revert` the merge on main, re-run install.sh (it sweeps links whose source is gone), then restore the dirs from the M0 tarball, or install.sh's backup dir, or `scripts/uninstall.sh --restore`.

**Risks:**
1. Genericising rigor changes its meaning: `diff -r` against the local copy; every changed line either removes a G1 token or applies G3, and the diff is saved to provenance.
2. A count site is missed (L-002): the sweep uses the reference.md list, and SECURITY.md:11's sorted name list is checked by `test_security_md_asset_lists_match_disk`.
3. A new orphan appears: the orphan-pin test runs in the milestone suite.

#### Contract
```text
Audit-Profile: full
Critical-Path: doc-count-drift
Files:
  Create  claude-code/skills/rigor/SKILL.md
  Create  claude-code/skills/double-check/SKILL.md
  Create  claude-code/skills/double-check/references/report-template.md
  Modify  claude-code/skills/ops-mode/SKILL.md        # inbound /rigor
  Create  tests/skills/test_adopted_skills.py
  Modify  tests/skills/_private_terms.py         # PR #112 review fixes (amended 2026-12-14)
  Modify  tests/skills/test_private_terms_helper.py
  Modify  TODOS.md                                # close the PR #112 entry
  Modify  docs/ATTRIBUTION.md
  Modify  README.md
  Modify  CHANGELOG.md
  Modify  SECURITY.md
  Modify  docs/spec/claude-code-foundations.md
  Modify  docs/adr/0030-promote-local-skills.md
  Modify  tests/golden/plugin-surface.json
  Modify  docs/architecture/
  Test    tests/skills/test_adopted_skills.py
  Test    tests/skills/test_model_invocation_list.py
  Test    tests/codemem/test_plugin_surface.py
  Test    tests/test_doc_counts.py
```

#### Step 1.0: Merge M0; new branch (HITL)
- **Effort:** 0.2 h · **Complexity:** 15% · **Acceptance:** M0 is on origin/main; the m1 branch is based on it. · **Artefacts:** provenance

#### Step 1.1: RED — test_adopted_skills.py, plus helper tests for the PR #112 findings
- **Effort:** 0.8 h · **Complexity:** 35% · **Acceptance:** pytest fails with an AssertionError on the missing dirs (not a collection error); committed alone before any skill file (L-082). · **Artefacts:** the test

#### Step 1.2: Copy in, genericise, drop the `false` flag, add the ops-mode inbound
- **Effort:** 0.5 h · **Complexity:** 30% · **Acceptance:** 1.1 passes; the shingle check gives 0; the diff is saved. · **Artefacts:** skill dirs, ops-mode

#### Step 1.3: Attribution, counts, CHANGELOG, regen
- **Effort:** 0.7 h · **Complexity:** 35% · **Acceptance:** the count, regen and full-suite criteria hold. · **Artefacts:** docs, golden

---

### Milestone 2: M1 live + session-handover + extract-lessons

- **Goal:** M1 goes live and is retired; the two continuity skills ship.
- **Effort:** 3.5 h · **Complexity:** 45% · **Mode:** AFK (2.0 HITL) · **Gate:** SOFT
- **Baseline:** N/A — pure local code, no API exercised
- **Critical-Path:** doc-count-drift

**Acceptance Criteria:**
- [ ] Step 2.0 makes M1 live:
  - Ste runs `/sole-dev-merge`, then `git pull` on main, then `scripts/install.sh` from the main checkout;
  - the install.sh backup dir lists `skills/rigor` and `skills/double-check`;
  - a `PROBE M1 readlink=ok listed=rigor,double-check descriptions=ok control=unparsed` line is in provenance.
- [ ] session-handover meets all of:
  - zero G1 hits;
  - the mattpocock `handoff` mention is prose, with no `Skill()` or `/x` form;
  - its default paths are `.claude/handovers/` (project, gitignored) and `~/.claude/docs/handovers/` (global).
- [ ] extract-lessons meets all of:
  - it is a skill whose description contains "Use when";
  - it resolves the project file in G3 order;
  - it writes the target file's format and takes the next ID as max + 1;
  - `grep -c 'lessons-pending.json' claude-code/skills/extract-lessons/SKILL.md` = 0.
- [ ] `tests/skills/test_extract_lessons_resolution.py` passes. It runs the fenced `resolve` block from SKILL.md against fixtures and checks seven cases (three added 2026-12-15: a single `lessons-*.md` with its own prefix → `GA-` max + 1; two `lessons-*.md` → `project: ambiguous`; no project file → `project: none`). The first four:
  - both files present → `docs/lessons.md`;
  - only `.claude/docs/lessons.md` → that file;
  - a forge-format fixture → `## L-` heading;
  - a global-format fixture with duplicate IDs → max + 1.
- [ ] Provenance records `extract-lessons-gate.sh rc=0` and `show-pending-lessons.sh (no staging file) rc=0`.
- [ ] Inbound references (orphan pin unchanged):
  - `claude-code/skills/aa-ma-execution/SKILL.md` names `/session-handover` for parking work;
  - `claude-code/skills/ops-mode/SKILL.md` names `/extract-lessons` in its lessons section.
- [ ] Counts are 44 / 17; regen with a clean diff; ADOPTED has 4 entries; the full suite is no worse than BASELINE.
- [ ] A `CRITICAL_PATH_REVIEW — Milestone 2 … — doc-count-drift: <each count site and its new value>` line is in provenance.

**Required Artefacts:** 2 skill dirs, the resolution test, inbound edits, ADR rows.

**Tests:** as M1, plus test_extract_lessons_resolution.py.

**Rollback Strategy:** as M1. The M1 go-live is undone by reverting its merge and re-running install.sh.

**Risks:**
1. A mixed format in the global lessons file: G3 makes the format follow the file, and the test covers both formats.
2. `/extract-lessons` is unreachable between retirement and go-live: its command file is retired only in Step 3.0, after its own PROBE passes.
3. The handover defaults assume the Claude Code layout: they are documented as defaults, not requirements.

#### Contract
```text
Audit-Profile: full
Critical-Path: doc-count-drift
Files:
  Create  claude-code/skills/session-handover/SKILL.md
  Create  claude-code/skills/session-handover/references/template.md
  Create  claude-code/skills/extract-lessons/SKILL.md
  Modify  claude-code/skills/aa-ma-execution/SKILL.md   # inbound /session-handover
  Modify  claude-code/skills/ops-mode/SKILL.md          # inbound /extract-lessons
  Create  tests/skills/test_extract_lessons_resolution.py
  Modify  tests/skills/test_adopted_skills.py
  Modify  README.md
  Modify  CHANGELOG.md
  Modify  SECURITY.md
  Modify  docs/spec/claude-code-foundations.md
  Modify  docs/adr/0030-promote-local-skills.md
  Modify  tests/golden/plugin-surface.json
  Modify  docs/architecture/
  Test    tests/skills/test_extract_lessons_resolution.py
```

#### Step 2.0: M1 go-live: merge, install, PROBE, retire (HITL)
- **Effort:** 0.5 h · **Complexity:** 30% · **Acceptance:** the M1 PROBE line is present; the install backup holds both former dirs. · **Artefacts:** provenance

#### Step 2.1: RED — extend ADOPTED; resolution test
- **Effort:** 0.6 h · **Complexity:** 40% · **Acceptance:** AssertionError failures only; committed alone. · **Artefacts:** tests

#### Step 2.2: Port session-handover
- **Effort:** 0.4 h · **Complexity:** 25% · **Acceptance:** ADOPTED passes for it. · **Artefacts:** skill dir

#### Step 2.3: Convert extract-lessons (G3, drop staging) and add the inbound refs
- **Effort:** 1.2 h · **Complexity:** 55% · **Acceptance:** both tests pass; SKILL.md ≤ 500 lines. · **Artefacts:** skill dir, inbound edits

#### Step 2.4: Counts, regen, suite
- **Effort:** 0.5 h · **Complexity:** 30% · **Acceptance:** the counts and regen criteria hold. · **Artefacts:** docs, golden

---

### Milestone 3: M2 live + plan-authoring-standards + env-var-drift

- **Goal:** M2 goes live. plan-authoring-standards becomes the one source for plan-authoring checks, with every forge citation remapped. env-var-drift ships.
- **Effort:** 3.5 h · **Complexity:** 55% · **Mode:** AFK (3.0 HITL) · **Gate:** SOFT
- **Baseline:** N/A — pure local code, no API exercised
- **Critical-Path:** doc-count-drift

**Acceptance Criteria:**
- [ ] Step 3.0: M2 goes live and `PROBE M2 … listed=session-handover,extract-lessons` is recorded. `~/.claude/commands/extract-lessons.md` is deleted only after its md5 matches the tarball. `ls ~/.claude/commands/extract-lessons.md` then fails.
- [ ] plan-authoring-standards uses PAS-01..PAS-11 (amended 2026-12-15 from ..10: ten lesson-backed checks plus Vertical Slicing, numbered in source order). `grep -cE 'L-0(5[4-9]|6[0-6])' claude-code/skills/plan-authoring-standards/SKILL.md` = 0, and it has zero G1 hits.
- [ ] Every forge citation of the old IDs or of the non-existent `rules/plan-authoring-standards.md` path is remapped. After the edit, `git grep -nE 'plan-authoring-standards\.md|rules/plan-authoring' -- claude-code` = 0, and the old L-IDs cited as plan-authoring evidence become PAS-IDs. The files:
  - `goal-condition-synthesis/SKILL.md:36`
  - `verify-plan/SKILL.md:144`
  - `understand-codebase/references/PLAYBOOK-CONTRIBUTE.md:28`
  - `plan-verification/SKILL.md:11`
  - `plan-verification/references/angles-1-5.md:8,48,148`
  - `plan-verification/references/verification-standards.md:18-35,48`
- [ ] `verification-standards.md` replaces its duplicate checklist with a pointer to `Skill(plan-authoring-standards)` plus a one-line-per-PAS-ID index. New `tests/skills/test_plan_authoring_ssot.py` asserts three things: the PAS index lists exactly the PAS-IDs defined in the skill, the old checklist rows are absent, and Vertical Slicing (PAS-10) appears in the index.
- [ ] env-var-drift uses EVD-01..03. `find claude-code/skills/env-var-drift -type f ! -name SKILL.md` is empty. The project drift script appears only in prose.
- [ ] Inbound reference: `claude-code/skills/python-quality-gates/SKILL.md` names `Skill(env-var-drift)`. The orphan pin is unchanged.
- [ ] Counts are 46 / 17; regen with a clean diff; ADOPTED has 6 entries; the full suite is no worse than BASELINE.
- [ ] A `CRITICAL_PATH_REVIEW — Milestone 3 … — doc-count-drift: <each count site and its new value>` line is in provenance.

**Required Artefacts:** 2 skill dirs, the SSoT test, remapped citations, ADR rows.

**Tests:** as M1, plus test_plan_authoring_ssot.py and tests/commands/test_plan_verification_angle6.py.

**Rollback Strategy:** as M1. The remaps are reverted with the merge.

**Risks:**
1. plan-verification agents lose inline checks: the PAS index keeps one line per check, and the SSoT test pins it.
2. The remap misses a citation: the post-edit `git grep` criterion is the oracle.
3. A reader thinks env-var-drift's Python-only scope (`os.getenv`) covers other languages: the scope is stated in its description.

#### Contract
```text
Audit-Profile: full
Critical-Path: doc-count-drift
Files:
  Create  claude-code/skills/plan-authoring-standards/SKILL.md
  Create  claude-code/skills/env-var-drift/SKILL.md
  Modify  claude-code/skills/plan-verification/references/verification-standards.md
  Modify  claude-code/skills/plan-verification/references/angles-1-5.md
  Modify  claude-code/skills/plan-verification/SKILL.md
  Modify  claude-code/skills/goal-condition-synthesis/SKILL.md
  Modify  claude-code/skills/verify-plan/SKILL.md
  Modify  claude-code/skills/understand-codebase/references/PLAYBOOK-CONTRIBUTE.md
  Modify  claude-code/skills/python-quality-gates/SKILL.md   # inbound Skill(env-var-drift)
  Create  tests/skills/test_plan_authoring_ssot.py
  Modify  tests/skills/test_adopted_skills.py
  Modify  README.md
  Modify  CHANGELOG.md
  Modify  SECURITY.md
  Modify  docs/spec/claude-code-foundations.md
  Modify  docs/adr/0030-promote-local-skills.md
  Modify  tests/golden/plugin-surface.json
  Modify  docs/architecture/
  Test    tests/skills/test_plan_authoring_ssot.py
Retire (outside repo, Step 3.0): ~/.claude/commands/extract-lessons.md
```

#### Step 3.0: M2 go-live and retire extract-lessons.md (HITL)
- **Effort:** 0.5 h · **Complexity:** 30% · **Acceptance:** the PROBE line is present and the command file is gone. · **Artefacts:** provenance

#### Step 3.1: RED — ADOPTED + SSoT test
- **Effort:** 0.5 h · **Complexity:** 35% · **Acceptance:** AssertionError failures only; committed alone. · **Artefacts:** tests

#### Step 3.2: Port both skills (G1, G4)
- **Effort:** 0.8 h · **Complexity:** 40% · **Acceptance:** ADOPTED passes for both. · **Artefacts:** skill dirs

#### Step 3.3: Remap citations and run DRY on verification-standards (Skill(impact-analysis) first)
- **Effort:** 1.2 h · **Complexity:** 60% · **Acceptance:** the SSoT test and the `git grep` criterion pass; an IMPACT entry naming the 8 files is in provenance. · **Artefacts:** the 8 files

#### Step 3.4: Inbound reference, counts, regen, suite
- **Effort:** 0.5 h · **Complexity:** 30% · **Acceptance:** as the milestone criteria. · **Artefacts:** docs, golden

---

### Milestone 4: M3 live + private-terms scan before every push

- **Goal:** M3 goes live. `/sole-dev-merge ship` scans everything it is about to push for private terms, home paths and e-mails, and refuses to push on any hit, so a slip cannot reach the public remote (added 2026-12-15 at Ste's request, after the M2 fixture leak; L-085).
- **Effort:** 3 h · **Complexity:** 60% · **Mode:** AFK (4.0 HITL) · **Gate:** SOFT
- **Baseline:** N/A — local code; the remote is never called by the tests
- **Critical-Path:** hook-modification

**Acceptance Criteria:**
- [ ] Step 4.0: M3 goes live and `PROBE M3 … listed=plan-authoring-standards,env-var-drift` is recorded.
- [ ] The scanner moves to `claude-code/skills/sole-dev-merge/scripts/private_terms.py` (stdlib only); `tests/skills/_private_terms.py` re-exports it, so every existing helper test passes unchanged.
- [ ] `private_terms.py --range <base>..<head>` scans, for every commit in the range: each added line (`+` lines of `git log -p`, never `+++` headers), each file name the commits touch, and each commit message. Lines already on `<base>` are never read. Exit 0 clean, 1 hits, 2 usage or git failure. Each hit prints `<commit-short> <path>:<line>: <kind>` with private terms shown as `<private>`.
- [ ] False positives that must not fire: `git@<host>` SSH remotes, and the `/home/<user>/` and `/home/.../` placeholders.
- [ ] `sdm.sh ship` runs the scan on `$BASE_REF..HEAD` after its argument checks and before `git push`:
  - any hit: `ABORT: ship: private-terms scan: <N> hit(s) — <first hit>`, exit 1, nothing pushed, no PR call;
  - terms file absent: `ABORT: ship: private-terms list not found (<path>); set SDM_PRIVATE_TERMS=none to skip the private layer for this run`, exit 1, nothing pushed;
  - `SDM_PRIVATE_TERMS=none`: private layer skipped with one stderr line saying so; home-path and e-mail checks still run;
  - clean: one stderr line `ship: private-terms scan clean (<N> commits)`.
- [ ] `sdm.sh help` lists the two new ABORT lines; the skill's SKILL.md documents the scan, the opt-out and the rewrite-before-push remedy.
- [ ] Tests: `tests/skills/test_private_terms_range.py` (pytest, temp git repos) covers a term in an intermediate commit removed later, a term in a file name, a term in a commit message, a pre-existing line on base (not flagged), the two false positives, and exit codes; `tests/commands/sdm/ship.bats` gains cases for hit → ABORT with no push, missing list → ABORT, `SDM_PRIVATE_TERMS=none` → push, clean → push.
- [ ] A `CRITICAL_PATH_REVIEW — Milestone 4 … — hook-modification: <files>` line is in provenance; the full suite and `bats --recursive tests/commands/sdm` pass.

**Required Artefacts:** the moved scanner with `--range`, the sdm.sh change, its docs, the tests.

**Tests:** test_private_terms_range.py, ship.bats, the existing helper tests.

**Rollback Strategy:** revert the merge and re-run install.sh; the scan is one call in `cmd_ship`.

**Risks:**
1. A false positive blocks a legitimate push: the opt-out covers the private layer; known public-layer false positives are tested; the ABORT names the hit so it can be fixed or reworded.
2. The scan is skipped by an unexpected path (no BASE_REF, git error): any scanner exit other than 0 or 1 aborts the push (fail closed).
3. Someone else's machine has no terms list: the ABORT says exactly how to opt out for one run.

#### Contract
```text
Audit-Profile: full
Critical-Path: hook-modification
Files:
  Create  claude-code/skills/sole-dev-merge/scripts/private_terms.py
  Modify  tests/skills/_private_terms.py                  # re-export shim
  Modify  claude-code/skills/sole-dev-merge/scripts/sdm.sh
  Modify  claude-code/skills/sole-dev-merge/SKILL.md
  Create  tests/skills/test_private_terms_range.py
  Modify  tests/commands/sdm/ship.bats
  Modify  CHANGELOG.md
  Test    tests/skills/test_private_terms_range.py
  Test    tests/commands/sdm/ship.bats
```

#### Step 4.0: M3 go-live (HITL)
- **Effort:** 0.4 h · **Complexity:** 25% · **Acceptance:** the PROBE M3 line is present. · **Artefacts:** provenance

#### Step 4.1: RED — range scan and ship cases
- **Effort:** 0.8 h · **Complexity:** 50% · **Acceptance:** AssertionError / bats failures only; committed alone. · **Artefacts:** tests

#### Step 4.2: Move the scanner and add `--range`
- **Effort:** 0.8 h · **Complexity:** 55% · **Acceptance:** range tests and existing helper tests pass. · **Artefacts:** private_terms.py, shim

#### Step 4.3: Wire it into `sdm.sh ship`; docs
- **Effort:** 0.6 h · **Complexity:** 55% · **Acceptance:** ship.bats passes; shellcheck clean; help lists the ABORT lines. · **Artefacts:** sdm.sh, SKILL.md

#### Step 4.4: Suite, changelog, review line
- **Effort:** 0.4 h · **Complexity:** 30% · **Acceptance:** full suite + sdm bats pass; CRITICAL_PATH_REVIEW written. · **Artefacts:** CHANGELOG, provenance

---

### Milestone 5: M4 live + doc cluster (doc-drift-detection + doc-sync)

- **Goal:** M4 goes live (amended 2026-12-15). doc-drift-detection ships: split under the cap, shellcheck-clean, run by pytest, and off the EXTERNAL allowlist. The merged `doc-sync --fix` ships.
- **Effort:** 5.5 h · **Complexity:** 65% · **Mode:** AFK (4.0 HITL) · **Gate:** SOFT
- **Baseline:** N/A — pure local code, no API exercised
- **Critical-Path:** doc-count-drift

**Acceptance Criteria:**
- [ ] Step 5.0: M4 goes live with a `LIVE M4 …` provenance line: the installed `sdm.sh help` lists the private-terms ABORT lines.
- [ ] `doc-drift-detection/SKILL.md` meets all of:
  - ≤ 500 lines;
  - tier procedures live in `references/`, and each file over 100 lines has a TOC (`test_references_over_threshold_have_a_toc`);
  - new `tests/skills/test_doc_drift_split.py` asserts that every `## ` heading of the original (listed in reference.md) appears in SKILL.md or `references/`;
  - the "14 assertions" text equals the count from the actual run;
  - the forge test path appears at `SKILL.md` and `tests/test_tier1.sh:22`;
  - `grep -c 'auto-loads every session' CHECK-DEFINITIONS.md` = 0.
- [ ] `shellcheck claude-code/skills/doc-drift-detection/**/*.sh` exits 0, with SC2038, SC2155 and SC2015 fixed in code, not disabled.
- [ ] `tests/skills/test_doc_drift_tier1.py` runs `bash …/tests/test_tier1.sh` and asserts rc 0. It is collected by the default `uv run pytest` and by CI's `uv run pytest tests`.
- [ ] G2 for the whole skill dir, scripts, tests and fixtures included:
  - `doc-fix` becomes `Skill(doc-sync)` with `--fix`;
  - `commit-and-push`, `pre-commit-full` and `git-status-smart` become prose (restored in M6), each recorded by file:line in the Result Log;
  - release-prep* becomes "the project's release script";
  - `doc-auto-render` becomes prose;
  - the env-drift script becomes `Skill(env-var-drift)`.
  `test_every_skill_target…` and `test_only_the_fork_route_command_dangles` pass unchanged.
- [ ] doc-sync defaults to detect and report, and applies fixes with `--fix`. `grep -cE "git log --(format|pretty)=%s|git add (-A|\\.)" claude-code/skills/doc-sync/SKILL.md` = 0.
- [ ] `doc-drift-detection` is removed from `surface_allowlist.py` EXTERNAL `skill`. `test_every_allowlisted_external_is_still_referenced` passes, and the `tests/assets/test_understand_codebase_xrefs.py:10` docstring no longer says "not shipped".
- [ ] Counts are 48 / 18; regen with a clean diff; ADOPTED has 8 entries; the full suite is no worse than BASELINE.
- [ ] A `CRITICAL_PATH_REVIEW — Milestone 5 … — doc-count-drift: <each count site and its new value>` line is in provenance.

**Required Artefacts:** 2 skill dirs, 2 tests, the allowlist edit, the xref docstring, ADR rows.

**Tests:** as M1, plus test_doc_drift_tier1.py, test_doc_drift_split.py, test_prompt_size.py and shellcheck.

**Rollback Strategy:** as M1. The allowlist entry is restored by the revert.

**Risks:**
1. The split loses content: the heading-preservation test.
2. understand-codebase and codebase-onboarding-health (12 inbound refs) change behaviour: run `Skill(impact-analysis)` on those refs; they become ON_DISK edges to the same skill text.
3. Fixture files under the skill dir trip repo tooling (pre-commit, count scanners): run `pre-commit run --files <fixtures>` in 4.2, and if it is not clean, rename the fixtures out of the scanned patterns.

#### Contract
```text
Audit-Profile: full
Critical-Path: doc-count-drift
API-Break: codemem.draw.surface_allowlist.EXTERNAL — `doc-drift-detection` leaves the skill set because the skill now ships (ON_DISK); consumers are plugin_surface._classify and the hook-name union (lookups by name) and test_plugin_surface, which requires the removal
Files:
  Create  claude-code/skills/doc-drift-detection/SKILL.md
  Create  claude-code/skills/doc-drift-detection/CHECK-DEFINITIONS.md
  Create  claude-code/skills/doc-drift-detection/references/
  Create  claude-code/skills/doc-drift-detection/scripts/analyze-skip-history.sh
  Create  claude-code/skills/doc-drift-detection/tests/test_tier1.sh
  Create  claude-code/skills/doc-drift-detection/tests/fixtures/
  Create  claude-code/skills/doc-sync/SKILL.md
  Modify  packages/codemem-mcp/src/codemem/draw/surface_allowlist.py   # EXTERNAL skill: - doc-drift-detection
  Create  tests/skills/test_doc_drift_tier1.py
  Create  tests/skills/test_doc_drift_split.py
  Modify  tests/assets/test_understand_codebase_xrefs.py
  Modify  tests/skills/test_adopted_skills.py
  Modify  README.md
  Modify  CHANGELOG.md
  Modify  SECURITY.md
  Modify  docs/spec/claude-code-foundations.md
  Modify  docs/adr/0030-promote-local-skills.md
  Modify  tests/golden/plugin-surface.json
  Modify  docs/architecture/
  Test    tests/skills/test_doc_drift_tier1.py
  Test    tests/skills/test_doc_drift_split.py
```

#### Step 5.0: M4 go-live (HITL)
- **Effort:** 0.4 h · **Complexity:** 25% · **Acceptance:** `readlink -f ~/.claude/skills/sole-dev-merge` resolves into the plugin worktree, and the installed `sdm.sh help` lists the private-terms ABORT lines; recorded as `LIVE M4 …` in provenance. · **Artefacts:** provenance

#### Step 5.1: RED — ADOPTED + tier1 wrapper + split test
- **Effort:** 0.5 h · **Complexity:** 35% · **Acceptance:** AssertionError failures only; committed alone. · **Artefacts:** tests

#### Step 5.2: Port and split doc-drift-detection; fix shellcheck, paths and counts; resolve G2
- **Effort:** 2 h · **Complexity:** 65% · **Acceptance:** ≤ 500 lines; tier1, split and shellcheck pass; zero new dangling. · **Artefacts:** skill dir

#### Step 5.3: Build doc-sync from doc-sync + doc-fix
- **Effort:** 1 h · **Complexity:** 55% · **Acceptance:** ADOPTED passes; the grep criterion holds. · **Artefacts:** skill dir

#### Step 5.4: Allowlist, xref docstring, counts, regen, suite
- **Effort:** 0.8 h · **Complexity:** 45% · **Acceptance:** as the milestone criteria. · **Artefacts:** allowlist, golden

---

### Milestone 6: M5 live + commit cluster (commit-and-push, git-status-smart, please-proceed)

- **Goal:** M5 goes live and the 2 doc commands are retired. The three workflow skills ship to forge policy, and M5's temporary prose becomes real references again.
- **Effort:** 7 h (prototype included) · **Complexity:** 70% · **Mode:** HITL · **Gate:** HARD
- **Baseline:** N/A — pure local code, no API exercised
- **Critical-Path:** doc-count-drift
- **Prototype-Required:** YES

**Acceptance Criteria:**
- [ ] Step 6.0 makes M5 live and retires the doc commands:
  - `PROBE M5 … listed=doc-drift-detection,doc-sync` is recorded;
  - `~/.claude/commands/{doc-sync,doc-fix}.md` are deleted after md5 = tarball;
  - the local callers (`commands/{release-prep,release-prep-fast,commit-local}.md` and `skills/doc-auto-render/SKILL.md`) are patched from `/doc-fix` to `/doc-sync --fix`;
  - `grep -rl '/doc-fix' ~/.claude/{commands,skills,rules,hooks} --exclude-dir=backups` is empty.
- [ ] A provenance line `[ts] PROTOTYPE — Milestone 6: M5 live + commit cluster (commit-and-push, git-status-smart, please-proceed) — <verdict> — verdict-changes-plan: YES|NO` exists. The prototype branch `prototype/commit-and-push-detect` exercises detection and branch/host reporting on 4 fixture repos: Makefile, pre-commit, uv/pyproject, package.json.
- [ ] `commit-and-push/scripts/detect-checks.sh [--quick|--full] [repo-dir]` meets all of:
  - prints `<kind>\t<command>` lines in the order Makefile → `.pre-commit-config.yaml` → pyproject/uv → package.json;
  - exits 0 when a check is found, 2 on a usage error, 3 when none is found;
  - `branch-info.sh [repo-dir]` prints `default=<yes|no>\thost=<github|gitlab|unknown>` and exits 0 (2 on usage). The default branch is the `origin/HEAD` target, falling back to main/master when there is no remote HEAD. Host comes from the push URLs; dual push URLs (GitLab origin plus GitHub mirror) report both;
  - committing on the default branch is allowed (amended 2026-12-14, Ste). Before a push to the default branch the skill asks once (global git rule), and prints a host hint: GitHub `/sole-dev-merge` or `gh pr create`, GitLab `glab mr create`. The local dual-remote advisory is kept;
  - `tests/commands/commit-and-push-detect-checks.bats` covers the 4 fixtures, the none case, no-remote-HEAD, GitHub, GitLab, self-hosted (unknown) and dual-push-URL remotes, a commit on main succeeding, and the footer helper being absent (fail closed, one stderr line). That file is already in CI's `bats tests/commands/*.bats` glob.
- [ ] commit-and-push SKILL.md meets all of:
  - `disable-model-invocation: true`;
  - `grep -cE 'git add (-A|\\.)' = 0`;
  - the only push form is `git push -u origin HEAD`;
  - the footer comes only from `emit_aa_ma_footer`. The helper is resolved skill-relative first (`$SKILL_DIR/../../hooks/lib/aa-ma-footer.sh`), then `~/.claude/hooks/lib/aa-ma-footer.sh`, checked with `[[ -r ]]` before sourcing; if neither resolves it fails closed;
  - no `Doc-Check-Skip` or `Code-Review-Skip` footers;
  - it names `/git-status-smart` (the inbound reference).
- [ ] `test_model_invocation_list.py` EXPECTED has the 5 names, its docstring says "five", and ADR-0020:53-60 is amended in place.
- [ ] git-status-smart has no `src/`-style package paths (grep = 0), and every `Skill(x)` or `/x` it names is ON_DISK.
- [ ] please-proceed meets all of:
  - its H2s are exactly `Execution loop` and `Completion protocol`;
  - ≤ 150 lines;
  - links `rules/aa-ma.md` and `coding-standards.md`;
  - `grep -cE 'git add|git push' = 0`;
  - no truncated `/execute-aa-ma-` glob;
  - `aa-ma-execution/SKILL.md:33` reads `/please-proceed`.
- [ ] gstack `review` and `document-release` are added to `surface_allowlist.py` EXTERNAL only if shipped text names them. `test_every_allowlisted_external_is_still_referenced` passes either way.
- [ ] Every M5 temporary-prose hit in the M5 Result Log is a real reference again, as is `python-quality-gates/SKILL.md:26-38`, whose "automatically enforced" claim is corrected. `docs/spec/aa-ma-specification.md:485` names the shipped skills.
- [ ] Counts are 51 / 21; regen with a clean diff; ADOPTED has all 11; the golden has zero DANGLING among the 11, and the orphan and dangling pins are unchanged; the full suite and bats are no worse than BASELINE.
- [ ] A `CRITICAL_PATH_REVIEW — Milestone 6 … — doc-count-drift: <each count site and its new value>` line is in provenance.
- [ ] A HARD GATE APPROVAL for Milestone 6 is in context-log before COMPLETE.

**Required Artefacts:** 3 skill dirs (commit-and-push with scripts/), the bats file, prototype branch and verdict, the ADR-0020 amendment, allowlist, spec and README edits.

**Tests:** as M1, plus `bats tests/commands/commit-and-push-detect-checks.bats`, test_model_invocation_list.py and shellcheck on the new scripts.

**Rollback Strategy:** as M1. The doc commands and local-caller patches come back from the M0 tarball.

**Risks:**
1. The default branch or host is misdetected: fallback order and bats cases cover it; a misdetection only changes the hint, never blocks a commit.
2. The footer helper is not installed: fail closed with one stderr line; bats covers it.
3. `/please_proceed` muscle memory: the description names the old spelling, and the CHANGELOG notes the rename.

#### Contract
```text
Audit-Profile: full
Critical-Path: doc-count-drift
Prototype-Required: YES
Files:
  Create  claude-code/skills/commit-and-push/SKILL.md
  Create  claude-code/skills/commit-and-push/scripts/detect-checks.sh
  Create  claude-code/skills/commit-and-push/scripts/branch-info.sh
  Create  claude-code/skills/git-status-smart/SKILL.md
  Create  claude-code/skills/please-proceed/SKILL.md
  Create  tests/commands/commit-and-push-detect-checks.bats
  Modify  claude-code/skills/aa-ma-execution/SKILL.md
  Modify  claude-code/skills/python-quality-gates/SKILL.md
  Modify  claude-code/skills/doc-drift-detection/SKILL.md
  Modify  claude-code/skills/doc-drift-detection/CHECK-DEFINITIONS.md
  Modify  claude-code/skills/doc-drift-detection/references/
  Modify  claude-code/skills/doc-sync/SKILL.md
  Modify  packages/codemem-mcp/src/codemem/draw/surface_allowlist.py
  Modify  tests/skills/test_model_invocation_list.py
  Modify  tests/skills/test_adopted_skills.py
  Modify  docs/adr/0020-commands-become-skills.md
  Modify  docs/spec/aa-ma-specification.md
  Modify  README.md
  Modify  CHANGELOG.md
  Modify  SECURITY.md
  Modify  docs/spec/claude-code-foundations.md
  Modify  docs/adr/0030-promote-local-skills.md
  Modify  tests/golden/plugin-surface.json
  Modify  docs/architecture/
  Test    tests/commands/commit-and-push-detect-checks.bats
  Test    tests/skills/test_model_invocation_list.py
# file: claude-code/skills/commit-and-push/scripts/detect-checks.sh
# CLI: detect-checks.sh [--quick|--full] [repo-dir]   stdout "<kind>\t<command>" lines; exit 0 found / 2 usage / 3 none
# file: claude-code/skills/commit-and-push/scripts/branch-info.sh
# CLI: branch-info.sh [repo-dir]   stdout "default=<yes|no>\thost=<github|gitlab|unknown>[,…]"; exit 0 / 2 usage. Never refuses.
Retire (outside repo, Step 6.0): ~/.claude/commands/{doc-sync,doc-fix}.md
```

#### Step 6.0: M5 go-live, retire doc commands, patch local callers (HITL)
- **Effort:** 0.6 h · **Complexity:** 35% · **Acceptance:** PROBE present; the grep is empty. · **Artefacts:** provenance

#### Step 6.1: Prototype detect-checks + branch-info on prototype/ branch (HITL)
- **Effort:** 2 h · **Complexity:** 60% · **Acceptance:** PROTOTYPE line present; if verdict-changes-plan is YES, the plan is amended before 5.2. · **Artefacts:** prototype branch

#### Step 6.2: RED — bats, EXPECTED, ADOPTED
- **Effort:** 0.8 h · **Complexity:** 45% · **Acceptance:** fails for the missing scripts and skills; committed alone. · **Artefacts:** tests

#### Step 6.3: Build commit-and-push (scripts + SKILL.md)
- **Effort:** 1.5 h · **Complexity:** 75% · **Acceptance:** bats, frontmatter and invocation-list tests pass; shellcheck clean. · **Artefacts:** skill dir

#### Step 6.4: Port git-status-smart and slim please-proceed; fix aa-ma-execution:33
- **Effort:** 1.2 h · **Complexity:** 50% · **Acceptance:** the grep and H2 criteria hold. · **Artefacts:** skill dirs

#### Step 6.5: Restore references, allowlist, ADR-0020, spec, counts, regen, HARD gate
- **Effort:** 0.9 h · **Complexity:** 45% · **Acceptance:** as the milestone criteria; GATE APPROVAL present. · **Artefacts:** docs, golden, context-log

---

### Milestone 7: M6 live + minor release

- **Goal:** M6 goes live, the last 5 commands are retired, and v0.21.0 is cut.
- **Effort:** 1.2 h · **Complexity:** 30% · **Mode:** HITL · **Gate:** HARD
- **Baseline:** N/A — pure local code, no API exercised
- **Critical-Path:** version-pipeline
- **TDD-Waiver:** tooling-config  <!-- CHANGELOG/README/VERSION/pyproject edits are written by release.sh itself, not hand-authored -->

**Acceptance Criteria:**
- [ ] Step 7.0 makes M6 live and retires the commit commands:
  - `PROBE M6 … listed=commit-and-push,git-status-smart,please-proceed` is recorded;
  - `~/.claude/commands/{commit-and-push,pre-commit-full,pre-commit-quick,please_proceed,git-status-smart}.md` are deleted after md5 = tarball;
  - local callers are patched: `/pre-commit-full` → `/commit-and-push --full`, `/pre-commit-quick` → `/commit-and-push --quick`, `/please_proceed` → `/please-proceed`;
  - `grep -rlE '/(pre-commit-full|pre-commit-quick|please_proceed)\b' ~/.claude/{commands,skills,rules,hooks,docs} --exclude-dir=backups` is empty.
- [ ] On main == origin/main, `uv run pytest -q` and the bats suites pass (L-083).
- [ ] Context-log has `RELEASE DRY-RUN REVIEWED — approved by Ste` after `scripts/release.sh minor --headline "…" --dry-run`, written before the real run.
- [ ] The real run passes all of: `git cat-file -t v0.21.0` = `tag`; `gh release view v0.21.0` exits 0; `## Unreleased` holds no bullets.
- [ ] CRITICAL_PATH_REVIEW and GATE APPROVAL entries are written.

**Required Artefacts:** tag, GitHub Release, CHANGELOG heading.

**Tests:** the full suite on main before the release cut.

**Rollback Strategy:** the rollback section of `docs/runbooks/release.md`. Commands come back from the M0 tarball.

**Risks:**
1. Stale main: release.sh refuses unless HEAD == origin/main (release.sh:40-43).
2. Missing notes: each of M1–M6 adds its Unreleased entry, and the dry run shows them.
3. Pushing without approval: an explicit ask before the real run.

#### Contract
```text
Audit-Profile: infra
Critical-Path: version-pipeline
Files:
  Modify  CHANGELOG.md
  Modify  README.md
  Modify  pyproject.toml      # by cz via release.sh; never hand-edited
  Modify  VERSION             # by cz (version_files); never hand-edited
# CLI: scripts/release.sh minor --headline "<text>" [--dry-run]
Retire (outside repo, Step 7.0): ~/.claude/commands/{commit-and-push,pre-commit-full,pre-commit-quick,please_proceed,git-status-smart}.md
```

#### Step 7.0: M6 go-live, retire commands, patch local callers (HITL)
- **Effort:** 0.6 h · **Complexity:** 35% · **Acceptance:** PROBE present; the grep is empty. · **Artefacts:** provenance

#### Step 7.1: Merge the m6 branch (HITL)
- **Effort:** 0.2 h · **Complexity:** 15% · **Acceptance:** Ste types `/sole-dev-merge`; the 6.0 evidence is on origin/main; local main == origin/main. · **Artefacts:** provenance (recorded in the 6.2 plan-signed commit)

#### Step 7.2: Release dry run, review, real run (HITL)
- **Effort:** 0.6 h · **Complexity:** 30% · **Acceptance:** as the milestone criteria. · **Artefacts:** tag, release

## Dependencies & Assumptions

### Dependencies

| Dependency | Class | Notes |
|---|---|---|
| `uv`, `bats`, `shellcheck` | Dev-only | suites and CI parity |
| codemem (workspace member) | Dev-only | `scripts/regen-generated.sh` |
| `~/.local/share/codemem-plugin-wt` | Required | install target (ADR-0025); advanced only by install.sh |
| `claude` CLI (`~/.local/bin/claude`) | Dev-only | PROBE; Ste runs it with a `!` line |
| `/sole-dev-merge` | Required | the only route to main; Ste types it per milestone |
| gstack `review`, `document-release` | Optional | declared-external only if referenced (M6) |

### Assumptions

1. The usage counts are a proxy (transcripts since 2026-06-01). Ste chose each item explicitly, so the scope does not depend on them.
2. A skill shadows a same-name personal command; per the docs this is unverified for `~/.claude/commands`. Each command file is retired right after its skill's PROBE passes, so the overlap window is one step.
3. Origins: 10 Promotions + 1 Adaptation, based on no upstream copy across plugins, `_archive`, `.agents`, gstack and GSD (the ADR-0019 evidence standard). If an upstream turns up, the row becomes a Fork with a FORKS.json entry and LICENSE.
4. Retired names are invoked outside `~/.claude/commands` only where Step 6.0/7.0 greps find them; the forge's own hit, `aa-ma-specification.md:485`, is in M6. `session-briefing.sh:38` `run /extract-lessons` still resolves, to the skill.

## 12. Engineering Standards Declaration

| Theme | Applies | Rationale |
|---|---|---|
| 1 Verification & Truth | yes | Each promotion is proven live by readlink plus an isolated load probe; M6 prototypes its new detection and branch/host logic. |
| 2 Development Principles | yes | Every milestone commits its RED test alone first (L-082). DRY drives the plan-authoring SSoT and the doc-sync and commit-and-push merges. |
| 3 Reasoning & Planning | yes | The scope came from a 17-question evidence-led grill and a 6-angle verification; subagent dispatches are logged. |
| 4 Safety & Continuity | yes | A whole-directory backup (global lesson L-1300), go-live before retirement with md5 checks, a public-safe G1 check, and lessons L-002/L-082/L-083/L-084 shape the gates. |
| 5 Execution Checklist | yes | doc-count-drift, version-pipeline and Prototype-Required evidence are HARD checks. |
| 6 Sync & Commit Discipline | yes | Per-sub-step Result Logs, signed commits, one branch per milestone, M6 and M7 HARD gates. |

## 13. Architecture View

### Component view
```mermaid
flowchart LR
  n1a46oz0["packages/codemem-mcp/src/codemem/draw/plugin_surface.py"]
  np8rlzg["packages/codemem-mcp/src/codemem/draw/surface_allowlist.py"]
  n1a46oz0 -->|"@import"| np8rlzg
  T["tests/skills/test_adopted_skills.py (new)"] -->|will check names against| np8rlzg
  OM["claude-code/skills/ops-mode/SKILL.md"] -->|will name| R["claude-code/skills/rigor/SKILL.md (new)"]
  OM -->|will name| EL["claude-code/skills/extract-lessons/SKILL.md (new)"]
  R -->|will invoke| D["claude-code/skills/double-check/SKILL.md (new)"]
  DCref["claude-code/skills/double-check/references/ (new)"] -->|template for| D
  AE["claude-code/skills/aa-ma-execution/SKILL.md"] -->|will name| SH["claude-code/skills/session-handover/SKILL.md (new)"]
  AE -->|will point to| PP["claude-code/skills/please-proceed/SKILL.md (new)"]
  SHref["claude-code/skills/session-handover/references/ (new)"] -->|template for| SH
  PVdir["claude-code/skills/plan-verification/"] -->|will point to| PAS["claude-code/skills/plan-authoring-standards/SKILL.md (new)"]
  GCS["claude-code/skills/goal-condition-synthesis/SKILL.md"] -->|will cite| PAS
  VP["claude-code/skills/verify-plan/SKILL.md"] -->|will cite| PAS
  SDM["claude-code/skills/sole-dev-merge/scripts/sdm.sh"] -->|will scan before push with| PT["claude-code/skills/sole-dev-merge/scripts/private_terms.py (new)"]
  PTS["tests/skills/_private_terms.py"] -->|will re-export| PT
  SDMS["claude-code/skills/sole-dev-merge/SKILL.md"] -->|documents| SDM
  UC["claude-code/skills/understand-codebase/references/PLAYBOOK-CONTRIBUTE.md"] -->|will cite| PAS
  PQG["claude-code/skills/python-quality-gates/SKILL.md"] -->|will name| EVD["claude-code/skills/env-var-drift/SKILL.md (new)"]
  PQG -->|will name| CP["claude-code/skills/commit-and-push/SKILL.md (new)"]
  DDDdir["claude-code/skills/doc-drift-detection/ (new)"] -->|routes to| DS["claude-code/skills/doc-sync/SKILL.md (new)"]
  DS -->|will invoke| DDDdir
  DDDdir -->|will invoke| EVD
  CPdir["claude-code/skills/commit-and-push/ (new)"] -->|holds scripts of| CP
  CP -->|will source| F["claude-code/hooks/lib/aa-ma-footer.sh"]
  CP -->|will name| GSS["claude-code/skills/git-status-smart/SKILL.md (new)"]
  CP -->|will offer| DS
  GSS -->|will recommend| CP
  REL["scripts/release.sh"] -->|will bump| VER["VERSION"]
```

### Flow view
```mermaid
sequenceDiagram
  participant L as Local source
  participant B as Milestone branch
  participant G as Milestone gate
  participant M as main
  participant W as Live worktree
  L->>B: copy and genericise, md5 checked
  B->>B: RED test committed alone, then GREEN, counts swept
  B->>G: regen clean, suite vs baseline, impact
  G->>M: Ste types sole-dev-merge
  M->>W: next milestone step 0 runs install.sh
  W->>L: readlink and probe pass, then retire local copy
  M->>M: M7 only, release.sh minor behind HARD gate
```

### Milestone graph

```mermaid
flowchart LR
  M0("Milestone 0: Baseline, backup, ADR draft")
  M1("Milestone 1: rigor + double-check")
  M2("Milestone 2: M1 live + session-handover + extract-lessons")
  M3("Milestone 3: M2 live + plan-authoring-standards + env-var-drift")
  M4("Milestone 4: M3 live + private-terms scan before every push")
  M5("Milestone 5: M4 live + doc cluster (doc-drift-detection + doc-sync)")
  M6("Milestone 6: M5 live + commit cluster (commit-and-push, git-status-smart, please-proceed)")
  M7("Milestone 7: M6 live + minor release")
  M0 --> M1
  M1 --> M2
  M2 --> M3
  M3 --> M4
  M4 --> M5
  M5 --> M6
  M6 --> M7
```

## Next Action

**Do this first:** Step 0.1: `git switch -c feat/adopt-local-skills-m0` from `f2763d12` (main == origin/main), run `uv run pytest -q` and `bats --recursive tests/hooks/`, and record `BASELINE` in provenance.
**Update:** TASKS (Step 0.1 Result Log) and PROVENANCE.

## AA-MA File Mapping

- **tasks.md:** one `## Milestone N` per milestone, `### Sub-step N.M` per step (N.0 = go-live of the previous cluster), Status PENDING.
- **reference.md:** Sources (14 rows with md5), Count sites, PROBE procedure, test names, G1–G7, branch names.
- **context-log.md:** grill decisions, approach A, themes, prototype M6, the verification rev-3 changes.
- **provenance.log:** initialization, ENG_STANDARDS_DECLARED, the plan-marker slug.
